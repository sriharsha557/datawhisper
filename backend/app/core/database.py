"""
Database configuration and session management.
"""

from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from typing import Generator
import os
from app.core.config import settings

# Create SQLAlchemy engine
def get_database_url() -> str:
    """Get the database URL from environment or settings."""
    if settings.SUPABASE_DB_URL:
        return settings.SUPABASE_DB_URL
    elif settings.DATABASE_URL:
        return settings.DATABASE_URL
    else:
        # Fallback to SQLite for development
        return "sqlite:///./datawhisper.db"

engine = create_engine(
    get_database_url(),
    pool_pre_ping=True,
    echo=False  # Set to True for SQL debugging
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

def get_db() -> Generator[Session, None, None]:
    """Dependency to get database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def create_tables():
    """Create all tables."""
    Base.metadata.create_all(bind=engine)