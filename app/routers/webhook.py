from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional
import httpx
from datetime import datetime

from app.models.schemas import WebhookEvent
from app.core.config import settings

router = APIRouter()

class WebhookConfig(BaseModel):
    url: str

_webhook_url: Optional[str] = None

def emit_webhook_event(
    event_type: str,
    document_id: Optional[str] = None,
    status: str = "completed",
    message: Optional[str] = None
):
    """Emit webhook event if URL is configured"""
    global _webhook_url
    url = _webhook_url or settings.webhook_url
    
    if not url:
        return
    
    event = WebhookEvent(
        event_type=event_type,
        document_id=document_id,
        status=status,
        message=message
    )
    
    try:
        httpx.post(url, json=event.model_dump(), timeout=5.0)
    except Exception as e:
        # Log error but don't fail the request
        print(f"Webhook error: {str(e)}")

@router.post("/events")
async def configure_webhook(config: WebhookConfig):
    """Configure webhook URL for events"""
    global _webhook_url
    _webhook_url = config.url
    return {"message": f"Webhook configured: {config.url}"}

@router.get("/events")
async def get_webhook_config():
    """Get current webhook configuration"""
    global _webhook_url
    url = _webhook_url or settings.webhook_url
    return {"webhook_url": url or "Not configured"}


