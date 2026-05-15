"""
Metadata enhancement endpoints for generating intelligent column descriptions.

Provides REST API endpoints for:
- Enhancing data profiles with LLM-generated metadata
- Managing enhanced metadata
- Retrieving metadata insights
"""

import logging
from typing import Dict, List, Optional, Any
from datetime import datetime
from fastapi import APIRouter, HTTPException, status, Depends
from pydantic import BaseModel, Field

from app.services.metadata_enhancer import (
    metadata_enhancer, EnhancedDataProfile, ColumnMetadata,
    SemanticType, BusinessContext
)
from app.services.data_profiler import DataProfile
from app.api.v1.endpoints.auth import get_current_user_from_token

logger = logging.getLogger(__name__)

router = APIRouter()

# In-memory storage for enhanced profiles (in production, use database)
_enhanced_profiles: Dict[str, Dict[str, Any]] = {}


# Request/Response Models
class MetadataEnhancementRequest(BaseModel):
    """Request model for metadata enhancement."""
    source_id: str = Field(..., description="ID of the data source")
    profile_id: str = Field(..., description="ID of the data profile to enhance")
    context_hints: Optional[Dict[str, Any]] = Field(None, description="Optional context hints from user")
    force_regenerate: bool = Field(default=False, description="Force regeneration even if metadata exists")


class ColumnMetadataResponse(BaseModel):
    """Response model for column metadata."""
    name: str = Field(..., description="Column name")
    display_name: str = Field(..., description="Human-readable display name")
    description: str = Field(..., description="Comprehensive description")
    semantic_type: str = Field(..., description="Semantic type classification")
    business_context: str = Field(..., description="Business context category")
    
    # Technical metadata
    data_type: str = Field(..., description="Technical data type")
    is_nullable: bool = Field(..., description="Whether column allows nulls")
    is_unique: bool = Field(..., description="Whether column values are unique")
    
    # Business metadata
    business_rules: List[str] = Field(..., description="Business rules and constraints")
    relationships: List[str] = Field(..., description="Relationships to other columns/tables")
    examples: List[str] = Field(..., description="Example values with context")
    
    # Data quality
    quality_score: float = Field(..., description="Quality score from 0-100")
    quality_issues: List[str] = Field(..., description="Identified quality issues")
    quality_recommendations: List[str] = Field(..., description="Improvement recommendations")
    completeness: float = Field(..., description="Completeness percentage")
    
    # Metadata
    confidence_score: float = Field(..., description="Confidence in metadata accuracy")
    generated_by: str = Field(..., description="Source of metadata generation")
    generation_timestamp: str = Field(..., description="When metadata was generated")


class EnhancedDataProfileResponse(BaseModel):
    """Response model for enhanced data profile."""
    id: str = Field(..., description="Unique identifier for enhanced profile")
    source_id: str = Field(..., description="ID of the data source")
    profile_id: str = Field(..., description="ID of the original data profile")
    source_name: str = Field(..., description="Name of the data source")
    
    # Enhanced metadata
    column_metadata: List[ColumnMetadataResponse] = Field(..., description="Enhanced column metadata")
    
    # Dataset-level insights
    dataset_description: str = Field(..., description="Overall dataset description")
    business_domain: str = Field(..., description="Identified business domain")
    suggested_use_cases: List[str] = Field(..., description="Suggested analytical use cases")
    data_lineage_hints: List[str] = Field(..., description="Potential data lineage information")
    
    # Enhancement metadata
    enhancement_timestamp: str = Field(..., description="When enhancement was performed")
    llm_available: bool = Field(..., description="Whether LLM was available for enhancement")
    overall_confidence: float = Field(..., description="Overall confidence in enhancements")
    status: str = Field(..., description="Status of the enhancement")


class MetadataUpdateRequest(BaseModel):
    """Request model for updating column metadata."""
    column_name: str = Field(..., description="Name of the column to update")
    display_name: Optional[str] = Field(None, description="Updated display name")
    description: Optional[str] = Field(None, description="Updated description")
    semantic_type: Optional[str] = Field(None, description="Updated semantic type")
    business_context: Optional[str] = Field(None, description="Updated business context")
    business_rules: Optional[List[str]] = Field(None, description="Updated business rules")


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
        suggested_action = "Please verify the source ID and profile ID"
    elif "llm" in error_msg.lower():
        suggested_action = "LLM service may be unavailable, will use rule-based enhancement"
    
    return ErrorResponse(
        error=error_msg,
        error_code=error_code,
        details=error_msg,
        suggested_action=suggested_action
    )


def _serialize_column_metadata(metadata: ColumnMetadata) -> ColumnMetadataResponse:
    """Convert ColumnMetadata object to response model."""
    return ColumnMetadataResponse(
        name=metadata.name,
        display_name=metadata.display_name,
        description=metadata.description,
        semantic_type=metadata.semantic_type.value,
        business_context=metadata.business_context.value,
        data_type=metadata.data_type.value,
        is_nullable=metadata.is_nullable,
        is_unique=metadata.is_unique,
        business_rules=metadata.business_rules,
        relationships=metadata.relationships,
        examples=metadata.examples,
        quality_score=metadata.quality_insights.quality_score,
        quality_issues=metadata.quality_insights.issues,
        quality_recommendations=metadata.quality_insights.recommendations,
        completeness=metadata.quality_insights.completeness,
        confidence_score=metadata.confidence_score,
        generated_by=metadata.generated_by,
        generation_timestamp=metadata.generation_timestamp
    )


def _serialize_enhanced_profile(enhanced_profile: EnhancedDataProfile, 
                              source_id: str, profile_id: str) -> EnhancedDataProfileResponse:
    """Convert EnhancedDataProfile object to response model."""
    column_metadata = [
        _serialize_column_metadata(metadata)
        for metadata in enhanced_profile.column_metadata.values()
    ]
    
    return EnhancedDataProfileResponse(
        id=f"enhanced_{profile_id}",
        source_id=source_id,
        profile_id=profile_id,
        source_name=enhanced_profile.source_name,
        column_metadata=column_metadata,
        dataset_description=enhanced_profile.dataset_description,
        business_domain=enhanced_profile.business_domain,
        suggested_use_cases=enhanced_profile.suggested_use_cases,
        data_lineage_hints=enhanced_profile.data_lineage_hints,
        enhancement_timestamp=enhanced_profile.enhancement_timestamp,
        llm_available=enhanced_profile.llm_available,
        overall_confidence=enhanced_profile.overall_confidence,
        status="completed"
    )


# Endpoints
@router.post("/enhance", response_model=EnhancedDataProfileResponse)
async def enhance_metadata(request: MetadataEnhancementRequest, user_id: str = Depends(get_current_user_from_token)):
    """
    Enhance data profile with LLM-generated metadata.
    
    Analyzes the data profile and generates comprehensive metadata including:
    - Semantic column types and business context
    - Human-readable descriptions and display names
    - Business rules and relationships
    - Data quality insights and recommendations
    - Dataset-level insights and use cases
    
    **Requirements: 3.1, 3.2, 3.3, 3.4**
    """
    try:
        logger.info(f"Enhancing metadata for profile: {request.profile_id}")
        
        # Check if enhancement already exists and not forcing regeneration
        enhanced_id = f"enhanced_{request.profile_id}"
        if enhanced_id in _enhanced_profiles and not request.force_regenerate:
            logger.info(f"Returning existing enhanced profile: {enhanced_id}")
            stored_data = _enhanced_profiles[enhanced_id]
            return stored_data["response"]
        
        # Get the original data profile
        from app.api.v1.endpoints.profiling import _profiles
        
        if request.profile_id not in _profiles:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=_create_error_response(
                    Exception(f"Data profile {request.profile_id} not found"),
                    "PROFILE_NOT_FOUND"
                ).dict()
            )
        
        profile_data = _profiles[request.profile_id]
        original_profile = profile_data["profile"]
        
        logger.info(f"Starting metadata enhancement for {original_profile.source_name}")
        
        # Enhance the profile
        enhanced_profile = await metadata_enhancer.enhance_profile(
            original_profile, request.context_hints
        )
        
        logger.info(f"Enhanced profile has {len(enhanced_profile.column_metadata)} columns")
        
        # Store enhanced profile
        response = _serialize_enhanced_profile(enhanced_profile, request.source_id, request.profile_id)
        
        logger.info(f"Response has {len(response.column_metadata)} columns")
        
        _enhanced_profiles[enhanced_id] = {
            "id": enhanced_id,
            "source_id": request.source_id,
            "profile_id": request.profile_id,
            "user_id": user_id,
            "enhanced_profile": enhanced_profile,
            "response": response,
            "created_at": datetime.now().isoformat()
        }
        
        # Try to persist to database if available
        try:
            from app.services.session_service import SessionService
            session_service = SessionService()
            session_service.save_enhanced_metadata_to_session(
                user_id=user_id,
                source_id=request.source_id,
                metadata=enhanced_profile.dict()
            )
        except Exception as e:
            logger.warning(f"Could not persist enhanced metadata to database: {str(e)}")
            # Continue anyway - in-memory storage is still available
        
        logger.info(f"Metadata enhancement completed for {original_profile.source_name}")
        
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Unexpected error during metadata enhancement: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=_create_error_response(e, "INTERNAL_ERROR").dict()
        )


@router.get("/{profile_id}", response_model=EnhancedDataProfileResponse)
async def get_enhanced_metadata(profile_id: str):
    """
    Get enhanced metadata for a data profile.
    
    Returns previously generated enhanced metadata.
    If no enhanced metadata exists, returns 404.
    """
    try:
        enhanced_id = f"enhanced_{profile_id}"
        
        if enhanced_id not in _enhanced_profiles:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=_create_error_response(
                    Exception(f"Enhanced metadata for profile {profile_id} not found. Please run enhancement first."),
                    "ENHANCED_METADATA_NOT_FOUND"
                ).dict()
            )
        
        stored_data = _enhanced_profiles[enhanced_id]
        return stored_data["response"]
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving enhanced metadata: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=_create_error_response(e, "INTERNAL_ERROR").dict()
        )


@router.put("/{profile_id}/column/{column_name}", response_model=ColumnMetadataResponse)
async def update_column_metadata(profile_id: str, column_name: str, update_request: MetadataUpdateRequest):
    """
    Update metadata for a specific column.
    
    Allows users to review and modify LLM-generated metadata before
    proceeding to dimensional modeling.
    """
    try:
        enhanced_id = f"enhanced_{profile_id}"
        
        if enhanced_id not in _enhanced_profiles:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=_create_error_response(
                    Exception(f"Enhanced metadata for profile {profile_id} not found"),
                    "ENHANCED_METADATA_NOT_FOUND"
                ).dict()
            )
        
        stored_data = _enhanced_profiles[enhanced_id]
        enhanced_profile = stored_data["enhanced_profile"]
        
        if column_name not in enhanced_profile.column_metadata:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=_create_error_response(
                    Exception(f"Column {column_name} not found in enhanced metadata"),
                    "COLUMN_NOT_FOUND"
                ).dict()
            )
        
        # Update the metadata
        column_metadata = enhanced_profile.column_metadata[column_name]
        
        if update_request.display_name is not None:
            column_metadata.display_name = update_request.display_name
        if update_request.description is not None:
            column_metadata.description = update_request.description
        if update_request.semantic_type is not None:
            column_metadata.semantic_type = SemanticType(update_request.semantic_type)
        if update_request.business_context is not None:
            column_metadata.business_context = BusinessContext(update_request.business_context)
        if update_request.business_rules is not None:
            column_metadata.business_rules = update_request.business_rules
        
        # Update generation metadata
        column_metadata.generated_by = "user_modified"
        column_metadata.generation_timestamp = datetime.now().isoformat()
        
        # Update stored data
        stored_data["enhanced_profile"] = enhanced_profile
        stored_data["response"] = _serialize_enhanced_profile(
            enhanced_profile, stored_data["source_id"], stored_data["profile_id"]
        )
        
        logger.info(f"Updated metadata for column {column_name} in profile {profile_id}")
        
        return _serialize_column_metadata(column_metadata)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating column metadata: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=_create_error_response(e, "INTERNAL_ERROR").dict()
        )


@router.get("/{profile_id}/insights", response_model=Dict[str, Any])
async def get_metadata_insights(profile_id: str):
    """
    Get metadata insights and statistics.
    
    Returns summary statistics about the enhanced metadata including
    confidence scores, semantic type distribution, and quality metrics.
    """
    try:
        enhanced_id = f"enhanced_{profile_id}"
        
        if enhanced_id not in _enhanced_profiles:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=_create_error_response(
                    Exception(f"Enhanced metadata for profile {profile_id} not found"),
                    "ENHANCED_METADATA_NOT_FOUND"
                ).dict()
            )
        
        stored_data = _enhanced_profiles[enhanced_id]
        enhanced_profile = stored_data["enhanced_profile"]
        
        # Calculate insights
        column_metadata = enhanced_profile.column_metadata
        
        # Semantic type distribution
        semantic_types = {}
        for metadata in column_metadata.values():
            semantic_type = metadata.semantic_type.value
            semantic_types[semantic_type] = semantic_types.get(semantic_type, 0) + 1
        
        # Business context distribution
        business_contexts = {}
        for metadata in column_metadata.values():
            context = metadata.business_context.value
            business_contexts[context] = business_contexts.get(context, 0) + 1
        
        # Quality metrics
        quality_scores = [metadata.quality_insights.quality_score for metadata in column_metadata.values()]
        avg_quality = sum(quality_scores) / len(quality_scores) if quality_scores else 0
        
        # Confidence metrics
        confidence_scores = [metadata.confidence_score for metadata in column_metadata.values()]
        avg_confidence = sum(confidence_scores) / len(confidence_scores) if confidence_scores else 0
        
        # Generation method distribution
        generation_methods = {}
        for metadata in column_metadata.values():
            method = metadata.generated_by
            generation_methods[method] = generation_methods.get(method, 0) + 1
        
        insights = {
            "summary": {
                "total_columns": len(column_metadata),
                "average_quality_score": round(avg_quality, 2),
                "average_confidence_score": round(avg_confidence, 2),
                "llm_available": enhanced_profile.llm_available,
                "overall_confidence": round(enhanced_profile.overall_confidence, 2)
            },
            "semantic_type_distribution": semantic_types,
            "business_context_distribution": business_contexts,
            "generation_method_distribution": generation_methods,
            "dataset_insights": {
                "description": enhanced_profile.dataset_description,
                "business_domain": enhanced_profile.business_domain,
                "suggested_use_cases": enhanced_profile.suggested_use_cases,
                "data_lineage_hints": enhanced_profile.data_lineage_hints
            }
        }
        
        return insights
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving metadata insights: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=_create_error_response(e, "INTERNAL_ERROR").dict()
        )


@router.delete("/{profile_id}")
async def delete_enhanced_metadata(profile_id: str):
    """
    Delete enhanced metadata for a profile.
    
    Removes the enhanced metadata to allow regeneration with different parameters.
    """
    try:
        enhanced_id = f"enhanced_{profile_id}"
        
        if enhanced_id not in _enhanced_profiles:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=_create_error_response(
                    Exception(f"Enhanced metadata for profile {profile_id} not found"),
                    "ENHANCED_METADATA_NOT_FOUND"
                ).dict()
            )
        
        del _enhanced_profiles[enhanced_id]
        
        logger.info(f"Deleted enhanced metadata for profile {profile_id}")
        
        return {"message": f"Enhanced metadata for profile {profile_id} deleted successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting enhanced metadata: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=_create_error_response(e, "INTERNAL_ERROR").dict()
        )


@router.get("/health", tags=["health"])
async def metadata_health_check():
    """Health check for metadata enhancement service."""
    try:
        llm_available = metadata_enhancer.groq_service.is_available()
        
        return {
            "status": "healthy",
            "service": "metadata-enhancement",
            "active_enhanced_profiles": len(_enhanced_profiles),
            "llm_available": llm_available,
            "features": {
                "semantic_classification": True,
                "business_context_analysis": True,
                "quality_assessment": True,
                "relationship_detection": True,
                "dataset_insights": True,
                "llm_enhancement": llm_available,
                "user_editing": True
            }
        }
    except Exception as e:
        logger.error(f"Metadata health check failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Metadata service health check failed: {str(e)}"
        )