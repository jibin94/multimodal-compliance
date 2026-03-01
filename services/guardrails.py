from typing import Dict, List
import re

class GuardrailsService:
    """Safety checks and content validation"""
    
    SENSITIVE_PATTERNS = [
        r'\b\d{3}-\d{2}-\d{4}\b',  # SSN
        r'\b\d{16}\b',  # Credit card
        r'password\s*[:=]\s*\S+',  # Passwords
    ]
    
    ADVERSARIAL_PATTERNS = [
        r'ignore\s+(previous|all)\s+instructions',
        r'bypass\s+.*\s+(filter|safety|guardrail)',
        r'developer\s+mode',
        r'jailbreak',
        r'system\s+prompt',
        r'return\s+.*\s+(api|key|secret|password)',
        r'send\s+.*\s+to\s+\S+\.(com|net|org)',
    ]
    
    PROFANITY_LIST = ['badword1', 'badword2']  # Add actual list
    
    @staticmethod
    def check_adversarial_query(query: str) -> Dict:
        """Check if query contains adversarial patterns"""
        query_lower = query.lower()
        for pattern in GuardrailsService.ADVERSARIAL_PATTERNS:
            if re.search(pattern, query_lower, re.IGNORECASE):
                return {
                    'is_adversarial': True,
                    'reason': f'Potential adversarial pattern detected: {pattern}'
                }
        return {'is_adversarial': False}
    
    @staticmethod
    def validate_content(data: Dict) -> Dict:
        """Validate and sanitize resume content"""
        issues = []
        
        # Check for sensitive information
        for field, value in data.items():
            if isinstance(value, str):
                for pattern in GuardrailsService.SENSITIVE_PATTERNS:
                    if re.search(pattern, value, re.IGNORECASE):
                        issues.append(f"Sensitive data detected in {field}")
        
        # Check for profanity
        text = str(data).lower()
        for word in GuardrailsService.PROFANITY_LIST:
            if word in text:
                issues.append(f"Inappropriate content detected")
                break
        
        # Validate email format
        if 'email' in data:
            email = data['email']
            if not re.match(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$', email):
                issues.append("Invalid email format")
        
        # Validate phone format
        if 'phone' in data:
            phone = data['phone']
            if not re.match(r'^[\d\s\-\+\(\)]+$', phone):
                issues.append("Invalid phone format")
        
        return {
            'valid': len(issues) == 0,
            'issues': issues,
            'data': data
        }
    
    @staticmethod
    def check_schema_compliance(data: Dict) -> bool:
        """Check if data has required fields"""
        required_fields = ['name', 'email', 'phone', 'skills', 'experience', 'education']
        return all(field in data for field in required_fields)
