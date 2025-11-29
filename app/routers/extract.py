from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.database import get_db, Document, Extraction
from app.services.llm_service import LLMService
from app.models.schemas import ExtractResponse, Party, Signatory, LiabilityCap
from app.routers.webhook import emit_webhook_event

router = APIRouter()
llm_service = LLMService()

class ExtractRequest(BaseModel):
    document_id: str

@router.post("", response_model=ExtractResponse)
async def extract_fields(
    request: ExtractRequest,
    db: Session = Depends(get_db)
):
    """Extract structured fields from a document"""
    # Get document
    doc = db.query(Document).filter(Document.id == request.document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    
    if not doc.text_content:
        raise HTTPException(status_code=400, detail="Document has no text content")
    
    try:
        # Extract fields using LLM
        extracted_data = llm_service.extract_fields(doc.text_content)
        
        # Store extraction
        extraction = Extraction(
            document_id=request.document_id,
            extracted_fields=extracted_data
        )
        db.add(extraction)
        db.commit()
        
        # Format response
        parties = [Party(**p) for p in extracted_data.get("parties", [])]
        signatories = [Signatory(**s) for s in extracted_data.get("signatories", [])]
        liability_cap_data = extracted_data.get("liability_cap")
        liability_cap = LiabilityCap(**liability_cap_data) if liability_cap_data else None
        
        response = ExtractResponse(
            document_id=request.document_id,
            parties=parties,
            effective_date=extracted_data.get("effective_date"),
            term=extracted_data.get("term"),
            governing_law=extracted_data.get("governing_law"),
            payment_terms=extracted_data.get("payment_terms"),
            termination=extracted_data.get("termination"),
            auto_renewal=extracted_data.get("auto_renewal"),
            confidentiality=extracted_data.get("confidentiality"),
            indemnity=extracted_data.get("indemnity"),
            liability_cap=liability_cap,
            signatories=signatories
        )
        
        emit_webhook_event("extraction_completed", request.document_id, "completed")
        
        return response
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error extracting fields: {str(e)}")


