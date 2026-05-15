"""
KPI endpoints for KPI suggestion, definition, and management.
"""

import logging
from typing import Dict, List, Optional, Any
from datetime import datetime
import uuid
from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field

from app.services.kpi_engine import (
    kpi_engine, KPISuggestion, KPIDefinition, CustomKPIRequest, 
    KPICollection, KPIType, BusinessDomain
)
from app.services.modeling_engine import FactTableSuggestion, DimensionSuggestion, ConfidenceLevel, DimensionType

logger = logging.getLogger(__name__)

router = APIRouter()

# In-memory storage for KPIs (in production, this would be a database)
_kpi_storage: Dict[str, Dict[str, Any]] = {}
_kpi_results_cache: Dict[str, Dict[str, Any]] = {}


# Request/Response Models
class KPISuggestionRequest(BaseModel):
    """Request model for KPI suggestions."""
    fact_tables: List[Dict[str, Any]] = Field(..., description="Fact table suggestions for KPI generation")
    dimensions: List[Dict[str, Any]] = Field(..., description="Dimension suggestions for KPI generation")
    business_context: Optional[str] = Field(None, description="Optional business context for better suggestions")


class CustomKPIDefinitionRequest(BaseModel):
    """Request model for custom KPI definition."""
    kpi_name: str = Field(..., description="Name of the custom KPI")
    business_objective: str = Field(..., description="Business objective the KPI should achieve")
    available_measures: List[str] = Field(..., description="Available measures for KPI calculation")
    available_dimensions: List[str] = Field(..., description="Available dimensions for KPI analysis")
    calculation_hints: Optional[str] = Field(None, description="Optional hints for calculation logic")
    business_context: Optional[str] = Field(None, description="Optional business context")
    fact_tables: List[Dict[str, Any]] = Field(..., description="Available fact tables for binding")


class KPICalculationRequest(BaseModel):
    """Request model for KPI calculation."""
    filters: Dict[str, Any] = Field(default_factory=dict, description="Filters to apply to KPI calculation")
    time_period: Optional[Dict[str, str]] = Field(None, description="Time period for calculation")
    dimensions: List[str] = Field(default_factory=list, description="Dimensions to group by")


# Response Models
class KPISuggestionResponse(BaseModel):
    """Response model for KPI suggestions."""
    kpi_collection: Dict[str, Any]
    suggestion_count: int
    business_domain: str
    overall_confidence: float
    llm_available: bool
    generation_notes: str


class KPIDefinitionResponse(BaseModel):
    """Response model for KPI definition."""
    kpi_id: str
    kpi_definition: Dict[str, Any]
    validation_results: Dict[str, Any]
    metadata: Dict[str, Any]
    created_at: str


class KPISQLResponse(BaseModel):
    """Response model for KPI SQL generation."""
    kpi_id: str
    sql_expression: str
    sql_documentation: str
    performance_notes: List[str]
    optimization_suggestions: List[str]
    alternative_sql: Optional[str] = None
    required_indexes: List[str]
    estimated_complexity: str


class KPICalculationResponse(BaseModel):
    """Response model for KPI calculation results."""
    kpi_id: str
    calculation_results: Dict[str, Any]
    execution_time_ms: float
    cached: bool
    cache_timestamp: Optional[str] = None


class KPIResultsResponse(BaseModel):
    """Response model for cached KPI results."""
    kpi_id: str
    results: Dict[str, Any]
    cache_timestamp: str
    is_fresh: bool
    cache_age_minutes: float


# Endpoints
@router.post("/suggest", response_model=KPISuggestionResponse)
async def suggest_kpis(
    request: KPISuggestionRequest
):
    """
    Generate KPI recommendations based on dimensional model.
    
    This endpoint analyzes fact tables and dimensions to provide intelligent
    KPI suggestions using LLM-powered analysis with rule-based fallbacks.
    Implements requirements 4.1, 4.2, 4.3.
    """
    try:
        logger.info("Generating KPI suggestions")
        
        # Validate input data
        if not request.fact_tables and not request.dimensions:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="At least one fact table or dimension is required for KPI suggestions"
            )
        
        # Convert request data to suggestion objects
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
        
        # Generate KPI suggestions
        kpi_collection = await kpi_engine.suggest_kpis(
            fact_tables, dimensions, request.business_context
        )
        
        if not kpi_collection:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to generate KPI suggestions - no suggestions returned"
            )
        
        # Convert KPI collection to response format
        kpi_collection_data = {
            "model_name": kpi_collection.model_name,
            "basic_kpis": [
                {
                    "name": kpi.name,
                    "description": kpi.description,
                    "kpi_type": kpi.kpi_type.value,
                    "calculation": kpi.calculation,
                    "measures_used": kpi.measures_used,
                    "dimensions_used": kpi.dimensions_used,
                    "business_value": kpi.business_value,
                    "confidence_score": kpi.confidence_score,
                    "business_domain": kpi.business_domain.value,
                    "source_type": kpi.source_type,
                    "metadata": kpi.metadata
                } for kpi in kpi_collection.basic_kpis
            ],
            "advanced_kpis": [
                {
                    "name": kpi.name,
                    "description": kpi.description,
                    "kpi_type": kpi.kpi_type.value,
                    "calculation": kpi.calculation,
                    "measures_used": kpi.measures_used,
                    "dimensions_used": kpi.dimensions_used,
                    "business_value": kpi.business_value,
                    "confidence_score": kpi.confidence_score,
                    "business_domain": kpi.business_domain.value,
                    "source_type": kpi.source_type,
                    "metadata": kpi.metadata
                } for kpi in kpi_collection.advanced_kpis
            ],
            "custom_kpis": [
                {
                    "name": kpi.name,
                    "description": kpi.description,
                    "kpi_type": kpi.kpi_type.value,
                    "calculation_logic": kpi.calculation_logic,
                    "sql_expression": kpi.sql_expression,
                    "measures_used": kpi.measures_used,
                    "dimensions_used": kpi.dimensions_used,
                    "fact_table": kpi.fact_table,
                    "business_value": kpi.business_value,
                    "confidence_score": kpi.confidence_score,
                    "source_type": kpi.source_type,
                    "metadata": kpi.metadata
                } for kpi in kpi_collection.custom_kpis
            ],
            "business_domain": kpi_collection.business_domain.value,
            "overall_confidence": kpi_collection.overall_confidence,
            "generation_notes": kpi_collection.generation_notes,
            "llm_available": kpi_collection.llm_available
        }
        
        total_suggestions = len(kpi_collection.basic_kpis) + len(kpi_collection.advanced_kpis) + len(kpi_collection.custom_kpis)
        
        return KPISuggestionResponse(
            kpi_collection=kpi_collection_data,
            suggestion_count=total_suggestions,
            business_domain=kpi_collection.business_domain.value,
            overall_confidence=kpi_collection.overall_confidence,
            llm_available=kpi_collection.llm_available,
            generation_notes=kpi_collection.generation_notes
        )
        
    except HTTPException:
        # Re-raise HTTP exceptions
        raise
    except Exception as e:
        logger.error(f"Error generating KPI suggestions: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate KPI suggestions: {str(e)}"
        )


@router.post("/define", response_model=KPIDefinitionResponse)
async def define_custom_kpi(
    request: CustomKPIDefinitionRequest
):
    """
    Define custom KPI with LLM assistance.
    
    This endpoint allows users to define custom KPIs with business objectives
    and gets LLM-assisted calculation logic and SQL generation.
    Implements requirements 4.2, 4.3, 4.4.
    """
    try:
        logger.info(f"Defining custom KPI: {request.kpi_name}")
        
        # Validate input data
        if not request.kpi_name or not request.kpi_name.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="KPI name is required and cannot be empty"
            )
        
        if not request.business_objective or not request.business_objective.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Business objective is required and cannot be empty"
            )
        
        if not request.available_measures and not request.available_dimensions:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="At least one measure or dimension must be available for KPI definition"
            )
        
        if not request.fact_tables:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="At least one fact table is required for KPI binding"
            )
        
        # Convert fact tables to suggestion objects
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
        
        # Create custom KPI request
        custom_request = CustomKPIRequest(
            kpi_name=request.kpi_name,
            business_objective=request.business_objective,
            available_measures=request.available_measures,
            available_dimensions=request.available_dimensions,
            calculation_hints=request.calculation_hints,
            business_context=request.business_context
        )
        
        # Define custom KPI
        kpi_definition = await kpi_engine.define_custom_kpi(custom_request, fact_tables)
        
        if not kpi_definition:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to define custom KPI - no definition returned"
            )
        
        # Generate comprehensive documentation and metadata
        enhanced_kpi = await kpi_engine.generate_kpi_documentation(
            kpi_definition, 
            {"business_context": request.business_context} if request.business_context else None
        )
        
        # Validate KPI definition
        validation_results = kpi_engine.validate_kpi_definition(enhanced_kpi)
        
        # Generate unique KPI ID and store
        kpi_id = str(uuid.uuid4())
        
        kpi_data = {
            "name": enhanced_kpi.name,
            "description": enhanced_kpi.description,
            "kpi_type": enhanced_kpi.kpi_type.value,
            "calculation_logic": enhanced_kpi.calculation_logic,
            "sql_expression": enhanced_kpi.sql_expression,
            "measures_used": enhanced_kpi.measures_used,
            "dimensions_used": enhanced_kpi.dimensions_used,
            "fact_table": enhanced_kpi.fact_table,
            "business_value": enhanced_kpi.business_value,
            "confidence_score": enhanced_kpi.confidence_score,
            "source_type": enhanced_kpi.source_type,
            "business_explanation": enhanced_kpi.business_explanation,
            "sql_documentation": enhanced_kpi.sql_documentation,
            "performance_notes": enhanced_kpi.performance_notes or [],
            "optimization_suggestions": enhanced_kpi.optimization_suggestions or [],
            "alternative_sql": enhanced_kpi.alternative_sql,
            "required_indexes": enhanced_kpi.required_indexes or [],
            "estimated_complexity": enhanced_kpi.estimated_complexity or "medium",
            "metadata": enhanced_kpi.metadata or {}
        }
        
        # Create comprehensive metadata
        comprehensive_metadata = await kpi_engine.create_comprehensive_kpi_metadata(
            enhanced_kpi,
            {"fact_tables": request.fact_tables},
            {"business_context": request.business_context} if request.business_context else None
        )
        
        # Store KPI with metadata
        _kpi_storage[kpi_id] = {
            "kpi_definition": kpi_data,
            "metadata": {
                "created_at": datetime.now().isoformat(),
                "updated_at": datetime.now().isoformat(),
                "validation_status": "valid" if validation_results["is_valid"] else "invalid",
                "has_documentation": bool(enhanced_kpi.sql_documentation),
                "has_business_explanation": bool(enhanced_kpi.business_explanation),
                "completeness_score": comprehensive_metadata["quality_indicators"]["completeness_score"],
                "meets_requirement_4_4": comprehensive_metadata["quality_indicators"]["meets_requirement_4_4"]
            },
            "comprehensive_metadata": comprehensive_metadata
        }
        
        return KPIDefinitionResponse(
            kpi_id=kpi_id,
            kpi_definition=kpi_data,
            validation_results=validation_results,
            metadata=comprehensive_metadata,
            created_at=datetime.now().isoformat()
        )
        
    except HTTPException:
        # Re-raise HTTP exceptions
        raise
    except Exception as e:
        logger.error(f"Error defining custom KPI: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to define custom KPI: {str(e)}"
        )


@router.get("/{kpi_id}/sql", response_model=KPISQLResponse)
async def get_kpi_sql(kpi_id: str):
    """
    Get generated SQL queries for KPI calculation.
    
    This endpoint returns the SQL expression, documentation, and optimization
    suggestions for a specific KPI. Implements requirement 4.4.
    """
    try:
        logger.info(f"Retrieving SQL for KPI: {kpi_id}")
        
        # Validate KPI ID format
        if not kpi_id or not kpi_id.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="KPI ID cannot be empty"
            )
        
        # Validate UUID format
        try:
            uuid.UUID(kpi_id)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid KPI ID format. Must be a valid UUID."
            )
        
        # Check if KPI exists
        if kpi_id not in _kpi_storage:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"KPI with ID '{kpi_id}' not found. The KPI may have been deleted or never existed."
            )
        
        stored_data = _kpi_storage[kpi_id]
        kpi_data = stored_data["kpi_definition"]
        
        # Validate stored data integrity
        if not kpi_data.get("sql_expression"):
            logger.error(f"KPI {kpi_id} has no SQL expression")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="KPI SQL expression is missing. Please regenerate the KPI definition."
            )
        
        # Generate optimized SQL if not already present
        sql_expression = kpi_data["sql_expression"]
        sql_documentation = kpi_data.get("sql_documentation", "")
        performance_notes = kpi_data.get("performance_notes", [])
        optimization_suggestions = kpi_data.get("optimization_suggestions", [])
        alternative_sql = kpi_data.get("alternative_sql")
        required_indexes = kpi_data.get("required_indexes", [])
        estimated_complexity = kpi_data.get("estimated_complexity", "medium")
        
        # If SQL documentation is missing, generate it
        if not sql_documentation:
            try:
                # Recreate KPI definition for documentation generation
                kpi_def = KPIDefinition(
                    name=kpi_data["name"],
                    description=kpi_data["description"],
                    kpi_type=KPIType(kpi_data["kpi_type"]),
                    calculation_logic=kpi_data["calculation_logic"],
                    sql_expression=kpi_data["sql_expression"],
                    measures_used=kpi_data["measures_used"],
                    dimensions_used=kpi_data["dimensions_used"],
                    fact_table=kpi_data["fact_table"],
                    business_value=kpi_data["business_value"],
                    confidence_score=kpi_data["confidence_score"],
                    source_type=kpi_data["source_type"],
                    metadata=kpi_data.get("metadata", {})
                )
                
                # Generate optimized SQL with documentation
                enhanced_kpi = await kpi_engine.generate_optimized_sql(
                    kpi_def, 
                    {"fact_tables": [{"name": kpi_data["fact_table"]}]}
                )
                
                # Update stored data with enhanced SQL information
                _kpi_storage[kpi_id]["kpi_definition"].update({
                    "sql_documentation": enhanced_kpi.sql_documentation,
                    "performance_notes": enhanced_kpi.performance_notes or [],
                    "optimization_suggestions": enhanced_kpi.optimization_suggestions or [],
                    "alternative_sql": enhanced_kpi.alternative_sql,
                    "required_indexes": enhanced_kpi.required_indexes or [],
                    "estimated_complexity": enhanced_kpi.estimated_complexity or "medium"
                })
                
                # Update response data
                sql_documentation = enhanced_kpi.sql_documentation or ""
                performance_notes = enhanced_kpi.performance_notes or []
                optimization_suggestions = enhanced_kpi.optimization_suggestions or []
                alternative_sql = enhanced_kpi.alternative_sql
                required_indexes = enhanced_kpi.required_indexes or []
                estimated_complexity = enhanced_kpi.estimated_complexity or "medium"
                
            except Exception as e:
                logger.warning(f"Failed to generate enhanced SQL documentation: {str(e)}")
                # Continue with existing data
        
        return KPISQLResponse(
            kpi_id=kpi_id,
            sql_expression=sql_expression,
            sql_documentation=sql_documentation,
            performance_notes=performance_notes,
            optimization_suggestions=optimization_suggestions,
            alternative_sql=alternative_sql,
            required_indexes=required_indexes,
            estimated_complexity=estimated_complexity
        )
        
    except HTTPException:
        # Re-raise HTTP exceptions
        raise
    except Exception as e:
        logger.error(f"Error retrieving KPI SQL: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve KPI SQL: {str(e)}"
        )


@router.post("/{kpi_id}/calculate", response_model=KPICalculationResponse)
async def calculate_kpi(
    kpi_id: str,
    request: KPICalculationRequest
):
    """
    Calculate KPI with specified filters and dimensions.
    
    This endpoint executes KPI calculations with user-specified filters,
    time periods, and dimensional breakdowns. Implements requirement 4.4.
    """
    try:
        logger.info(f"Calculating KPI: {kpi_id}")
        
        # Validate KPI ID format
        if not kpi_id or not kpi_id.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="KPI ID cannot be empty"
            )
        
        # Validate UUID format
        try:
            uuid.UUID(kpi_id)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid KPI ID format. Must be a valid UUID."
            )
        
        # Check if KPI exists
        if kpi_id not in _kpi_storage:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"KPI with ID '{kpi_id}' not found. The KPI may have been deleted or never existed."
            )
        
        stored_data = _kpi_storage[kpi_id]
        kpi_data = stored_data["kpi_definition"]
        
        # Validate KPI has SQL expression
        if not kpi_data.get("sql_expression") or kpi_data["sql_expression"] == "-- Custom SQL expression needed":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="KPI does not have a valid SQL expression for calculation. Please update the KPI definition."
            )
        
        # Record calculation start time
        start_time = datetime.now()
        
        # Check cache first
        cache_key = f"{kpi_id}_{hash(str(request.filters))}_{hash(str(request.time_period))}_{hash(str(request.dimensions))}"
        cached_result = _kpi_results_cache.get(cache_key)
        
        if cached_result:
            # Check if cache is still fresh (within 5 minutes as per requirement)
            cache_time = datetime.fromisoformat(cached_result["timestamp"])
            cache_age = (datetime.now() - cache_time).total_seconds()
            
            if cache_age < 300:  # 5 minutes = 300 seconds
                execution_time = (datetime.now() - start_time).total_seconds() * 1000
                
                return KPICalculationResponse(
                    kpi_id=kpi_id,
                    calculation_results=cached_result["results"],
                    execution_time_ms=execution_time,
                    cached=True,
                    cache_timestamp=cached_result["timestamp"]
                )
        
        # Perform actual calculation (mock implementation for demonstration)
        # In a real implementation, this would execute the SQL against the data warehouse
        calculation_results = await _execute_kpi_calculation(kpi_data, request)
        
        # Calculate execution time
        execution_time = (datetime.now() - start_time).total_seconds() * 1000
        
        # Cache the results
        _kpi_results_cache[cache_key] = {
            "results": calculation_results,
            "timestamp": datetime.now().isoformat(),
            "kpi_id": kpi_id,
            "filters": request.filters,
            "time_period": request.time_period,
            "dimensions": request.dimensions
        }
        
        return KPICalculationResponse(
            kpi_id=kpi_id,
            calculation_results=calculation_results,
            execution_time_ms=execution_time,
            cached=False,
            cache_timestamp=None
        )
        
    except HTTPException:
        # Re-raise HTTP exceptions
        raise
    except Exception as e:
        logger.error(f"Error calculating KPI: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to calculate KPI: {str(e)}"
        )


@router.get("/{kpi_id}/results", response_model=KPIResultsResponse)
async def get_kpi_results(kpi_id: str):
    """
    Get cached results for KPI calculations.
    
    This endpoint returns the most recent cached calculation results
    for a specific KPI. Implements requirement 4.4.
    """
    try:
        logger.info(f"Retrieving cached results for KPI: {kpi_id}")
        
        # Validate KPI ID format
        if not kpi_id or not kpi_id.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="KPI ID cannot be empty"
            )
        
        # Validate UUID format
        try:
            uuid.UUID(kpi_id)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid KPI ID format. Must be a valid UUID."
            )
        
        # Check if KPI exists
        if kpi_id not in _kpi_storage:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"KPI with ID '{kpi_id}' not found. The KPI may have been deleted or never existed."
            )
        
        # Find cached results for this KPI
        kpi_results = []
        for cache_key, cached_data in _kpi_results_cache.items():
            if cached_data.get("kpi_id") == kpi_id:
                kpi_results.append(cached_data)
        
        if not kpi_results:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"No cached results found for KPI '{kpi_id}'. Please calculate the KPI first."
            )
        
        # Get the most recent result
        most_recent = max(kpi_results, key=lambda x: x["timestamp"])
        
        # Check if results are fresh (within 5 minutes)
        cache_time = datetime.fromisoformat(most_recent["timestamp"])
        cache_age_minutes = (datetime.now() - cache_time).total_seconds() / 60
        is_fresh = cache_age_minutes < 5  # 5 minutes as per requirement
        
        return KPIResultsResponse(
            kpi_id=kpi_id,
            results=most_recent["results"],
            cache_timestamp=most_recent["timestamp"],
            is_fresh=is_fresh,
            cache_age_minutes=cache_age_minutes
        )
        
    except HTTPException:
        # Re-raise HTTP exceptions
        raise
    except Exception as e:
        logger.error(f"Error retrieving KPI results: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve KPI results: {str(e)}"
        )


# Helper Functions
async def _execute_kpi_calculation(kpi_data: Dict[str, Any], request: KPICalculationRequest) -> Dict[str, Any]:
    """
    Execute KPI calculation (mock implementation).
    
    In a real implementation, this would:
    1. Build SQL query with filters and dimensions
    2. Execute against data warehouse (DuckDB, Snowflake, etc.)
    3. Return formatted results
    
    For now, this returns mock data that demonstrates the expected structure.
    """
    import random
    
    # Mock calculation based on KPI type
    kpi_type = kpi_data.get("kpi_type", "count")
    kpi_name = kpi_data.get("name", "Unknown KPI")
    
    # Generate mock results based on KPI type
    if kpi_type == "count":
        base_value = random.randint(100, 10000)
    elif kpi_type == "sum":
        base_value = random.uniform(10000, 1000000)
    elif kpi_type == "average":
        base_value = random.uniform(10, 1000)
    elif kpi_type in ["ratio", "percentage"]:
        base_value = random.uniform(0.1, 0.9)
    else:
        base_value = random.uniform(100, 10000)
    
    # Create results structure
    results = {
        "kpi_name": kpi_name,
        "kpi_type": kpi_type,
        "calculation_timestamp": datetime.now().isoformat(),
        "total_value": round(base_value, 2),
        "sql_executed": kpi_data.get("sql_expression", ""),
        "filters_applied": request.filters,
        "time_period": request.time_period,
        "execution_status": "success"
    }
    
    # Add dimensional breakdown if dimensions were requested
    if request.dimensions:
        dimensional_data = []
        for i in range(min(10, random.randint(3, 8))):  # Generate 3-8 dimensional breakdowns
            dim_value = base_value * random.uniform(0.1, 0.3)  # Each dimension gets portion of total
            dimensional_data.append({
                "dimension_values": {dim: f"Value_{i+1}" for dim in request.dimensions},
                "kpi_value": round(dim_value, 2),
                "percentage_of_total": round((dim_value / base_value) * 100, 1)
            })
        
        results["dimensional_breakdown"] = dimensional_data
        results["dimensions_analyzed"] = request.dimensions
    
    # Add time series data if time period was specified
    if request.time_period:
        time_series = []
        for i in range(7):  # Generate 7 data points
            time_value = base_value * random.uniform(0.8, 1.2)  # Vary around base value
            time_series.append({
                "period": f"2024-01-{i+1:02d}",
                "kpi_value": round(time_value, 2)
            })
        
        results["time_series"] = time_series
    
    # Add metadata
    results["metadata"] = {
        "calculation_method": "mock_calculation",
        "data_freshness": "real_time",
        "confidence_level": kpi_data.get("confidence_score", 0.8),
        "data_quality_score": random.uniform(0.85, 0.98)
    }
    
    return results