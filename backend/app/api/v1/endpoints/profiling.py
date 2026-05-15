"""
Data profiling endpoints for analyzing data characteristics.

Provides REST API endpoints for:
- Data profiling and analysis
- Data preview and sampling
- Response serialization for frontend consumption
"""

import logging
from typing import Dict, List, Optional, Any
from datetime import datetime
from fastapi import APIRouter, HTTPException, status, Depends
from pydantic import BaseModel, Field

from app.services.data_profiler import DataProfiler, DataProfile, ColumnProfile
from app.services.data_source_manager import DataSourceError
from app.api.v1.endpoints.auth import get_current_user_from_token

logger = logging.getLogger(__name__)

router = APIRouter()

# Global data profiler instance
_data_profiler = DataProfiler()

# In-memory storage for profiles (in production, use database)
_profiles: Dict[str, Dict[str, Any]] = {}

# Reference to data sources (will be populated from data_sources module)
_data_sources: Dict[str, Dict[str, Any]] = {}


# Request/Response Models
class ProfileAnalysisRequest(BaseModel):
    """Request model for data profiling analysis."""
    source_id: str = Field(..., description="ID of the data source to profile")
    name: Optional[str] = Field(None, description="Optional name for this profile")


class ColumnProfileResponse(BaseModel):
    """Response model for column profile information."""
    name: str = Field(..., description="Column name")
    data_type: str = Field(..., description="Detected data type")
    null_percentage: float = Field(..., description="Percentage of null values")
    null_count: int = Field(..., description="Count of null values")
    cardinality: int = Field(..., description="Number of unique values")
    cardinality_level: str = Field(..., description="Cardinality classification: low, medium, high")
    sample_values: List[Any] = Field(..., description="Sample values from the column")
    statistics: Optional[Dict[str, Any]] = Field(None, description="Statistical summary for numeric columns")


class DataProfileResponse(BaseModel):
    """Response model for data profile."""
    id: str = Field(..., description="Unique identifier for this profile")
    source_id: str = Field(..., description="ID of the analyzed data source")
    source_name: str = Field(..., description="Name of the data source")
    row_count: int = Field(..., description="Total number of rows")
    column_count: int = Field(..., description="Total number of columns")
    columns: List[ColumnProfileResponse] = Field(..., description="Profile for each column")
    data_quality_score: float = Field(..., description="Overall data quality score (0-100)")
    profiling_timestamp: str = Field(..., description="When the profile was created")
    status: str = Field(..., description="Status of the profiling")


class DataPreviewResponse(BaseModel):
    """Response model for data preview."""
    id: str = Field(..., description="Unique identifier for this preview")
    source_id: str = Field(..., description="ID of the data source")
    row_count: int = Field(..., description="Number of rows in preview")
    column_count: int = Field(..., description="Number of columns")
    columns: List[str] = Field(..., description="Column names")
    rows: List[Dict[str, Any]] = Field(..., description="Preview data rows")
    total_rows_in_source: int = Field(..., description="Total rows in the source")
    preview_timestamp: str = Field(..., description="When the preview was created")


class ErrorResponse(BaseModel):
    """Response model for error messages."""
    error: str = Field(..., description="Error message")
    error_code: str = Field(..., description="Error code for categorization")
    details: Optional[str] = Field(None, description="Additional error details")
    suggested_action: Optional[str] = Field(None, description="Suggested action to resolve")


# Helper functions
def _create_error_response(error: Exception, error_code: str) -> ErrorResponse:
    """Create a standardized error response."""
    error_msg = str(error)
    suggested_action = None
    
    if "not found" in error_msg.lower():
        suggested_action = "Please verify the data source ID and try again"
    elif "empty" in error_msg.lower():
        suggested_action = "Please ensure the data source contains data"
    elif "type" in error_msg.lower():
        suggested_action = "Please check the data types in your data source"
    
    return ErrorResponse(
        error=error_msg,
        error_code=error_code,
        details=error_msg,
        suggested_action=suggested_action
    )


def _serialize_column_profile(column_profile: ColumnProfile) -> ColumnProfileResponse:
    """Convert ColumnProfile object to response model."""
    # Extract statistics if available
    stats = None
    if hasattr(column_profile, 'statistics') and column_profile.statistics:
        stats = {
            "min": getattr(column_profile.statistics, 'min_value', None),
            "max": getattr(column_profile.statistics, 'max_value', None),
            "mean": getattr(column_profile.statistics, 'mean', None),
            "std": getattr(column_profile.statistics, 'std_dev', None),
            "median": getattr(column_profile.statistics, 'median', None)
        }
    
    # Get cardinality level
    cardinality_level = "unknown"
    if hasattr(column_profile.cardinality, 'level'):
        cardinality_level = column_profile.cardinality.level.value
    
    return ColumnProfileResponse(
        name=column_profile.name,
        data_type=column_profile.data_type.value,
        null_percentage=column_profile.null_percentage,
        null_count=column_profile.null_count,
        cardinality=column_profile.cardinality.unique_count if hasattr(column_profile.cardinality, 'unique_count') else 0,
        cardinality_level=cardinality_level,
        sample_values=column_profile.sample_values[:5] if column_profile.sample_values else [],
        statistics=stats
    )


def _serialize_data_profile(profile: DataProfile, source_id: str, source_name: str) -> DataProfileResponse:
    """Convert DataProfile object to response model."""
    columns = [
        _serialize_column_profile(col_profile)
        for col_profile in profile.column_profiles.values()
    ]
    
    return DataProfileResponse(
        id=profile.id if hasattr(profile, 'id') else f"profile_{source_id}",
        source_id=source_id,
        source_name=source_name,
        row_count=profile.row_count,
        column_count=profile.column_count,
        columns=columns,
        data_quality_score=profile.data_quality_score,
        profiling_timestamp=profile.profiling_timestamp,
        status="completed"
    )


# Endpoints
@router.post("/analyze", response_model=DataProfileResponse)
async def analyze_data_profile(
    request: ProfileAnalysisRequest,
    user_id: str = Depends(get_current_user_from_token)
):
    """
    Analyze and profile a data source.
    
    Performs comprehensive data profiling including:
    - Column type detection
    - Null percentage calculation
    - Cardinality analysis
    - Date/timestamp field detection
    - Statistical summaries
    
    **Requirements: 2.1, 2.2, 2.3, 2.4**
    """
    try:
        # Import here to avoid circular imports
        from app.api.v1.endpoints.data_sources import _data_sources as ds_storage
        
        # Validate source exists
        if request.source_id not in ds_storage:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=_create_error_response(
                    Exception(f"Data source {request.source_id} not found"),
                    "SOURCE_NOT_FOUND"
                ).dict()
            )
        
        source = ds_storage[request.source_id]
        
        # Validate it's a file source (profiling works on loaded data)
        if source["source_type"] != "file":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=_create_error_response(
                    Exception("Profiling is only supported for file-based data sources"),
                    "INVALID_SOURCE_TYPE"
                ).dict()
            )
        
        # Get the data
        data = source.get("data")
        if data is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=_create_error_response(
                    Exception("Data not found for this source"),
                    "NO_DATA"
                ).dict()
            )
        
        logger.info(f"Starting data profiling for source: {request.source_id}")

        # Determine source name - use active sheet name for Excel files, otherwise use source name
        source_name = source.get("active_sheet") or source.get("name", "Unknown")
        logger.info(f"Profiling data with source_name: {source_name}")

        # Profile the data
        profile = _data_profiler.profile_dataset(data, source_name=source_name)

        # Generate profile ID
        profile_id = f"profile_{request.source_id}"
        
        # Store profile in memory
        _profiles[profile_id] = {
            "id": profile_id,
            "source_id": request.source_id,
            "profile": profile,
            "user_id": user_id,
            "created_at": datetime.now().isoformat()
        }
        
        # Try to persist to database if available
        try:
            from app.services.session_service import SessionService
            session_service = SessionService()
            session_service.save_profile_to_session(
                user_id=user_id,
                source_id=request.source_id,
                profile_data=profile.dict()
            )
        except Exception as e:
            logger.warning(f"Could not persist profile to database: {str(e)}")
            # Continue anyway - in-memory storage is still available
        
        logger.info(f"Data profiling completed for source: {request.source_id}")
        
        # Serialize and return
        return _serialize_data_profile(profile, request.source_id, source["name"])
        
    except HTTPException:
        raise
    except DataSourceError as e:
        logger.error(f"Data source error during profiling: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=_create_error_response(e, "DATA_SOURCE_ERROR").dict()
        )
    except Exception as e:
        logger.error(f"Unexpected error during data profiling: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=_create_error_response(e, "INTERNAL_ERROR").dict()
        )


@router.get("/{source_id}/preview", response_model=DataPreviewResponse)
async def get_data_preview(
    source_id: str,
    limit: int = 100,
    user_id: str = Depends(get_current_user_from_token)
):
    """
    Get a preview of data from a data source.
    
    Returns the first N rows of data for preview purposes.
    Preserves original structure and data types.
    
    **Requirements: 2.5**
    """
    try:
        # Import here to avoid circular imports
        from app.api.v1.endpoints.data_sources import _data_sources as ds_storage
        
        # Validate source exists
        if source_id not in ds_storage:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=_create_error_response(
                    Exception(f"Data source {source_id} not found"),
                    "SOURCE_NOT_FOUND"
                ).dict()
            )
        
        source = ds_storage[source_id]
        
        # Validate it's a file source
        if source["source_type"] != "file":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=_create_error_response(
                    Exception("Preview is only supported for file-based data sources"),
                    "INVALID_SOURCE_TYPE"
                ).dict()
            )
        
        # Get the data
        data = source.get("data")
        if data is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=_create_error_response(
                    Exception("Data not found for this source"),
                    "NO_DATA"
                ).dict()
            )
        
        logger.info(f"Generating preview for source: {source_id} (limit: {limit})")
        
        # Get preview data (first N rows)
        preview_data = data.head(limit)
        
        # Convert to list of dictionaries for JSON serialization
        rows = preview_data.to_dict(orient='records')
        
        # Convert any non-serializable types to strings
        serialized_rows = []
        for row in rows:
            serialized_row = {}
            for key, value in row.items():
                # Handle NaN and None values
                if value is None or (isinstance(value, float) and value != value):  # NaN check
                    serialized_row[key] = None
                else:
                    # Convert to string if not JSON serializable
                    try:
                        import json
                        json.dumps(value)
                        serialized_row[key] = value
                    except (TypeError, ValueError):
                        serialized_row[key] = str(value)
            serialized_rows.append(serialized_row)
        
        logger.info(f"Preview generated: {len(serialized_rows)} rows")
        
        return DataPreviewResponse(
            id=f"preview_{source_id}",
            source_id=source_id,
            row_count=len(serialized_rows),
            column_count=len(data.columns),
            columns=list(data.columns),
            rows=serialized_rows,
            total_rows_in_source=len(data),
            preview_timestamp=datetime.now().isoformat()
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Unexpected error generating preview: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=_create_error_response(e, "INTERNAL_ERROR").dict()
        )


@router.get("/{source_id}", response_model=DataProfileResponse)
async def get_profile(
    source_id: str,
    user_id: str = Depends(get_current_user_from_token)
):
    """
    Get the profile for a data source.
    
    Returns previously computed profile information.
    If no profile exists, returns 404.
    """
    try:
        # Look for profile
        profile_id = f"profile_{source_id}"
        
        if profile_id not in _profiles:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=_create_error_response(
                    Exception(f"Profile for source {source_id} not found. Please run analysis first."),
                    "PROFILE_NOT_FOUND"
                ).dict()
            )
        
        profile_data = _profiles[profile_id]
        profile = profile_data["profile"]
        
        # Import here to avoid circular imports
        from app.api.v1.endpoints.data_sources import _data_sources as ds_storage
        
        source = ds_storage.get(source_id, {})
        source_name = source.get("name", "Unknown")
        
        return _serialize_data_profile(profile, source_id, source_name)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving profile: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=_create_error_response(e, "INTERNAL_ERROR").dict()
        )


@router.get("/health", tags=["health"])
async def profiling_health_check():
    """Health check for profiling service."""
    try:
        return {
            "status": "healthy",
            "service": "profiling",
            "active_profiles": len(_profiles),
            "features": {
                "type_detection": True,
                "null_analysis": True,
                "cardinality_analysis": True,
                "date_detection": True,
                "statistical_summary": True,
                "data_preview": True,
                "performance_optimized": True
            }
        }
    except Exception as e:
        logger.error(f"Profiling health check failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Profiling service health check failed: {str(e)}"
        )
