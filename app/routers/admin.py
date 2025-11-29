from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.core.database import get_db, Document, Extraction, Metric
from app.models.schemas import MetricsResponse

router = APIRouter()

@router.get("/healthz")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "service": "contract-intelligence-api"}

@router.get("/metrics", response_model=MetricsResponse)
async def get_metrics(db: Session = Depends(get_db)):
    """Get basic metrics"""
    documents_count = db.query(func.count(Document.id)).scalar() or 0
    extractions_count = db.query(func.count(Extraction.id)).scalar() or 0
    
    # Simple counters (can be enhanced)
    questions_count = db.query(func.count(Metric.id)).filter(Metric.name == "questions_asked").scalar() or 0
    audits_count = db.query(func.count(Metric.id)).filter(Metric.name == "audits_performed").scalar() or 0
    
    return MetricsResponse(
        documents_ingested=documents_count,
        extractions_performed=extractions_count,
        questions_asked=questions_count,
        audits_performed=audits_count
    )

@router.get("/docs")
async def get_docs():
    """Redirect to OpenAPI docs"""
    return {"docs_url": "/docs", "openapi_url": "/openapi.json"}


