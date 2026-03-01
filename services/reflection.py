import os
from config import Config

# Set LangSmith environment variables before any LangChain imports
os.environ["LANGCHAIN_TRACING_V2"] = "true"
os.environ["LANGCHAIN_API_KEY"] = Config.LANGSMITH_API_KEY
os.environ["LANGCHAIN_PROJECT"] = Config.LANGCHAIN_PROJECT

from langchain_google_genai import ChatGoogleGenerativeAI
from langsmith import traceable
from utils.metrics import MetricsTracker
import json

class ReflectionService:
    def __init__(self):
        self.model = ChatGoogleGenerativeAI(
            model="gemini-2.5-flash",
            google_api_key=Config.GEMINI_API_KEY,
            temperature=0
        )
    
    @traceable(name="reflect_and_correct")
    def reflect_and_correct(self, initial_parse: dict, original_text: str = None) -> dict:
        """Apply reflection to correct parsing errors"""
        
        prompt = f"""Review this parsed resume data and correct any errors:

Parsed Data:
{json.dumps(initial_parse, indent=2)}

Check for:
1. Date format consistency (YYYY or YYYY-YYYY)
2. Email format validity
3. Phone number format
4. Missing or incomplete information
5. Logical inconsistencies

Return the corrected JSON in the same format. Only fix errors, don't add fictional data."""

        try:
            response = self.model.invoke(prompt)
            MetricsTracker.track_api_call('gemini', 1500, 800)
            
            # Parse corrected JSON
            result_text = response.content.strip()
            if result_text.startswith('```json'):
                result_text = result_text[7:-3].strip()
            elif result_text.startswith('```'):
                result_text = result_text[3:-3].strip()
            
            corrected = json.loads(result_text)
            return corrected
            
        except Exception as e:
            print(f"Reflection error: {e}")
            return initial_parse
    
    @traceable(name="generate_summary")
    def generate_summary(self, resume_data: dict) -> str:
        """Generate a professional summary"""
        
        prompt = f"""Based on this resume data, write a 1-2 sentence professional summary:

{json.dumps(resume_data, indent=2)}

Focus on: name, years of experience, key skills, and education."""

        try:
            response = self.model.invoke(prompt)
            MetricsTracker.track_api_call('gemini', 1000, 500)
            return response.content.strip()
            
        except Exception as e:
            return f"{resume_data.get('name', 'Candidate')} - Professional with experience in {', '.join(resume_data.get('skills', [])[:3])}"
