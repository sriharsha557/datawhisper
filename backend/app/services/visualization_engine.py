"""
Visualization engine for chart type recommendations and rendering.
"""

import logging
from typing import Dict, Any, Optional, List
from dataclasses import dataclass
from enum import Enum
import json

from .groq_service import groq_service, LLMResponse

logger = logging.getLogger(__name__)


class ChartType(Enum):
    """Supported chart types for visualization."""
    TABLE = "table"
    BAR_CHART = "bar_chart"
    LINE_CHART = "line_chart"
    PIE_CHART = "pie_chart"
    SCATTER_PLOT = "scatter_plot"
    HISTOGRAM = "histogram"
    HEATMAP = "heatmap"
    AREA_CHART = "area_chart"


class DataType(Enum):
    """Data types for visualization analysis."""
    NUMERIC = "numeric"
    CATEGORICAL = "categorical"
    DATE_TIME = "date_time"
    TEXT = "text"
    BOOLEAN = "boolean"


@dataclass
class ColumnInfo:
    """Information about a data column for visualization."""
    name: str
    data_type: DataType
    cardinality: int
    null_percentage: float
    sample_values: List[Any]
    is_measure: bool = False
    is_dimension: bool = False


@dataclass
class ChartSuggestion:
    """Suggestion for chart visualization."""
    chart_type: ChartType
    confidence_score: float
    reasoning: str
    configuration: Dict[str, Any]
    x_axis: Optional[str] = None
    y_axis: Optional[str] = None
    color_by: Optional[str] = None
    size_by: Optional[str] = None
    filters: List[str] = None
    aggregation: Optional[str] = None


@dataclass
class VisualizationSuggestion:
    """Complete visualization suggestion with multiple chart options."""
    primary_suggestion: ChartSuggestion
    alternative_suggestions: List[ChartSuggestion]
    data_insights: List[str]
    configuration_notes: List[str]
    overall_confidence: float
    llm_available: bool


class VisualizationEngine:
    """Engine for generating visualization suggestions and configurations."""
    
    def __init__(self):
        """Initialize visualization engine."""
        self.groq_service = groq_service
    
    async def suggest_visualizations(
        self, 
        data_columns: List[ColumnInfo], 
        kpi_context: Optional[Dict[str, Any]] = None,
        business_context: Optional[str] = None
    ) -> VisualizationSuggestion:
        """
        Suggest appropriate visualizations based on data characteristics.
        
        Args:
            data_columns: Information about available data columns
            kpi_context: Optional KPI context for targeted suggestions
            business_context: Optional business context for domain-specific suggestions
            
        Returns:
            VisualizationSuggestion with primary and alternative chart recommendations
        """
        try:
            logger.info("Generating visualization suggestions")
            
            # Analyze data characteristics
            data_analysis = self._analyze_data_characteristics(data_columns)
            
            # Get LLM-powered suggestions if available
            llm_suggestions = None
            if self.groq_service.is_available():
                try:
                    llm_suggestions = await self._get_llm_suggestions(
                        data_columns, data_analysis, kpi_context, business_context
                    )
                except Exception as e:
                    logger.warning(f"LLM suggestions failed, using rule-based fallback: {str(e)}")
            
            # Generate rule-based suggestions as primary or fallback
            rule_based_suggestions = self._generate_rule_based_suggestions(
                data_columns, data_analysis, kpi_context
            )
            
            # Combine LLM and rule-based suggestions
            if llm_suggestions and llm_suggestions.suggestions:
                primary_suggestion = self._parse_llm_chart_suggestion(
                    llm_suggestions.suggestions[0], data_columns
                )
                alternative_suggestions = [
                    self._parse_llm_chart_suggestion(sugg, data_columns) 
                    for sugg in llm_suggestions.suggestions[1:3]  # Take up to 2 alternatives
                ]
                # Add rule-based as additional alternatives
                alternative_suggestions.extend(rule_based_suggestions[:2])
                
                data_insights = self._extract_data_insights(llm_suggestions, data_analysis)
                configuration_notes = self._extract_configuration_notes(llm_suggestions)
                overall_confidence = llm_suggestions.confidence_score
                llm_available = True
            else:
                # Use rule-based suggestions as primary
                primary_suggestion = rule_based_suggestions[0] if rule_based_suggestions else self._get_default_suggestion(data_columns)
                alternative_suggestions = rule_based_suggestions[1:4] if len(rule_based_suggestions) > 1 else []
                
                data_insights = self._generate_rule_based_insights(data_analysis)
                configuration_notes = self._generate_rule_based_notes(data_analysis)
                overall_confidence = 0.7  # Moderate confidence for rule-based
                llm_available = False
            
            return VisualizationSuggestion(
                primary_suggestion=primary_suggestion,
                alternative_suggestions=alternative_suggestions,
                data_insights=data_insights,
                configuration_notes=configuration_notes,
                overall_confidence=overall_confidence,
                llm_available=llm_available
            )
            
        except Exception as e:
            logger.error(f"Error generating visualization suggestions: {str(e)}")
            # Return minimal fallback suggestion
            return self._create_fallback_suggestion(data_columns, str(e))
    
    def _analyze_data_characteristics(self, data_columns: List[ColumnInfo]) -> Dict[str, Any]:
        """Analyze data characteristics for visualization recommendations."""
        numeric_columns = [col for col in data_columns if col.data_type == DataType.NUMERIC]
        categorical_columns = [col for col in data_columns if col.data_type == DataType.CATEGORICAL]
        date_columns = [col for col in data_columns if col.data_type == DataType.DATE_TIME]
        
        measures = [col for col in data_columns if col.is_measure]
        dimensions = [col for col in data_columns if col.is_dimension]
        
        return {
            "total_columns": len(data_columns),
            "numeric_count": len(numeric_columns),
            "categorical_count": len(categorical_columns),
            "date_count": len(date_columns),
            "measure_count": len(measures),
            "dimension_count": len(dimensions),
            "high_cardinality_columns": [col.name for col in data_columns if col.cardinality > 100],
            "low_cardinality_columns": [col.name for col in data_columns if col.cardinality <= 10],
            "has_time_series": len(date_columns) > 0,
            "has_measures": len(measures) > 0,
            "has_dimensions": len(dimensions) > 0,
            "column_details": {
                "numeric": [{"name": col.name, "cardinality": col.cardinality} for col in numeric_columns],
                "categorical": [{"name": col.name, "cardinality": col.cardinality} for col in categorical_columns],
                "dates": [{"name": col.name, "cardinality": col.cardinality} for col in date_columns],
                "measures": [{"name": col.name, "cardinality": col.cardinality} for col in measures],
                "dimensions": [{"name": col.name, "cardinality": col.cardinality} for col in dimensions]
            }
        }
    
    async def _get_llm_suggestions(
        self, 
        data_columns: List[ColumnInfo], 
        data_analysis: Dict[str, Any],
        kpi_context: Optional[Dict[str, Any]] = None,
        business_context: Optional[str] = None
    ) -> LLMResponse:
        """Get visualization suggestions from LLM."""
        
        # Prepare column information for LLM
        columns_info = []
        for col in data_columns:
            columns_info.append({
                "name": col.name,
                "data_type": col.data_type.value,
                "cardinality": col.cardinality,
                "null_percentage": col.null_percentage,
                "sample_values": col.sample_values[:5],  # First 5 sample values
                "is_measure": col.is_measure,
                "is_dimension": col.is_dimension
            })
        
        prompt = f"""
You are an expert data visualization specialist recommending optimal chart types for analytics dashboards.

Data Columns:
{json.dumps(columns_info, indent=2)}

Data Analysis:
{json.dumps(data_analysis, indent=2)}

KPI Context:
{json.dumps(kpi_context, indent=2) if kpi_context else "No specific KPI context provided"}

Business Context:
{business_context or "General business analytics"}

Task: Recommend the best visualization approaches for this data.

Consider:
- Data types and their visualization suitability
- Cardinality levels and their impact on chart readability
- Measure vs dimension relationships
- Time series potential
- Business context and typical use cases
- Interactive filtering possibilities
- Chart performance with data volume

For each recommendation, provide:
1. Chart type (table, bar_chart, line_chart, pie_chart, scatter_plot, histogram, heatmap, area_chart)
2. Confidence score (0.0-1.0)
3. Clear reasoning for the recommendation
4. Specific configuration (axes, grouping, aggregation)
5. Suggested interactions (filters, drill-downs)

Prioritize:
- Clarity and readability
- Business value and insights
- Performance with expected data volumes
- User interaction possibilities

Respond in JSON format:
{{
    "visualization_suggestions": [
        {{
            "chart_type": "bar_chart|line_chart|pie_chart|table|scatter_plot|histogram|heatmap|area_chart",
            "confidence_score": 0.0-1.0,
            "reasoning": "string",
            "configuration": {{
                "x_axis": "column_name",
                "y_axis": "column_name",
                "color_by": "column_name",
                "size_by": "column_name",
                "aggregation": "sum|count|avg|min|max",
                "filters": ["column1", "column2"],
                "sort_by": "column_name",
                "limit": 100
            }},
            "interaction_suggestions": ["string"],
            "performance_notes": ["string"]
        }}
    ],
    "data_insights": [
        "Key insights about the data that influence visualization choices"
    ],
    "configuration_recommendations": [
        "Specific configuration advice for optimal visualization"
    ],
    "overall_confidence": 0.0-1.0
}}
"""
        
        response = await self.groq_service._make_api_call(prompt)
        return self.groq_service._parse_llm_response(response, self.groq_service.prompt_templates.keys().__iter__().__next__())
    
    def _generate_rule_based_suggestions(
        self, 
        data_columns: List[ColumnInfo], 
        data_analysis: Dict[str, Any],
        kpi_context: Optional[Dict[str, Any]] = None
    ) -> List[ChartSuggestion]:
        """Generate visualization suggestions using rule-based logic."""
        suggestions = []
        
        numeric_cols = [col for col in data_columns if col.data_type == DataType.NUMERIC]
        categorical_cols = [col for col in data_columns if col.data_type == DataType.CATEGORICAL]
        date_cols = [col for col in data_columns if col.data_type == DataType.DATE_TIME]
        measures = [col for col in data_columns if col.is_measure]
        dimensions = [col for col in data_columns if col.is_dimension]
        
        # Rule 1: Time series data -> Line chart
        if date_cols and measures:
            suggestions.append(ChartSuggestion(
                chart_type=ChartType.LINE_CHART,
                confidence_score=0.9,
                reasoning="Time series data with measures is ideal for line charts to show trends over time",
                configuration={
                    "x_axis": date_cols[0].name,
                    "y_axis": measures[0].name,
                    "aggregation": "sum" if measures[0].name.lower() in ["amount", "total", "sum"] else "avg"
                },
                x_axis=date_cols[0].name,
                y_axis=measures[0].name,
                aggregation="sum" if measures[0].name.lower() in ["amount", "total", "sum"] else "avg"
            ))
        
        # Rule 2: Single categorical dimension with measures -> Bar chart
        if categorical_cols and measures:
            low_cardinality_cats = [col for col in categorical_cols if col.cardinality <= 20]
            if low_cardinality_cats:
                suggestions.append(ChartSuggestion(
                    chart_type=ChartType.BAR_CHART,
                    confidence_score=0.85,
                    reasoning="Categorical data with low cardinality and measures works well with bar charts",
                    configuration={
                        "x_axis": low_cardinality_cats[0].name,
                        "y_axis": measures[0].name,
                        "aggregation": "sum"
                    },
                    x_axis=low_cardinality_cats[0].name,
                    y_axis=measures[0].name,
                    aggregation="sum"
                ))
        
        # Rule 3: High cardinality or multiple dimensions -> Table
        if data_analysis["total_columns"] > 5 or any(col.cardinality > 50 for col in categorical_cols):
            suggestions.append(ChartSuggestion(
                chart_type=ChartType.TABLE,
                confidence_score=0.8,
                reasoning="High cardinality or many columns are best displayed in tabular format",
                configuration={
                    "columns": [col.name for col in data_columns[:10]],  # Limit to first 10 columns
                    "sortable": True,
                    "filterable": True
                }
            ))
        
        # Rule 4: Two numeric measures -> Scatter plot
        if len(measures) >= 2:
            suggestions.append(ChartSuggestion(
                chart_type=ChartType.SCATTER_PLOT,
                confidence_score=0.75,
                reasoning="Two or more numeric measures can reveal correlations in scatter plots",
                configuration={
                    "x_axis": measures[0].name,
                    "y_axis": measures[1].name,
                    "color_by": dimensions[0].name if dimensions else None
                },
                x_axis=measures[0].name,
                y_axis=measures[1].name,
                color_by=dimensions[0].name if dimensions else None
            ))
        
        # Rule 5: Single numeric column -> Histogram
        if len(numeric_cols) == 1:
            suggestions.append(ChartSuggestion(
                chart_type=ChartType.HISTOGRAM,
                confidence_score=0.7,
                reasoning="Single numeric column distribution is well-suited for histograms",
                configuration={
                    "x_axis": numeric_cols[0].name,
                    "bins": 20
                },
                x_axis=numeric_cols[0].name
            ))
        
        # Rule 6: Categorical with very low cardinality -> Pie chart
        very_low_cardinality = [col for col in categorical_cols if col.cardinality <= 6]
        if very_low_cardinality and measures:
            suggestions.append(ChartSuggestion(
                chart_type=ChartType.PIE_CHART,
                confidence_score=0.65,
                reasoning="Very low cardinality categorical data with measures works for pie charts",
                configuration={
                    "category": very_low_cardinality[0].name,
                    "value": measures[0].name,
                    "aggregation": "sum"
                },
                color_by=very_low_cardinality[0].name
            ))
        
        # Sort by confidence score
        suggestions.sort(key=lambda x: x.confidence_score, reverse=True)
        
        return suggestions
    
    def _parse_llm_chart_suggestion(self, llm_suggestion: Dict[str, Any], data_columns: List[ColumnInfo]) -> ChartSuggestion:
        """Parse LLM suggestion into ChartSuggestion object."""
        try:
            chart_type_str = llm_suggestion.get("chart_type", "table")
            chart_type = ChartType(chart_type_str)
        except ValueError:
            chart_type = ChartType.TABLE
        
        config = llm_suggestion.get("configuration", {})
        
        return ChartSuggestion(
            chart_type=chart_type,
            confidence_score=llm_suggestion.get("confidence_score", 0.5),
            reasoning=llm_suggestion.get("reasoning", "LLM-generated suggestion"),
            configuration=config,
            x_axis=config.get("x_axis"),
            y_axis=config.get("y_axis"),
            color_by=config.get("color_by"),
            size_by=config.get("size_by"),
            filters=config.get("filters", []),
            aggregation=config.get("aggregation")
        )
    
    def _extract_data_insights(self, llm_response: LLMResponse, data_analysis: Dict[str, Any]) -> List[str]:
        """Extract data insights from LLM response."""
        try:
            content = json.loads(llm_response.content)
            return content.get("data_insights", [])
        except (json.JSONDecodeError, KeyError):
            return [
                f"Dataset contains {data_analysis['total_columns']} columns",
                f"Found {data_analysis['measure_count']} measures and {data_analysis['dimension_count']} dimensions",
                "Time series analysis available" if data_analysis['has_time_series'] else "No time series data detected"
            ]
    
    def _extract_configuration_notes(self, llm_response: LLMResponse) -> List[str]:
        """Extract configuration notes from LLM response."""
        try:
            content = json.loads(llm_response.content)
            return content.get("configuration_recommendations", [])
        except (json.JSONDecodeError, KeyError):
            return [
                "Consider filtering high-cardinality dimensions for better performance",
                "Use aggregation for large datasets to improve chart readability",
                "Enable interactive features for better user experience"
            ]
    
    def _generate_rule_based_insights(self, data_analysis: Dict[str, Any]) -> List[str]:
        """Generate data insights using rule-based logic."""
        insights = []
        
        if data_analysis['has_time_series']:
            insights.append("Time series data detected - trend analysis possible")
        
        if data_analysis['measure_count'] > 1:
            insights.append(f"Multiple measures ({data_analysis['measure_count']}) available for comparison")
        
        if data_analysis['high_cardinality_columns']:
            insights.append(f"High cardinality columns detected: {', '.join(data_analysis['high_cardinality_columns'][:3])}")
        
        if data_analysis['dimension_count'] > 2:
            insights.append("Multiple dimensions available for drill-down analysis")
        
        return insights
    
    def _generate_rule_based_notes(self, data_analysis: Dict[str, Any]) -> List[str]:
        """Generate configuration notes using rule-based logic."""
        notes = []
        
        if data_analysis['high_cardinality_columns']:
            notes.append("Filter or limit high-cardinality columns to improve performance")
        
        if data_analysis['total_columns'] > 10:
            notes.append("Consider selecting subset of columns for focused analysis")
        
        if data_analysis['has_measures'] and data_analysis['has_dimensions']:
            notes.append("Enable drill-down capabilities for dimensional analysis")
        
        return notes
    
    def _get_default_suggestion(self, data_columns: List[ColumnInfo]) -> ChartSuggestion:
        """Get default table suggestion when no other suggestions are available."""
        return ChartSuggestion(
            chart_type=ChartType.TABLE,
            confidence_score=0.5,
            reasoning="Default table view for data exploration",
            configuration={
                "columns": [col.name for col in data_columns[:10]],
                "sortable": True,
                "filterable": True
            }
        )
    
    def _create_fallback_suggestion(self, data_columns: List[ColumnInfo], error_message: str) -> VisualizationSuggestion:
        """Create fallback suggestion when all else fails."""
        fallback_suggestion = ChartSuggestion(
            chart_type=ChartType.TABLE,
            confidence_score=0.3,
            reasoning=f"Fallback suggestion due to error: {error_message}",
            configuration={
                "columns": [col.name for col in data_columns[:5]],
                "sortable": True
            }
        )
        
        return VisualizationSuggestion(
            primary_suggestion=fallback_suggestion,
            alternative_suggestions=[],
            data_insights=[f"Error occurred: {error_message}"],
            configuration_notes=["Using basic table view as fallback"],
            overall_confidence=0.3,
            llm_available=False
        )
    
    def create_chart_configuration(
        self, 
        chart_suggestion: ChartSuggestion, 
        data_sample: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Create detailed chart configuration for frontend rendering."""
        base_config = {
            "chart_type": chart_suggestion.chart_type.value,
            "title": self._generate_chart_title(chart_suggestion),
            "confidence_score": chart_suggestion.confidence_score,
            "reasoning": chart_suggestion.reasoning
        }
        
        # Add chart-specific configuration
        if chart_suggestion.chart_type == ChartType.BAR_CHART:
            base_config.update({
                "x_axis": {
                    "field": chart_suggestion.x_axis,
                    "title": chart_suggestion.x_axis,
                    "type": "categorical"
                },
                "y_axis": {
                    "field": chart_suggestion.y_axis,
                    "title": chart_suggestion.y_axis,
                    "type": "numeric",
                    "aggregation": chart_suggestion.aggregation or "sum"
                },
                "orientation": "vertical"
            })
        
        elif chart_suggestion.chart_type == ChartType.LINE_CHART:
            base_config.update({
                "x_axis": {
                    "field": chart_suggestion.x_axis,
                    "title": chart_suggestion.x_axis,
                    "type": "temporal" if chart_suggestion.x_axis else "categorical"
                },
                "y_axis": {
                    "field": chart_suggestion.y_axis,
                    "title": chart_suggestion.y_axis,
                    "type": "numeric",
                    "aggregation": chart_suggestion.aggregation or "sum"
                },
                "interpolation": "linear"
            })
        
        elif chart_suggestion.chart_type == ChartType.SCATTER_PLOT:
            base_config.update({
                "x_axis": {
                    "field": chart_suggestion.x_axis,
                    "title": chart_suggestion.x_axis,
                    "type": "numeric"
                },
                "y_axis": {
                    "field": chart_suggestion.y_axis,
                    "title": chart_suggestion.y_axis,
                    "type": "numeric"
                }
            })
            
            if chart_suggestion.color_by:
                base_config["color"] = {
                    "field": chart_suggestion.color_by,
                    "type": "categorical"
                }
        
        elif chart_suggestion.chart_type == ChartType.PIE_CHART:
            base_config.update({
                "category_field": chart_suggestion.color_by,
                "value_field": chart_suggestion.y_axis,
                "aggregation": chart_suggestion.aggregation or "sum"
            })
        
        elif chart_suggestion.chart_type == ChartType.TABLE:
            base_config.update({
                "columns": chart_suggestion.configuration.get("columns", []),
                "sortable": chart_suggestion.configuration.get("sortable", True),
                "filterable": chart_suggestion.configuration.get("filterable", True),
                "pagination": True,
                "page_size": 50
            })
        
        # Add filtering configuration
        if chart_suggestion.filters:
            base_config["filters"] = [
                {"field": filter_field, "type": "categorical"} 
                for filter_field in chart_suggestion.filters
            ]
        
        return base_config
    
    def _generate_chart_title(self, chart_suggestion: ChartSuggestion) -> str:
        """Generate appropriate title for chart."""
        chart_type_names = {
            ChartType.BAR_CHART: "Bar Chart",
            ChartType.LINE_CHART: "Line Chart", 
            ChartType.PIE_CHART: "Pie Chart",
            ChartType.SCATTER_PLOT: "Scatter Plot",
            ChartType.TABLE: "Data Table",
            ChartType.HISTOGRAM: "Histogram",
            ChartType.HEATMAP: "Heatmap",
            ChartType.AREA_CHART: "Area Chart"
        }
        
        base_title = chart_type_names.get(chart_suggestion.chart_type, "Chart")
        
        if chart_suggestion.y_axis and chart_suggestion.x_axis:
            return f"{chart_suggestion.y_axis} by {chart_suggestion.x_axis}"
        elif chart_suggestion.y_axis:
            return f"{chart_suggestion.y_axis} - {base_title}"
        else:
            return base_title

    async def suggest_visualizations_for_tests(self, kpi_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Wrapper method for backward compatibility with tests.
        Converts input to expected format and returns results in test-expected format.
        """
        try:
            from .data_profiler import ColumnInfo, ColumnType
            
            # Convert KPI data to ColumnInfo objects
            data_columns = []
            basic_kpis = kpi_data.get("basic_kpis", [])
            
            for kpi in basic_kpis:
                # Create a column info for each KPI
                column_info = ColumnInfo(
                    name=kpi.get("kpi_name", "Unknown KPI"),
                    data_type=ColumnType.NUMERIC,  # KPIs are typically numeric
                    sample_values=[100, 200, 300],  # Mock sample values
                    null_percentage=0.0,
                    unique_count=100,
                    cardinality_ratio=0.8
                )
                data_columns.append(column_info)
            
            # Call the actual method
            viz_suggestion = await self.suggest_visualizations(data_columns)
            
            # Convert to expected format
            suggestions = []
            
            # Add primary suggestion
            if viz_suggestion.primary_suggestion:
                suggestions.append({
                    "chart_type": viz_suggestion.primary_suggestion.chart_type.value,
                    "title": viz_suggestion.primary_suggestion.title,
                    "description": viz_suggestion.primary_suggestion.description
                })
            
            # Add alternative suggestions
            for alt_sugg in viz_suggestion.alternative_suggestions[:2]:  # Limit to 2
                suggestions.append({
                    "chart_type": alt_sugg.chart_type.value,
                    "title": alt_sugg.title,
                    "description": alt_sugg.description
                })
            
            return {
                "suggestions": suggestions,
                "fallback_used": not viz_suggestion.llm_available,
                "error_message": "" if viz_suggestion.llm_available else "LLM service unavailable"
            }
            
        except Exception as e:
            logger.error(f"Error in suggest_visualizations_for_tests: {str(e)}")
            return {
                "suggestions": [],
                "fallback_used": True,
                "error_message": str(e)
            }


# Global instance
visualization_engine = VisualizationEngine()