from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.database import get_db, Document, Extraction
from app.services.llm_service import LLMService
from app.models.schemas import AuditResponse, AuditFinding
from app.routers.webhook import emit_webhook_event

router = APIRouter()
llm_service = LLMService()

class AuditRequest(BaseModel):
    document_id: str

@router.post("", response_model=AuditResponse)
async def audit_document(
    request: AuditRequest,
    db: Session = Depends(get_db)
):
    """Audit a document for risky clauses"""
    # Get document
    doc = db.query(Document).filter(Document.id == request.document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    
    if not doc.text_content:
        raise HTTPException(status_code=400, detail="Document has no text content")
    
    try:
        # Get extracted fields if available
        extraction = db.query(Extraction).filter(
            Extraction.document_id == request.document_id
        ).order_by(Extraction.extraction_date.desc()).first()
        
        extracted_fields = extraction.extracted_fields if extraction else {}
        
        # Run audit
        findings_data = llm_service.audit_contract(doc.text_content, extracted_fields)
        
        # Calculate risk score
        severity_scores = {"high": 1.0, "medium": 0.5, "low": 0.2}
        risk_score = min(1.0, sum(severity_scores.get(f.get("severity", "low"), 0.2) for f in findings_data) / 5.0)
        
        # Format findings
        findings = [
            AuditFinding(
                severity=f.get("severity", "low"),
                category=f.get("category", "unknown"),
                description=f.get("description", ""),
                evidence=f.get("evidence", "")
            )
            for f in findings_data
        ]
        
        response = AuditResponse(
            document_id=request.document_id,
            findings=findings,
            risk_score=risk_score
        )
        
        emit_webhook_event("audit_completed", request.document_id, "completed")
        
        return response
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error auditing document: {str(e)}")

