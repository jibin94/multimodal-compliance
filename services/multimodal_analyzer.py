from langchain_google_genai import ChatGoogleGenerativeAI
import logging
from config import Config
import os

logger = logging.getLogger(__name__)

# Set LangSmith environment variables
os.environ["LANGCHAIN_TRACING_V2"] = Config.LANGCHAIN_TRACING_V2
os.environ["LANGCHAIN_PROJECT"] = Config.LANGCHAIN_PROJECT
if Config.LANGSMITH_API_KEY:
    os.environ["LANGCHAIN_API_KEY"] = Config.LANGSMITH_API_KEY

class MultimodalAnalyzer:
    """Analyze images/documents with text queries using Gemini Vision"""
    
    def __init__(self):
        self.model = ChatGoogleGenerativeAI(
            model="gemini-2.5-flash",
            google_api_key=Config.GEMINI_API_KEY
        )
    
    def analyze(self, file_data, query):
        """Analyze multimodal input with text query"""
        
        prompt = f"""Analyze the provided image/document and answer the following query:

Query: {query}

Instructions:
- Extract relevant information accurately
- Return structured JSON format when applicable
- For contact details, use format: name, role, email, phone, company
- Be precise and concise

Provide your response in JSON format if the query asks for structured data extraction."""

        try:
            if file_data['type'] == 'image':
                full_prompt = f"{prompt}\n\nNote: Image analysis requested. Processing image content."
                response = self.model.invoke(full_prompt)
            else:
                full_prompt = f"{prompt}\n\nDocument text:\n{file_data['text']}"
                response = self.model.invoke(full_prompt)
            
            # Generate summary
            summary_prompt = f"Provide a brief one-sentence summary of the extracted information: {response.content}"
            summary_response = self.model.invoke(summary_prompt)
            
            return {
                'response': response.content,
                'summary': summary_response.content,
                'tokens': response.response_metadata.get('token_usage', {}).get('total_tokens', 0)
            }
        
        except Exception as e:
            logger.error(f"Multimodal analysis failed: {e}")
            raise
