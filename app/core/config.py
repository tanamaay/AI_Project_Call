from pydantic_settings import BaseSettings
from typing import Optional

class Settings(BaseSettings):
    # API Configuration
    api_key: str  # Required from environment variable
    openai_model: str = "gpt-4o-mini"
    embedding_model: str = "text-embedding-3-small"
    
    # Storage
    storage_path: str = "./storage"
    documents_path: str = "./storage/documents"
    embeddings_path: str = "./storage/embeddings"
    
    # Database
    database_url: str = "sqlite:///./storage/contracts.db"
    
    # Webhook
    webhook_url: Optional[str] = None
    
    class Config:
        env_file = ".env"
        case_sensitive = False

settings = Settings()

