"""
Test client configuration for bypassing authentication during testing.

This module provides a test client that bypasses security middleware
for comprehensive API endpoint testing.
"""

from fastapi import FastAPI
from fastapi.testclient import TestClient
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.api.v1.api import api_router


def create_test_app() -> FastAPI:
    """
    Create a FastAPI app for testing without security middleware.
    
    Returns:
        FastAPI app configured for testing
    """
    app = FastAPI(
        title="Analytics Wireframe Studio API (Test)",
        description="Test version without security middleware",
        version="1.0.0-test",
        openapi_url=f"{settings.API_V1_STR}/openapi.json"
    )
    
    # Add CORS middleware only (no security middleware for testing)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],  # Allow all origins for testing
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    # Include API router
    app.include_router(api_router, prefix=settings.API_V1_STR)
    
    @app.get("/")
    async def root():
        """Health check endpoint."""
        return {"message": "Test API", "version": "1.0.0-test", "status": "healthy"}
    
    @app.get("/health")
    async def health_check():
        """Detailed health check endpoint."""
        return {"status": "healthy", "service": "test-api", "version": "1.0.0-test"}
    
    return app


def create_test_client() -> TestClient:
    """
    Create a test client without security middleware.
    
    Returns:
        TestClient instance for testing
    """
    test_app = create_test_app()
    return TestClient(test_app)