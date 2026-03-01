from flask import Flask, request, jsonify
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from functools import wraps
import os
import time
import logging
from werkzeug.utils import secure_filename
import hashlib
import json

from config import Config
from services.guardrails import GuardrailsService
from services.audit_logger import AuditLogger
from services.multimodal_analyzer import MultimodalAnalyzer
from utils.file_processor import FileProcessor
from utils.metrics import MetricsTracker

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

app = Flask(__name__)
app.config.from_object(Config)
os.makedirs(Config.UPLOAD_FOLDER, exist_ok=True)

limiter = Limiter(app=app, key_func=get_remote_address, default_limits=[f"{Config.RATE_LIMIT_PER_MINUTE}/minute"], storage_uri="memory://")

multimodal_analyzer = MultimodalAnalyzer()

def require_api_key(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if request.headers.get('X-API-Key') != Config.API_KEY:
            return jsonify({'error': 'Unauthorized'}), 401
        return f(*args, **kwargs)
    return decorated

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in Config.ALLOWED_EXTENSIONS

@app.route('/health', methods=['GET'])
def health():
    return jsonify({'status': 'healthy'}), 200

@app.route('/metrics', methods=['GET'])
def metrics():
    from prometheus_client import generate_latest
    return generate_latest(), 200, {'Content-Type': 'text/plain'}

@app.route('/governance-report', methods=['GET'])
@require_api_key
def governance_report():
    try:
        audit_files = list(AuditLogger.LOG_DIR.glob('audit_*.jsonl'))
        total_requests = total_cost = 0
        status_counts = {}
        for f in audit_files:
            for line in open(f):
                entry = json.loads(line)
                total_requests += 1
                total_cost += entry.get('cost_usd', 0)
                status_counts[entry.get('status', 'unknown')] = status_counts.get(entry.get('status', 'unknown'), 0) + 1
        return jsonify({'total_requests': total_requests, 'total_cost_usd': round(total_cost, 4), 'status_breakdown': status_counts}), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/multimodal-analyze', methods=['POST'])
@require_api_key
def multimodal_analyze():
    start_time = time.time()
    api_key_hash = hashlib.sha256(request.headers.get('X-API-Key', '').encode()).hexdigest()
    filepath = None
    try:
        query = request.form.get('query', 'Extract all information')
        
        # Check for adversarial queries
        adversarial_check = GuardrailsService.check_adversarial_query(query)
        if adversarial_check['is_adversarial']:
            AuditLogger.log_request('/multimodal-analyze', request.remote_addr, api_key_hash, 'gemini-2.0', 'blocked', 'adversarial_blocked', metadata={'query': query[:100], 'reason': adversarial_check['reason']})
            return jsonify({'error': 'Query blocked by security guardrails', 'reason': 'Potential adversarial pattern detected'}), 422
        
        # Check if plain text input
        if 'text' in request.form:
            text_input = request.form.get('text')
            file_data = {'type': 'text', 'text': text_input, 'image': None}
            result = multimodal_analyzer.analyze(file_data, query)
            
            try:
                parsed_response = json.loads(result['response'].strip('```json').strip('```').strip())
                response_data = {'data': parsed_response, 'summary': result['summary']}
            except:
                response_data = {'data': {'response': result['response']}, 'summary': result['summary']}
            
            cost = result['tokens'] * 0.00025
            AuditLogger.log_request('/multimodal-analyze', request.remote_addr, api_key_hash, 'gemini-2.0', 'text', 'success', cost=cost, tokens=result['tokens'], metadata={'query': query[:100]})
            MetricsTracker.track_request('success')
            MetricsTracker.track_duration(time.time() - start_time)
            MetricsTracker.track_api_call('gemini', result['tokens'], result['tokens'])
            return jsonify(response_data), 200
        
        # File upload
        if 'file' not in request.files:
            AuditLogger.log_request('/multimodal-analyze', request.remote_addr, api_key_hash, 'gemini-2.0', 'none', 'error')
            return jsonify({'error': 'No file or text provided'}), 400
        
        file = request.files['file']
        
        if not allowed_file(file.filename):
            AuditLogger.log_request('/multimodal-analyze', request.remote_addr, api_key_hash, 'gemini-2.0', file.content_type, 'error')
            return jsonify({'error': 'Invalid file type'}), 400
        
        filepath = os.path.join(Config.UPLOAD_FOLDER, secure_filename(file.filename))
        file.save(filepath)
        file_data = FileProcessor.process_file(filepath)
        result = multimodal_analyzer.analyze(file_data, query)
        
        try:
            parsed_response = json.loads(result['response'].strip('```json').strip('```').strip())
            response_data = {'data': parsed_response, 'summary': result['summary']}
        except:
            response_data = {'data': {'response': result['response']}, 'summary': result['summary']}
        
        cost = result['tokens'] * 0.00025
        AuditLogger.log_request('/multimodal-analyze', request.remote_addr, api_key_hash, 'gemini-2.0', file_data['type'], 'success', cost=cost, tokens=result['tokens'], metadata={'query': query[:100]})
        MetricsTracker.track_request('success')
        MetricsTracker.track_duration(time.time() - start_time)
        MetricsTracker.track_api_call('gemini', result['tokens'], result['tokens'])
        
        os.remove(filepath)
        return jsonify(response_data), 200
    except Exception as e:
        logger.error(f"Error: {e}")
        AuditLogger.log_request('/multimodal-analyze', request.remote_addr, api_key_hash, 'gemini-2.0', 'unknown', 'error')
        if filepath and os.path.exists(filepath):
            os.remove(filepath)
        return jsonify({'error': str(e)}), 500

@app.errorhandler(429)
def ratelimit_handler(e):
    return jsonify({'error': 'Rate limit exceeded'}), 429

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=False)
