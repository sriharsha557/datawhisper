"""
Modeling Engine for LLM-powered dimensional modeling and fact table detection.

This module provides the ModelingEngine class that handles:
- LLM-powered fact table suggestion using data profiling context
- Intelligent dimension table identification using categorical analysis
- Time dimension detection with LLM reasoning for date fields
- Confidence scoring for LLM suggestions
- Fallback to rule-based logic when LLM is unavailable
"""

import logging
import asyncio
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass
from enum import Enum
from datetime import datetime
import pandas as pd
from pydantic import BaseModel, Field

from .data_profiler import DataProfile, ColumnProfile, ColumnType, CardinalityLevel
from .groq_service import groq_service, LLMResponse

logger = logging.getLogger(__name__)


class TableType(str, Enum):
    """Types of tables in dimensional modeling."""
    FACT = "fact"
    DIMENSION = "dimension"
    BRIDGE = "bridge"
    UNKNOWN = "unknown"


class DimensionType(str, Enum):
    """Types of dimension tables."""
    CUSTOMER = "customer"
    PRODUCT = "product"
    GEOGRAPHY = "geography"
    TIME = "time"
    EMPLOYEE = "employee"
    ORGANIZATION = "organization"
    GENERIC = "generic"


class ConfidenceLevel(str, Enum):
    """Confidence levels for suggestions."""
    HIGH = "high"      # > 0.8
    MEDIUM = "medium"  # 0.5 - 0.8
    LOW = "low"        # < 0.5


class RelationshipType(str, Enum):
    """Types of relationships in star schema."""
    ONE_TO_MANY = "one_to_many"
    MANY_TO_ONE = "many_to_one"
    ONE_TO_ONE = "one_to_one"


@dataclass
class Relationship:
    """Relationship between tables in star schema."""
    from_table: str
    from_column: str
    to_table: str
    to_column: str
    relationship_type: RelationshipType
    confidence_score: float
    reasoning: str


@dataclass
class FactTable:
    """Fact table definition in star schema."""
    name: str
    measures: List[str]
    foreign_keys: List[Dict[str, str]]  # [{"column": "dim_id", "references_table": "dim", "references_column": "id"}]
    grain: List[str]
    source_table: str
    confidence_score: float
    metadata: Dict[str, Any] = None


@dataclass
class DimensionTable:
    """Dimension table definition in star schema."""
    name: str
    primary_key: str
    attributes: List[str]
    dimension_type: DimensionType
    source_table: str
    confidence_score: float
    metadata: Dict[str, Any] = None


@dataclass
class StarSchema:
    """Complete star schema definition."""
    schema_name: str
    fact_tables: List[FactTable]
    dimension_tables: List[DimensionTable]
    relationships: List[Relationship]
    confidence_score: float
    optimization_suggestions: List[str]
    documentation: str
    source_type: str  # "llm" or "rule_based"
    metadata: Dict[str, Any] = None


class TableType(str, Enum):
    """Types of tables in dimensional modeling."""
    FACT = "fact"
    DIMENSION = "dimension"
    BRIDGE = "bridge"
    UNKNOWN = "unknown"


class DimensionType(str, Enum):
    """Types of dimension tables."""
    CUSTOMER = "customer"
    PRODUCT = "product"
    GEOGRAPHY = "geography"
    TIME = "time"
    EMPLOYEE = "employee"
    ORGANIZATION = "organization"
    GENERIC = "generic"


class ConfidenceLevel(str, Enum):
    """Confidence levels for suggestions."""
    HIGH = "high"      # > 0.8
    MEDIUM = "medium"  # 0.5 - 0.8
    LOW = "low"        # < 0.5


@dataclass
class FactTableSuggestion:
    """Suggestion for a fact table."""
    table_name: str
    confidence_score: float
    confidence_level: ConfidenceLevel
    reasoning: str
    measures: List[str]
    potential_grain: List[str]
    business_context: str
    source_type: str  # "llm" or "rule_based"
    metadata: Dict[str, Any] = None


@dataclass
class DimensionSuggestion:
    """Suggestion for a dimension table."""
    dimension_name: str
    confidence_score: float
    confidence_level: ConfidenceLevel
    reasoning: str
    attributes: List[str]
    primary_key: Optional[str]
    dimension_type: DimensionType
    business_context: str
    source_type: str  # "llm" or "rule_based"
    metadata: Dict[str, Any] = None


@dataclass
class TimeDimensionSuggestion:
    """Suggestion for time dimension structure."""
    primary_date_column: str
    confidence_score: float
    confidence_level: ConfidenceLevel
    reasoning: str
    hierarchies: List[Dict[str, Any]]
    additional_attributes: List[Dict[str, str]]
    recommended_granularity: str
    source_type: str  # "llm" or "rule_based"
    metadata: Dict[str, Any] = None


@dataclass
class UserOverride:
    """User override for LLM suggestions."""
    override_type: str  # "fact_table", "dimension", "grain", "relationship"
    original_suggestion: Dict[str, Any]
    user_modification: Dict[str, Any]
    user_reasoning: str
    timestamp: str
    confidence_impact: float  # How this override affects overall confidence


@dataclass
class GrainValidationResult:
    """Result of grain definition validation."""
    is_valid: bool
    confidence_score: float
    validation_errors: List[str]
    validation_warnings: List[str]
    llm_reasoning: str
    suggested_improvements: List[str]


@dataclass
class SchemaRefinementSuggestion:
    """LLM suggestion for schema refinement."""
    refinement_type: str  # "add_dimension", "modify_relationship", "adjust_grain", etc.
    target_element: str  # Name of the element to refine
    suggestion: str
    reasoning: str
    confidence_score: float
    implementation_steps: List[str]


@dataclass
class ModelingSuggestions:
    """Complete set of modeling suggestions."""
    fact_tables: List[FactTableSuggestion]
    dimensions: List[DimensionSuggestion]
    time_dimension: Optional[TimeDimensionSuggestion]
    overall_confidence: float
    llm_available: bool
    analysis_notes: str
    user_overrides: List[UserOverride] = None
    refinement_suggestions: List[SchemaRefinementSuggestion] = None


class ModelingEngine:
    """
    Engine for LLM-powered dimensional modeling with rule-based fallbacks.
    
    Provides intelligent suggestions for fact tables, dimensions, and time dimensions
    using LLM analysis combined with traditional rule-based approaches.
    """
    
    def __init__(self):
        """Initialize the ModelingEngine."""
        self.groq_service = groq_service
        
        # Thresholds for rule-based analysis
        self.fact_table_thresholds = {
            "min_numeric_columns": 2,
            "min_rows_for_fact": 100,
            "max_cardinality_ratio": 0.8,  # High cardinality suggests transactional data
            "min_confidence_numeric_measures": 0.6
        }
        
        self.dimension_thresholds = {
            "max_cardinality_for_dimension": 1000,
            "min_categorical_ratio": 0.3,
            "max_null_percentage": 50.0
        }
    
    def _classify_confidence_level(self, score: float) -> ConfidenceLevel:
        """Classify confidence score into levels."""
        if score > 0.8:
            return ConfidenceLevel.HIGH
        elif score > 0.5:
            return ConfidenceLevel.MEDIUM
        else:
            return ConfidenceLevel.LOW

    def _clean_table_name(self, source_name: str) -> str:
        """
        Clean and sanitize table name from source filename.
        Removes file extensions and converts to a proper table name format.
        """
        import re
        import os

        # Remove file extension
        name = os.path.splitext(source_name)[0]

        # Remove common prefixes/suffixes
        name = re.sub(r'^(file_|data_|dataset_|table_)', '', name, flags=re.IGNORECASE)

        # Replace special characters and spaces with underscores
        name = re.sub(r'[^\w\s-]', '_', name)
        name = re.sub(r'[-\s]+', '_', name)

        # Convert to title case for better readability
        name = '_'.join(word.capitalize() for word in name.split('_') if word)

        # If name is still too long or unclear, use a generic name
        if len(name) > 50 or not name:
            name = "Data_Table"

        return name

    def _prepare_dataset_info(self, profile: DataProfile) -> Dict[str, Any]:
        """Prepare dataset information for LLM analysis."""
        return {
            "source_name": profile.source_name,
            "row_count": profile.row_count,
            "column_count": profile.column_count,
            "data_quality_score": profile.data_quality_score,
            "memory_usage_mb": profile.memory_usage_mb
        }
    
    def _prepare_column_profiles(self, profile: DataProfile) -> Dict[str, Any]:
        """Prepare column profiles for LLM analysis."""
        column_info = {}
        
        for col_name, col_profile in profile.column_profiles.items():
            column_info[col_name] = {
                "data_type": col_profile.data_type,
                "null_percentage": col_profile.null_percentage,
                "unique_count": col_profile.cardinality.unique_count,
                "cardinality_level": col_profile.cardinality.level,
                "cardinality_ratio": col_profile.cardinality.cardinality_ratio,
                "top_values": col_profile.cardinality.top_values[:5],  # Limit for LLM context
                "sample_values": col_profile.sample_values[:10]  # Limit for LLM context
            }
            
            # Add statistics for numeric columns
            if col_profile.statistics:
                column_info[col_name]["statistics"] = {
                    "min": col_profile.statistics.min_value,
                    "max": col_profile.statistics.max_value,
                    "mean": col_profile.statistics.mean,
                    "median": col_profile.statistics.median
                }
            
            # Add date format for date columns
            if col_profile.date_format:
                column_info[col_name]["date_format"] = col_profile.date_format
        
        return column_info
    
    async def _get_llm_fact_table_suggestions(self, profile: DataProfile) -> List[FactTableSuggestion]:
        """Get fact table suggestions from LLM."""
        try:
            dataset_info = self._prepare_dataset_info(profile)
            column_profiles = self._prepare_column_profiles(profile)
            
            llm_response = await self.groq_service.suggest_fact_tables(dataset_info, column_profiles)
            
            suggestions = []
            for suggestion_data in llm_response.suggestions:
                confidence_score = suggestion_data.get("confidence_score", 0.5)

                suggestion = FactTableSuggestion(
                    table_name=suggestion_data.get("table_name", self._clean_table_name(profile.source_name)),
                    confidence_score=confidence_score,
                    confidence_level=self._classify_confidence_level(confidence_score),
                    reasoning=suggestion_data.get("reasoning", "LLM analysis"),
                    measures=suggestion_data.get("measures", []),
                    potential_grain=suggestion_data.get("potential_grain", []),
                    business_context=suggestion_data.get("business_context", ""),
                    source_type="llm",
                    metadata={
                        "llm_confidence": llm_response.confidence_score,
                        "llm_reasoning": llm_response.reasoning
                    }
                )
                suggestions.append(suggestion)
            
            return suggestions
            
        except Exception as e:
            logger.warning(f"LLM fact table suggestion failed: {str(e)}")
            return []
    
    def _get_rule_based_fact_table_suggestions(self, profile: DataProfile) -> List[FactTableSuggestion]:
        """Get fact table suggestions using rule-based analysis."""
        suggestions = []

        # Analyze the dataset for fact table characteristics
        numeric_columns = []
        high_cardinality_columns = []
        foreign_key_columns = []

        for col_name, col_profile in profile.column_profiles.items():
            if col_profile.data_type == ColumnType.NUMERIC:
                numeric_columns.append(col_name)

            if col_profile.cardinality.level == CardinalityLevel.HIGH:
                high_cardinality_columns.append(col_name)

            # Detect foreign key patterns
            col_lower = col_name.lower()
            if any(pattern in col_lower for pattern in ['_id', 'id_', '_key', 'key_']) and col_lower not in ['id', 'key']:
                foreign_key_columns.append(col_name)

        # Calculate confidence based on fact table indicators
        # Use weighted scoring where each factor contributes to overall confidence
        confidence_score = 0.0
        reasoning_parts = []
        critical_factors = 0  # Count of critical fact table indicators

        # Factor 1: Table name patterns - check if table name suggests fact table
        table_name_lower = profile.source_name.lower()
        fact_keywords = ['order', 'transaction', 'sale', 'purchase', 'payment', 'event', 'log', 'activity', 'item']
        dimension_keywords = ['customer', 'product', 'user', 'account', 'category', 'location', 'store', 'employee']

        name_is_fact = any(keyword in table_name_lower for keyword in fact_keywords)
        name_is_dimension = any(keyword in table_name_lower for keyword in dimension_keywords)

        if name_is_dimension:
            # If name clearly indicates dimension, don't suggest as fact table
            return suggestions
        
        if name_is_fact:
            confidence_score += 0.25
            reasoning_parts.append(f"Table name '{profile.source_name}' suggests transactional/fact data")
            critical_factors += 1
        else:
            reasoning_parts.append(f"Table name '{profile.source_name}' is generic")

        # Factor 2: Number of numeric columns (potential measures) - CRITICAL
        if len(numeric_columns) >= self.fact_table_thresholds["min_numeric_columns"]:
            confidence_score += 0.35
            reasoning_parts.append(f"Contains {len(numeric_columns)} numeric columns suitable as measures")
            critical_factors += 1
        elif len(numeric_columns) == 1:
            confidence_score += 0.15
            reasoning_parts.append(f"Contains {len(numeric_columns)} numeric column")
        else:
            # No numeric columns is a strong indicator this is NOT a fact table
            reasoning_parts.append("No numeric measure columns - unlikely to be a fact table")
            return suggestions

        # Factor 3: Foreign key columns (facts have FKs to dimensions)
        if len(foreign_key_columns) >= 2:
            confidence_score += 0.25
            reasoning_parts.append(f"Multiple foreign key columns ({len(foreign_key_columns)}) linking to dimensions")
            critical_factors += 1
        elif len(foreign_key_columns) == 1:
            confidence_score += 0.10
            reasoning_parts.append(f"One foreign key column identified")
        else:
            reasoning_parts.append("No foreign key columns detected")

        # Factor 4: Data quality
        quality_factor = min(profile.data_quality_score / 100.0 * 0.15, 0.15)
        confidence_score += quality_factor
        reasoning_parts.append(f"Data quality score: {profile.data_quality_score:.1f}%")

        # Ensure confidence doesn't exceed 1.0
        confidence_score = min(1.0, confidence_score)
        
        # Only suggest if we have at least some critical factors and reasonable confidence
        if critical_factors >= 1 and confidence_score > 0.35:
            # Identify potential grain columns (high cardinality, non-numeric)
            potential_grain = []
            for col_name, col_profile in profile.column_profiles.items():
                if (col_profile.cardinality.level == CardinalityLevel.HIGH and 
                    col_profile.data_type != ColumnType.NUMERIC):
                    potential_grain.append(col_name)
            
            # Use clean table name
            cleaned_name = self._clean_table_name(profile.source_name)
            
            # Skip if cleaned name still looks like a source table name (contains underscores or is too long)
            if '_' in cleaned_name or len(cleaned_name) > 20:
                logger.warning(f"Skipping fact table suggestion for '{cleaned_name}' - appears to be a source table name")
                return suggestions
            
            suggestion = FactTableSuggestion(
                table_name=f"{cleaned_name}_Fact",
                confidence_score=confidence_score,
                confidence_level=self._classify_confidence_level(confidence_score),
                reasoning="; ".join(reasoning_parts),
                measures=numeric_columns,
                potential_grain=potential_grain[:3],  # Limit to top 3
                business_context="Rule-based analysis suggests this could be a fact table based on numeric measures and data patterns",
                source_type="rule_based"
            )
            suggestions.append(suggestion)
        
        return suggestions
    
    async def _get_llm_dimension_suggestions(self, profile: DataProfile) -> List[DimensionSuggestion]:
        """Get dimension suggestions from LLM."""
        try:
            dataset_info = self._prepare_dataset_info(profile)
            column_profiles = self._prepare_column_profiles(profile)
            
            llm_response = await self.groq_service.suggest_dimensions(dataset_info, column_profiles)
            
            suggestions = []
            for suggestion_data in llm_response.suggestions:
                confidence_score = suggestion_data.get("confidence_score", 0.5)
                
                # Map dimension type
                dim_type_str = suggestion_data.get("dimension_type", "generic").lower()
                try:
                    dimension_type = DimensionType(dim_type_str)
                except ValueError:
                    dimension_type = DimensionType.GENERIC
                
                suggestion = DimensionSuggestion(
                    dimension_name=suggestion_data.get("dimension_name", "Unknown Dimension"),
                    confidence_score=confidence_score,
                    confidence_level=self._classify_confidence_level(confidence_score),
                    reasoning=suggestion_data.get("reasoning", "LLM analysis"),
                    attributes=suggestion_data.get("attributes", []),
                    primary_key=suggestion_data.get("primary_key"),
                    dimension_type=dimension_type,
                    business_context=suggestion_data.get("business_context", ""),
                    source_type="llm",
                    metadata={
                        "llm_confidence": llm_response.confidence_score,
                        "llm_reasoning": llm_response.reasoning
                    }
                )
                suggestions.append(suggestion)
            
            return suggestions
            
        except Exception as e:
            logger.warning(f"LLM dimension suggestion failed: {str(e)}")
            return []
    
    def _get_rule_based_dimension_suggestions(self, profile: DataProfile) -> List[DimensionSuggestion]:
        """Get dimension suggestions using rule-based analysis."""
        suggestions = []

        # Analyze columns for dimension characteristics
        categorical_columns = []
        low_cardinality_columns = []
        potential_keys = []

        for col_name, col_profile in profile.column_profiles.items():
            if col_profile.data_type == ColumnType.CATEGORICAL:
                categorical_columns.append(col_name)

            if col_profile.cardinality.level == CardinalityLevel.LOW:
                low_cardinality_columns.append(col_name)

            # Potential primary keys: unique or near-unique, non-null
            if (col_profile.cardinality.cardinality_ratio > 0.9 and
                col_profile.null_percentage < 10.0):
                potential_keys.append(col_name)

        # Calculate confidence for dimension table using weighted scoring
        confidence_score = 0.0
        reasoning_parts = []
        critical_factors = 0  # Count of critical dimension indicators

        # Factor 1: Table name patterns - check if table name suggests dimension table
        table_name_lower = profile.source_name.lower()
        dimension_keywords = ['customer', 'product', 'user', 'account', 'category', 'location', 'store', 'employee', 'vendor', 'supplier']
        fact_keywords = ['order', 'transaction', 'sale', 'purchase', 'payment', 'event', 'log', 'activity', 'item']

        name_is_dimension = any(keyword in table_name_lower for keyword in dimension_keywords)
        name_is_fact = any(keyword in table_name_lower for keyword in fact_keywords)

        if name_is_fact:
            # Skip dimension suggestion if name clearly indicates fact table
            return suggestions
        
        if name_is_dimension:
            confidence_score += 0.35
            reasoning_parts.append(f"Table name '{profile.source_name}' strongly suggests dimensional data")
            critical_factors += 1
        else:
            reasoning_parts.append(f"Table name '{profile.source_name}' is generic")

        # Factor 2: Categorical columns (dimension attributes) - CRITICAL
        if len(categorical_columns) >= 2:
            confidence_score += 0.35
            reasoning_parts.append(f"Contains {len(categorical_columns)} categorical columns suitable as dimension attributes")
            critical_factors += 1
        elif len(categorical_columns) == 1:
            confidence_score += 0.15
            reasoning_parts.append(f"Contains {len(categorical_columns)} categorical column")
        else:
            # No categorical columns is a strong indicator this is NOT a dimension
            reasoning_parts.append("No categorical columns - unlikely to be a dimension")
            return suggestions

        # Factor 3: Potential primary keys
        if len(potential_keys) > 0:
            confidence_score += 0.20
            reasoning_parts.append(f"Primary key identified: {potential_keys[0]}")
            critical_factors += 1
        else:
            reasoning_parts.append("No clear primary key - lower confidence")

        # Factor 4: Low cardinality columns (good for dimensions)
        if len(low_cardinality_columns) > 0:
            confidence_score += 0.10
            reasoning_parts.append(f"Contains {len(low_cardinality_columns)} low-cardinality columns")

        # Ensure confidence doesn't exceed 1.0
        confidence_score = min(1.0, confidence_score)

        # Only suggest if we have at least some critical factors and reasonable confidence
        if critical_factors >= 1 and confidence_score > 0.40:
            # Determine dimension type based on column names and content
            dimension_type = self._infer_dimension_type(profile.column_profiles)
            
            # Collect all descriptive attributes
            attributes = categorical_columns + low_cardinality_columns
            attributes = list(set(attributes))  # Remove duplicates

            # Use clean table name, capitalize it properly for dimension naming
            cleaned_name = self._clean_table_name(profile.source_name)
            
            # Skip if cleaned name still looks like a source table name (contains underscores or is too long)
            if '_' in cleaned_name or len(cleaned_name) > 20:
                logger.warning(f"Skipping dimension suggestion for '{cleaned_name}' - appears to be a source table name")
                return suggestions

            suggestion = DimensionSuggestion(
                dimension_name=f"{cleaned_name}_Dim",
                confidence_score=confidence_score,
                confidence_level=self._classify_confidence_level(confidence_score),
                reasoning="; ".join(reasoning_parts),
                attributes=attributes,
                primary_key=potential_keys[0] if potential_keys else None,
                dimension_type=dimension_type,
                business_context="Rule-based analysis suggests this could be a dimension table based on categorical attributes and data patterns",
                source_type="rule_based"
            )
            suggestions.append(suggestion)
        
        return suggestions
    
    def _infer_dimension_type(self, column_profiles: Dict[str, ColumnProfile]) -> DimensionType:
        """Infer dimension type based on column names and patterns."""
        column_names = [col.lower() for col in column_profiles.keys()]
        
        # Check for common patterns
        if any(keyword in ' '.join(column_names) for keyword in ['customer', 'client', 'user']):
            return DimensionType.CUSTOMER
        elif any(keyword in ' '.join(column_names) for keyword in ['product', 'item', 'sku']):
            return DimensionType.PRODUCT
        elif any(keyword in ' '.join(column_names) for keyword in ['location', 'address', 'city', 'state', 'country', 'region']):
            return DimensionType.GEOGRAPHY
        elif any(keyword in ' '.join(column_names) for keyword in ['employee', 'staff', 'worker']):
            return DimensionType.EMPLOYEE
        elif any(keyword in ' '.join(column_names) for keyword in ['organization', 'company', 'department', 'division']):
            return DimensionType.ORGANIZATION
        else:
            return DimensionType.GENERIC
    
    async def _get_llm_time_dimension_suggestion(self, profile: DataProfile) -> Optional[TimeDimensionSuggestion]:
        """Get time dimension suggestion from LLM."""
        # Find date columns
        date_columns = []
        for col_name, col_profile in profile.column_profiles.items():
            if col_profile.data_type == ColumnType.DATE:
                date_columns.append({
                    "name": col_name,
                    "format": col_profile.date_format,
                    "null_percentage": col_profile.null_percentage,
                    "sample_values": col_profile.sample_values[:5]
                })
        
        if not date_columns:
            return None
        
        try:
            dataset_info = self._prepare_dataset_info(profile)
            
            llm_response = await self.groq_service.suggest_time_dimension(dataset_info, date_columns)
            
            if llm_response.suggestions:
                suggestion_data = llm_response.suggestions[0]  # Take first suggestion
                confidence_score = suggestion_data.get("confidence_score", 0.5)
                
                return TimeDimensionSuggestion(
                    primary_date_column=suggestion_data.get("primary_date_column", date_columns[0]["name"]),
                    confidence_score=confidence_score,
                    confidence_level=self._classify_confidence_level(confidence_score),
                    reasoning=suggestion_data.get("reasoning", "LLM analysis"),
                    hierarchies=suggestion_data.get("hierarchies", []),
                    additional_attributes=suggestion_data.get("additional_attributes", []),
                    recommended_granularity=suggestion_data.get("recommended_granularity", "day"),
                    source_type="llm",
                    metadata={
                        "llm_confidence": llm_response.confidence_score,
                        "llm_reasoning": llm_response.reasoning
                    }
                )
            
        except Exception as e:
            logger.warning(f"LLM time dimension suggestion failed: {str(e)}")
        
        return None
    
    def _get_rule_based_time_dimension_suggestion(self, profile: DataProfile) -> Optional[TimeDimensionSuggestion]:
        """Get time dimension suggestion using rule-based analysis."""
        # Find the best date column
        date_columns = []
        for col_name, col_profile in profile.column_profiles.items():
            if col_profile.data_type == ColumnType.DATE:
                date_columns.append((col_name, col_profile))
        
        if not date_columns:
            return None
        
        # Select primary date column (lowest null percentage, highest cardinality)
        primary_date_col = min(date_columns, 
                              key=lambda x: (x[1].null_percentage, -x[1].cardinality.unique_count))
        
        col_name, col_profile = primary_date_col
        
        # Calculate confidence based on date column quality
        confidence_factors = []
        reasoning_parts = []
        
        # Factor 1: Low null percentage
        null_factor = max(0, (100 - col_profile.null_percentage) / 100 * 0.4)
        confidence_factors.append(null_factor)
        reasoning_parts.append(f"Date column '{col_name}' has {col_profile.null_percentage:.1f}% null values")
        
        # Factor 2: Reasonable cardinality for time dimension
        if col_profile.cardinality.level in [CardinalityLevel.MEDIUM, CardinalityLevel.HIGH]:
            confidence_factors.append(0.3)
            reasoning_parts.append(f"Good cardinality ({col_profile.cardinality.unique_count} unique values)")
        else:
            confidence_factors.append(0.1)
            reasoning_parts.append(f"Low cardinality ({col_profile.cardinality.unique_count} unique values)")
        
        # Factor 3: Recognized date format
        if col_profile.date_format and col_profile.date_format != "Unknown":
            confidence_factors.append(0.3)
            reasoning_parts.append(f"Recognized date format: {col_profile.date_format}")
        else:
            confidence_factors.append(0.1)
            reasoning_parts.append("Date format not clearly recognized")
        
        confidence_score = sum(confidence_factors)
        
        # Standard time hierarchies
        hierarchies = [
            {
                "name": "Calendar Hierarchy",
                "levels": ["Year", "Quarter", "Month", "Day"]
            }
        ]
        
        # Standard time attributes
        additional_attributes = [
            {"name": "DayOfWeek", "description": "Day of the week (1-7)", "data_type": "integer"},
            {"name": "IsWeekend", "description": "Weekend flag", "data_type": "boolean"},
            {"name": "MonthName", "description": "Month name", "data_type": "string"},
            {"name": "QuarterName", "description": "Quarter name (Q1, Q2, etc.)", "data_type": "string"}
        ]
        
        return TimeDimensionSuggestion(
            primary_date_column=col_name,
            confidence_score=confidence_score,
            confidence_level=self._classify_confidence_level(confidence_score),
            reasoning="; ".join(reasoning_parts),
            hierarchies=hierarchies,
            additional_attributes=additional_attributes,
            recommended_granularity="day",
            source_type="rule_based"
        )
    
    async def suggest_fact_tables(self, profile: DataProfile) -> List[FactTableSuggestion]:
        """
        Suggest fact tables using LLM analysis with rule-based fallback.
        
        Args:
            profile: DataProfile object with dataset analysis
            
        Returns:
            List of FactTableSuggestion objects
        """
        logger.info(f"Generating fact table suggestions for {profile.source_name}")
        
        suggestions = []
        
        # Try LLM suggestions first
        if self.groq_service.is_available():
            try:
                llm_suggestions = await self._get_llm_fact_table_suggestions(profile)
                suggestions.extend(llm_suggestions)
                logger.info(f"Generated {len(llm_suggestions)} LLM-based fact table suggestions")
            except Exception as e:
                logger.warning(f"LLM fact table suggestions failed: {str(e)}")
        
        # Add rule-based suggestions (always run for comparison/fallback)
        rule_suggestions = self._get_rule_based_fact_table_suggestions(profile)
        suggestions.extend(rule_suggestions)
        logger.info(f"Generated {len(rule_suggestions)} rule-based fact table suggestions")
        
        # Sort by confidence score
        suggestions.sort(key=lambda x: x.confidence_score, reverse=True)
        
        return suggestions
    
    async def suggest_dimensions(self, profile: DataProfile) -> List[DimensionSuggestion]:
        """
        Suggest dimension tables using LLM analysis with rule-based fallback.
        
        Args:
            profile: DataProfile object with dataset analysis
            
        Returns:
            List of DimensionSuggestion objects
        """
        logger.info(f"Generating dimension suggestions for {profile.source_name}")
        
        suggestions = []
        
        # Try LLM suggestions first
        if self.groq_service.is_available():
            try:
                llm_suggestions = await self._get_llm_dimension_suggestions(profile)
                suggestions.extend(llm_suggestions)
                logger.info(f"Generated {len(llm_suggestions)} LLM-based dimension suggestions")
            except Exception as e:
                logger.warning(f"LLM dimension suggestions failed: {str(e)}")
        
        # Add rule-based suggestions (always run for comparison/fallback)
        rule_suggestions = self._get_rule_based_dimension_suggestions(profile)
        suggestions.extend(rule_suggestions)
        logger.info(f"Generated {len(rule_suggestions)} rule-based dimension suggestions")
        
        # Sort by confidence score
        suggestions.sort(key=lambda x: x.confidence_score, reverse=True)
        
        return suggestions
    
    async def detect_time_dimension(self, profile: DataProfile) -> Optional[TimeDimensionSuggestion]:
        """
        Detect and suggest time dimension structure using LLM reasoning with rule-based fallback.
        
        Args:
            profile: DataProfile object with dataset analysis
            
        Returns:
            TimeDimensionSuggestion object or None if no time dimension detected
        """
        logger.info(f"Detecting time dimension for {profile.source_name}")
        
        # Try LLM suggestion first
        if self.groq_service.is_available():
            try:
                llm_suggestion = await self._get_llm_time_dimension_suggestion(profile)
                if llm_suggestion:
                    logger.info("Generated LLM-based time dimension suggestion")
                    return llm_suggestion
            except Exception as e:
                logger.warning(f"LLM time dimension suggestion failed: {str(e)}")
        
        # Fallback to rule-based suggestion
        rule_suggestion = self._get_rule_based_time_dimension_suggestion(profile)
        if rule_suggestion:
            logger.info("Generated rule-based time dimension suggestion")
        else:
            logger.info("No time dimension detected")
        
        return rule_suggestion
    
    async def generate_modeling_suggestions(self, profile: DataProfile, 
                                           enhanced_metadata: Optional[Dict[str, Any]] = None) -> ModelingSuggestions:
        """
        Generate complete modeling suggestions for a dataset.
        
        Args:
            profile: DataProfile object with dataset analysis
            enhanced_metadata: Optional enhanced metadata with business context for columns
            
        Returns:
            ModelingSuggestions object with all suggestions
        """
        logger.info(f"Generating complete modeling suggestions for {profile.source_name}")
        
        # If enhanced metadata is provided, use it to generate entity-aware suggestions
        if enhanced_metadata:
            logger.info("Using enhanced metadata for entity-aware modeling")
            fact_tables, dimensions = await self._generate_entity_aware_suggestions(profile, enhanced_metadata)
        else:
            # Generate all types of suggestions using traditional approach
            fact_tables = await self.suggest_fact_tables(profile)
            dimensions = await self.suggest_dimensions(profile)
        
        time_dimension = await self.detect_time_dimension(profile)
        
        # Calculate overall confidence
        all_confidences = []
        if fact_tables:
            all_confidences.extend([ft.confidence_score for ft in fact_tables])
        if dimensions:
            all_confidences.extend([d.confidence_score for d in dimensions])
        if time_dimension:
            all_confidences.append(time_dimension.confidence_score)
        
        overall_confidence = sum(all_confidences) / len(all_confidences) if all_confidences else 0.0
        
        # Generate analysis notes
        analysis_notes = []
        analysis_notes.append(f"Generated {len(fact_tables)} fact table suggestions")
        analysis_notes.append(f"Generated {len(dimensions)} dimension suggestions")
        if time_dimension:
            analysis_notes.append("Time dimension detected")
        else:
            analysis_notes.append("No time dimension detected")
        
        if enhanced_metadata:
            analysis_notes.append("Used enhanced metadata for entity-aware modeling")
        
        llm_available = self.groq_service.is_available()
        if llm_available:
            analysis_notes.append("LLM-powered analysis available")
        else:
            analysis_notes.append("Using rule-based analysis only")
        
        return ModelingSuggestions(
            fact_tables=fact_tables,
            dimensions=dimensions,
            time_dimension=time_dimension,
            overall_confidence=overall_confidence,
            llm_available=llm_available,
            analysis_notes="; ".join(analysis_notes),
            user_overrides=[],
            refinement_suggestions=[]
        )

    async def _generate_entity_aware_suggestions(self, profile: DataProfile, 
                                                enhanced_metadata: Dict[str, Any]) -> Tuple[List[FactTableSuggestion], List[DimensionSuggestion]]:
        """
        Generate fact and dimension suggestions by grouping columns by business entity.
        
        Args:
            profile: DataProfile object with dataset analysis
            enhanced_metadata: Enhanced metadata with business context for columns
            
        Returns:
            Tuple of (fact_table_suggestions, dimension_suggestions)
        """
        logger.info("Generating entity-aware modeling suggestions")
        
        # Group columns by business context
        entity_groups = self._group_columns_by_entity(profile, enhanced_metadata)
        
        fact_tables = []
        dimensions = []
        
        # Generate suggestions for each entity group
        for entity_name, entity_data in entity_groups.items():
            logger.info(f"Processing entity group: {entity_name} with {len(entity_data['columns'])} columns")
            
            if entity_data['is_transactional']:
                # Generate fact table suggestion
                fact_suggestion = self._create_fact_table_from_entity(entity_name, entity_data, profile)
                if fact_suggestion:
                    fact_tables.append(fact_suggestion)
                    logger.info(f"Created fact table suggestion: {fact_suggestion.table_name}")
            else:
                # Generate dimension suggestion
                dim_suggestion = self._create_dimension_from_entity(entity_name, entity_data, profile)
                if dim_suggestion:
                    dimensions.append(dim_suggestion)
                    logger.info(f"Created dimension suggestion: {dim_suggestion.dimension_name}")
        
        logger.info(f"Entity-aware modeling generated {len(fact_tables)} fact tables and {len(dimensions)} dimensions")
        
        return fact_tables, dimensions
    
    def _group_columns_by_entity(self, profile: DataProfile, 
                                enhanced_metadata: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
        """
        Group columns by their business entity based on enhanced metadata.
        
        Args:
            profile: DataProfile object
            enhanced_metadata: Enhanced metadata with business context
            
        Returns:
            Dictionary mapping entity names to their column groups
        """
        entity_groups = {}
        column_metadata = enhanced_metadata.get('column_metadata', {})
        
        for col_name, col_profile in profile.column_profiles.items():
            # Get enhanced metadata for this column
            if isinstance(column_metadata, list):
                # If column_metadata is a list, find the matching column
                col_meta = next((cm for cm in column_metadata if cm.get('name') == col_name), None)
            else:
                # If it's a dict, access directly
                col_meta = column_metadata.get(col_name, {})
            
            if not col_meta:
                continue
            
            # Get business context
            business_context = col_meta.get('business_context', 'unknown')
            semantic_type = col_meta.get('semantic_type', 'unknown')
            
            # Determine entity name based on business context
            if business_context == 'customer':
                entity_name = 'Customer'
            elif business_context == 'product':
                entity_name = 'Product'
            elif business_context in ['transaction', 'financial']:
                # Check if it's order-related or sales-related
                if 'order' in col_name.lower():
                    entity_name = 'Order'
                elif 'sale' in col_name.lower() or 'revenue' in col_name.lower():
                    entity_name = 'Sales'
                else:
                    entity_name = 'Transaction'
            elif business_context == 'temporal':
                # Temporal columns can belong to multiple entities, skip for now
                continue
            else:
                # Group by semantic type if business context is unknown
                if semantic_type == 'measure':
                    entity_name = 'Metrics'
                else:
                    continue
            
            # Initialize entity group if not exists
            if entity_name not in entity_groups:
                entity_groups[entity_name] = {
                    'columns': [],
                    'measures': [],
                    'dimensions': [],
                    'identifiers': [],
                    'is_transactional': False
                }
            
            # Add column to entity group
            entity_groups[entity_name]['columns'].append(col_name)
            
            # Categorize column by semantic type
            if semantic_type == 'measure':
                entity_groups[entity_name]['measures'].append(col_name)
                entity_groups[entity_name]['is_transactional'] = True
            elif semantic_type in ['dimension', 'category']:
                entity_groups[entity_name]['dimensions'].append(col_name)
            elif semantic_type == 'identifier':
                entity_groups[entity_name]['identifiers'].append(col_name)
        
        # Determine if entity is transactional based on presence of measures
        for entity_name, entity_data in entity_groups.items():
            if len(entity_data['measures']) >= 1:
                entity_data['is_transactional'] = True
        
        logger.info(f"Grouped columns into {len(entity_groups)} entities: {list(entity_groups.keys())}")
        
        return entity_groups
    
    def _create_fact_table_from_entity(self, entity_name: str, entity_data: Dict[str, Any], 
                                      profile: DataProfile) -> Optional[FactTableSuggestion]:
        """
        Create a fact table suggestion from an entity group.
        
        Args:
            entity_name: Name of the entity
            entity_data: Entity data with columns and categorization
            profile: DataProfile object
            
        Returns:
            FactTableSuggestion or None
        """
        measures = entity_data['measures']
        identifiers = entity_data['identifiers']
        
        if not measures:
            return None
        
        # Skip if entity name looks like a source table name (contains underscores or is too long)
        if '_' in entity_name or len(entity_name) > 20:
            logger.warning(f"Skipping fact table creation for entity '{entity_name}' - appears to be a source table name")
            return None
        
        # Calculate confidence based on entity characteristics
        confidence_score = 0.0
        reasoning_parts = []
        
        # Factor 1: Has measures (critical for fact tables)
        confidence_score += 0.4
        reasoning_parts.append(f"Contains {len(measures)} measure columns")
        
        # Factor 2: Has identifiers (foreign keys to dimensions)
        if len(identifiers) >= 2:
            confidence_score += 0.3
            reasoning_parts.append(f"Contains {len(identifiers)} identifier columns linking to dimensions")
        elif len(identifiers) == 1:
            confidence_score += 0.15
            reasoning_parts.append(f"Contains {len(identifiers)} identifier column")
        
        # Factor 3: Entity name suggests transactional data
        if entity_name.lower() in ['order', 'sales', 'transaction', 'purchase', 'payment']:
            confidence_score += 0.2
            reasoning_parts.append(f"Entity name '{entity_name}' indicates transactional data")
        else:
            confidence_score += 0.1
        
        # Factor 4: Data quality
        quality_factor = min(profile.data_quality_score / 100.0 * 0.1, 0.1)
        confidence_score += quality_factor
        
        confidence_score = min(1.0, confidence_score)
        
        # Determine grain (identifiers + any high-cardinality dimensions)
        potential_grain = identifiers.copy()
        
        # Create clean table name without redundant suffixes
        table_name = f"{entity_name}_Fact"
        
        return FactTableSuggestion(
            table_name=table_name,
            confidence_score=confidence_score,
            confidence_level=self._classify_confidence_level(confidence_score),
            reasoning="; ".join(reasoning_parts),
            measures=measures,
            potential_grain=potential_grain,
            business_context=f"Fact table for {entity_name.lower()} transactions and metrics",
            source_type="entity_aware"
        )
    
    def _create_dimension_from_entity(self, entity_name: str, entity_data: Dict[str, Any], 
                                     profile: DataProfile) -> Optional[DimensionSuggestion]:
        """
        Create a dimension suggestion from an entity group.
        
        Args:
            entity_name: Name of the entity
            entity_data: Entity data with columns and categorization
            profile: DataProfile object
            
        Returns:
            DimensionSuggestion or None
        """
        dimensions = entity_data['dimensions']
        identifiers = entity_data['identifiers']
        
        if not dimensions and not identifiers:
            return None
        
        # Skip if entity name looks like a source table name (contains underscores or is too long)
        if '_' in entity_name or len(entity_name) > 20:
            logger.warning(f"Skipping dimension creation for entity '{entity_name}' - appears to be a source table name")
            return None
        
        # Calculate confidence based on entity characteristics
        confidence_score = 0.0
        reasoning_parts = []
        
        # Factor 1: Has dimensional attributes
        if len(dimensions) >= 2:
            confidence_score += 0.4
            reasoning_parts.append(f"Contains {len(dimensions)} dimensional attributes")
        elif len(dimensions) == 1:
            confidence_score += 0.2
            reasoning_parts.append(f"Contains {len(dimensions)} dimensional attribute")
        
        # Factor 2: Has identifier (primary key)
        if len(identifiers) >= 1:
            confidence_score += 0.3
            reasoning_parts.append(f"Contains identifier column as primary key")
        else:
            reasoning_parts.append("No clear primary key identified")
        
        # Factor 3: Entity name suggests dimensional data
        if entity_name.lower() in ['customer', 'product', 'user', 'location', 'store', 'employee']:
            confidence_score += 0.2
            reasoning_parts.append(f"Entity name '{entity_name}' indicates dimensional data")
        else:
            confidence_score += 0.1
        
        # Factor 4: Data quality
        quality_factor = min(profile.data_quality_score / 100.0 * 0.1, 0.1)
        confidence_score += quality_factor
        
        confidence_score = min(1.0, confidence_score)
        
        # Determine dimension type
        entity_lower = entity_name.lower()
        if 'customer' in entity_lower or 'client' in entity_lower:
            dimension_type = DimensionType.CUSTOMER
        elif 'product' in entity_lower or 'item' in entity_lower:
            dimension_type = DimensionType.PRODUCT
        elif 'location' in entity_lower or 'geography' in entity_lower:
            dimension_type = DimensionType.GEOGRAPHY
        elif 'employee' in entity_lower or 'staff' in entity_lower:
            dimension_type = DimensionType.EMPLOYEE
        else:
            dimension_type = DimensionType.GENERIC
        
        # Combine all attributes
        all_attributes = dimensions + identifiers
        
        # Determine primary key
        primary_key = identifiers[0] if identifiers else None
        
        # Create clean dimension name without redundant suffixes
        dimension_name = f"{entity_name}_Dim"
        
        return DimensionSuggestion(
            dimension_name=dimension_name,
            confidence_score=confidence_score,
            confidence_level=self._classify_confidence_level(confidence_score),
            reasoning="; ".join(reasoning_parts),
            attributes=all_attributes,
            primary_key=primary_key,
            dimension_type=dimension_type,
            business_context=f"Dimension table for {entity_name.lower()} attributes",
            source_type="entity_aware"
        )
    
    def detect_relationships(
        self,
        fact_tables: List[FactTableSuggestion],
        dimensions: List[DimensionSuggestion],
        profile: DataProfile
    ) -> List[Relationship]:
        """
        Automatically detect relationships between fact and dimension tables
        based on column name patterns and data types.

        Args:
            fact_tables: List of suggested fact tables
            dimensions: List of suggested dimensions
            profile: DataProfile with column information

        Returns:
            List of detected relationships (deduplicated)
        """
        relationships = []
        # Track seen relationships to avoid duplicates: (from_table, from_column, to_table, to_column)
        seen_relationships = set()

        for fact in fact_tables:
            # Get ALL columns from the profile (not just measures and grain)
            # This ensures we can detect relationships even if FK columns weren't
            # explicitly identified as measures or grain
            fact_columns = set(profile.column_profiles.keys())

            for dimension in dimensions:
                # Try to find matching columns
                # Clean dimension name by removing common suffixes
                dim_name_lower = dimension.dimension_name.lower()
                # Remove various dimension suffixes
                for suffix in ['_dimension', ' dimension', '_dim', ' dim']:
                    if dim_name_lower.endswith(suffix):
                        dim_name_lower = dim_name_lower[:-len(suffix)]
                        break

                # Common foreign key patterns (ordered by specificity)
                fk_patterns = [
                    f"{dim_name_lower}_id",
                    f"{dim_name_lower}id",
                    f"{dim_name_lower}_key",
                    f"{dim_name_lower}key",
                    dim_name_lower
                ]

                # Track if we found a relationship for this fact-dimension pair
                found_relationship_for_pair = False

                # Check if any pattern matches a column in the fact table
                for pattern in fk_patterns:
                    if found_relationship_for_pair:
                        break  # Stop checking patterns once we find a match for this fact-dimension pair
                    
                    # More precise matching: column must END with the pattern or BE exactly the pattern
                    # This prevents matching "customer_region" when looking for "customer"
                    matching_columns = []
                    for col in fact_columns:
                        col_lower = col.lower()
                        # Exact match
                        if col_lower == pattern:
                            matching_columns.append(col)
                        # Pattern at the end (e.g., "customer_id" matches pattern "customer_id")
                        elif col_lower.endswith(pattern):
                            # Make sure it's a proper suffix (preceded by underscore or start of string)
                            if len(col_lower) == len(pattern) or col_lower[-(len(pattern)+1)] == '_':
                                matching_columns.append(col)

                    for fk_column in matching_columns:
                        # Determine primary key in dimension (use primary_key if available)
                        pk_column = dimension.primary_key if dimension.primary_key else f"{dim_name_lower}_id"

                        # Create relationship key for deduplication
                        rel_key = (fact.table_name, fk_column, dimension.dimension_name, pk_column)
                        
                        # Skip if we've already added this relationship
                        if rel_key in seen_relationships:
                            logger.debug(f"Skipping duplicate relationship: {fact.table_name}.{fk_column} -> {dimension.dimension_name}.{pk_column}")
                            continue

                        # Calculate confidence based on naming match quality
                        confidence = 0.9 if pattern == f"{dim_name_lower}_id" else 0.7

                        relationship = Relationship(
                            from_table=fact.table_name,
                            from_column=fk_column,
                            to_table=dimension.dimension_name,
                            to_column=pk_column,
                            relationship_type=RelationshipType.MANY_TO_ONE,
                            confidence_score=confidence,
                            reasoning=f"Foreign key '{fk_column}' in fact table likely references '{pk_column}' in {dimension.dimension_name} based on naming convention"
                        )
                        relationships.append(relationship)
                        seen_relationships.add(rel_key)
                        found_relationship_for_pair = True
                        logger.info(f"Detected relationship: {fact.table_name}.{fk_column} -> {dimension.dimension_name}.{pk_column}")
                        break  # Stop checking columns once we find one for this pattern

        return relationships

    async def _get_llm_star_schema(self, fact_tables: List[FactTableSuggestion], 
                                   dimensions: List[DimensionSuggestion]) -> Optional[StarSchema]:
        """Generate star schema using LLM analysis."""
        try:
            # Prepare fact table data for LLM
            fact_data = []
            for ft in fact_tables:
                fact_data.append({
                    "name": ft.table_name,
                    "measures": ft.measures,
                    "potential_grain": ft.potential_grain,
                    "confidence_score": ft.confidence_score,
                    "business_context": ft.business_context
                })
            
            # Prepare dimension data for LLM
            dimension_data = []
            for dim in dimensions:
                dimension_data.append({
                    "name": dim.dimension_name,
                    "attributes": dim.attributes,
                    "primary_key": dim.primary_key,
                    "dimension_type": dim.dimension_type,
                    "confidence_score": dim.confidence_score,
                    "business_context": dim.business_context
                })
            
            llm_response = await self.groq_service.generate_star_schema(fact_data, dimension_data)
            
            if llm_response.suggestions:
                schema_data = llm_response.suggestions[0]  # Take first suggestion
                
                # Parse fact tables
                fact_tables_parsed = []
                for ft_data in schema_data.get("fact_tables", []):
                    fact_table = FactTable(
                        name=ft_data.get("name", "Unknown Fact"),
                        measures=ft_data.get("measures", []),
                        foreign_keys=ft_data.get("foreign_keys", []),
                        grain=ft_data.get("grain", []),
                        source_table=ft_data.get("name", "Unknown"),
                        confidence_score=llm_response.confidence_score,
                        metadata={"source": "llm"}
                    )
                    fact_tables_parsed.append(fact_table)
                
                # Parse dimension tables
                dimension_tables_parsed = []
                for dim_data in schema_data.get("dimension_tables", []):
                    # Map dimension type
                    dim_type_str = dim_data.get("type", "generic").lower()
                    try:
                        dimension_type = DimensionType(dim_type_str)
                    except ValueError:
                        dimension_type = DimensionType.GENERIC
                    
                    dimension_table = DimensionTable(
                        name=dim_data.get("name", "Unknown Dimension"),
                        primary_key=dim_data.get("primary_key", "id"),
                        attributes=dim_data.get("attributes", []),
                        dimension_type=dimension_type,
                        source_table=dim_data.get("name", "Unknown"),
                        confidence_score=llm_response.confidence_score,
                        metadata={"source": "llm"}
                    )
                    dimension_tables_parsed.append(dimension_table)
                
                # Parse relationships
                relationships_parsed = []
                for rel_data in schema_data.get("relationships", []):
                    # Map relationship type
                    rel_type_str = rel_data.get("relationship_type", "many_to_one").lower()
                    try:
                        relationship_type = RelationshipType(rel_type_str)
                    except ValueError:
                        relationship_type = RelationshipType.MANY_TO_ONE
                    
                    relationship = Relationship(
                        from_table=rel_data.get("from_table", ""),
                        from_column=rel_data.get("from_column", ""),
                        to_table=rel_data.get("to_table", ""),
                        to_column=rel_data.get("to_column", ""),
                        relationship_type=relationship_type,
                        confidence_score=llm_response.confidence_score,
                        reasoning=llm_response.reasoning
                    )
                    relationships_parsed.append(relationship)
                
                return StarSchema(
                    schema_name=schema_data.get("schema_name", "Generated Schema"),
                    fact_tables=fact_tables_parsed,
                    dimension_tables=dimension_tables_parsed,
                    relationships=relationships_parsed,
                    confidence_score=llm_response.confidence_score,
                    optimization_suggestions=schema_data.get("optimization_suggestions", []),
                    documentation=schema_data.get("documentation", llm_response.reasoning),
                    source_type="llm",
                    metadata={
                        "llm_confidence": llm_response.confidence_score,
                        "llm_reasoning": llm_response.reasoning
                    }
                )
            
        except Exception as e:
            logger.warning(f"LLM star schema generation failed: {str(e)}")
        
        return None
    
    def _get_rule_based_star_schema(self, fact_tables: List[FactTableSuggestion], 
                                    dimensions: List[DimensionSuggestion]) -> Optional[StarSchema]:
        """Generate star schema using rule-based analysis."""
        if not fact_tables:
            return None
        
        # Take the highest confidence fact table
        primary_fact = fact_tables[0]
        
        # Create fact table definition
        fact_table = FactTable(
            name=f"{primary_fact.table_name}_fact",
            measures=primary_fact.measures,
            foreign_keys=[],  # Will be populated based on relationships
            grain=primary_fact.potential_grain,
            source_table=primary_fact.table_name,
            confidence_score=primary_fact.confidence_score,
            metadata={"source": "rule_based"}
        )
        
        # Create dimension table definitions
        dimension_tables = []
        relationships = []
        
        for dim_suggestion in dimensions:
            # Create dimension table
            dimension_table = DimensionTable(
                name=f"{dim_suggestion.dimension_name.lower().replace(' ', '_')}_dim",
                primary_key=dim_suggestion.primary_key or f"{dim_suggestion.dimension_name.lower()}_id",
                attributes=dim_suggestion.attributes,
                dimension_type=dim_suggestion.dimension_type,
                source_table=dim_suggestion.dimension_name,
                confidence_score=dim_suggestion.confidence_score,
                metadata={"source": "rule_based"}
            )
            dimension_tables.append(dimension_table)
            
            # Create relationship from fact to dimension
            foreign_key_column = f"{dimension_table.name[:-4]}_key"  # Remove "_dim" suffix
            
            relationship = Relationship(
                from_table=fact_table.name,
                from_column=foreign_key_column,
                to_table=dimension_table.name,
                to_column=dimension_table.primary_key,
                relationship_type=RelationshipType.MANY_TO_ONE,
                confidence_score=min(fact_table.confidence_score, dimension_table.confidence_score),
                reasoning=f"Rule-based relationship inference between {fact_table.name} and {dimension_table.name}"
            )
            relationships.append(relationship)
            
            # Add foreign key to fact table
            fact_table.foreign_keys.append({
                "column": foreign_key_column,
                "references_table": dimension_table.name,
                "references_column": dimension_table.primary_key
            })
        
        # Calculate overall confidence
        all_confidences = [fact_table.confidence_score] + [dt.confidence_score for dt in dimension_tables]
        overall_confidence = sum(all_confidences) / len(all_confidences)
        
        # Generate optimization suggestions
        optimization_suggestions = []
        if len(dimension_tables) < 3:
            optimization_suggestions.append("Consider adding more dimension tables for better analytical capabilities")
        if not fact_table.grain:
            optimization_suggestions.append("Define explicit grain for fact table to ensure data integrity")
        if len(fact_table.measures) < 2:
            optimization_suggestions.append("Consider adding more measures to the fact table")
        
        # Generate documentation
        documentation = f"""
Rule-based Star Schema for {primary_fact.table_name}

Fact Table: {fact_table.name}
- Measures: {', '.join(fact_table.measures)}
- Grain: {', '.join(fact_table.grain) if fact_table.grain else 'Not defined'}

Dimension Tables: {len(dimension_tables)}
{chr(10).join([f"- {dt.name}: {dt.dimension_type} dimension with {len(dt.attributes)} attributes" for dt in dimension_tables])}

Relationships: {len(relationships)} fact-to-dimension relationships defined
        """.strip()
        
        return StarSchema(
            schema_name=f"{primary_fact.table_name}_star_schema",
            fact_tables=[fact_table],
            dimension_tables=dimension_tables,
            relationships=relationships,
            confidence_score=overall_confidence,
            optimization_suggestions=optimization_suggestions,
            documentation=documentation,
            source_type="rule_based"
        )
    
    async def generate_star_schema(self, fact_tables: List[FactTableSuggestion], 
                                   dimensions: List[DimensionSuggestion]) -> Optional[StarSchema]:
        """
        Generate optimal star schema design using LLM with rule-based fallback.
        
        Args:
            fact_tables: List of fact table suggestions
            dimensions: List of dimension suggestions
            
        Returns:
            StarSchema object or None if generation fails
        """
        logger.info("Generating star schema design")
        
        if not fact_tables:
            logger.warning("No fact tables provided for star schema generation")
            return None
        
        # Try LLM generation first
        if self.groq_service.is_available():
            try:
                llm_schema = await self._get_llm_star_schema(fact_tables, dimensions)
                if llm_schema:
                    logger.info("Generated LLM-based star schema")
                    return llm_schema
            except Exception as e:
                logger.warning(f"LLM star schema generation failed: {str(e)}")
        
        # Fallback to rule-based generation
        rule_schema = self._get_rule_based_star_schema(fact_tables, dimensions)
        if rule_schema:
            logger.info("Generated rule-based star schema")
        else:
            logger.warning("Failed to generate star schema")
        
        return rule_schema
    
    def validate_star_schema(self, schema: StarSchema) -> Dict[str, Any]:
        """
        Validate star schema design and provide comprehensive recommendations.
        
        Args:
            schema: StarSchema object to validate
            
        Returns:
            Dictionary with validation results and recommendations
        """
        validation_results = {
            "is_valid": True,
            "errors": [],
            "warnings": [],
            "recommendations": [],
            "validation_score": 0.0,
            "critical_issues": 0,
            "minor_issues": 0
        }
        
        # Check for fact tables
        if not schema.fact_tables:
            validation_results["is_valid"] = False
            validation_results["errors"].append("No fact tables defined in schema")
            validation_results["critical_issues"] += 1
        
        # Validate each fact table
        for fact_table in schema.fact_tables:
            # Check measures
            if not fact_table.measures:
                validation_results["warnings"].append(f"Fact table '{fact_table.name}' has no measures defined")
                validation_results["minor_issues"] += 1
            elif len(fact_table.measures) < 2:
                validation_results["recommendations"].append(
                    f"Fact table '{fact_table.name}' has only one measure - consider adding more metrics"
                )
            
            # Check grain definition (critical for fact tables)
            if not fact_table.grain:
                validation_results["is_valid"] = False
                validation_results["errors"].append(f"Fact table '{fact_table.name}' has no grain defined - this is required")
                validation_results["critical_issues"] += 1
            elif len(fact_table.grain) > 5:
                validation_results["warnings"].append(
                    f"Fact table '{fact_table.name}' has very fine grain ({len(fact_table.grain)} columns) - consider if this is appropriate"
                )
                validation_results["minor_issues"] += 1
            
            # Check foreign key relationships
            if not fact_table.foreign_keys:
                validation_results["warnings"].append(f"Fact table '{fact_table.name}' has no foreign key relationships")
                validation_results["minor_issues"] += 1
            
            for fk in fact_table.foreign_keys:
                referenced_table = fk.get("references_table")
                if not any(dt.name == referenced_table for dt in schema.dimension_tables):
                    validation_results["is_valid"] = False
                    validation_results["errors"].append(
                        f"Fact table '{fact_table.name}' references non-existent dimension '{referenced_table}'"
                    )
                    validation_results["critical_issues"] += 1
                
                # Check if foreign key column exists in grain
                fk_column = fk.get("column")
                if fk_column and fk_column not in fact_table.grain:
                    validation_results["recommendations"].append(
                        f"Foreign key '{fk_column}' in fact table '{fact_table.name}' should typically be part of the grain"
                    )
        
        # Validate dimension tables
        if not schema.dimension_tables:
            validation_results["warnings"].append("No dimension tables defined - fact tables alone provide limited analytical value")
            validation_results["minor_issues"] += 1
        
        for dim_table in schema.dimension_tables:
            # Check primary key
            if not dim_table.primary_key:
                validation_results["is_valid"] = False
                validation_results["errors"].append(f"Dimension table '{dim_table.name}' has no primary key defined")
                validation_results["critical_issues"] += 1
            
            # Check attributes
            if not dim_table.attributes:
                validation_results["warnings"].append(f"Dimension table '{dim_table.name}' has no attributes defined")
                validation_results["minor_issues"] += 1
            elif len(dim_table.attributes) < 2:
                validation_results["recommendations"].append(
                    f"Dimension table '{dim_table.name}' has few attributes - consider adding more descriptive fields"
                )
            
            # Check for surrogate vs natural keys
            if dim_table.primary_key and not dim_table.primary_key.endswith('_id') and not dim_table.primary_key.endswith('_key'):
                validation_results["recommendations"].append(
                    f"Dimension table '{dim_table.name}' may benefit from a surrogate key instead of natural key '{dim_table.primary_key}'"
                )
        
        # Check relationships
        if not schema.relationships:
            validation_results["warnings"].append("No relationships defined between fact and dimension tables")
            validation_results["minor_issues"] += 1
        else:
            # Validate relationship integrity
            for rel in schema.relationships:
                # Check if referenced tables exist
                from_table_exists = any(ft.name == rel.from_table for ft in schema.fact_tables) or \
                                  any(dt.name == rel.from_table for dt in schema.dimension_tables)
                to_table_exists = any(ft.name == rel.to_table for ft in schema.fact_tables) or \
                                any(dt.name == rel.to_table for dt in schema.dimension_tables)
                
                if not from_table_exists:
                    validation_results["errors"].append(f"Relationship references non-existent table '{rel.from_table}'")
                    validation_results["critical_issues"] += 1
                
                if not to_table_exists:
                    validation_results["errors"].append(f"Relationship references non-existent table '{rel.to_table}'")
                    validation_results["critical_issues"] += 1
        
        # Generate recommendations based on schema patterns
        if len(schema.dimension_tables) < 2:
            validation_results["recommendations"].append("Consider adding more dimension tables for richer analytics")
        
        if len(schema.fact_tables) > 1:
            validation_results["recommendations"].append("Multiple fact tables detected - ensure this constellation schema is intentional")
        
        # Check for time dimension
        has_time_dimension = any(dt.dimension_type == DimensionType.TIME for dt in schema.dimension_tables)
        if not has_time_dimension:
            validation_results["recommendations"].append("Consider adding a time dimension for temporal analysis")
        
        # Check for common dimension types
        dimension_types = [dt.dimension_type for dt in schema.dimension_tables]
        if DimensionType.CUSTOMER not in dimension_types and any('customer' in dt.name.lower() for dt in schema.dimension_tables):
            validation_results["recommendations"].append("Consider explicitly marking customer-related dimensions as CUSTOMER type")
        
        if DimensionType.PRODUCT not in dimension_types and any('product' in dt.name.lower() for dt in schema.dimension_tables):
            validation_results["recommendations"].append("Consider explicitly marking product-related dimensions as PRODUCT type")
        
        # Calculate validation score (0-100)
        total_checks = 10  # Base number of validation checks
        passed_checks = total_checks - validation_results["critical_issues"] - (validation_results["minor_issues"] * 0.5)
        validation_results["validation_score"] = max(0, min(100, (passed_checks / total_checks) * 100))
        
        # Set overall validity
        if validation_results["critical_issues"] > 0:
            validation_results["is_valid"] = False
        
        return validation_results
    
    def optimize_star_schema(self, schema: StarSchema) -> StarSchema:
        """
        Optimize star schema design with performance and usability improvements.
        
        Args:
            schema: StarSchema object to optimize
            
        Returns:
            Optimized StarSchema object
        """
        optimized_schema = StarSchema(
            schema_name=schema.schema_name,
            fact_tables=schema.fact_tables.copy(),
            dimension_tables=schema.dimension_tables.copy(),
            relationships=schema.relationships.copy(),
            confidence_score=schema.confidence_score,
            optimization_suggestions=schema.optimization_suggestions.copy(),
            documentation=schema.documentation,
            source_type=schema.source_type,
            metadata=schema.metadata
        )
        
        # Add optimization suggestions
        new_suggestions = []
        
        # Suggest surrogate keys for dimensions without them
        for dim_table in optimized_schema.dimension_tables:
            if not dim_table.primary_key or dim_table.primary_key in dim_table.attributes:
                new_suggestions.append(f"Add surrogate key for dimension '{dim_table.name}' for better performance")
        
        # Suggest indexing strategies
        for fact_table in optimized_schema.fact_tables:
            if fact_table.foreign_keys:
                new_suggestions.append(f"Create indexes on foreign keys in fact table '{fact_table.name}'")
        
        # Suggest partitioning for large fact tables
        for fact_table in optimized_schema.fact_tables:
            time_fks = [fk for fk in fact_table.foreign_keys 
                       if any(dt.dimension_type == DimensionType.TIME and dt.name == fk.get("references_table") 
                             for dt in optimized_schema.dimension_tables)]
            if time_fks:
                new_suggestions.append(f"Consider partitioning fact table '{fact_table.name}' by time dimension")
        
        # Add new suggestions to existing ones
        optimized_schema.optimization_suggestions.extend(new_suggestions)
        
        return optimized_schema
    
    def apply_user_override(self, suggestions: ModelingSuggestions, override: UserOverride) -> ModelingSuggestions:
        """
        Apply user override to modeling suggestions with reasoning tracking.
        
        Args:
            suggestions: Original ModelingSuggestions object
            override: UserOverride object with user modifications
            
        Returns:
            Updated ModelingSuggestions object with override applied
        """
        logger.info(f"Applying user override of type '{override.override_type}'")
        
        # Create a copy of suggestions to modify
        updated_suggestions = ModelingSuggestions(
            fact_tables=suggestions.fact_tables.copy(),
            dimensions=suggestions.dimensions.copy(),
            time_dimension=suggestions.time_dimension,
            overall_confidence=suggestions.overall_confidence,
            llm_available=suggestions.llm_available,
            analysis_notes=suggestions.analysis_notes,
            user_overrides=suggestions.user_overrides.copy() if suggestions.user_overrides else [],
            refinement_suggestions=suggestions.refinement_suggestions.copy() if suggestions.refinement_suggestions else []
        )
        
        # Apply override based on type
        if override.override_type == "fact_table":
            updated_suggestions = self._apply_fact_table_override(updated_suggestions, override)
        elif override.override_type == "dimension":
            updated_suggestions = self._apply_dimension_override(updated_suggestions, override)
        elif override.override_type == "grain":
            updated_suggestions = self._apply_grain_override(updated_suggestions, override)
        elif override.override_type == "relationship":
            updated_suggestions = self._apply_relationship_override(updated_suggestions, override)
        else:
            logger.warning(f"Unknown override type: {override.override_type}")
            return suggestions
        
        # Add override to tracking list
        updated_suggestions.user_overrides.append(override)
        
        # Recalculate overall confidence considering user override
        updated_suggestions.overall_confidence = self._recalculate_confidence_with_override(
            updated_suggestions, override
        )
        
        # Update analysis notes
        updated_suggestions.analysis_notes += f"; User override applied: {override.override_type}"
        
        logger.info(f"User override applied successfully. New confidence: {updated_suggestions.overall_confidence:.2f}")
        
        return updated_suggestions
    
    def _apply_fact_table_override(self, suggestions: ModelingSuggestions, override: UserOverride) -> ModelingSuggestions:
        """Apply user override to fact table suggestions."""
        original_name = override.original_suggestion.get("table_name")
        
        # Find and update the fact table suggestion
        for i, fact_table in enumerate(suggestions.fact_tables):
            if fact_table.table_name == original_name:
                # Apply user modifications
                if "table_name" in override.user_modification:
                    fact_table.table_name = override.user_modification["table_name"]
                if "measures" in override.user_modification:
                    fact_table.measures = override.user_modification["measures"]
                if "potential_grain" in override.user_modification:
                    fact_table.potential_grain = override.user_modification["potential_grain"]
                if "business_context" in override.user_modification:
                    fact_table.business_context = override.user_modification["business_context"]
                
                # Update metadata to reflect user override
                if not fact_table.metadata:
                    fact_table.metadata = {}
                fact_table.metadata["user_override"] = {
                    "reasoning": override.user_reasoning,
                    "timestamp": override.timestamp,
                    "original_source": fact_table.source_type
                }
                fact_table.source_type = "user_override"
                
                # Adjust confidence based on user input quality
                fact_table.confidence_score = min(1.0, fact_table.confidence_score + override.confidence_impact)
                
                break
        
        return suggestions
    
    def _apply_dimension_override(self, suggestions: ModelingSuggestions, override: UserOverride) -> ModelingSuggestions:
        """Apply user override to dimension suggestions."""
        original_name = override.original_suggestion.get("dimension_name")
        
        # Find and update the dimension suggestion
        for i, dimension in enumerate(suggestions.dimensions):
            if dimension.dimension_name == original_name:
                # Apply user modifications
                if "dimension_name" in override.user_modification:
                    dimension.dimension_name = override.user_modification["dimension_name"]
                if "attributes" in override.user_modification:
                    dimension.attributes = override.user_modification["attributes"]
                if "primary_key" in override.user_modification:
                    dimension.primary_key = override.user_modification["primary_key"]
                if "dimension_type" in override.user_modification:
                    try:
                        dimension.dimension_type = DimensionType(override.user_modification["dimension_type"])
                    except ValueError:
                        dimension.dimension_type = DimensionType.GENERIC
                if "business_context" in override.user_modification:
                    dimension.business_context = override.user_modification["business_context"]
                
                # Update metadata to reflect user override
                if not dimension.metadata:
                    dimension.metadata = {}
                dimension.metadata["user_override"] = {
                    "reasoning": override.user_reasoning,
                    "timestamp": override.timestamp,
                    "original_source": dimension.source_type
                }
                dimension.source_type = "user_override"
                
                # Adjust confidence based on user input quality
                dimension.confidence_score = min(1.0, dimension.confidence_score + override.confidence_impact)
                
                break
        
        return suggestions
    
    def _apply_grain_override(self, suggestions: ModelingSuggestions, override: UserOverride) -> ModelingSuggestions:
        """Apply user override to grain definitions."""
        fact_table_name = override.original_suggestion.get("table_name")
        
        # Find and update the fact table grain
        for fact_table in suggestions.fact_tables:
            if fact_table.table_name == fact_table_name:
                if "grain" in override.user_modification:
                    fact_table.potential_grain = override.user_modification["grain"]
                
                # Update metadata
                if not fact_table.metadata:
                    fact_table.metadata = {}
                fact_table.metadata["grain_override"] = {
                    "reasoning": override.user_reasoning,
                    "timestamp": override.timestamp,
                    "original_grain": override.original_suggestion.get("potential_grain", [])
                }
                
                break
        
        return suggestions
    
    def _apply_relationship_override(self, suggestions: ModelingSuggestions, override: UserOverride) -> ModelingSuggestions:
        """Apply user override to relationship suggestions."""
        # This would be used when working with star schema objects
        # For now, just log the override for future schema generation
        logger.info(f"Relationship override recorded: {override.user_reasoning}")
        return suggestions
    
    def _recalculate_confidence_with_override(self, suggestions: ModelingSuggestions, override: UserOverride) -> float:
        """Recalculate overall confidence considering user override impact."""
        # Get all current confidence scores
        all_confidences = []
        
        if suggestions.fact_tables:
            all_confidences.extend([ft.confidence_score for ft in suggestions.fact_tables])
        if suggestions.dimensions:
            all_confidences.extend([d.confidence_score for d in suggestions.dimensions])
        if suggestions.time_dimension:
            all_confidences.append(suggestions.time_dimension.confidence_score)
        
        if not all_confidences:
            return 0.0
        
        # Calculate base confidence
        base_confidence = sum(all_confidences) / len(all_confidences)
        
        # Apply override impact (user overrides generally increase confidence in human judgment)
        user_override_boost = 0.1 if override.confidence_impact > 0 else -0.05
        
        return min(1.0, max(0.0, base_confidence + user_override_boost))
    
    async def validate_grain_definition(self, fact_table: FactTableSuggestion, proposed_grain: List[str], 
                                       profile: DataProfile) -> GrainValidationResult:
        """
        Validate grain definition using LLM understanding with rule-based fallback.
        
        Args:
            fact_table: FactTableSuggestion object
            proposed_grain: List of column names for the grain
            profile: DataProfile for validation context
            
        Returns:
            GrainValidationResult with validation details
        """
        logger.info(f"Validating grain definition for fact table '{fact_table.table_name}'")
        
        # Try LLM validation first
        if self.groq_service.is_available():
            try:
                llm_result = await self._get_llm_grain_validation(fact_table, proposed_grain, profile)
                if llm_result:
                    return llm_result
            except Exception as e:
                logger.warning(f"LLM grain validation failed: {str(e)}")
        
        # Fallback to rule-based validation
        return self._get_rule_based_grain_validation(fact_table, proposed_grain, profile)
    
    async def _get_llm_grain_validation(self, fact_table: FactTableSuggestion, 
                                       proposed_grain: List[str], profile: DataProfile) -> Optional[GrainValidationResult]:
        """Get grain validation from LLM."""
        try:
            # Prepare context for LLM
            fact_context = {
                "table_name": fact_table.table_name,
                "measures": fact_table.measures,
                "business_context": fact_table.business_context,
                "current_grain": fact_table.potential_grain,
                "proposed_grain": proposed_grain
            }
            
            column_context = {}
            for col_name in proposed_grain:
                if col_name in profile.column_profiles:
                    col_profile = profile.column_profiles[col_name]
                    column_context[col_name] = {
                        "data_type": col_profile.data_type,
                        "cardinality": col_profile.cardinality.unique_count,
                        "null_percentage": col_profile.null_percentage,
                        "sample_values": col_profile.sample_values[:5]
                    }
            
            llm_response = await self.groq_service.validate_grain_definition(fact_context, column_context)
            
            if llm_response.suggestions:
                validation_data = llm_response.suggestions[0]
                
                return GrainValidationResult(
                    is_valid=validation_data.get("is_valid", False),
                    confidence_score=llm_response.confidence_score,
                    validation_errors=validation_data.get("errors", []),
                    validation_warnings=validation_data.get("warnings", []),
                    llm_reasoning=llm_response.reasoning,
                    suggested_improvements=validation_data.get("improvements", [])
                )
            
        except Exception as e:
            logger.warning(f"LLM grain validation failed: {str(e)}")
        
        return None
    
    def _get_rule_based_grain_validation(self, fact_table: FactTableSuggestion, 
                                        proposed_grain: List[str], profile: DataProfile) -> GrainValidationResult:
        """Get grain validation using rule-based analysis."""
        errors = []
        warnings = []
        suggested_improvements = []
        
        # Check if grain columns exist in the dataset
        available_columns = set(profile.column_profiles.keys())
        missing_columns = set(proposed_grain) - available_columns
        if missing_columns:
            errors.append(f"Grain columns not found in dataset: {', '.join(missing_columns)}")
        
        # Validate grain columns
        valid_grain_columns = [col for col in proposed_grain if col in available_columns]
        
        if not valid_grain_columns:
            errors.append("No valid grain columns specified")
            return GrainValidationResult(
                is_valid=False,
                confidence_score=0.0,
                validation_errors=errors,
                validation_warnings=warnings,
                llm_reasoning="Rule-based validation: No valid grain columns found",
                suggested_improvements=["Specify at least one valid column for the grain definition"]
            )
        
        # Check cardinality of grain columns
        total_combinations = 1
        for col_name in valid_grain_columns:
            col_profile = profile.column_profiles[col_name]
            
            # High null percentage in grain columns is problematic
            if col_profile.null_percentage > 10.0:
                warnings.append(f"Grain column '{col_name}' has {col_profile.null_percentage:.1f}% null values")
            
            # Very low cardinality might indicate the grain is too coarse
            if col_profile.cardinality.level == CardinalityLevel.LOW:
                warnings.append(f"Grain column '{col_name}' has low cardinality ({col_profile.cardinality.unique_count} unique values)")
            
            total_combinations *= col_profile.cardinality.unique_count
        
        # Check if grain is too fine or too coarse
        if total_combinations > profile.row_count * 0.9:
            warnings.append("Grain definition may be too fine (approaching one row per grain)")
            suggested_improvements.append("Consider using fewer or higher-level grain columns")
        elif total_combinations < profile.row_count * 0.1:
            warnings.append("Grain definition may be too coarse (many rows per grain)")
            suggested_improvements.append("Consider adding more specific grain columns")
        
        # Check if grain columns are appropriate for a fact table
        for col_name in valid_grain_columns:
            col_profile = profile.column_profiles[col_name]
            if col_profile.data_type == ColumnType.NUMERIC and col_name in fact_table.measures:
                errors.append(f"Grain column '{col_name}' is also defined as a measure - this is typically incorrect")
        
        # Calculate confidence score
        confidence_factors = []
        
        # Factor 1: All grain columns exist and are valid
        if not missing_columns:
            confidence_factors.append(0.3)
        else:
            confidence_factors.append(0.0)
        
        # Factor 2: Reasonable cardinality
        if profile.row_count * 0.1 <= total_combinations <= profile.row_count * 0.9:
            confidence_factors.append(0.3)
        else:
            confidence_factors.append(0.1)
        
        # Factor 3: Low null percentages
        avg_null_pct = sum(profile.column_profiles[col].null_percentage 
                          for col in valid_grain_columns) / len(valid_grain_columns)
        if avg_null_pct < 5.0:
            confidence_factors.append(0.2)
        elif avg_null_pct < 15.0:
            confidence_factors.append(0.1)
        else:
            confidence_factors.append(0.0)
        
        # Factor 4: No overlap with measures
        measure_overlap = set(valid_grain_columns) & set(fact_table.measures)
        if not measure_overlap:
            confidence_factors.append(0.2)
        else:
            confidence_factors.append(0.0)
        
        confidence_score = sum(confidence_factors)
        is_valid = len(errors) == 0 and confidence_score > 0.5
        
        reasoning = f"Rule-based grain validation: {len(valid_grain_columns)} valid grain columns, "
        reasoning += f"{total_combinations} potential combinations, confidence: {confidence_score:.2f}"
        
        return GrainValidationResult(
            is_valid=is_valid,
            confidence_score=confidence_score,
            validation_errors=errors,
            validation_warnings=warnings,
            llm_reasoning=reasoning,
            suggested_improvements=suggested_improvements
        )
    
    async def generate_schema_refinement_suggestions(self, schema: StarSchema, 
                                                   profile: DataProfile) -> List[SchemaRefinementSuggestion]:
        """
        Generate LLM-powered suggestions for schema refinement and improvement.
        
        Args:
            schema: Current StarSchema object
            profile: DataProfile for context
            
        Returns:
            List of SchemaRefinementSuggestion objects
        """
        logger.info(f"Generating schema refinement suggestions for '{schema.schema_name}'")
        
        suggestions = []
        
        # Try LLM suggestions first
        if self.groq_service.is_available():
            try:
                llm_suggestions = await self._get_llm_refinement_suggestions(schema, profile)
                suggestions.extend(llm_suggestions)
            except Exception as e:
                logger.warning(f"LLM refinement suggestions failed: {str(e)}")
        
        # Add rule-based suggestions
        rule_suggestions = self._get_rule_based_refinement_suggestions(schema, profile)
        suggestions.extend(rule_suggestions)
        
        # Sort by confidence score
        suggestions.sort(key=lambda x: x.confidence_score, reverse=True)
        
        return suggestions
    
    async def _get_llm_refinement_suggestions(self, schema: StarSchema, 
                                            profile: DataProfile) -> List[SchemaRefinementSuggestion]:
        """Get schema refinement suggestions from LLM."""
        try:
            # Prepare schema context
            schema_context = {
                "schema_name": schema.schema_name,
                "fact_tables": [
                    {
                        "name": ft.name,
                        "measures": ft.measures,
                        "grain": ft.grain,
                        "foreign_keys": ft.foreign_keys
                    } for ft in schema.fact_tables
                ],
                "dimension_tables": [
                    {
                        "name": dt.name,
                        "type": dt.dimension_type,
                        "attributes": dt.attributes,
                        "primary_key": dt.primary_key
                    } for dt in schema.dimension_tables
                ],
                "relationships": [
                    {
                        "from_table": rel.from_table,
                        "from_column": rel.from_column,
                        "to_table": rel.to_table,
                        "to_column": rel.to_column,
                        "type": rel.relationship_type
                    } for rel in schema.relationships
                ]
            }
            
            # Prepare data context
            data_context = {
                "source_name": profile.source_name,
                "row_count": profile.row_count,
                "column_count": profile.column_count,
                "unused_columns": [col for col in profile.column_profiles.keys() 
                                 if not self._is_column_used_in_schema(col, schema)]
            }
            
            llm_response = await self.groq_service.suggest_schema_refinements(schema_context, data_context)
            
            suggestions = []
            for suggestion_data in llm_response.suggestions:
                suggestion = SchemaRefinementSuggestion(
                    refinement_type=suggestion_data.get("refinement_type", "general"),
                    target_element=suggestion_data.get("target_element", ""),
                    suggestion=suggestion_data.get("suggestion", ""),
                    reasoning=suggestion_data.get("reasoning", llm_response.reasoning),
                    confidence_score=suggestion_data.get("confidence_score", llm_response.confidence_score),
                    implementation_steps=suggestion_data.get("implementation_steps", [])
                )
                suggestions.append(suggestion)
            
            return suggestions
            
        except Exception as e:
            logger.warning(f"LLM schema refinement failed: {str(e)}")
            return []
    
    def _get_rule_based_refinement_suggestions(self, schema: StarSchema, 
                                             profile: DataProfile) -> List[SchemaRefinementSuggestion]:
        """Get schema refinement suggestions using rule-based analysis."""
        suggestions = []
        
        # Check for unused columns that could be dimensions
        used_columns = set()
        for ft in schema.fact_tables:
            used_columns.update(ft.measures)
            used_columns.update(ft.grain)
        for dt in schema.dimension_tables:
            used_columns.update(dt.attributes)
            if dt.primary_key:
                used_columns.add(dt.primary_key)
        
        unused_columns = set(profile.column_profiles.keys()) - used_columns
        
        for col_name in unused_columns:
            col_profile = profile.column_profiles[col_name]
            
            # Suggest adding categorical columns as dimension attributes
            if (col_profile.data_type == ColumnType.CATEGORICAL and 
                col_profile.cardinality.level == CardinalityLevel.LOW):
                
                suggestions.append(SchemaRefinementSuggestion(
                    refinement_type="add_dimension_attribute",
                    target_element=col_name,
                    suggestion=f"Consider adding '{col_name}' as a dimension attribute",
                    reasoning=f"Column '{col_name}' is categorical with low cardinality ({col_profile.cardinality.unique_count} values), suitable for dimensional analysis",
                    confidence_score=0.7,
                    implementation_steps=[
                        f"Add '{col_name}' to an existing dimension table",
                        "Or create a new dimension table if it represents a distinct business concept"
                    ]
                ))
            
            # Suggest adding numeric columns as measures
            elif (col_profile.data_type == ColumnType.NUMERIC and 
                  col_profile.null_percentage < 20.0):
                
                suggestions.append(SchemaRefinementSuggestion(
                    refinement_type="add_measure",
                    target_element=col_name,
                    suggestion=f"Consider adding '{col_name}' as a fact table measure",
                    reasoning=f"Column '{col_name}' is numeric with low null percentage ({col_profile.null_percentage:.1f}%), suitable as a measure",
                    confidence_score=0.6,
                    implementation_steps=[
                        f"Add '{col_name}' to the measures list of the appropriate fact table",
                        "Verify the column represents a quantifiable business metric"
                    ]
                ))
        
        # Check for missing time dimension
        has_time_dimension = any(dt.dimension_type == DimensionType.TIME for dt in schema.dimension_tables)
        date_columns = [col for col, prof in profile.column_profiles.items() 
                       if prof.data_type == ColumnType.DATE]
        
        if not has_time_dimension and date_columns:
            suggestions.append(SchemaRefinementSuggestion(
                refinement_type="add_time_dimension",
                target_element=date_columns[0],
                suggestion="Consider adding a time dimension for temporal analysis",
                reasoning=f"Date columns detected ({', '.join(date_columns)}) but no time dimension in schema",
                confidence_score=0.8,
                implementation_steps=[
                    f"Create a time dimension based on '{date_columns[0]}'",
                    "Add time hierarchies (Year, Quarter, Month, Day)",
                    "Link fact table to time dimension via foreign key"
                ]
            ))
        
        # Check for grain definition issues
        for ft in schema.fact_tables:
            if not ft.grain:
                suggestions.append(SchemaRefinementSuggestion(
                    refinement_type="define_grain",
                    target_element=ft.name,
                    suggestion=f"Define explicit grain for fact table '{ft.name}'",
                    reasoning="Fact tables should have clearly defined grain for data integrity and query performance",
                    confidence_score=0.9,
                    implementation_steps=[
                        "Identify the lowest level of detail in the fact table",
                        "Specify the combination of dimensions that uniquely identify each fact row",
                        "Validate grain definition against actual data"
                    ]
                ))
        
        return suggestions
    
    def _is_column_used_in_schema(self, column_name: str, schema: StarSchema) -> bool:
        """Check if a column is used anywhere in the schema."""
        # Check fact tables
        for ft in schema.fact_tables:
            if column_name in ft.measures or column_name in ft.grain:
                return True
            for fk in ft.foreign_keys:
                if column_name == fk.get("column"):
                    return True
        
        # Check dimension tables
        for dt in schema.dimension_tables:
            if column_name in dt.attributes or column_name == dt.primary_key:
                return True
        
        return False
    
    async def generate_modeling_decision_explanation(self, suggestions: ModelingSuggestions, 
                                                   decision_context: Dict[str, Any]) -> str:
        """
        Generate comprehensive explanation for modeling decisions using LLM.
        
        Args:
            suggestions: ModelingSuggestions object
            decision_context: Context about the decision being explained
            
        Returns:
            Detailed explanation string
        """
        logger.info("Generating modeling decision explanation")
        
        # Try LLM explanation first
        if self.groq_service.is_available():
            try:
                llm_explanation = await self._get_llm_decision_explanation(suggestions, decision_context)
                if llm_explanation:
                    return llm_explanation
            except Exception as e:
                logger.warning(f"LLM decision explanation failed: {str(e)}")
        
        # Fallback to rule-based explanation
        return self._get_rule_based_decision_explanation(suggestions, decision_context)
    
    async def _get_llm_decision_explanation(self, suggestions: ModelingSuggestions, 
                                          decision_context: Dict[str, Any]) -> Optional[str]:
        """Get decision explanation from LLM."""
        try:
            # Prepare context for explanation
            explanation_context = {
                "decision_type": decision_context.get("decision_type", "general"),
                "fact_tables": [
                    {
                        "name": ft.table_name,
                        "confidence": ft.confidence_score,
                        "reasoning": ft.reasoning,
                        "source": ft.source_type
                    } for ft in suggestions.fact_tables
                ],
                "dimensions": [
                    {
                        "name": d.dimension_name,
                        "confidence": d.confidence_score,
                        "reasoning": d.reasoning,
                        "source": d.source_type
                    } for d in suggestions.dimensions
                ],
                "overrides": [
                    {
                        "type": override.override_type,
                        "reasoning": override.user_reasoning
                    } for override in (suggestions.user_overrides or [])
                ],
                "overall_confidence": suggestions.overall_confidence,
                "llm_available": suggestions.llm_available
            }
            
            llm_response = await self.groq_service.explain_modeling_decisions(explanation_context)
            
            if llm_response.content:
                return llm_response.content
            
        except Exception as e:
            logger.warning(f"LLM decision explanation failed: {str(e)}")
        
        return None
    
    def _get_rule_based_decision_explanation(self, suggestions: ModelingSuggestions, 
                                           decision_context: Dict[str, Any]) -> str:
        """Generate rule-based decision explanation."""
        explanation_parts = []
        
        # Overall approach explanation
        if suggestions.llm_available:
            explanation_parts.append("This dimensional model was created using a combination of AI-powered analysis and rule-based validation.")
        else:
            explanation_parts.append("This dimensional model was created using rule-based analysis due to AI service unavailability.")
        
        # Fact table decisions
        if suggestions.fact_tables:
            explanation_parts.append(f"\n**Fact Table Analysis ({len(suggestions.fact_tables)} suggestions):**")
            for ft in suggestions.fact_tables:
                confidence_desc = "high" if ft.confidence_score > 0.7 else "medium" if ft.confidence_score > 0.4 else "low"
                explanation_parts.append(f"- '{ft.table_name}': {confidence_desc} confidence ({ft.confidence_score:.2f})")
                explanation_parts.append(f"  Reasoning: {ft.reasoning}")
                if ft.source_type == "user_override":
                    explanation_parts.append(f"  Note: Modified by user override")
        
        # Dimension decisions
        if suggestions.dimensions:
            explanation_parts.append(f"\n**Dimension Analysis ({len(suggestions.dimensions)} suggestions):**")
            for dim in suggestions.dimensions:
                confidence_desc = "high" if dim.confidence_score > 0.7 else "medium" if dim.confidence_score > 0.4 else "low"
                explanation_parts.append(f"- '{dim.dimension_name}': {confidence_desc} confidence ({dim.confidence_score:.2f})")
                explanation_parts.append(f"  Type: {dim.dimension_type}, Reasoning: {dim.reasoning}")
                if dim.source_type == "user_override":
                    explanation_parts.append(f"  Note: Modified by user override")
        
        # Time dimension
        if suggestions.time_dimension:
            explanation_parts.append(f"\n**Time Dimension:**")
            explanation_parts.append(f"- Primary date column: '{suggestions.time_dimension.primary_date_column}'")
            explanation_parts.append(f"- Confidence: {suggestions.time_dimension.confidence_score:.2f}")
            explanation_parts.append(f"- Reasoning: {suggestions.time_dimension.reasoning}")
        
        # User overrides
        if suggestions.user_overrides:
            explanation_parts.append(f"\n**User Overrides ({len(suggestions.user_overrides)}):**")
            for override in suggestions.user_overrides:
                explanation_parts.append(f"- {override.override_type}: {override.user_reasoning}")
        
        # Overall confidence explanation
        confidence_desc = "high" if suggestions.overall_confidence > 0.7 else "medium" if suggestions.overall_confidence > 0.4 else "low"
        explanation_parts.append(f"\n**Overall Assessment:**")
        explanation_parts.append(f"Model confidence: {confidence_desc} ({suggestions.overall_confidence:.2f})")
        explanation_parts.append(f"Analysis notes: {suggestions.analysis_notes}")
        
        return "\n".join(explanation_parts)

    async def suggest_dimensional_model(self, data_profile: Dict[str, Any]) -> Dict[str, Any]:
        """
        Wrapper method for backward compatibility with tests.
        Converts data profile dict to DataProfile object and returns results in expected format.
        """
        try:
            # Convert dict to DataProfile object (simplified for testing)
            from .data_profiler import DataProfile, ColumnProfile, ColumnType, CardinalityLevel, CardinalityInfo
            
            # Create column profiles from the input data
            column_profiles = {}
            for col_name, col_data in data_profile.get("column_profiles", {}).items():
                # Create cardinality object
                cardinality = CardinalityInfo(
                    unique_count=col_data.get("unique_count", 0),
                    total_count=col_data.get("total_count", 0),
                    cardinality_ratio=col_data.get("cardinality_ratio", 0.0),
                    level=CardinalityLevel(col_data.get("cardinality_level", "low")),
                    top_values=col_data.get("sample_values", [])[:5]
                )
                
                # Map data type
                data_type_str = col_data.get("data_type", "string").lower()
                if data_type_str in ["integer", "float", "numeric"]:
                    data_type = ColumnType.NUMERIC
                elif data_type_str in ["date", "datetime", "timestamp"]:
                    data_type = ColumnType.DATE
                else:
                    data_type = ColumnType.CATEGORICAL
                
                # Create column profile
                column_profile = ColumnProfile(
                    name=col_name,
                    data_type=data_type,
                    cardinality=cardinality,
                    null_count=col_data.get("null_count", 0),
                    null_percentage=col_data.get("null_percentage", 0.0),
                    unique_values=col_data.get("sample_values", [])
                )
                column_profiles[col_name] = column_profile
            
            # Create DataProfile object
            profile = DataProfile(
                source_name=data_profile.get("source_name", "test_dataset"),
                source_type="test",
                row_count=data_profile.get("row_count", 0),
                column_count=data_profile.get("column_count", 0),
                column_profiles=column_profiles,
                data_quality_score=85.0,  # Default for testing
                memory_usage_mb=10.0  # Default for testing
            )
            
            # Generate suggestions using the actual method
            suggestions = await self.generate_modeling_suggestions(profile)
            
            # Convert to expected format
            return {
                "fallback_used": not suggestions.llm_available,
                "error_message": "" if suggestions.llm_available else "LLM service unavailable, using rule-based analysis",
                "suggestions": {
                    "fact_tables": [
                        {
                            "table_name": ft.table_name,
                            "measures": ft.measures,
                            "confidence_score": ft.confidence_score,
                            "reasoning": ft.reasoning
                        } for ft in suggestions.fact_tables
                    ],
                    "dimensions": [
                        {
                            "dimension_name": dim.dimension_name,
                            "attributes": dim.attributes,
                            "confidence_score": dim.confidence_score,
                            "reasoning": dim.reasoning
                        } for dim in suggestions.dimensions
                    ]
                }
            }
            
        except Exception as e:
            logger.error(f"Error in suggest_dimensional_model: {str(e)}")
            # Return fallback response
            return {
                "fallback_used": True,
                "error_message": str(e),
                "suggestions": {
                    "fact_tables": [],
                    "dimensions": []
                }
            }


# Global instance
modeling_engine = ModelingEngine()