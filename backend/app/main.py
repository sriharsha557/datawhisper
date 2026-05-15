"""
Main FastAPI application entry point for Analytics Wireframe Studio.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import logging

from app.core.config import settings
from app.core.middleware import SecurityMiddleware, SessionCleanupMiddleware, DataPersistenceMiddleware
from app.api.v1.api import api_router
from app.core.init_db import init_database

logger = logging.getLogger(__name__)

app = FastAPI(
    title="Analytics Wireframe Studio API",
    description="A lightweight prototyping tool for analytics and dimensional modeling",
    version="1.0.0",
    openapi_url=f"{settings.API_V1_STR}/openapi.json"
)

# Initialize database on startup
@app.on_event("startup")
async def startup_event():
    """Initialize database on application startup."""
    try:
        logger.info("Initializing database...")
        init_database()
        logger.info("Database initialization completed")
    except Exception as e:
        logger.error(f"Database initialization failed: {str(e)}")
        # Don't fail startup, but log the error

# Add security middleware (order matters - add from innermost to outermost)
app.add_middleware(DataPersistenceMiddleware)
app.add_middleware(SessionCleanupMiddleware)
# Temporarily disable SecurityMiddleware to use JWT authentication
# app.add_middleware(SecurityMiddleware, rate_limit_requests=1000)

# Set up CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.BACKEND_CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API router
app.include_router(api_router, prefix=settings.API_V1_STR)


@app.get("/")
async def root():
    """Health check endpoint."""
    return JSONResponse(
        content={
            "message": "Analytics Wireframe Studio API",
            "version": "1.0.0",
            "status": "healthy"
        }
    )


@app.get("/health")
async def health_check():
    """Detailed health check endpoint."""
    return JSONResponse(
        content={
            "status": "healthy",
            "service": "analytics-wireframe-studio",
            "version": "1.0.0"
        }
    )


@app.get("/llm-status")
async def llm_status():
    """Check LLM service availability."""
    from app.services.groq_service import groq_service
    
    try:
        health = await groq_service.health_check()
        return JSONResponse(
            content={
                "llm_available": groq_service.is_available(),
                "service_health": health,
                "model": settings.GROQ_MODEL if groq_service.is_available() else None
            }
        )
    except Exception as e:
        return JSONResponse(
            content={
                "llm_available": False,
                "error": str(e),
                "model": None
            }
        )