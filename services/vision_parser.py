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

class VisionParser:
    def __init__(self):
        self.model = ChatGoogleGenerativeAI(
            model="gemini-2.5-flash",
            google_api_key=Config.GEMINI_API_KEY,
            temperature=0
        )
    
    @traceable(name="parse_resume")
    def parse_resume(self, file_data: dict) -> dict:
        """Parse resume using Gemini Vision API"""
        
        prompt = """Extract the following information from this resume and return ONLY valid JSON:
{
  "name": "full name",
  "email": "email address",
  "phone": "phone number",
  "skills": ["skill1", "skill2", ...],
  "experience": [
    {
      "company": "company name",
      "role": "job title",
      "duration": "start-end year"
    }
  ],
  "education": [
    {
      "institution": "university/college name",
      "degree": "degree name",
      "year": "graduation year"
    }
  ]
}

Extract all information accurately. If a field is not found, use empty string or empty array."""

        try:
            # For now, use text-only (vision support requires different approach)
            full_prompt = f"{prompt}\n\nResume Text:\n{file_data['text']}"
            response = self.model.invoke(full_prompt)
            
            MetricsTracker.track_api_call('gemini', 2000, 1000)
            
            # Parse JSON from response
            result_text = response.content.strip()
            if result_text.startswith('```json'):
                result_text = result_text[7:-3].strip()
            elif result_text.startswith('```'):
                result_text = result_text[3:-3].strip()
            
            return json.loads(result_text)
            
        except Exception as e:
            raise Exception(f"Vision parsing failed: {str(e)}")
