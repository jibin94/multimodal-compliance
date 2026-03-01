from prometheus_client import Counter, Histogram, Gauge
import time

# Metrics
request_count = Counter('resume_parse_requests_total', 'Total resume parse requests', ['status'])
request_duration = Histogram('resume_parse_duration_seconds', 'Request duration')
api_calls = Counter('llm_api_calls_total', 'Total LLM API calls', ['provider'])
api_cost = Gauge('llm_api_cost_total', 'Total estimated API cost in USD', ['provider'])
cache_hits = Counter('cache_hits_total', 'Total cache hits')
cache_misses = Counter('cache_misses_total', 'Total cache misses')

class MetricsTracker:
    # Estimated costs per 1K tokens
    COSTS = {
        'gemini': {'input': 0.00025, 'output': 0.0005}
    }
    
    @staticmethod
    def track_request(status: str):
        """Track request count by status"""
        request_count.labels(status=status).inc()
    
    @staticmethod
    def track_duration(duration: float):
        """Track request duration"""
        request_duration.observe(duration)
    
    @staticmethod
    def track_api_call(provider: str, input_tokens: int, output_tokens: int):
        """Track API call and estimate cost"""
        api_calls.labels(provider=provider).inc()
        
        cost = (
            (input_tokens / 1000) * MetricsTracker.COSTS[provider]['input'] +
            (output_tokens / 1000) * MetricsTracker.COSTS[provider]['output']
        )
        api_cost.labels(provider=provider).inc(cost)
    
    @staticmethod
    def track_cache_hit():
        """Track cache hit"""
        cache_hits.inc()
    
    @staticmethod
    def track_cache_miss():
        """Track cache miss"""
        cache_misses.inc()
