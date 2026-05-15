"""
Main API router for v1 endpoints.
"""

from fastapi import APIRouter
from fastapi.responses import JSONResponse

# Import routers
from app.api.v1.endpoints import modeling, data_sources, profiling, metadata, kpis, visualizations, security, auth, sessions

api_router = APIRouter()

# Health check endpoint
@api_router.get("/health")
async def health_check():
    """Health check endpoint for the API."""
    return JSONResponse(
        content={
            "status": "healthy",
            "service": "Analytics Wireframe Studio API",
            "version": "1.0.0"
        }
    )

# Include endpoint routers
api_router.include_router(auth.router, prefix="/auth", tags=["authentication"])
api_router.include_router(sessions.router, prefix="/sessions", tags=["sessions"])
api_router.include_router(security.router, prefix="/security", tags=["security"])
api_router.include_router(data_sources.router, prefix="/data-sources", tags=["data-sources"])
api_router.include_router(profiling.router, prefix="/profiling", tags=["profiling"])
api_router.include_router(metadata.router, prefix="/metadata", tags=["metadata"])
api_router.include_router(modeling.router, prefix="/modeling", tags=["modeling"])
api_router.include_router(kpis.router, prefix="/kpis", tags=["kpis"])
api_router.include_router(visualizations.router, prefix="/visualizations", tags=["visualizations"])