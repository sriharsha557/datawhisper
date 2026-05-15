"""
Visualization endpoints for chart recommendations, rendering, and filtering.
"""

import logging
from typing import Dict, List, Optional, Any
from datetime import datetime
import uuid
from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field

from app.services.visualization_engine import (
    visualization_engine, ColumnInfo, DataType, ChartType, 
    ChartSuggestion, VisualizationSuggestion
)

logger = logging.getLogger(__name__)

router = APIRouter()

# In-memory storage for visualization configurations and rendered charts
_visualization_storage: Dict[str, Dict[str, Any]] = {}
_chart_cache: Dict[str, Dict[str, Any]] = {}


# Request/Response Models
class ColumnInfoRequest(BaseModel):
    """Request model for column information."""
    name: str = Field(..., description="Column name")
    data_type: str = Field(..., description="Data type: numeric, categorical, date_time, text, boolean")
    cardinality: int = Field(..., description="Number of unique values")
    null_percentage: float = Field(..., description="Percentage of null values (0.0-1.0)")
    sample_values: List[Any] = Field(..., description="Sample values from the column")
    is_measure: bool = Field(default=False, description="Whether this column is a measure")
    is_dimension: bool = Field(default=False, description="Whether this column is a dimension")


class VisualizationSuggestionRequest(BaseModel):
    """Request model for visualization suggestions."""
    data_columns: List[ColumnInfoRequest] = Field(..., description="Information about data columns")
    kpi_context: Optional[Dict[str, Any]] = Field(None, description="Optional KPI context for targeted suggestions")
    business_context: Optional[str] = Field(None, description="Optional business context for domain-specific suggestions")


class ChartRenderRequest(BaseModel):
    """Request model for chart rendering."""
    chart_type: str = Field(..., description="Type of chart to render")
    data_source: Dict[str, Any] = Field(..., description="Data source configuration")
    configuration: Dict[str, Any] = Field(..., description="Chart configuration parameters")
    filters: Optional[Dict[str, Any]] = Field(None, description="Optional filters to apply")
    title: Optional[str] = Field(None, description="Optional chart title")


class FilterRequest(BaseModel):
    """Request model for applying filters to visualizations."""
    visualization_id: str = Field(..., description="ID of the visualization to filter")
    filters: Dict[str, Any] = Field(..., description="Filters to apply")
    aggregation_level: Optional[str] = Field(None, description="Optional aggregation level")


# Response Models
class ChartSuggestionResponse(BaseModel):
    """Response model for individual chart suggestions."""
    chart_type: str
    confidence_score: float
    reasoning: str
    configuration: Dict[str, Any]
    x_axis: Optional[str] = None
    y_axis: Optional[str] = None
    color_by: Optional[str] = None
    size_by: Optional[str] = None
    filters: List[str] = []
    aggregation: Optional[str] = None


class VisualizationSuggestionResponse(BaseModel):
    """Response model for visualization suggestions."""
    primary_suggestion: ChartSuggestionResponse
    alternative_suggestions: List[ChartSuggestionResponse]
    data_insights: List[str]
    configuration_notes: List[str]
    overall_confidence: float
    llm_available: bool
    suggestion_count: int


class ChartRenderResponse(BaseModel):
    """Response model for chart rendering."""
    visualization_id: str
    chart_configuration: Dict[str, Any]
    render_status: str
    data_summary: Dict[str, Any]
    performance_metrics: Dict[str, Any]
    created_at: str


class FilterResponse(BaseModel):
    """Response model for filter operations."""
    visualization_id: str
    applied_filters: Dict[str, Any]
    updated_configuration: Dict[str, Any]
    data_summary: Dict[str, Any]
    filter_status: str


# Endpoints
@router.post("/suggest", response_model=VisualizationSuggestionResponse)
async def suggest_visualizations(
    request: VisualizationSuggestionRequest
):
    """
    Generate chart type recommendations based on data characteristics.
    
    This endpoint analyzes data columns and provides intelligent visualization
    suggestions using LLM-powered analysis with rule-based fallbacks.
    Implements requirement 5.1.
    """
    try:
        logger.info("Generating visualization suggestions")
        
        # Validate input data
        if not request.data_columns:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="At least one data column is required for visualization suggestions"
            )
        
        # Convert request data to ColumnInfo objects
        data_columns = []
        for col_data in request.data_columns:
            try:
                data_type = DataType(col_data.data_type.lower())
            except ValueError:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Invalid data type '{col_data.data_type}' for column '{col_data.name}'. "
                           f"Must be one of: {[dt.value for dt in DataType]}"
                )
            
            # Validate cardinality and null percentage
            if col_data.cardinality < 0:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Cardinality must be non-negative for column '{col_data.name}'"
                )
            
            if not 0.0 <= col_data.null_percentage <= 1.0:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Null percentage must be between 0.0 and 1.0 for column '{col_data.name}'"
                )
            
            column_info = ColumnInfo(
                name=col_data.name,
                data_type=data_type,
                cardinality=col_data.cardinality,
                null_percentage=col_data.null_percentage,
                sample_values=col_data.sample_values,
                is_measure=col_data.is_measure,
                is_dimension=col_data.is_dimension
            )
            data_columns.append(column_info)
        
        # Generate visualization suggestions
        suggestions = await visualization_engine.suggest_visualizations(
            data_columns=data_columns,
            kpi_context=request.kpi_context,
            business_context=request.business_context
        )
        
        if not suggestions:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to generate visualization suggestions"
            )
        
        # Convert suggestions to response format
        def convert_chart_suggestion(chart_sugg: ChartSuggestion) -> ChartSuggestionResponse:
            return ChartSuggestionResponse(
                chart_type=chart_sugg.chart_type.value,
                confidence_score=chart_sugg.confidence_score,
                reasoning=chart_sugg.reasoning,
                configuration=chart_sugg.configuration,
                x_axis=chart_sugg.x_axis,
                y_axis=chart_sugg.y_axis,
                color_by=chart_sugg.color_by,
                size_by=chart_sugg.size_by,
                filters=chart_sugg.filters or [],
                aggregation=chart_sugg.aggregation
            )
        
        primary_suggestion = convert_chart_suggestion(suggestions.primary_suggestion)
        alternative_suggestions = [
            convert_chart_suggestion(alt_sugg) 
            for alt_sugg in suggestions.alternative_suggestions
        ]
        
        total_suggestions = 1 + len(alternative_suggestions)
        
        return VisualizationSuggestionResponse(
            primary_suggestion=primary_suggestion,
            alternative_suggestions=alternative_suggestions,
            data_insights=suggestions.data_insights,
            configuration_notes=suggestions.configuration_notes,
            overall_confidence=suggestions.overall_confidence,
            llm_available=suggestions.llm_available,
            suggestion_count=total_suggestions
        )
        
    except HTTPException:
        # Re-raise HTTP exceptions
        raise
    except Exception as e:
        logger.error(f"Error generating visualization suggestions: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate visualization suggestions: {str(e)}"
        )


@router.post("/render", response_model=ChartRenderResponse)
async def render_chart(
    request: ChartRenderRequest
):
    """
    Render chart with specified configuration and data.
    
    This endpoint creates a chart configuration for frontend rendering
    based on the specified chart type and data source.
    Implements requirement 5.1.
    """
    try:
        logger.info(f"Rendering chart: {request.chart_type}")
        
        # Validate chart type
        try:
            chart_type = ChartType(request.chart_type.lower())
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid chart type '{request.chart_type}'. "
                       f"Must be one of: {[ct.value for ct in ChartType]}"
            )
        
        # Validate required configuration based on chart type
        config = request.configuration
        if chart_type in [ChartType.BAR_CHART, ChartType.LINE_CHART]:
            if not config.get("x_axis") or not config.get("y_axis"):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"{chart_type.value} requires both x_axis and y_axis in configuration"
                )
        
        elif chart_type == ChartType.SCATTER_PLOT:
            if not config.get("x_axis") or not config.get("y_axis"):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Scatter plot requires both x_axis and y_axis in configuration"
                )
        
        elif chart_type == ChartType.PIE_CHART:
            if not config.get("category_field") or not config.get("value_field"):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Pie chart requires both category_field and value_field in configuration"
                )
        
        # Record rendering start time
        start_time = datetime.now()
        
        # Create chart suggestion object for configuration generation
        chart_suggestion = ChartSuggestion(
            chart_type=chart_type,
            confidence_score=1.0,  # User-specified, so full confidence
            reasoning="User-specified chart configuration",
            configuration=config,
            x_axis=config.get("x_axis"),
            y_axis=config.get("y_axis"),
            color_by=config.get("color_by"),
            size_by=config.get("size_by"),
            filters=config.get("filters", []),
            aggregation=config.get("aggregation")
        )
        
        # Generate detailed chart configuration
        chart_configuration = visualization_engine.create_chart_configuration(
            chart_suggestion=chart_suggestion,
            data_sample=request.data_source.get("sample_data")
        )
        
        # Add user-specified title if provided
        if request.title:
            chart_configuration["title"] = request.title
        
        # Apply filters if specified
        if request.filters:
            chart_configuration["applied_filters"] = request.filters
            # Add filter configuration to chart config
            if "filters" not in chart_configuration:
                chart_configuration["filters"] = []
            
            for filter_field, filter_value in request.filters.items():
                chart_configuration["filters"].append({
                    "field": filter_field,
                    "value": filter_value,
                    "type": "equals"  # Default filter type
                })
        
        # Calculate performance metrics
        end_time = datetime.now()
        render_time_ms = (end_time - start_time).total_seconds() * 1000
        
        # Generate unique visualization ID
        visualization_id = str(uuid.uuid4())
        
        # Create data summary
        data_summary = {
            "data_source_type": request.data_source.get("type", "unknown"),
            "estimated_rows": request.data_source.get("row_count", 0),
            "columns_used": _extract_columns_from_config(chart_configuration),
            "has_filters": bool(request.filters),
            "aggregation_applied": bool(config.get("aggregation"))
        }
        
        # Performance metrics
        performance_metrics = {
            "render_time_ms": render_time_ms,
            "configuration_complexity": _calculate_config_complexity(chart_configuration),
            "estimated_performance": _estimate_chart_performance(chart_type, data_summary)
        }
        
        # Store visualization configuration
        _visualization_storage[visualization_id] = {
            "chart_type": chart_type.value,
            "configuration": chart_configuration,
            "data_source": request.data_source,
            "filters": request.filters or {},
            "created_at": datetime.now().isoformat(),
            "data_summary": data_summary,
            "performance_metrics": performance_metrics
        }
        
        return ChartRenderResponse(
            visualization_id=visualization_id,
            chart_configuration=chart_configuration,
            render_status="success",
            data_summary=data_summary,
            performance_metrics=performance_metrics,
            created_at=datetime.now().isoformat()
        )
        
    except HTTPException:
        # Re-raise HTTP exceptions
        raise
    except Exception as e:
        logger.error(f"Error rendering chart: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to render chart: {str(e)}"
        )


@router.post("/filter", response_model=FilterResponse)
async def apply_filters(
    request: FilterRequest
):
    """
    Apply filters to existing visualization.
    
    This endpoint updates an existing visualization with new filters
    and returns the updated configuration.
    Implements requirements 5.2, 5.3.
    """
    try:
        logger.info(f"Applying filters to visualization: {request.visualization_id}")
        
        # Validate visualization ID format
        if not request.visualization_id or not request.visualization_id.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Visualization ID cannot be empty"
            )
        
        # Validate UUID format
        try:
            uuid.UUID(request.visualization_id)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid visualization ID format. Must be a valid UUID."
            )
        
        # Check if visualization exists
        if request.visualization_id not in _visualization_storage:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Visualization with ID '{request.visualization_id}' not found"
            )
        
        stored_viz = _visualization_storage[request.visualization_id]
        
        # Validate filters against available columns
        available_columns = _extract_columns_from_config(stored_viz["configuration"])
        invalid_filters = []
        for filter_field in request.filters.keys():
            if filter_field not in available_columns:
                invalid_filters.append(filter_field)
        
        if invalid_filters:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid filter fields: {invalid_filters}. "
                       f"Available columns: {available_columns}"
            )
        
        # Update configuration with new filters
        updated_config = stored_viz["configuration"].copy()
        
        # Merge existing filters with new filters
        existing_filters = stored_viz.get("filters", {})
        merged_filters = {**existing_filters, **request.filters}
        
        # Update filter configuration in chart config
        if "applied_filters" not in updated_config:
            updated_config["applied_filters"] = {}
        updated_config["applied_filters"].update(request.filters)
        
        # Add filter UI configuration
        if "filters" not in updated_config:
            updated_config["filters"] = []
        
        # Update or add filter configurations
        existing_filter_fields = {f["field"] for f in updated_config["filters"]}
        for filter_field, filter_value in request.filters.items():
            if filter_field not in existing_filter_fields:
                updated_config["filters"].append({
                    "field": filter_field,
                    "value": filter_value,
                    "type": "equals"  # Default filter type
                })
            else:
                # Update existing filter
                for filter_config in updated_config["filters"]:
                    if filter_config["field"] == filter_field:
                        filter_config["value"] = filter_value
                        break
        
        # Apply aggregation level if specified
        if request.aggregation_level:
            if "y_axis" in updated_config and isinstance(updated_config["y_axis"], dict):
                updated_config["y_axis"]["aggregation"] = request.aggregation_level
            elif "aggregation" in updated_config:
                updated_config["aggregation"] = request.aggregation_level
        
        # Update data summary
        updated_data_summary = stored_viz["data_summary"].copy()
        updated_data_summary.update({
            "has_filters": True,
            "filter_count": len(merged_filters),
            "last_filtered": datetime.now().isoformat()
        })
        
        # Update stored visualization
        _visualization_storage[request.visualization_id].update({
            "configuration": updated_config,
            "filters": merged_filters,
            "data_summary": updated_data_summary,
            "updated_at": datetime.now().isoformat()
        })
        
        return FilterResponse(
            visualization_id=request.visualization_id,
            applied_filters=merged_filters,
            updated_configuration=updated_config,
            data_summary=updated_data_summary,
            filter_status="success"
        )
        
    except HTTPException:
        # Re-raise HTTP exceptions
        raise
    except Exception as e:
        logger.error(f"Error applying filters: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to apply filters: {str(e)}"
        )


@router.get("/{visualization_id}")
async def get_visualization(visualization_id: str):
    """
    Get visualization configuration and metadata.
    
    This endpoint returns the complete configuration and metadata
    for a specific visualization.
    """
    try:
        logger.info(f"Retrieving visualization: {visualization_id}")
        
        # Validate visualization ID format
        if not visualization_id or not visualization_id.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Visualization ID cannot be empty"
            )
        
        # Validate UUID format
        try:
            uuid.UUID(visualization_id)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid visualization ID format. Must be a valid UUID."
            )
        
        # Check if visualization exists
        if visualization_id not in _visualization_storage:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Visualization with ID '{visualization_id}' not found"
            )
        
        return _visualization_storage[visualization_id]
        
    except HTTPException:
        # Re-raise HTTP exceptions
        raise
    except Exception as e:
        logger.error(f"Error retrieving visualization: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve visualization: {str(e)}"
        )


@router.delete("/{visualization_id}")
async def delete_visualization(visualization_id: str):
    """
    Delete visualization and clear cached data.
    
    This endpoint removes a visualization and cleans up associated resources.
    """
    try:
        logger.info(f"Deleting visualization: {visualization_id}")
        
        # Validate visualization ID format
        if not visualization_id or not visualization_id.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Visualization ID cannot be empty"
            )
        
        # Validate UUID format
        try:
            uuid.UUID(visualization_id)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid visualization ID format. Must be a valid UUID."
            )
        
        # Check if visualization exists
        if visualization_id not in _visualization_storage:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Visualization with ID '{visualization_id}' not found"
            )
        
        # Remove from storage
        del _visualization_storage[visualization_id]
        
        # Remove from cache if present
        if visualization_id in _chart_cache:
            del _chart_cache[visualization_id]
        
        return {
            "message": f"Visualization '{visualization_id}' deleted successfully",
            "deleted_at": datetime.now().isoformat()
        }
        
    except HTTPException:
        # Re-raise HTTP exceptions
        raise
    except Exception as e:
        logger.error(f"Error deleting visualization: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete visualization: {str(e)}"
        )


# Helper Functions
def _extract_columns_from_config(chart_config: Dict[str, Any]) -> List[str]:
    """Extract column names from chart configuration."""
    columns = set()
    
    # Extract from axes
    if "x_axis" in chart_config:
        if isinstance(chart_config["x_axis"], dict):
            columns.add(chart_config["x_axis"].get("field"))
        else:
            columns.add(chart_config["x_axis"])
    
    if "y_axis" in chart_config:
        if isinstance(chart_config["y_axis"], dict):
            columns.add(chart_config["y_axis"].get("field"))
        else:
            columns.add(chart_config["y_axis"])
    
    # Extract from color/size encodings
    if "color" in chart_config and isinstance(chart_config["color"], dict):
        columns.add(chart_config["color"].get("field"))
    
    if "size" in chart_config and isinstance(chart_config["size"], dict):
        columns.add(chart_config["size"].get("field"))
    
    # Extract from pie chart fields
    columns.add(chart_config.get("category_field"))
    columns.add(chart_config.get("value_field"))
    
    # Extract from table columns
    if "columns" in chart_config:
        columns.update(chart_config["columns"])
    
    # Remove None values
    return [col for col in columns if col is not None]


def _calculate_config_complexity(chart_config: Dict[str, Any]) -> str:
    """Calculate configuration complexity for performance estimation."""
    complexity_score = 0
    
    # Base complexity
    complexity_score += 1
    
    # Add complexity for each encoding
    if chart_config.get("x_axis"):
        complexity_score += 1
    if chart_config.get("y_axis"):
        complexity_score += 1
    if chart_config.get("color"):
        complexity_score += 1
    if chart_config.get("size"):
        complexity_score += 1
    
    # Add complexity for filters
    if chart_config.get("filters"):
        complexity_score += len(chart_config["filters"])
    
    # Add complexity for aggregation
    if chart_config.get("aggregation") or (
        isinstance(chart_config.get("y_axis"), dict) and 
        chart_config["y_axis"].get("aggregation")
    ):
        complexity_score += 1
    
    if complexity_score <= 3:
        return "low"
    elif complexity_score <= 6:
        return "medium"
    else:
        return "high"


def _estimate_chart_performance(chart_type: ChartType, data_summary: Dict[str, Any]) -> str:
    """Estimate chart rendering performance."""
    row_count = data_summary.get("estimated_rows", 0)
    
    # Performance estimates based on chart type and data size
    if chart_type == ChartType.TABLE:
        if row_count > 10000:
            return "slow"
        elif row_count > 1000:
            return "medium"
        else:
            return "fast"
    
    elif chart_type in [ChartType.SCATTER_PLOT, ChartType.HEATMAP]:
        if row_count > 5000:
            return "slow"
        elif row_count > 1000:
            return "medium"
        else:
            return "fast"
    
    else:  # Bar, line, pie charts
        if row_count > 50000:
            return "slow"
        elif row_count > 10000:
            return "medium"
        else:
            return "fast"