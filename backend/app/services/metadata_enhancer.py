"""
Metadata Enhancement Service for generating intelligent column descriptions.

This service uses LLM to analyze data profiles and generate comprehensive
metadata including semantic meaning, business context, and data quality insights.
"""

import logging
from typing import Dict, List, Optional, Any
from datetime import datetime
from enum import Enum
from pydantic import BaseModel, Field

from app.services.data_profiler import DataProfile, ColumnProfile, ColumnType
from app.services.groq_service import GroqService

logger = logging.getLogger(__name__)


class SemanticType(str, Enum):
    """Semantic types for columns based on business meaning."""
    IDENTIFIER = "identifier"
    MEASURE = "measure"
    DIMENSION = "dimension"
    DATE_TIME = "date_time"
    CATEGORY = "category"
    TEXT_CONTENT = "text_content"
    FLAG = "flag"
    FOREIGN_KEY = "foreign_key"
    UNKNOWN = "unknown"


class BusinessContext(str, Enum):
    """Business context categories for columns."""
    CUSTOMER = "customer"
    PRODUCT = "product"
    TRANSACTION = "transaction"
    FINANCIAL = "financial"
    OPERATIONAL = "operational"
    TEMPORAL = "temporal"
    GEOGRAPHIC = "geographic"
    SYSTEM = "system"
    UNKNOWN = "unknown"


class DataQualityInsight(BaseModel):
    """Data quality insights for a column."""
    quality_score: float = Field(..., description="Quality score from 0-100")
    issues: List[str] = Field(default_factory=list, description="Identified quality issues")
    recommendations: List[str] = Field(default_factory=list, description="Improvement recommendations")
    completeness: float = Field(..., description="Completeness percentage")
    consistency: float = Field(..., description="Consistency score")


class ColumnMetadata(BaseModel):
    """Enhanced metadata for a single column."""
    name: str = Field(..., description="Column name")
    display_name: str = Field(..., description="Human-readable display name")
    description: str = Field(..., description="Comprehensive description")
    semantic_type: SemanticType = Field(..., description="Semantic type classification")
    business_context: BusinessContext = Field(..., description="Business context category")
    
    # Technical metadata
    data_type: ColumnType = Field(..., description="Technical data type")
    is_nullable: bool = Field(..., description="Whether column allows nulls")
    is_unique: bool = Field(..., description="Whether column values are unique")
    
    # Business metadata
    business_rules: List[str] = Field(default_factory=list, description="Business rules and constraints")
    relationships: List[str] = Field(default_factory=list, description="Relationships to other columns/tables")
    examples: List[str] = Field(default_factory=list, description="Example values with context")
    
    # Data quality
    quality_insights: DataQualityInsight = Field(..., description="Data quality analysis")
    
    # LLM metadata
    confidence_score: float = Field(..., description="Confidence in metadata accuracy")
    generated_by: str = Field(..., description="Source of metadata generation")
    generation_timestamp: str = Field(..., description="When metadata was generated")


class EnhancedDataProfile(BaseModel):
    """Data profile enhanced with LLM-generated metadata."""
    model_config = {"arbitrary_types_allowed": True}
    
    source_name: str = Field(..., description="Name of the data source")
    original_profile: DataProfile = Field(..., description="Original data profile")
    
    # Enhanced metadata
    column_metadata: Dict[str, ColumnMetadata] = Field(..., description="Enhanced column metadata")
    
    # Dataset-level insights
    dataset_description: str = Field(..., description="Overall dataset description")
    business_domain: str = Field(..., description="Identified business domain")
    suggested_use_cases: List[str] = Field(default_factory=list, description="Suggested analytical use cases")
    data_lineage_hints: List[str] = Field(default_factory=list, description="Potential data lineage information")
    
    # Enhancement metadata
    enhancement_timestamp: str = Field(..., description="When enhancement was performed")
    llm_available: bool = Field(..., description="Whether LLM was available for enhancement")
    overall_confidence: float = Field(..., description="Overall confidence in enhancements")


class MetadataEnhancer:
    """
    Service for enhancing data profiles with LLM-generated metadata.
    
    Analyzes data profiles and generates comprehensive metadata including
    semantic types, business context, and data quality insights.
    """
    
    def __init__(self):
        """Initialize the metadata enhancer."""
        self.groq_service = GroqService()
        
    async def enhance_profile(self, data_profile: DataProfile, 
                            context_hints: Optional[Dict[str, Any]] = None) -> EnhancedDataProfile:
        """
        Enhance a data profile with LLM-generated metadata.
        
        Args:
            data_profile: Original data profile to enhance
            context_hints: Optional context hints from user
            
        Returns:
            Enhanced data profile with comprehensive metadata
        """
        logger.info(f"Enhancing metadata for profile: {data_profile.source_name}")
        logger.info(f"Total columns to enhance: {len(data_profile.column_profiles)}")
        
        # Generate column metadata
        column_metadata = {}
        llm_failures = 0
        
        for col_name, col_profile in data_profile.column_profiles.items():
            try:
                metadata = await self._generate_column_metadata(
                    col_profile, data_profile, context_hints
                )
                column_metadata[col_name] = metadata
                
                # Track LLM failures
                if metadata.generated_by == "fallback":
                    llm_failures += 1
                    
            except Exception as e:
                logger.error(f"Failed to generate metadata for column {col_name}: {str(e)}")
                # Create fallback metadata
                column_metadata[col_name] = self._create_fallback_metadata(col_profile)
                llm_failures += 1
        
        # Generate dataset-level insights
        try:
            dataset_insights = await self._generate_dataset_insights(
                data_profile, column_metadata, context_hints
            )
        except Exception as e:
            logger.error(f"Failed to generate dataset insights: {str(e)}")
            dataset_insights = self._generate_rule_based_dataset_insights(data_profile, column_metadata)
        
        # Calculate overall confidence
        overall_confidence = self._calculate_overall_confidence(column_metadata)
        
        # Adjust confidence based on LLM failures
        if llm_failures > 0:
            failure_ratio = llm_failures / len(column_metadata)
            overall_confidence *= (1 - failure_ratio * 0.5)  # Reduce confidence by up to 50%
        
        logger.info(f"Metadata enhancement completed for {data_profile.source_name}: "
                   f"{len(column_metadata)} columns processed (expected {len(data_profile.column_profiles)}), "
                   f"{llm_failures} LLM failures, "
                   f"overall confidence: {overall_confidence:.2f}")
        
        # Verify all columns were enhanced
        if len(column_metadata) != len(data_profile.column_profiles):
            logger.warning(f"Column count mismatch! Expected {len(data_profile.column_profiles)}, got {len(column_metadata)}")
            missing_columns = set(data_profile.column_profiles.keys()) - set(column_metadata.keys())
            logger.warning(f"Missing columns: {missing_columns}")
            
            # Create fallback metadata for any missing columns
            for col_name in missing_columns:
                logger.warning(f"Creating fallback metadata for missing column: {col_name}")
                col_profile = data_profile.column_profiles[col_name]
                column_metadata[col_name] = self._create_fallback_metadata(col_profile)
                llm_failures += 1
            
            # Recalculate overall confidence
            overall_confidence = self._calculate_overall_confidence(column_metadata)
            if llm_failures > 0:
                failure_ratio = llm_failures / len(column_metadata)
                overall_confidence *= (1 - failure_ratio * 0.5)
        
        return EnhancedDataProfile(
            source_name=data_profile.source_name,
            original_profile=data_profile,
            column_metadata=column_metadata,
            dataset_description=dataset_insights["description"],
            business_domain=dataset_insights["domain"],
            suggested_use_cases=dataset_insights["use_cases"],
            data_lineage_hints=dataset_insights["lineage_hints"],
            enhancement_timestamp=datetime.now().isoformat(),
            llm_available=self.groq_service.is_available(),
            overall_confidence=overall_confidence
        )
    
    async def _generate_column_metadata(self, col_profile: ColumnProfile, 
                                      data_profile: DataProfile,
                                      context_hints: Optional[Dict[str, Any]] = None) -> ColumnMetadata:
        """Generate comprehensive metadata for a single column."""
        
        if self.groq_service.is_available():
            return await self._generate_llm_metadata(col_profile, data_profile, context_hints)
        else:
            return self._generate_rule_based_metadata(col_profile, data_profile)
    
    async def _generate_llm_metadata(self, col_profile: ColumnProfile,
                                   data_profile: DataProfile,
                                   context_hints: Optional[Dict[str, Any]] = None) -> ColumnMetadata:
        """Generate metadata using LLM analysis."""
        
        # Prepare context for LLM
        context = self._prepare_llm_context(col_profile, data_profile, context_hints)
        
        # Create LLM prompt
        prompt = f"""
Analyze this data column and provide comprehensive metadata:

Column Name: {col_profile.name}
Data Type: {col_profile.data_type.value}
Sample Values: {col_profile.sample_values[:10]}
Null Percentage: {col_profile.null_percentage:.1f}%
Unique Values: {col_profile.cardinality.unique_count}
Cardinality Level: {col_profile.cardinality.level.value}

Dataset Context:
- Source: {data_profile.source_name}
- Total Columns: {data_profile.column_count}
- Total Rows: {data_profile.row_count}

Other Columns in Dataset: {list(data_profile.column_profiles.keys())[:10]}

IMPORTANT: Use only these exact values for semantic_type:
- identifier, measure, dimension, date_time, category, text_content, flag, foreign_key, unknown

IMPORTANT: Use only these exact values for business_context:
- customer, product, transaction, financial, operational, temporal, geographic, system, unknown

Provide a valid JSON response with these exact keys:
{{
    "display_name": "Business friendly name",
    "description": "Clear description in 2-3 sentences",
    "semantic_type": "one of the allowed values above",
    "business_context": "one of the allowed values above", 
    "business_rules": ["rule1", "rule2"],
    "relationships": ["relationship1", "relationship2"],
    "quality_issues": ["issue1", "issue2"],
    "quality_recommendations": ["recommendation1", "recommendation2"]
}}

Respond with ONLY the JSON object, no additional text.
        """
        try:
            # Use asyncio.wait_for to add an additional timeout layer
            import asyncio
            response = await asyncio.wait_for(
                self.groq_service.generate_response(prompt),
                timeout=45.0  # 45 seconds timeout for individual column
            )
            llm_data = self._parse_llm_response(response)
            
            # Create quality insights
            quality_insights = DataQualityInsight(
                quality_score=self._calculate_quality_score(col_profile),
                issues=llm_data.get("quality_issues", []),
                recommendations=llm_data.get("quality_recommendations", []),
                completeness=100 - col_profile.null_percentage,
                consistency=self._calculate_consistency_score(col_profile)
            )
            
            return ColumnMetadata(
                name=col_profile.name,
                display_name=llm_data.get("display_name", col_profile.name.replace("_", " ").title()),
                description=llm_data.get("description", f"Column containing {col_profile.data_type.value} data"),
                semantic_type=SemanticType(llm_data.get("semantic_type", "unknown")),
                business_context=BusinessContext(llm_data.get("business_context", "unknown")),
                data_type=col_profile.data_type,
                is_nullable=col_profile.null_percentage > 0,
                is_unique=col_profile.cardinality.cardinality_ratio > 0.95,
                business_rules=llm_data.get("business_rules", []),
                relationships=llm_data.get("relationships", []),
                examples=[str(val) for val in col_profile.sample_values[:5]],
                quality_insights=quality_insights,
                confidence_score=0.85,  # High confidence for LLM-generated
                generated_by="llm",
                generation_timestamp=datetime.now().isoformat()
            )
            
        except asyncio.TimeoutError:
            logger.warning(f"LLM metadata generation timed out for column {col_profile.name}, falling back to rule-based")
            return self._generate_rule_based_metadata(col_profile, data_profile)
        except Exception as e:
            logger.error(f"LLM metadata generation failed: {str(e)}")
            return self._generate_rule_based_metadata(col_profile, data_profile)
    
    def _generate_rule_based_metadata(self, col_profile: ColumnProfile,
                                    data_profile: DataProfile) -> ColumnMetadata:
        """Generate metadata using rule-based analysis."""
        
        # Determine semantic type based on rules
        semantic_type = self._classify_semantic_type(col_profile)
        business_context = self._classify_business_context(col_profile, semantic_type)
        
        # Generate description
        description = self._generate_rule_based_description(col_profile, semantic_type)
        
        # Create quality insights
        quality_insights = DataQualityInsight(
            quality_score=self._calculate_quality_score(col_profile),
            issues=self._identify_quality_issues(col_profile),
            recommendations=self._generate_quality_recommendations(col_profile),
            completeness=100 - col_profile.null_percentage,
            consistency=self._calculate_consistency_score(col_profile)
        )
        
        return ColumnMetadata(
            name=col_profile.name,
            display_name=col_profile.name.replace("_", " ").title(),
            description=description,
            semantic_type=semantic_type,
            business_context=business_context,
            data_type=col_profile.data_type,
            is_nullable=col_profile.null_percentage > 0,
            is_unique=col_profile.cardinality.cardinality_ratio > 0.95,
            business_rules=self._generate_business_rules(col_profile, semantic_type),
            relationships=self._identify_relationships(col_profile, data_profile),
            examples=[str(val) for val in col_profile.sample_values[:5]],
            quality_insights=quality_insights,
            confidence_score=0.65,  # Lower confidence for rule-based
            generated_by="rule_based",
            generation_timestamp=datetime.now().isoformat()
        )
    
    def _classify_semantic_type(self, col_profile: ColumnProfile) -> SemanticType:
        """Classify semantic type based on column characteristics."""
        name_lower = col_profile.name.lower()
        
        # Check for identifiers
        if any(keyword in name_lower for keyword in ["id", "key", "uuid", "guid"]):
            return SemanticType.IDENTIFIER
        
        # Check for measures
        if col_profile.data_type == ColumnType.NUMERIC:
            if any(keyword in name_lower for keyword in ["amount", "price", "cost", "value", "total", "sum", "count", "quantity"]):
                return SemanticType.MEASURE
        
        # Check for dates
        if col_profile.data_type == ColumnType.DATE:
            return SemanticType.DATE_TIME
        
        # Check for flags/booleans
        if col_profile.data_type == ColumnType.BOOLEAN or col_profile.cardinality.unique_count <= 2:
            return SemanticType.FLAG
        
        # Check for categories
        if col_profile.data_type == ColumnType.CATEGORICAL:
            return SemanticType.CATEGORY
        
        # Check for text content
        if col_profile.data_type == ColumnType.TEXT:
            return SemanticType.TEXT_CONTENT
        
        # Check for dimensions (categorical with reasonable cardinality)
        if col_profile.cardinality.unique_count < col_profile.cardinality.total_count * 0.5:
            return SemanticType.DIMENSION
        
        return SemanticType.UNKNOWN
    
    def _classify_business_context(self, col_profile: ColumnProfile, semantic_type: SemanticType) -> BusinessContext:
        """Classify business context based on column name and type."""
        name_lower = col_profile.name.lower()
        
        # Customer context
        if any(keyword in name_lower for keyword in ["customer", "client", "user", "person", "contact"]):
            return BusinessContext.CUSTOMER
        
        # Product context
        if any(keyword in name_lower for keyword in ["product", "item", "sku", "inventory", "catalog"]):
            return BusinessContext.PRODUCT
        
        # Transaction context
        if any(keyword in name_lower for keyword in ["order", "transaction", "sale", "purchase", "payment"]):
            return BusinessContext.TRANSACTION
        
        # Financial context
        if any(keyword in name_lower for keyword in ["amount", "price", "cost", "revenue", "profit", "tax"]):
            return BusinessContext.FINANCIAL
        
        # Temporal context
        if semantic_type == SemanticType.DATE_TIME or any(keyword in name_lower for keyword in ["date", "time", "created", "updated"]):
            return BusinessContext.TEMPORAL
        
        # Geographic context
        if any(keyword in name_lower for keyword in ["address", "city", "state", "country", "zip", "location"]):
            return BusinessContext.GEOGRAPHIC
        
        # System context
        if any(keyword in name_lower for keyword in ["id", "key", "status", "flag", "created_by", "updated_by"]):
            return BusinessContext.SYSTEM
        
        return BusinessContext.UNKNOWN
    
    def _generate_rule_based_description(self, col_profile: ColumnProfile, semantic_type: SemanticType) -> str:
        """Generate a description based on rules."""
        name = col_profile.name.replace("_", " ").title()
        data_type = col_profile.data_type.value
        
        if semantic_type == SemanticType.IDENTIFIER:
            return f"{name} serves as a unique identifier with {data_type} values."
        elif semantic_type == SemanticType.MEASURE:
            return f"{name} is a numeric measure containing {data_type} values for quantitative analysis."
        elif semantic_type == SemanticType.DIMENSION:
            return f"{name} is a dimensional attribute with {col_profile.cardinality.unique_count} distinct values for grouping and filtering."
        elif semantic_type == SemanticType.DATE_TIME:
            return f"{name} contains temporal data for time-based analysis and filtering."
        elif semantic_type == SemanticType.CATEGORY:
            return f"{name} is a categorical field with {col_profile.cardinality.unique_count} categories."
        elif semantic_type == SemanticType.FLAG:
            return f"{name} is a boolean flag indicating a binary state or condition."
        else:
            return f"{name} contains {data_type} data with {col_profile.cardinality.unique_count} unique values."
    
    def _calculate_quality_score(self, col_profile: ColumnProfile) -> float:
        """Calculate overall quality score for a column."""
        completeness = 100 - col_profile.null_percentage
        consistency = self._calculate_consistency_score(col_profile)
        
        # Weight completeness more heavily
        return (completeness * 0.7) + (consistency * 0.3)
    
    def _calculate_consistency_score(self, col_profile: ColumnProfile) -> float:
        """Calculate consistency score based on data patterns."""
        # For now, use cardinality ratio as a proxy for consistency
        # High cardinality ratio suggests more consistent/unique data
        if col_profile.cardinality.total_count == 0:
            return 0.0
        
        ratio = col_profile.cardinality.cardinality_ratio
        
        # Different scoring based on expected patterns
        if col_profile.data_type == ColumnType.NUMERIC:
            # For numeric data, moderate cardinality is good
            if 0.1 <= ratio <= 0.9:
                return 90.0
            else:
                return 70.0
        elif col_profile.data_type == ColumnType.CATEGORICAL:
            # For categorical, lower cardinality is expected
            if ratio <= 0.3:
                return 90.0
            else:
                return 70.0
        else:
            # For other types, use ratio directly
            return min(90.0, ratio * 100)
    
    def _identify_quality_issues(self, col_profile: ColumnProfile) -> List[str]:
        """Identify potential quality issues."""
        issues = []
        
        if col_profile.null_percentage > 20:
            issues.append(f"High null percentage ({col_profile.null_percentage:.1f}%)")
        
        if col_profile.cardinality.unique_count == 1:
            issues.append("All values are identical")
        
        if col_profile.data_type == ColumnType.UNKNOWN:
            issues.append("Data type could not be determined")
        
        return issues
    
    def _generate_quality_recommendations(self, col_profile: ColumnProfile) -> List[str]:
        """Generate quality improvement recommendations."""
        recommendations = []
        
        if col_profile.null_percentage > 10:
            recommendations.append("Consider investigating and handling null values")
        
        if col_profile.cardinality.unique_count == 1:
            recommendations.append("Column may not be useful for analysis due to lack of variation")
        
        if col_profile.data_type == ColumnType.UNKNOWN:
            recommendations.append("Review data format and consider data cleaning")
        
        return recommendations
    
    def _generate_business_rules(self, col_profile: ColumnProfile, semantic_type: SemanticType) -> List[str]:
        """Generate business rules based on column characteristics."""
        rules = []
        
        if semantic_type == SemanticType.IDENTIFIER:
            rules.append("Should be unique across all records")
            if col_profile.null_percentage > 0:
                rules.append("Should not contain null values")
        
        if semantic_type == SemanticType.MEASURE and col_profile.data_type == ColumnType.NUMERIC:
            rules.append("Should contain valid numeric values")
            rules.append("May be used in aggregations and calculations")
        
        return rules
    
    def _identify_relationships(self, col_profile: ColumnProfile, data_profile: DataProfile) -> List[str]:
        """Identify potential relationships to other columns."""
        relationships = []
        name_lower = col_profile.name.lower()
        
        # Look for foreign key patterns
        if "id" in name_lower and col_profile.name != "id":
            table_name = col_profile.name.replace("_id", "").replace("id", "")
            relationships.append(f"Likely foreign key to {table_name} table")
        
        # Look for related columns in the same dataset
        for other_col_name in data_profile.column_profiles.keys():
            if other_col_name != col_profile.name:
                other_lower = other_col_name.lower()
                if any(word in other_lower for word in name_lower.split("_") if len(word) > 2):
                    relationships.append(f"Related to {other_col_name}")
        
        return relationships[:3]  # Limit to top 3 relationships
    
    async def _generate_dataset_insights(self, data_profile: DataProfile,
                                       column_metadata: Dict[str, ColumnMetadata],
                                       context_hints: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Generate dataset-level insights."""
        
        if self.groq_service.is_available():
            return await self._generate_llm_dataset_insights(data_profile, column_metadata, context_hints)
        else:
            return self._generate_rule_based_dataset_insights(data_profile, column_metadata)
    
    async def _generate_llm_dataset_insights(self, data_profile: DataProfile,
                                           column_metadata: Dict[str, ColumnMetadata],
                                           context_hints: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Generate dataset insights using LLM."""
        
        # Prepare column summary for LLM
        column_summary = []
        for col_name, metadata in column_metadata.items():
            column_summary.append({
                "name": col_name,
                "type": metadata.semantic_type.value,
                "context": metadata.business_context.value,
                "description": metadata.description
            })
        
        prompt = f"""
Analyze this dataset and provide comprehensive insights:

Dataset: {data_profile.source_name}
Rows: {data_profile.row_count:,}
Columns: {data_profile.column_count}

Column Summary:
{column_summary}

Provide a valid JSON response with these exact keys:
{{
    "description": "Comprehensive dataset description in 2-3 sentences",
    "domain": "Primary business domain (e.g. E-commerce, Finance, Healthcare)",
    "use_cases": ["use case 1", "use case 2", "use case 3"],
    "lineage_hints": ["hint 1", "hint 2"]
}}

Respond with ONLY the JSON object, no additional text.
        """
        
        try:
            # Use asyncio.wait_for to add timeout for dataset insights
            import asyncio
            response = await asyncio.wait_for(
                self.groq_service.generate_response(prompt),
                timeout=30.0  # 30 seconds timeout for dataset insights
            )
            parsed_data = self._parse_llm_response(response)
            
            # Ensure required keys exist with defaults
            return {
                "description": parsed_data.get("description", f"Dataset containing {data_profile.row_count:,} records with {data_profile.column_count} attributes."),
                "domain": parsed_data.get("domain", "General Business"),
                "use_cases": parsed_data.get("use_cases", ["Data analysis", "Reporting"]),
                "lineage_hints": parsed_data.get("lineage_hints", ["Manual review recommended"])
            }
        except asyncio.TimeoutError:
            logger.warning(f"LLM dataset insights generation timed out for {data_profile.source_name}, falling back to rule-based")
            return self._generate_rule_based_dataset_insights(data_profile, column_metadata)
        except Exception as e:
            logger.error(f"LLM dataset insights generation failed: {str(e)}")
            return self._generate_rule_based_dataset_insights(data_profile, column_metadata)
    
    def _generate_rule_based_dataset_insights(self, data_profile: DataProfile,
                                            column_metadata: Dict[str, ColumnMetadata]) -> Dict[str, Any]:
        """Generate dataset insights using rules."""
        
        # Analyze business contexts
        contexts = [metadata.business_context for metadata in column_metadata.values()]
        context_counts = {}
        for context in contexts:
            context_counts[context] = context_counts.get(context, 0) + 1
        
        # Determine primary domain
        primary_context = max(context_counts.items(), key=lambda x: x[1])[0]
        domain_mapping = {
            BusinessContext.CUSTOMER: "Customer Management",
            BusinessContext.PRODUCT: "Product Management",
            BusinessContext.TRANSACTION: "Transaction Processing",
            BusinessContext.FINANCIAL: "Financial Analysis",
            BusinessContext.OPERATIONAL: "Operations",
            BusinessContext.TEMPORAL: "Time Series Analysis",
            BusinessContext.GEOGRAPHIC: "Geographic Analysis",
            BusinessContext.SYSTEM: "System Data"
        }
        domain = domain_mapping.get(primary_context, "General Business")
        
        # Generate description
        description = f"Dataset containing {data_profile.row_count:,} records with {data_profile.column_count} attributes, primarily focused on {domain.lower()}. The data includes various {primary_context.value} related information suitable for analytical processing."
        
        # Generate use cases based on semantic types
        semantic_types = [metadata.semantic_type for metadata in column_metadata.values()]
        use_cases = []
        
        if SemanticType.MEASURE in semantic_types and SemanticType.DIMENSION in semantic_types:
            use_cases.append("Dimensional analysis and reporting")
        if SemanticType.DATE_TIME in semantic_types:
            use_cases.append("Time series analysis and trending")
        if SemanticType.CATEGORY in semantic_types:
            use_cases.append("Segmentation and classification analysis")
        if SemanticType.IDENTIFIER in semantic_types:
            use_cases.append("Entity relationship analysis")
        
        # Add domain-specific use cases
        if primary_context == BusinessContext.FINANCIAL:
            use_cases.append("Financial performance analysis")
        elif primary_context == BusinessContext.CUSTOMER:
            use_cases.append("Customer behavior analysis")
        elif primary_context == BusinessContext.PRODUCT:
            use_cases.append("Product performance analysis")
        
        return {
            "description": description,
            "domain": domain,
            "use_cases": use_cases[:5],  # Limit to 5 use cases
            "lineage_hints": [f"Likely sourced from {domain.lower()} system", "May require data validation and cleansing"]
        }
    
    def _calculate_overall_confidence(self, column_metadata: Dict[str, ColumnMetadata]) -> float:
        """Calculate overall confidence score for the enhancement."""
        if not column_metadata:
            return 0.0
        
        total_confidence = sum(metadata.confidence_score for metadata in column_metadata.values())
        return total_confidence / len(column_metadata)
    
    def _prepare_llm_context(self, col_profile: ColumnProfile, data_profile: DataProfile,
                           context_hints: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Prepare context information for LLM analysis."""
        context = {
            "column": {
                "name": col_profile.name,
                "type": col_profile.data_type.value,
                "samples": col_profile.sample_values[:10],
                "null_pct": col_profile.null_percentage,
                "unique_count": col_profile.cardinality.unique_count,
                "total_count": col_profile.cardinality.total_count
            },
            "dataset": {
                "name": data_profile.source_name,
                "columns": list(data_profile.column_profiles.keys()),
                "row_count": data_profile.row_count,
                "quality_score": data_profile.data_quality_score
            }
        }
        
        if context_hints:
            context["hints"] = context_hints
        
        return context
    
    def _parse_llm_response(self, response: str) -> Dict[str, Any]:
        """Parse LLM response and extract structured data."""
        import json
        import re
        
        try:
            # Clean the response - remove any markdown formatting
            cleaned_response = response.strip()
            if cleaned_response.startswith('```json'):
                cleaned_response = cleaned_response[7:]
            if cleaned_response.endswith('```'):
                cleaned_response = cleaned_response[:-3]
            cleaned_response = cleaned_response.strip()
            
            # Try to extract JSON from response
            json_match = re.search(r'\{.*\}', cleaned_response, re.DOTALL)
            if json_match:
                json_str = json_match.group()
                parsed_data = json.loads(json_str)
                
                # Validate and fix enum values
                parsed_data = self._validate_and_fix_enums(parsed_data)
                return parsed_data
            else:
                logger.warning("No JSON found in LLM response, using fallback")
                return self._create_fallback_response()
                
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse LLM response as JSON: {str(e)}")
            logger.error(f"Response content: {response[:500]}")
            return self._create_fallback_response()
        except Exception as e:
            logger.error(f"Failed to parse LLM response: {str(e)}")
            return self._create_fallback_response()
    
    def _validate_and_fix_enums(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Validate and fix enum values in parsed data."""
        # Fix semantic_type
        semantic_type = data.get("semantic_type", "unknown").lower()
        valid_semantic_types = {
            "identifier", "measure", "dimension", "date_time", "category", 
            "text_content", "flag", "foreign_key", "unknown"
        }
        
        # Map common variations
        semantic_type_mapping = {
            "id": "identifier",
            "key": "identifier", 
            "datetime": "date_time",
            "date": "date_time",
            "time": "date_time",
            "numeric": "measure",
            "number": "measure",
            "text": "text_content",
            "string": "text_content",
            "boolean": "flag",
            "bool": "flag"
        }
        
        if semantic_type not in valid_semantic_types:
            semantic_type = semantic_type_mapping.get(semantic_type, "unknown")
        data["semantic_type"] = semantic_type
        
        # Fix business_context
        business_context = data.get("business_context", "unknown").lower()
        valid_business_contexts = {
            "customer", "product", "transaction", "financial", "operational", 
            "temporal", "geographic", "system", "unknown"
        }
        
        # Map common variations
        business_context_mapping = {
            "transactional": "transaction",
            "transactions": "transaction",
            "finance": "financial",
            "money": "financial",
            "time": "temporal",
            "date": "temporal",
            "location": "geographic",
            "place": "geographic",
            "tech": "system",
            "technical": "system"
        }
        
        if business_context not in valid_business_contexts:
            business_context = business_context_mapping.get(business_context, "unknown")
        data["business_context"] = business_context
        
        # Ensure lists are present
        for key in ["business_rules", "relationships", "quality_issues", "quality_recommendations"]:
            if key not in data or not isinstance(data[key], list):
                data[key] = []
        
        return data
    
    def _create_fallback_response(self) -> Dict[str, Any]:
        """Create a fallback response when parsing fails."""
        return {
            "display_name": "Generated Column",
            "description": "Column metadata generated by AI analysis",
            "semantic_type": "unknown",
            "business_context": "unknown",
            "business_rules": [],
            "relationships": [],
            "quality_issues": [],
            "quality_recommendations": []
        }
    
    def _create_fallback_metadata(self, col_profile: ColumnProfile) -> ColumnMetadata:
        """Create fallback metadata when enhancement fails."""
        quality_insights = DataQualityInsight(
            quality_score=50.0,
            issues=["Metadata generation failed"],
            recommendations=["Manual review recommended"],
            completeness=100 - col_profile.null_percentage,
            consistency=50.0
        )
        
        return ColumnMetadata(
            name=col_profile.name,
            display_name=col_profile.name.replace("_", " ").title(),
            description=f"Column containing {col_profile.data_type.value} data",
            semantic_type=SemanticType.UNKNOWN,
            business_context=BusinessContext.UNKNOWN,
            data_type=col_profile.data_type,
            is_nullable=col_profile.null_percentage > 0,
            is_unique=False,
            business_rules=[],
            relationships=[],
            examples=[str(val) for val in col_profile.sample_values[:5]],
            quality_insights=quality_insights,
            confidence_score=0.3,
            generated_by="fallback",
            generation_timestamp=datetime.now().isoformat()
        )


# Global metadata enhancer instance
metadata_enhancer = MetadataEnhancer()
