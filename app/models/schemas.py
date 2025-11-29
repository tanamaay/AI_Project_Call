from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime

# Ingest Models
class IngestResponse(BaseModel):
    document_ids: List[str]
    message: str

# Extract Models
class Party(BaseModel):
    name: str
    role: Optional[str] = None

class Signatory(BaseModel):
    name: str
    title: Optional[str] = None

class LiabilityCap(BaseModel):
    amount: Optional[float] = None
    currency: Optional[str] = None

class ExtractResponse(BaseModel):
    document_id: str
    parties: List[Party] = []
    effective_date: Optional[str] = None
    term: Optional[str] = None
    governing_law: Optional[str] = None
    payment_terms: Optional[str] = None
    termination: Optional[str] = None
    auto_renewal: Optional[str] = None
    confidentiality: Optional[str] = None
    indemnity: Optional[str] = None
    liability_cap: Optional[LiabilityCap] = None
    signatories: List[Signatory] = []

# Ask Models
class Citation(BaseModel):
    document_id: str
    page: Optional[int] = None
    char_range: Optional[Dict[str, int]] = None
    text_snippet: Optional[str] = None

class AskRequest(BaseModel):
    question: str
    document_ids: Optional[List[str]] = None  # If None, search all documents

class AskResponse(BaseModel):
    answer: str
    citations: List[Citation] = []

# Audit Models
class AuditFinding(BaseModel):
    severity: str  # "high", "medium", "low"
    category: str
    description: str
    evidence: str
    char_range: Optional[Dict[str, int]] = None
    page: Optional[int] = None

class AuditResponse(BaseModel):
    document_id: str
    findings: List[AuditFinding]
    risk_score: float  # 0.0 to 1.0

# Webhook Models
class WebhookEvent(BaseModel):
    event_type: str
    document_id: Optional[str] = None
    status: str
    message: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)

# Metrics Models
class MetricsResponse(BaseModel):
    documents_ingested: int
    extractions_performed: int
    questions_asked: int
    audits_performed: int

