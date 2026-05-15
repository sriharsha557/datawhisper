"""
Modeling endpoints for dimensional modeling with user override and LLM collaboration.
"""

import logging
from typing import Dict, List, Optional, Any
from datetime import datetime
import uuid
from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field

from app.services.modeling_engine import (
    modeling_engine, UserOverride, ModelingSuggestions, 
    GrainValidationResult, SchemaRefinementSuggestion, StarSchema
)
from app.services.data_profiler import DataProfile

logger = logging.getLogger(__name__)

router = APIRouter()

# In-memory storage for schemas (in production, this would be a database)
_schema_storage: Dict[str, Dict[str, Any]] = {}


# Request/Response Models
class UserOverrideRequest(BaseModel):
    """Request model for applying user overrides."""
    override_type: str = Field(..., description="Type of override: fact_table, dimension, grain, relationship")
    original_suggestion: Dict[str, Any] = Field(..., description="Original suggestion being overridden")
    user_modification: Dict[str, Any] = Field(..., description="User's modifications")
    user_reasoning: str = Field(..., description="User's reasoning for the override")
    confidence_impact: float = Field(default=0.1, description="Impact on confidence score")


class GrainValidationRequest(BaseModel):
    """Request model for grain validation."""
    fact_table_name: str = Field(..., description="Name of the fact table")
    proposed_grain: List[str] = Field(..., description="List of column names for the grain")


class SchemaRefinementRequest(BaseModel):
    """Request model for schema refinement suggestions."""
    schema_name: str = Field(..., description="Name of the schema")
    fact_tables: List[Dict[str, Any]] = Field(..., description="Current fact tables")
    dimension_tables: List[Dict[str, Any]] = Field(..., description="Current dimension tables")
    relationships: List[Dict[str, Any]] = Field(default_factory=list, description="Current relationships")


class ModelingDecisionExplanationRequest(BaseModel):
    """Request model for modeling decision explanation."""
    decision_type: str = Field(default="complete_model", description="Type of decision to explain")
    context: Dict[str, Any] = Field(default_factory=dict, description="Additional context")


class ModelingSuggestionsRequest(BaseModel):
    """Request model for dimensional model suggestions."""
    data_profile: Dict[str, Any] = Field(..., description="Data profile information")
    enhanced_metadata: Optional[Dict[str, Any]] = Field(None, description="Enhanced metadata with business context")
    preferences: Dict[str, Any] = Field(default_factory=dict, description="User preferences for modeling")


class StarSchemaGenerationRequest(BaseModel):
    """Request model for star schema generation."""
    fact_tables: List[Dict[str, Any]] = Field(..., description="Fact table suggestions")
    dimensions: List[Dict[str, Any]] = Field(..., description="Dimension suggestions")
    schema_name: str = Field(..., description="Name for the generated schema")
    optimization_level: str = Field(default="standard", description="Optimization level: basic, standard, advanced")


class SchemaRetrievalResponse(BaseModel):
    """Response model for schema retrieval."""
    schema_id: str
    schema: Dict[str, Any]
    metadata: Dict[str, Any]
    created_at: str
    updated_at: str


# Response Models
class UserOverrideResponse(BaseModel):
    """Response model for user override application."""
    success: bool
    message: str
    updated_suggestions: Optional[Dict[str, Any]] = None
    new_confidence: Optional[float] = None


class GrainValidationResponse(BaseModel):
    """Response model for grain validation."""
    is_valid: bool
    confidence_score: float
    validation_errors: List[str]
    validation_warnings: List[str]
    reasoning: str
    suggested_improvements: List[str]


class SchemaRefinementResponse(BaseModel):
    """Response model for schema refinement suggestions."""
    suggestions: List[Dict[str, Any]]
    total_suggestions: int


class ModelingDecisionExplanationResponse(BaseModel):
    """Response model for modeling decision explanation."""
    explanation: str
    explanation_length: int
    generated_by: str  # "llm" or "rule_based"


class ModelingSuggestionsResponse(BaseModel):
    """Response model for dimensional model suggestions."""
    suggestions: Dict[str, Any]
    overall_confidence: float
    llm_available: bool
    analysis_notes: str
    suggestion_count: int


class StarSchemaGenerationResponse(BaseModel):
    """Response model for star schema generation."""
    schema_id: str
    schema: Dict[str, Any]
    validation_results: Dict[str, Any]
    optimization_applied: bool
    generation_method: str  # "llm" or "rule_based"


# Endpoints
@router.post("/suggest", response_model=ModelingSuggestionsResponse)
async def suggest_dimensional_model(
    request: ModelingSuggestionsRequest
):
    """
    Generate dimensional model suggestions based on data profiling.
    
    This endpoint analyzes data profiles and provides intelligent suggestions
    for fact tables, dimensions, and time dimensions using LLM-powered analysis
    with rule-based fallbacks.
    """
    try:
        logger.info("Generating dimensional model suggestions")
        
        # Validate input data
        if not request.data_profile:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Data profile is required for generating modeling suggestions"
            )
        
        profile_data = request.data_profile
        
        # Validate required profile fields
        required_fields = ["source_name", "row_count", "column_count", "column_profiles"]
        missing_fields = [field for field in required_fields if field not in profile_data]
        if missing_fields:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Missing required profile fields: {', '.join(missing_fields)}"
            )
        
        # Validate column profiles
        if not profile_data.get("column_profiles"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="At least one column profile is required for modeling suggestions"
            )
        
        # Convert request data to DataProfile object
        from app.services.data_profiler import DataProfile, ColumnProfile, ColumnType, CardinalityInfo, CardinalityLevel
        
        # Create mock column profiles from request data
        column_profiles = {}
        for col_name, col_data in profile_data.get("column_profiles", {}).items():
            try:
                column_profiles[col_name] = ColumnProfile(
                    name=col_name,
                    data_type=ColumnType(col_data.get("data_type", "categorical")),
                    null_count=col_data.get("null_count", 0),
                    null_percentage=col_data.get("null_percentage", 0.0),
                    cardinality=CardinalityInfo(
                        unique_count=col_data.get("unique_count", 100),
                        total_count=col_data.get("total_count", 1000),
                        cardinality_ratio=col_data.get("cardinality_ratio", 0.1),
                        level=CardinalityLevel(col_data.get("cardinality_level", "medium")),
                        top_values=col_data.get("top_values", [])
                    ),
                    sample_values=col_data.get("sample_values", [])
                )
            except ValueError as e:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Invalid data type or cardinality level for column '{col_name}': {str(e)}"
                )
        
        # Create DataProfile object
        try:
            data_profile = DataProfile(
                source_name=profile_data.get("source_name", "unknown"),
                row_count=profile_data.get("row_count", 1000),
                column_count=profile_data.get("column_count", 10),
                column_profiles=column_profiles,
                data_quality_score=profile_data.get("data_quality_score", 85.0),
                profiling_timestamp=datetime.now().isoformat()
            )
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Failed to create data profile: {str(e)}"
            )
        
        # Generate modeling suggestions
        suggestions = await modeling_engine.generate_modeling_suggestions(
            data_profile, 
            enhanced_metadata=request.enhanced_metadata
        )

        if not suggestions:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to generate modeling suggestions - no suggestions returned"
            )

        # Detect relationships between fact tables and dimensions
        relationships = modeling_engine.detect_relationships(
            suggestions.fact_tables,
            suggestions.dimensions,
            data_profile
        )
        logger.info(f"Detected {len(relationships)} relationships")

        # Deduplicate relationships as a safety measure
        seen_relationships = set()
        deduplicated_relationships = []
        for rel in relationships:
            rel_key = (rel.from_table, rel.from_column, rel.to_table, rel.to_column)
            if rel_key not in seen_relationships:
                seen_relationships.add(rel_key)
                deduplicated_relationships.append(rel)
        
        if len(deduplicated_relationships) < len(relationships):
            logger.info(f"Removed {len(relationships) - len(deduplicated_relationships)} duplicate relationships")

        # Convert suggestions to response format
        suggestions_data = {
            "fact_tables": [
                {
                    "table_name": ft.table_name,
                    "confidence_score": ft.confidence_score,
                    "confidence_level": ft.confidence_level,
                    "reasoning": ft.reasoning,
                    "measures": ft.measures,
                    "potential_grain": ft.potential_grain,
                    "business_context": ft.business_context,
                    "source_type": ft.source_type
                } for ft in suggestions.fact_tables
            ],
            "dimensions": [
                {
                    "dimension_name": d.dimension_name,
                    "confidence_score": d.confidence_score,
                    "confidence_level": d.confidence_level,
                    "reasoning": d.reasoning,
                    "attributes": d.attributes,
                    "primary_key": d.primary_key,
                    "dimension_type": d.dimension_type,
                    "business_context": d.business_context,
                    "source_type": d.source_type
                } for d in suggestions.dimensions
            ],
            "time_dimension": {
                "primary_date_column": suggestions.time_dimension.primary_date_column,
                "confidence_score": suggestions.time_dimension.confidence_score,
                "confidence_level": suggestions.time_dimension.confidence_level,
                "reasoning": suggestions.time_dimension.reasoning,
                "hierarchies": suggestions.time_dimension.hierarchies,
                "additional_attributes": suggestions.time_dimension.additional_attributes,
                "recommended_granularity": suggestions.time_dimension.recommended_granularity,
                "source_type": suggestions.time_dimension.source_type
            } if suggestions.time_dimension else None,
            "relationships": [
                {
                    "from_table": rel.from_table,
                    "from_column": rel.from_column,
                    "to_table": rel.to_table,
                    "to_column": rel.to_column,
                    "relationship_type": rel.relationship_type,
                    "confidence_score": rel.confidence_score,
                    "reasoning": rel.reasoning
                } for rel in deduplicated_relationships
            ]
        }

        return ModelingSuggestionsResponse(
            suggestions=suggestions_data,
            overall_confidence=suggestions.overall_confidence,
            llm_available=suggestions.llm_available,
            analysis_notes=suggestions.analysis_notes,
            suggestion_count=len(suggestions.fact_tables) + len(suggestions.dimensions) + (1 if suggestions.time_dimension else 0)
        )
        
    except HTTPException:
        # Re-raise HTTP exceptions
        raise
    except Exception as e:
        logger.error(f"Error generating dimensional model suggestions: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate dimensional model suggestions: {str(e)}"
        )


@router.post("/generate-schema", response_model=StarSchemaGenerationResponse)
async def generate_star_schema(
    request: StarSchemaGenerationRequest
):
    """
    Generate star schema from fact table and dimension suggestions.
    
    This endpoint takes modeling suggestions and generates a complete star schema
    with relationships, validation, and optimization recommendations.
    """
    try:
        logger.info(f"Generating star schema: {request.schema_name}")
        
        # Validate input data
        if not request.fact_tables and not request.dimensions:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="At least one fact table or dimension is required to generate a star schema"
            )
        
        if not request.schema_name or not request.schema_name.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Schema name is required and cannot be empty"
            )
        
        # Validate optimization level
        valid_optimization_levels = ["basic", "standard", "advanced"]
        if request.optimization_level not in valid_optimization_levels:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid optimization level. Must be one of: {', '.join(valid_optimization_levels)}"
            )
        
        # Convert request data to suggestion objects
        from app.services.modeling_engine import FactTableSuggestion, DimensionSuggestion, ConfidenceLevel, DimensionType
        
        fact_tables = []
        for ft_data in request.fact_tables:
            try:
                fact_table = FactTableSuggestion(
                    table_name=ft_data.get("table_name", "unknown_fact"),
                    confidence_score=ft_data.get("confidence_score", 0.5),
                    confidence_level=ConfidenceLevel(ft_data.get("confidence_level", "medium")),
                    reasoning=ft_data.get("reasoning", "User provided"),
                    measures=ft_data.get("measures", []),
                    potential_grain=ft_data.get("potential_grain", []),
                    business_context=ft_data.get("business_context", ""),
                    source_type=ft_data.get("source_type", "user_input")
                )
                fact_tables.append(fact_table)
            except ValueError as e:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Invalid confidence level in fact table '{ft_data.get('table_name', 'unknown')}': {str(e)}"
                )
        
        dimensions = []
        for dim_data in request.dimensions:
            try:
                dimension = DimensionSuggestion(
                    dimension_name=dim_data.get("dimension_name", "unknown_dimension"),
                    confidence_score=dim_data.get("confidence_score", 0.5),
                    confidence_level=ConfidenceLevel(dim_data.get("confidence_level", "medium")),
                    reasoning=dim_data.get("reasoning", "User provided"),
                    attributes=dim_data.get("attributes", []),
                    primary_key=dim_data.get("primary_key"),
                    dimension_type=DimensionType(dim_data.get("dimension_type", "generic")),
                    business_context=dim_data.get("business_context", ""),
                    source_type=dim_data.get("source_type", "user_input")
                )
                dimensions.append(dimension)
            except ValueError as e:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Invalid confidence level or dimension type in dimension '{dim_data.get('dimension_name', 'unknown')}': {str(e)}"
                )
        
        # Generate star schema
        star_schema = await modeling_engine.generate_star_schema(fact_tables, dimensions)
        
        if not star_schema:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to generate star schema from provided suggestions. Please check that fact tables have measures and dimensions have attributes."
            )
        
        # Update schema name if provided
        if request.schema_name:
            star_schema.schema_name = request.schema_name
        
        # Apply optimization if requested
        optimization_applied = False
        if request.optimization_level in ["standard", "advanced"]:
            try:
                star_schema = modeling_engine.optimize_star_schema(star_schema)
                optimization_applied = True
            except Exception as e:
                logger.warning(f"Schema optimization failed: {str(e)}")
                # Continue without optimization rather than failing
        
        # Validate the schema
        validation_results = modeling_engine.validate_star_schema(star_schema)
        
        # Check if validation found critical issues
        if not validation_results.get("is_valid", True):
            logger.warning(f"Generated schema has validation errors: {validation_results.get('errors', [])}")
            # Don't fail the request, but include validation results in response
        
        # Generate unique schema ID and store
        import uuid
        schema_id = str(uuid.uuid4())
        
        schema_data = {
            "schema_name": star_schema.schema_name,
            "fact_tables": [
                {
                    "name": ft.name,
                    "measures": ft.measures,
                    "foreign_keys": ft.foreign_keys,
                    "grain": ft.grain,
                    "source_table": ft.source_table,
                    "confidence_score": ft.confidence_score
                } for ft in star_schema.fact_tables
            ],
            "dimension_tables": [
                {
                    "name": dt.name,
                    "primary_key": dt.primary_key,
                    "attributes": dt.attributes,
                    "dimension_type": dt.dimension_type,
                    "source_table": dt.source_table,
                    "confidence_score": dt.confidence_score
                } for dt in star_schema.dimension_tables
            ],
            "relationships": [
                {
                    "from_table": rel.from_table,
                    "from_column": rel.from_column,
                    "to_table": rel.to_table,
                    "to_column": rel.to_column,
                    "relationship_type": rel.relationship_type,
                    "confidence_score": rel.confidence_score,
                    "reasoning": rel.reasoning
                } for rel in star_schema.relationships
            ],
            "confidence_score": star_schema.confidence_score,
            "optimization_suggestions": star_schema.optimization_suggestions,
            "documentation": star_schema.documentation,
            "source_type": star_schema.source_type
        }
        
        # Store schema with metadata
        _schema_storage[schema_id] = {
            "schema": schema_data,
            "metadata": {
                "created_at": datetime.now().isoformat(),
                "updated_at": datetime.now().isoformat(),
                "optimization_level": request.optimization_level,
                "validation_status": "valid" if validation_results["is_valid"] else "invalid",
                "validation_score": validation_results.get("validation_score", 0.0),
                "critical_issues": validation_results.get("critical_issues", 0),
                "minor_issues": validation_results.get("minor_issues", 0)
            }
        }
        
        return StarSchemaGenerationResponse(
            schema_id=schema_id,
            schema=schema_data,
            validation_results=validation_results,
            optimization_applied=optimization_applied,
            generation_method=star_schema.source_type
        )
        
    except HTTPException:
        # Re-raise HTTP exceptions
        raise
    except Exception as e:
        logger.error(f"Error generating star schema: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate star schema: {str(e)}"
        )


@router.get("/{schema_id}/schema", response_model=SchemaRetrievalResponse)
async def retrieve_schema(schema_id: str):
    """
    Retrieve a previously generated star schema by ID.
    
    This endpoint allows retrieval of stored schemas with their metadata
    and validation status.
    """
    try:
        logger.info(f"Retrieving schema: {schema_id}")
        
        # Validate schema ID format
        if not schema_id or not schema_id.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Schema ID cannot be empty"
            )
        
        # Validate UUID format
        try:
            import uuid
            uuid.UUID(schema_id)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid schema ID format. Must be a valid UUID."
            )
        
        # Check if schema exists
        if schema_id not in _schema_storage:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Schema with ID '{schema_id}' not found. The schema may have been deleted or never existed."
            )
        
        stored_data = _schema_storage[schema_id]
        
        # Validate stored data integrity
        if not stored_data.get("schema") or not stored_data.get("metadata"):
            logger.error(f"Corrupted schema data for ID: {schema_id}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Schema data is corrupted. Please regenerate the schema."
            )
        
        return SchemaRetrievalResponse(
            schema_id=schema_id,
            schema=stored_data["schema"],
            metadata=stored_data["metadata"],
            created_at=stored_data["metadata"]["created_at"],
            updated_at=stored_data["metadata"]["updated_at"]
        )
        
    except HTTPException:
        # Re-raise HTTP exceptions
        raise
    except Exception as e:
        logger.error(f"Error retrieving schema: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve schema: {str(e)}"
        )


# Endpoints
@router.post("/apply-override", response_model=UserOverrideResponse)
async def apply_user_override(
    override_request: UserOverrideRequest,
    suggestions_data: Dict[str, Any]  # This would normally come from session/database
):
    """
    Apply user override to modeling suggestions with reasoning tracking.
    
    This endpoint allows users to manually override LLM suggestions while
    maintaining traceability of the changes and their reasoning.
    """
    try:
        logger.info(f"Applying user override of type: {override_request.override_type}")
        
        # Create UserOverride object
        user_override = UserOverride(
            override_type=override_request.override_type,
            original_suggestion=override_request.original_suggestion,
            user_modification=override_request.user_modification,
            user_reasoning=override_request.user_reasoning,
            timestamp=datetime.now().isoformat(),
            confidence_impact=override_request.confidence_impact
        )
        
        # For demonstration, create a mock ModelingSuggestions object
        # In a real implementation, this would come from session storage or database
        from app.services.modeling_engine import FactTableSuggestion, DimensionSuggestion, ConfidenceLevel, DimensionType
        
        # Mock suggestions (in real app, this would be retrieved from storage)
        mock_fact_table = FactTableSuggestion(
            table_name=override_request.original_suggestion.get("table_name", "sample_table"),
            confidence_score=0.8,
            confidence_level=ConfidenceLevel.HIGH,
            reasoning="Mock fact table for demonstration",
            measures=override_request.original_suggestion.get("measures", []),
            potential_grain=override_request.original_suggestion.get("potential_grain", []),
            business_context="Mock business context",
            source_type="llm"
        )
        
        mock_suggestions = ModelingSuggestions(
            fact_tables=[mock_fact_table],
            dimensions=[],
            time_dimension=None,
            overall_confidence=0.8,
            llm_available=True,
            analysis_notes="Mock suggestions for demonstration",
            user_overrides=[],
            refinement_suggestions=[]
        )
        
        # Apply the override
        updated_suggestions = modeling_engine.apply_user_override(mock_suggestions, user_override)
        
        return UserOverrideResponse(
            success=True,
            message=f"User override of type '{override_request.override_type}' applied successfully",
            updated_suggestions={
                "fact_tables": [
                    {
                        "table_name": ft.table_name,
                        "confidence_score": ft.confidence_score,
                        "source_type": ft.source_type,
                        "measures": ft.measures,
                        "potential_grain": ft.potential_grain,
                        "business_context": ft.business_context
                    } for ft in updated_suggestions.fact_tables
                ],
                "user_overrides_count": len(updated_suggestions.user_overrides)
            },
            new_confidence=updated_suggestions.overall_confidence
        )
        
    except Exception as e:
        logger.error(f"Error applying user override: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to apply user override: {str(e)}"
        )


@router.post("/validate-grain", response_model=GrainValidationResponse)
async def validate_grain_definition(
    validation_request: GrainValidationRequest,
    profile_data: Dict[str, Any]  # This would normally come from session/database
):
    """
    Validate grain definition using LLM understanding with rule-based fallback.
    
    This endpoint validates whether a proposed grain definition is appropriate
    for a fact table, providing detailed feedback and suggestions.
    """
    try:
        logger.info(f"Validating grain definition for fact table: {validation_request.fact_table_name}")
        
        # For demonstration, create mock objects
        # In a real implementation, these would be retrieved from storage
        from app.services.modeling_engine import FactTableSuggestion, ConfidenceLevel
        from app.services.data_profiler import DataProfile, ColumnProfile, ColumnType, CardinalityInfo, CardinalityLevel
        
        # Create mock fact table suggestion
        mock_fact_table = FactTableSuggestion(
            table_name=validation_request.fact_table_name,
            confidence_score=0.8,
            confidence_level=ConfidenceLevel.HIGH,
            reasoning="Mock fact table for grain validation",
            measures=["amount", "quantity"],
            potential_grain=validation_request.proposed_grain,
            business_context="Mock business context",
            source_type="llm"
        )
        
        # Create mock data profile
        column_profiles = {}
        for col_name in validation_request.proposed_grain:
            column_profiles[col_name] = ColumnProfile(
                name=col_name,
                data_type=ColumnType.NUMERIC if "id" in col_name.lower() else ColumnType.CATEGORICAL,
                null_count=0,
                null_percentage=0.0,
                cardinality=CardinalityInfo(
                    unique_count=1000,
                    total_count=1000,
                    cardinality_ratio=1.0,
                    level=CardinalityLevel.HIGH,
                    top_values=[]
                ),
                sample_values=[1, 2, 3, 4, 5]
            )
        
        mock_profile = DataProfile(
            source_name="mock_data",
            row_count=1000,
            column_count=len(validation_request.proposed_grain),
            column_profiles=column_profiles,
            data_quality_score=95.0,
            profiling_timestamp=datetime.now().isoformat()
        )
        
        # Validate the grain
        validation_result = await modeling_engine.validate_grain_definition(
            mock_fact_table, validation_request.proposed_grain, mock_profile
        )
        
        return GrainValidationResponse(
            is_valid=validation_result.is_valid,
            confidence_score=validation_result.confidence_score,
            validation_errors=validation_result.validation_errors,
            validation_warnings=validation_result.validation_warnings,
            reasoning=validation_result.llm_reasoning,
            suggested_improvements=validation_result.suggested_improvements
        )
        
    except Exception as e:
        logger.error(f"Error validating grain definition: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to validate grain definition: {str(e)}"
        )


@router.post("/suggest-refinements", response_model=SchemaRefinementResponse)
async def suggest_schema_refinements(
    refinement_request: SchemaRefinementRequest,
    profile_data: Dict[str, Any]  # This would normally come from session/database
):
    """
    Generate LLM-powered suggestions for schema refinement and improvement.
    
    This endpoint analyzes the current schema and provides intelligent
    suggestions for improvements, optimizations, and enhancements.
    """
    try:
        logger.info(f"Generating schema refinement suggestions for: {refinement_request.schema_name}")
        
        # For demonstration, create mock objects
        from app.services.modeling_engine import StarSchema, FactTable, DimensionTable, DimensionType
        from app.services.data_profiler import DataProfile, ColumnProfile, ColumnType, CardinalityInfo, CardinalityLevel
        
        # Create mock star schema
        fact_tables = []
        for ft_data in refinement_request.fact_tables:
            fact_table = FactTable(
                name=ft_data.get("name", "mock_fact"),
                measures=ft_data.get("measures", []),
                foreign_keys=ft_data.get("foreign_keys", []),
                grain=ft_data.get("grain", []),
                source_table=ft_data.get("name", "mock_fact"),
                confidence_score=0.8
            )
            fact_tables.append(fact_table)
        
        dimension_tables = []
        for dt_data in refinement_request.dimension_tables:
            dimension_table = DimensionTable(
                name=dt_data.get("name", "mock_dim"),
                primary_key=dt_data.get("primary_key", "id"),
                attributes=dt_data.get("attributes", []),
                dimension_type=DimensionType.GENERIC,
                source_table=dt_data.get("name", "mock_dim"),
                confidence_score=0.8
            )
            dimension_tables.append(dimension_table)
        
        mock_schema = StarSchema(
            schema_name=refinement_request.schema_name,
            fact_tables=fact_tables,
            dimension_tables=dimension_tables,
            relationships=[],
            confidence_score=0.8,
            optimization_suggestions=[],
            documentation="Mock schema for refinement suggestions",
            source_type="mock"
        )
        
        # Create mock data profile
        mock_profile = DataProfile(
            source_name="mock_data",
            row_count=1000,
            column_count=10,
            column_profiles={
                "unused_column": ColumnProfile(
                    name="unused_column",
                    data_type=ColumnType.CATEGORICAL,
                    null_count=0,
                    null_percentage=0.0,
                    cardinality=CardinalityInfo(
                        unique_count=10,
                        total_count=1000,
                        cardinality_ratio=0.01,
                        level=CardinalityLevel.LOW,
                        top_values=["A", "B", "C"]
                    ),
                    sample_values=["A", "B", "C", "D", "E"]
                )
            },
            data_quality_score=95.0,
            profiling_timestamp=datetime.now().isoformat()
        )
        
        # Generate refinement suggestions
        suggestions = await modeling_engine.generate_schema_refinement_suggestions(mock_schema, mock_profile)
        
        suggestions_data = []
        for suggestion in suggestions:
            suggestions_data.append({
                "refinement_type": suggestion.refinement_type,
                "target_element": suggestion.target_element,
                "suggestion": suggestion.suggestion,
                "reasoning": suggestion.reasoning,
                "confidence_score": suggestion.confidence_score,
                "implementation_steps": suggestion.implementation_steps
            })
        
        return SchemaRefinementResponse(
            suggestions=suggestions_data,
            total_suggestions=len(suggestions_data)
        )
        
    except Exception as e:
        logger.error(f"Error generating schema refinement suggestions: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate schema refinement suggestions: {str(e)}"
        )


@router.post("/explain-decisions", response_model=ModelingDecisionExplanationResponse)
async def explain_modeling_decisions(
    explanation_request: ModelingDecisionExplanationRequest,
    suggestions_data: Dict[str, Any]  # This would normally come from session/database
):
    """
    Generate comprehensive explanation for modeling decisions using LLM.
    
    This endpoint provides detailed, human-readable explanations of why
    certain modeling decisions were made, helping users understand the
    reasoning behind the suggestions.
    """
    try:
        logger.info(f"Generating modeling decision explanation for: {explanation_request.decision_type}")
        
        # For demonstration, create mock suggestions
        from app.services.modeling_engine import FactTableSuggestion, DimensionSuggestion, ConfidenceLevel, DimensionType, ModelingSuggestions
        
        mock_fact_table = FactTableSuggestion(
            table_name="sales_fact",
            confidence_score=0.9,
            confidence_level=ConfidenceLevel.HIGH,
            reasoning="High confidence due to numeric measures and transaction patterns",
            measures=["amount", "quantity"],
            potential_grain=["order_id", "product_id"],
            business_context="Sales transaction data suitable for fact table",
            source_type="llm"
        )
        
        mock_dimension = DimensionSuggestion(
            dimension_name="Product Dimension",
            confidence_score=0.8,
            confidence_level=ConfidenceLevel.HIGH,
            reasoning="Categorical attributes suitable for dimensional analysis",
            attributes=["product_name", "category", "brand"],
            primary_key="product_id",
            dimension_type=DimensionType.PRODUCT,
            business_context="Product reference data for dimensional analysis",
            source_type="llm"
        )
        
        mock_suggestions = ModelingSuggestions(
            fact_tables=[mock_fact_table],
            dimensions=[mock_dimension],
            time_dimension=None,
            overall_confidence=0.85,
            llm_available=True,
            analysis_notes="LLM-powered analysis with high confidence suggestions",
            user_overrides=[],
            refinement_suggestions=[]
        )
        
        # Generate explanation
        explanation = await modeling_engine.generate_modeling_decision_explanation(
            mock_suggestions, explanation_request.context
        )
        
        # Determine if explanation was generated by LLM or rule-based
        generated_by = "llm" if modeling_engine.groq_service.is_available() else "rule_based"
        
        return ModelingDecisionExplanationResponse(
            explanation=explanation,
            explanation_length=len(explanation),
            generated_by=generated_by
        )
        
    except Exception as e:
        logger.error(f"Error generating modeling decision explanation: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate modeling decision explanation: {str(e)}"
        )


@router.get("/health")
async def modeling_health_check():
    """Health check for modeling service."""
    try:
        # Check if modeling engine is available
        llm_available = modeling_engine.groq_service.is_available()
        
        return {
            "status": "healthy",
            "service": "modeling-engine",
            "llm_available": llm_available,
            "features": {
                "user_overrides": True,
                "grain_validation": True,
                "schema_refinement": True,
                "decision_explanation": True,
                "llm_collaboration": llm_available
            }
        }
    except Exception as e:
        logger.error(f"Modeling health check failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Modeling service health check failed: {str(e)}"
        )