import os
from PIL import Image
from PyPDF2 import PdfReader
from docx import Document
import base64
from io import BytesIO

class FileProcessor:
    @staticmethod
    def process_file(filepath: str):
        """Process uploaded file and return content for vision API"""
        ext = os.path.splitext(filepath)[1].lower()
        
        if ext == '.pdf':
            return FileProcessor._process_pdf(filepath)
        elif ext in ['.png', '.jpg', '.jpeg']:
            return FileProcessor._process_image(filepath)
        elif ext == '.docx':
            return FileProcessor._process_docx(filepath)
        else:
            raise ValueError(f"Unsupported file type: {ext}")
    
    @staticmethod
    def _process_pdf(filepath: str):
        """Extract text from PDF"""
        try:
            reader = PdfReader(filepath)
            text = ""
            for page in reader.pages:
                text += page.extract_text()
            
            return {
                'type': 'pdf',
                'text': text,
                'image': None
            }
        except Exception as e:
            raise Exception(f"Error processing PDF: {str(e)}")
    
    @staticmethod
    def _process_image(filepath: str):
        """Process image file"""
        try:
            image = Image.open(filepath)
            return {
                'type': 'image',
                'text': None,
                'image': image
            }
        except Exception as e:
            raise Exception(f"Error processing image: {str(e)}")
    
    @staticmethod
    def _process_docx(filepath: str):
        """Extract text from DOCX"""
        try:
            doc = Document(filepath)
            text = "\n".join([para.text for para in doc.paragraphs])
            return {
                'type': 'docx',
                'text': text,
                'image': None
            }
        except Exception as e:
            raise Exception(f"Error processing DOCX: {str(e)}")
    
    @staticmethod
    def image_to_base64(image: Image.Image) -> str:
        """Convert PIL Image to base64 string"""
        buffered = BytesIO()
        image.save(buffered, format="PNG")
        return base64.b64encode(buffered.getvalue()).decode()
