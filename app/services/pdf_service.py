import PyPDF2
import pdfplumber
from typing import Dict, List, Tuple
import os
import uuid
from datetime import datetime

class PDFService:
    @staticmethod
    def extract_text(pdf_path: str) -> Tuple[str, int, Dict]:
        """Extract text from PDF and return text, page count, and metadata"""
        text_parts = []
        page_count = 0
        metadata = {}
        
        try:
            # Extract metadata using PyPDF2
            with open(pdf_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                page_count = len(pdf_reader.pages)
                
                if pdf_reader.metadata:
                    metadata = {
                        "title": pdf_reader.metadata.get("/Title", ""),
                        "author": pdf_reader.metadata.get("/Author", ""),
                        "subject": pdf_reader.metadata.get("/Subject", ""),
                        "creator": pdf_reader.metadata.get("/Creator", ""),
                    }
            
            # Extract text using pdfplumber (better text extraction)
            with pdfplumber.open(pdf_path) as pdf:
                for page_num, page in enumerate(pdf.pages, 1):
                    page_text = page.extract_text()
                    if page_text:
                        text_parts.append(f"--- Page {page_num} ---\n{page_text}\n")
            
            full_text = "\n".join(text_parts)
            return full_text, page_count, metadata
            
        except Exception as e:
            raise Exception(f"Error extracting text from PDF: {str(e)}")
    
    @staticmethod
    def save_pdf(file_content: bytes, filename: str, storage_path: str) -> Tuple[str, str]:
        """Save PDF file and return file path and document ID"""
        document_id = str(uuid.uuid4())
        file_extension = os.path.splitext(filename)[1] or ".pdf"
        saved_filename = f"{document_id}{file_extension}"
        file_path = os.path.join(storage_path, saved_filename)
        
        os.makedirs(storage_path, exist_ok=True)
        
        with open(file_path, 'wb') as f:
            f.write(file_content)
        
        return file_path, document_id


