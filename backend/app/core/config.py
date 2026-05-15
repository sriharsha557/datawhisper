"""
Application configuration settings.
"""

from typing import List, Optional
from pydantic import field_validator
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings."""
    
    API_V1_STR: str = "/api/v1"
    PROJECT_NAME: str = "Analytics Wireframe Studio"
    
    # CORS settings
    BACKEND_CORS_ORIGINS: List[str] = ["http://localhost:3000", "http://localhost:8080"]
    
    @field_validator("BACKEND_CORS_ORIGINS", mode="before")
    @classmethod
    def assemble_cors_origins(cls, v):
        if isinstance(v, str) and not v.startswith("["):
            return [i.strip() for i in v.split(",")]
        elif isinstance(v, (list, str)):
            return v
        raise ValueError(v)
    
    # Database settings
    DATABASE_URL: Optional[str] = None
    DUCKDB_PATH: str = ":memory:"  # In-memory by default
    
    # Supabase settings
    SUPABASE_URL: Optional[str] = None
    SUPABASE_KEY: Optional[str] = None
    SUPABASE_DB_URL: Optional[str] = None  # Direct PostgreSQL connection
    
    # Security settings
    SECRET_KEY: str = "your-secret-key-change-in-production"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    
    # File upload settings
    MAX_FILE_SIZE: int = 100 * 1024 * 1024  # 100MB
    UPLOAD_DIR: str = "uploads"
    
    # Performance settings
    MAX_ROWS_FOR_PROFILING: int = 1_000_000
    SAMPLE_SIZE: int = 100
    
    # GROQ API settings
    GROQ_API_KEY: Optional[str] = None
    GROQ_MODEL: str = "llama-3.1-8b-instant"  # Updated to current supported model
    GROQ_MAX_TOKENS: int = 4096
    GROQ_TEMPERATURE: float = 0.1
    GROQ_TIMEOUT: int = 120  # Increased from 60 to 120 seconds for better reliability
    GROQ_MAX_RETRIES: int = 3
    GROQ_RETRY_DELAY: float = 2.0  # Increased from 1.0 to 2.0 seconds
    
    # Frontend/Supabase settings (ignored by backend)
    NEXT_PUBLIC_SUPABASE_URL: Optional[str] = None
    NEXT_PUBLIC_SUPABASE_PUBLISHABLE_DEFAULT_KEY: Optional[str] = None
    
    # LLM settings (alternative naming)
    LLM_PROVIDER: Optional[str] = None
    LLM_MODEL: Optional[str] = None
    LLM_MAX_TOKENS: Optional[str] = None
    LLM_TEMPERATURE: Optional[str] = None
    
    model_config = {"env_file": ".env"}


settings = Settings()