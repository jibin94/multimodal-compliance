import json
import logging
from datetime import datetime
from pathlib import Path

logger = logging.getLogger(__name__)

class AuditLogger:
    """Compliance audit logging for AI API requests"""
    
    LOG_DIR = Path("audit_logs")
    
    @classmethod
    def _ensure_log_dir(cls):
        cls.LOG_DIR.mkdir(exist_ok=True)
    
    @classmethod
    def log_request(cls, endpoint, user_ip, api_key_hash, model, input_type, 
                   status, cost=0.0, tokens=0, metadata=None):
        """Log API request for audit trail"""
        cls._ensure_log_dir()
        
        log_entry = {
            "timestamp": datetime.utcnow().isoformat(),
            "endpoint": endpoint,
            "user_ip": user_ip,
            "api_key_hash": api_key_hash[:8],  # Partial hash for privacy
            "model": model,
            "input_type": input_type,
            "status": status,
            "cost_usd": round(cost, 6),
            "tokens": tokens,
            "metadata": metadata or {}
        }
        
        log_file = cls.LOG_DIR / f"audit_{datetime.utcnow().strftime('%Y%m%d')}.jsonl"
        
        try:
            with open(log_file, 'a') as f:
                f.write(json.dumps(log_entry) + '\n')
        except Exception as e:
            logger.error(f"Failed to write audit log: {e}")
