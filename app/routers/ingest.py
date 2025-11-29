from fastapi import APIRouter, UploadFile, File, HTTPException, BackgroundTasks
from typing import List
from sqlalchemy.orm import Session
from fastapi import Depends
import os

from app.core.database import get_db, Document
from app.services.pdf_service import PDFService
from app.services.rag_service import RAGService
from app.models.schemas import IngestResponse
from app.core.config import settings
from app.routers.webhook import emit_webhook_event

router = APIRouter()
pdf_service = PDFService()
rag_service = RAGService()

@router.post("", response_model=IngestResponse)
async def ingest_documents(
    files: List[UploadFile] = File(...),
    background_tasks: BackgroundTasks = None,
    db: Session = Depends(get_db)
):
    """Ingest one or more PDF documents"""
    if not files:
        raise HTTPException(status_code=400, detail="No files provided")
    
    document_ids = []
    
    for file in files:
        if not file.filename.endswith('.pdf'):
            raise HTTPException(status_code=400, detail=f"File {file.filename} is not a PDF")
        
        try:
            # Read file content
            content = await file.read()
            
            # Save PDF
            file_path, document_id = pdf_service.save_pdf(
                content, 
                file.filename, 
                settings.documents_path
            )
            
            # Extract text
            text_content, page_count, metadata = pdf_service.extract_text(file_path)
            
            # Store in database
            doc = Document(
                id=document_id,
                filename=file.filename,
                text_content=text_content,
                page_count=page_count,
                doc_metadata=metadata,
                file_path=file_path
            )
            db.add(doc)
            db.commit()
            
            # Index document for RAG (in background)
            def index_doc():
                rag_service.index_document(document_id, text_content)
                emit_webhook_event("document_indexed", document_id, "completed")
            
            if background_tasks:
                background_tasks.add_task(index_doc)
            else:
                index_doc()
            
            document_ids.append(document_id)
            
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Error processing {file.filename}: {str(e)}")
    
    # Emit webhook
    emit_webhook_event("documents_ingested", None, "completed", f"Ingested {len(document_ids)} documents")
    
    return IngestResponse(
        document_ids=document_ids,
        message=f"Successfully ingested {len(document_ids)} document(s)"
    )

