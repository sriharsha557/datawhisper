"""
KPI Engine for LLM-powered KPI suggestion and management.

This module provides the KPIEngine class that handles:
- GROQ API integration for intelligent KPI recommendations
- Context-aware KPI suggestions based on business domain recognition
- Custom KPI definition with LLM-assisted calculation logic
- KPI binding to fact tables with semantic understanding
- Business context interpretation for meaningful KPI names and descriptions
"""

import logging
import asyncio
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass
from enum import Enum
from datetime import datetime
import json
from pydantic import BaseModel, Field

from .groq_service import groq_service, LLMResponse, PromptType
from .modeling_engine import FactTableSuggestion, DimensionSuggestion, StarSchema

logger = logging.getLogger(__name__)


class KPIType(str, Enum):
    """Types of KPIs."""
    COUNT = "count"
    SUM = "sum"
    AVERAGE = "average"
    RATIO = "ratio"
    PERCENTAGE = "percentage"
    GROWTH_RATE = "growth_rate"
    CUSTOM = "custom"


class AggregationType(str, Enum):
    """Types of aggregations for KPI calculations."""
    SUM = "SUM"
    COUNT = "COUNT"
    AVG = "AVG"
    MIN = "MIN"
    MAX = "MAX"
    DISTINCT_COUNT = "COUNT(DISTINCT {})"
    CUSTOM = "CUSTOM"


class BusinessDomain(str, Enum):
    """Business domains for context-aware KPI suggestions."""
    SALES = "sales"
    MARKETING = "marketing"
    FINANCE = "finance"
    OPERATIONS = "operations"
    HR = "hr"
    CUSTOMER_SERVICE = "customer_service"
    SUPPLY_CHAIN = "supply_chain"
    GENERIC = "generic"


@dataclass
class KPIDefinition:
    """Definition of a KPI with calculation logic."""
    name: str
    description: str
    kpi_type: KPIType
    calculation_logic: str
    sql_expression: str
    measures_used: List[str]
    dimensions_used: List[str]
    fact_table: str
    business_value: str
    confidence_score: float
    source_type: str  # "llm", "rule_based", "user_defined"
    metadata: Dict[str, Any] = None
    # New fields for enhanced documentation
    business_explanation: Optional[str] = None
    sql_documentation: Optional[str] = None
    performance_notes: Optional[List[str]] = None
    optimization_suggestions: Optional[List[str]] = None
    alternative_sql: Optional[str] = None
    required_indexes: Optional[List[str]] = None
    estimated_complexity: Optional[str] = None  # "low", "medium", "high"


@dataclass
class KPISuggestion:
    """Suggestion for a KPI with business context."""
    name: str
    description: str
    kpi_type: KPIType
    calculation: str
    measures_used: List[str]
    dimensions_used: List[str]
    business_value: str
    confidence_score: float
    business_domain: BusinessDomain
    example_sql: Optional[str] = None
    implementation_notes: List[str] = None
    source_type: str = "llm"
    metadata: Dict[str, Any] = None


@dataclass
class CustomKPIRequest:
    """Request for custom KPI definition with LLM assistance."""
    kpi_name: str
    business_objective: str
    available_measures: List[str]
    available_dimensions: List[str]
    calculation_hints: Optional[str] = None
    business_context: Optional[str] = None


@dataclass
class KPIBinding:
    """Binding of KPI to fact tables and dimensions."""
    kpi_name: str
    fact_table: str
    measure_bindings: Dict[str, str]  # {kpi_measure: fact_table_column}
    dimension_bindings: Dict[str, str]  # {kpi_dimension: dimension_table}
    grain_compatibility: bool
    binding_confidence: float
    semantic_validation: Dict[str, Any]


@dataclass
class KPICollection:
    """Collection of KPIs for a dimensional model."""
    model_name: str
    basic_kpis: List[KPISuggestion]
    advanced_kpis: List[KPISuggestion]
    custom_kpis: List[KPIDefinition]
    kpi_bindings: List[KPIBinding]
    business_domain: BusinessDomain
    overall_confidence: float
    generation_notes: str
    llm_available: bool


class KPIEngine:
    """
    Engine for LLM-powered KPI suggestion and management.
    
    Provides intelligent KPI recommendations, custom KPI definition assistance,
    and semantic binding to dimensional models.
    """
    
    def __init__(self):
        """Initialize the KPI Engine."""
        self.groq_service = groq_service
        
        # Business domain patterns for automatic recognition
        self.domain_patterns = {
            BusinessDomain.SALES: ["sales", "revenue", "order", "customer", "product", "transaction"],
            BusinessDomain.MARKETING: ["campaign", "lead", "conversion", "click", "impression", "engagement"],
            BusinessDomain.FINANCE: ["cost", "expense", "profit", "budget", "invoice", "payment"],
            BusinessDomain.OPERATIONS: ["production", "inventory", "shipment", "delivery", "quality"],
            BusinessDomain.HR: ["employee", "staff", "payroll", "performance", "training"],
            BusinessDomain.CUSTOMER_SERVICE: ["ticket", "support", "satisfaction", "response", "resolution"],
            BusinessDomain.SUPPLY_CHAIN: ["supplier", "vendor", "procurement", "logistics", "warehouse"]
        }
        
        # Standard KPI templates by domain
        self.standard_kpi_templates = {
            BusinessDomain.SALES: [
                {
                    "name": "Total Revenue",
                    "type": KPIType.SUM,
                    "description": "Total sales revenue across all transactions",
                    "calculation": "SUM(revenue_amount)",
                    "business_value": "Primary indicator of business performance and growth"
                },
                {
                    "name": "Average Order Value",
                    "type": KPIType.AVERAGE,
                    "description": "Average value per order",
                    "calculation": "AVG(order_amount)",
                    "business_value": "Indicates customer spending patterns and pricing effectiveness"
                },
                {
                    "name": "Order Count",
                    "type": KPIType.COUNT,
                    "description": "Total number of orders",
                    "calculation": "COUNT(*)",
                    "business_value": "Measures transaction volume and business activity"
                }
            ],
            BusinessDomain.MARKETING: [
                {
                    "name": "Conversion Rate",
                    "type": KPIType.PERCENTAGE,
                    "description": "Percentage of leads that convert to customers",
                    "calculation": "(COUNT(conversions) / COUNT(leads)) * 100",
                    "business_value": "Measures marketing campaign effectiveness"
                },
                {
                    "name": "Cost Per Acquisition",
                    "type": KPIType.RATIO,
                    "description": "Average cost to acquire a new customer",
                    "calculation": "SUM(marketing_cost) / COUNT(new_customers)",
                    "business_value": "Evaluates marketing efficiency and ROI"
                }
            ],
            BusinessDomain.FINANCE: [
                {
                    "name": "Gross Profit Margin",
                    "type": KPIType.PERCENTAGE,
                    "description": "Percentage of revenue remaining after cost of goods sold",
                    "calculation": "((SUM(revenue) - SUM(cogs)) / SUM(revenue)) * 100",
                    "business_value": "Indicates pricing strategy effectiveness and operational efficiency"
                }
            ]
        }
    
    def _detect_business_domain(self, fact_tables: List[FactTableSuggestion], 
                               dimensions: List[DimensionSuggestion]) -> BusinessDomain:
        """Detect business domain based on table and column names."""
        # Collect all relevant terms
        terms = []
        
        for fact_table in fact_tables:
            terms.extend([fact_table.table_name.lower()])
            terms.extend([measure.lower() for measure in fact_table.measures])
            terms.extend([grain.lower() for grain in fact_table.potential_grain])
        
        for dimension in dimensions:
            terms.extend([dimension.dimension_name.lower()])
            terms.extend([attr.lower() for attr in dimension.attributes])
        
        # Score each domain based on pattern matches
        domain_scores = {}
        for domain, patterns in self.domain_patterns.items():
            score = 0
            for pattern in patterns:
                for term in terms:
                    if pattern in term:
                        score += 1
            domain_scores[domain] = score
        
        # Return domain with highest score, or generic if no clear match
        if domain_scores:
            best_domain = max(domain_scores, key=domain_scores.get)
            if domain_scores[best_domain] > 0:
                return best_domain
        
        return BusinessDomain.GENERIC
    
    async def _get_llm_kpi_suggestions(self, fact_tables: List[FactTableSuggestion], 
                                      dimensions: List[DimensionSuggestion],
                                      business_context: Optional[str] = None) -> List[KPISuggestion]:
        """Get KPI suggestions from LLM."""
        try:
            # Prepare context for LLM
            fact_data = []
            for ft in fact_tables:
                fact_data.append({
                    "name": ft.table_name,
                    "measures": ft.measures,
                    "grain": ft.potential_grain,
                    "business_context": ft.business_context,
                    "confidence": ft.confidence_score
                })
            
            dimension_data = []
            for dim in dimensions:
                dimension_data.append({
                    "name": dim.dimension_name,
                    "type": dim.dimension_type,
                    "attributes": dim.attributes,
                    "business_context": dim.business_context
                })
            
            # Use the existing KPI suggestion prompt from GROQ service
            llm_response = await self.groq_service._make_api_call(
                self.groq_service.prompt_templates[PromptType.KPI_SUGGESTION].format(
                    fact_tables=json.dumps(fact_data, indent=2),
                    dimensions=json.dumps(dimension_data, indent=2),
                    business_context=business_context or "General business analytics"
                )
            )
            
            parsed_response = self.groq_service._parse_llm_response(llm_response, PromptType.KPI_SUGGESTION)
            
            suggestions = []
            for suggestion_data in parsed_response.suggestions:
                # Determine KPI type
                kpi_type = KPIType.CUSTOM
                calculation = suggestion_data.get("calculation", "").upper()
                if "SUM(" in calculation:
                    kpi_type = KPIType.SUM
                elif "COUNT(" in calculation:
                    kpi_type = KPIType.COUNT
                elif "AVG(" in calculation:
                    kpi_type = KPIType.AVERAGE
                elif "/" in calculation or "RATIO" in calculation:
                    kpi_type = KPIType.RATIO
                elif "%" in calculation or "PERCENT" in calculation:
                    kpi_type = KPIType.PERCENTAGE
                
                # Detect business domain
                business_domain = self._detect_business_domain(fact_tables, dimensions)
                
                suggestion = KPISuggestion(
                    name=suggestion_data.get("name", "Unnamed KPI"),
                    description=suggestion_data.get("description", ""),
                    kpi_type=kpi_type,
                    calculation=suggestion_data.get("calculation", ""),
                    measures_used=suggestion_data.get("measures_used", []),
                    dimensions_used=suggestion_data.get("dimensions_used", []),
                    business_value=suggestion_data.get("business_value", ""),
                    confidence_score=suggestion_data.get("confidence_score", parsed_response.confidence_score),
                    business_domain=business_domain,
                    source_type="llm",
                    metadata={
                        "llm_reasoning": parsed_response.reasoning,
                        "llm_confidence": parsed_response.confidence_score
                    }
                )
                suggestions.append(suggestion)
            
            return suggestions
            
        except Exception as e:
            logger.warning(f"LLM KPI suggestions failed: {str(e)}")
            return []
    
    def _get_rule_based_kpi_suggestions(self, fact_tables: List[FactTableSuggestion], 
                                       dimensions: List[DimensionSuggestion]) -> List[KPISuggestion]:
        """Get KPI suggestions using rule-based analysis."""
        suggestions = []
        
        # Detect business domain
        business_domain = self._detect_business_domain(fact_tables, dimensions)
        
        # Generate basic KPIs for each fact table
        for fact_table in fact_tables:
            # Count KPI (always applicable)
            count_kpi = KPISuggestion(
                name=f"{fact_table.table_name.title()} Count",
                description=f"Total number of records in {fact_table.table_name}",
                kpi_type=KPIType.COUNT,
                calculation="COUNT(*)",
                measures_used=[],
                dimensions_used=[],
                business_value="Measures volume and activity level",
                confidence_score=0.9,
                business_domain=business_domain,
                source_type="rule_based"
            )
            suggestions.append(count_kpi)
            
            # Sum KPIs for numeric measures
            for measure in fact_table.measures:
                sum_kpi = KPISuggestion(
                    name=f"Total {measure.title()}",
                    description=f"Sum of all {measure} values",
                    kpi_type=KPIType.SUM,
                    calculation=f"SUM({measure})",
                    measures_used=[measure],
                    dimensions_used=[],
                    business_value=f"Aggregate measure of {measure} across all records",
                    confidence_score=0.8,
                    business_domain=business_domain,
                    source_type="rule_based"
                )
                suggestions.append(sum_kpi)
                
                # Average KPIs for numeric measures
                avg_kpi = KPISuggestion(
                    name=f"Average {measure.title()}",
                    description=f"Average value of {measure}",
                    kpi_type=KPIType.AVERAGE,
                    calculation=f"AVG({measure})",
                    measures_used=[measure],
                    dimensions_used=[],
                    business_value=f"Typical {measure} value per record",
                    confidence_score=0.7,
                    business_domain=business_domain,
                    source_type="rule_based"
                )
                suggestions.append(avg_kpi)
        
        # Add domain-specific KPIs if templates exist
        if business_domain in self.standard_kpi_templates:
            for template in self.standard_kpi_templates[business_domain]:
                # Check if required measures exist
                template_measures = self._extract_measures_from_calculation(template["calculation"])
                available_measures = []
                for ft in fact_tables:
                    available_measures.extend(ft.measures)
                
                if all(measure in available_measures for measure in template_measures):
                    domain_kpi = KPISuggestion(
                        name=template["name"],
                        description=template["description"],
                        kpi_type=template["type"],
                        calculation=template["calculation"],
                        measures_used=template_measures,
                        dimensions_used=[],
                        business_value=template["business_value"],
                        confidence_score=0.8,
                        business_domain=business_domain,
                        source_type="rule_based"
                    )
                    suggestions.append(domain_kpi)
        
        return suggestions
    
    def _extract_measures_from_calculation(self, calculation: str) -> List[str]:
        """Extract measure names from calculation string."""
        import re
        # Simple regex to extract column names from SQL-like expressions
        pattern = r'\b(?:SUM|AVG|COUNT|MIN|MAX)\s*\(\s*([^)]+)\s*\)'
        matches = re.findall(pattern, calculation, re.IGNORECASE)
        
        measures = []
        for match in matches:
            # Clean up the match (remove quotes, whitespace)
            measure = match.strip().strip('"\'')
            if measure != '*':  # Exclude COUNT(*)
                measures.append(measure)
        
        return measures
    
    async def suggest_kpis(self, fact_tables: List[FactTableSuggestion], 
                          dimensions: List[DimensionSuggestion],
                          business_context: Optional[str] = None) -> KPICollection:
        """
        Suggest KPIs based on dimensional model with LLM enhancement.
        
        Args:
            fact_tables: List of fact table suggestions
            dimensions: List of dimension suggestions
            business_context: Optional business context for better suggestions
            
        Returns:
            KPICollection with suggested KPIs
        """
        logger.info(f"Generating KPI suggestions for {len(fact_tables)} fact tables and {len(dimensions)} dimensions")
        
        basic_kpis = []
        advanced_kpis = []
        
        # Try LLM suggestions first
        if self.groq_service.is_available():
            try:
                llm_suggestions = await self._get_llm_kpi_suggestions(fact_tables, dimensions, business_context)
                # Separate basic and advanced KPIs
                for kpi in llm_suggestions:
                    if kpi.kpi_type in [KPIType.COUNT, KPIType.SUM, KPIType.AVERAGE]:
                        basic_kpis.append(kpi)
                    else:
                        advanced_kpis.append(kpi)
                logger.info(f"Generated {len(llm_suggestions)} LLM-based KPI suggestions")
            except Exception as e:
                logger.warning(f"LLM KPI suggestions failed: {str(e)}")
        
        # Add rule-based suggestions
        rule_suggestions = self._get_rule_based_kpi_suggestions(fact_tables, dimensions)
        for kpi in rule_suggestions:
            if kpi.kpi_type in [KPIType.COUNT, KPIType.SUM, KPIType.AVERAGE]:
                basic_kpis.append(kpi)
            else:
                advanced_kpis.append(kpi)
        logger.info(f"Generated {len(rule_suggestions)} rule-based KPI suggestions")
        
        # Remove duplicates based on name and calculation
        basic_kpis = self._deduplicate_kpis(basic_kpis)
        advanced_kpis = self._deduplicate_kpis(advanced_kpis)
        
        # Detect business domain
        business_domain = self._detect_business_domain(fact_tables, dimensions)
        
        # Calculate overall confidence
        all_kpis = basic_kpis + advanced_kpis
        overall_confidence = sum(kpi.confidence_score for kpi in all_kpis) / len(all_kpis) if all_kpis else 0.0
        
        # Generate notes
        notes = []
        notes.append(f"Generated {len(basic_kpis)} basic KPIs and {len(advanced_kpis)} advanced KPIs")
        notes.append(f"Detected business domain: {business_domain}")
        if self.groq_service.is_available():
            notes.append("LLM-powered suggestions included")
        else:
            notes.append("Rule-based suggestions only (LLM unavailable)")
        
        return KPICollection(
            model_name=fact_tables[0].table_name if fact_tables else "Unknown Model",
            basic_kpis=basic_kpis,
            advanced_kpis=advanced_kpis,
            custom_kpis=[],
            kpi_bindings=[],
            business_domain=business_domain,
            overall_confidence=overall_confidence,
            generation_notes="; ".join(notes),
            llm_available=self.groq_service.is_available()
        )
    
    def _deduplicate_kpis(self, kpis: List[KPISuggestion]) -> List[KPISuggestion]:
        """Remove duplicate KPIs based on name and calculation."""
        seen = set()
        unique_kpis = []
        
        for kpi in kpis:
            # Create a key based on name and calculation
            key = (kpi.name.lower(), kpi.calculation.lower())
            if key not in seen:
                seen.add(key)
                unique_kpis.append(kpi)
        
        return unique_kpis
    
    async def define_custom_kpi(self, request: CustomKPIRequest, 
                               fact_tables: List[FactTableSuggestion]) -> KPIDefinition:
        """
        Define custom KPI with LLM assistance.
        
        Args:
            request: CustomKPIRequest with user requirements
            fact_tables: Available fact tables for binding
            
        Returns:
            KPIDefinition with LLM-assisted calculation logic
        """
        logger.info(f"Defining custom KPI: {request.kpi_name}")
        
        # Try LLM assistance first
        if self.groq_service.is_available():
            try:
                llm_definition = await self._get_llm_custom_kpi_definition(request, fact_tables)
                if llm_definition:
                    return llm_definition
            except Exception as e:
                logger.warning(f"LLM custom KPI definition failed: {str(e)}")
        
        # Fallback to rule-based definition
        return self._get_rule_based_custom_kpi_definition(request, fact_tables)
    
    async def _get_llm_custom_kpi_definition(self, request: CustomKPIRequest, 
                                           fact_tables: List[FactTableSuggestion]) -> Optional[KPIDefinition]:
        """Get custom KPI definition from LLM."""
        try:
            # Prepare context for LLM
            context = {
                "kpi_name": request.kpi_name,
                "business_objective": request.business_objective,
                "available_measures": request.available_measures,
                "available_dimensions": request.available_dimensions,
                "calculation_hints": request.calculation_hints,
                "business_context": request.business_context,
                "fact_tables": [
                    {
                        "name": ft.table_name,
                        "measures": ft.measures,
                        "grain": ft.potential_grain
                    } for ft in fact_tables
                ]
            }
            
            prompt = f"""
You are an expert business analyst helping to define a custom KPI.

KPI Requirements:
{json.dumps(context, indent=2)}

Task: Create a comprehensive KPI definition that achieves the business objective.

Provide:
1. Clear KPI description
2. Precise calculation logic
3. SQL expression for implementation
4. Business value explanation
5. Implementation considerations

Respond in JSON format:
{{
    "name": "string",
    "description": "string",
    "kpi_type": "sum|count|average|ratio|percentage|growth_rate|custom",
    "calculation_logic": "string",
    "sql_expression": "string",
    "measures_used": ["string"],
    "dimensions_used": ["string"],
    "fact_table": "string",
    "business_value": "string",
    "confidence_score": 0.0-1.0,
    "implementation_notes": ["string"],
    "validation_rules": ["string"]
}}
"""
            
            response = await self.groq_service._make_api_call(prompt)
            parsed_response = self.groq_service._parse_llm_response(response, PromptType.KPI_SUGGESTION)
            
            if parsed_response.suggestions:
                kpi_data = parsed_response.suggestions[0]
                
                # Map KPI type
                kpi_type_str = kpi_data.get("kpi_type", "custom").lower()
                try:
                    kpi_type = KPIType(kpi_type_str)
                except ValueError:
                    kpi_type = KPIType.CUSTOM
                
                return KPIDefinition(
                    name=kpi_data.get("name", request.kpi_name),
                    description=kpi_data.get("description", ""),
                    kpi_type=kpi_type,
                    calculation_logic=kpi_data.get("calculation_logic", ""),
                    sql_expression=kpi_data.get("sql_expression", ""),
                    measures_used=kpi_data.get("measures_used", []),
                    dimensions_used=kpi_data.get("dimensions_used", []),
                    fact_table=kpi_data.get("fact_table", fact_tables[0].table_name if fact_tables else ""),
                    business_value=kpi_data.get("business_value", ""),
                    confidence_score=kpi_data.get("confidence_score", parsed_response.confidence_score),
                    source_type="llm",
                    metadata={
                        "llm_reasoning": parsed_response.reasoning,
                        "implementation_notes": kpi_data.get("implementation_notes", []),
                        "validation_rules": kpi_data.get("validation_rules", [])
                    }
                )
            
        except Exception as e:
            logger.warning(f"LLM custom KPI definition failed: {str(e)}")
        
        return None
    
    def _get_rule_based_custom_kpi_definition(self, request: CustomKPIRequest, 
                                            fact_tables: List[FactTableSuggestion]) -> KPIDefinition:
        """Get custom KPI definition using rule-based analysis."""
        # Simple rule-based approach
        # Determine KPI type based on business objective keywords
        objective_lower = request.business_objective.lower()
        
        if any(word in objective_lower for word in ["total", "sum", "aggregate"]):
            kpi_type = KPIType.SUM
            calculation_logic = f"Sum of {request.available_measures[0] if request.available_measures else 'measure'}"
            sql_expression = f"SUM({request.available_measures[0]})" if request.available_measures else "SUM(measure_column)"
        elif any(word in objective_lower for word in ["count", "number", "quantity"]):
            kpi_type = KPIType.COUNT
            calculation_logic = "Count of records"
            sql_expression = "COUNT(*)"
        elif any(word in objective_lower for word in ["average", "mean", "typical"]):
            kpi_type = KPIType.AVERAGE
            calculation_logic = f"Average of {request.available_measures[0] if request.available_measures else 'measure'}"
            sql_expression = f"AVG({request.available_measures[0]})" if request.available_measures else "AVG(measure_column)"
        elif any(word in objective_lower for word in ["ratio", "rate", "percentage"]):
            kpi_type = KPIType.RATIO
            calculation_logic = "Ratio calculation"
            sql_expression = "numerator / denominator"
        else:
            kpi_type = KPIType.CUSTOM
            calculation_logic = "Custom calculation based on business requirements"
            sql_expression = "-- Custom SQL expression needed"
        
        return KPIDefinition(
            name=request.kpi_name,
            description=f"Custom KPI: {request.business_objective}",
            kpi_type=kpi_type,
            calculation_logic=calculation_logic,
            sql_expression=sql_expression,
            measures_used=request.available_measures[:2],  # Limit to first 2
            dimensions_used=request.available_dimensions[:2],  # Limit to first 2
            fact_table=fact_tables[0].table_name if fact_tables else "fact_table",
            business_value=request.business_objective,
            confidence_score=0.6,  # Medium confidence for rule-based
            source_type="rule_based",
            metadata={
                "calculation_hints": request.calculation_hints,
                "business_context": request.business_context
            }
        )
    
    def bind_kpi_to_fact_table(self, kpi: KPISuggestion, fact_table: FactTableSuggestion, 
                              dimensions: List[DimensionSuggestion]) -> KPIBinding:
        """
        Bind KPI to fact table with semantic understanding.
        
        Args:
            kpi: KPI to bind
            fact_table: Target fact table
            dimensions: Available dimensions
            
        Returns:
            KPIBinding with semantic validation
        """
        logger.info(f"Binding KPI '{kpi.name}' to fact table '{fact_table.table_name}'")
        
        # Map KPI measures to fact table columns
        measure_bindings = {}
        for kpi_measure in kpi.measures_used:
            # Find best match in fact table measures
            best_match = None
            best_score = 0
            
            for fact_measure in fact_table.measures:
                # Simple string similarity
                score = self._calculate_string_similarity(kpi_measure.lower(), fact_measure.lower())
                if score > best_score:
                    best_score = score
                    best_match = fact_measure
            
            if best_match and best_score > 0.5:
                measure_bindings[kpi_measure] = best_match
        
        # Map KPI dimensions to dimension tables
        dimension_bindings = {}
        for kpi_dimension in kpi.dimensions_used:
            # Find best match in available dimensions
            best_match = None
            best_score = 0
            
            for dimension in dimensions:
                # Check dimension name and attributes
                name_score = self._calculate_string_similarity(kpi_dimension.lower(), dimension.dimension_name.lower())
                attr_scores = [self._calculate_string_similarity(kpi_dimension.lower(), attr.lower()) 
                              for attr in dimension.attributes]
                max_attr_score = max(attr_scores) if attr_scores else 0
                
                total_score = max(name_score, max_attr_score)
                if total_score > best_score:
                    best_score = total_score
                    best_match = dimension.dimension_name
            
            if best_match and best_score > 0.5:
                dimension_bindings[kpi_dimension] = best_match
        
        # Check grain compatibility
        grain_compatibility = True
        if kpi.dimensions_used:
            # KPI dimensions should be compatible with fact table grain
            kpi_grain_elements = set(kpi.dimensions_used)
            fact_grain_elements = set(fact_table.potential_grain)
            
            # KPI grain should be at same or higher level than fact grain
            if not kpi_grain_elements.issubset(fact_grain_elements):
                grain_compatibility = False
        
        # Calculate binding confidence
        measure_confidence = len(measure_bindings) / max(len(kpi.measures_used), 1)
        dimension_confidence = len(dimension_bindings) / max(len(kpi.dimensions_used), 1) if kpi.dimensions_used else 1.0
        grain_confidence = 1.0 if grain_compatibility else 0.5
        
        binding_confidence = (measure_confidence + dimension_confidence + grain_confidence) / 3
        
        # Semantic validation
        semantic_validation = {
            "measure_matches": len(measure_bindings),
            "dimension_matches": len(dimension_bindings),
            "grain_compatible": grain_compatibility,
            "missing_measures": [m for m in kpi.measures_used if m not in measure_bindings],
            "missing_dimensions": [d for d in kpi.dimensions_used if d not in dimension_bindings]
        }
        
        return KPIBinding(
            kpi_name=kpi.name,
            fact_table=fact_table.table_name,
            measure_bindings=measure_bindings,
            dimension_bindings=dimension_bindings,
            grain_compatibility=grain_compatibility,
            binding_confidence=binding_confidence,
            semantic_validation=semantic_validation
        )
    
    def _calculate_string_similarity(self, str1: str, str2: str) -> float:
        """Calculate simple string similarity score."""
        if str1 == str2:
            return 1.0
        
        # Check if one string contains the other
        if str1 in str2 or str2 in str1:
            return 0.8
        
        # Check for common words
        words1 = set(str1.split('_'))
        words2 = set(str2.split('_'))
        
        if words1 & words2:  # Intersection
            return 0.6
        
        return 0.0
    
    def validate_kpi_definition(self, kpi_definition: KPIDefinition) -> Dict[str, Any]:
        """
        Validate KPI definition for completeness and correctness.
        
        Args:
            kpi_definition: KPI definition to validate
            
        Returns:
            Validation results with errors and warnings
        """
        validation_results = {
            "is_valid": True,
            "errors": [],
            "warnings": [],
            "suggestions": []
        }
        
        # Check required fields
        if not kpi_definition.name:
            validation_results["errors"].append("KPI name is required")
            validation_results["is_valid"] = False
        
        if not kpi_definition.description:
            validation_results["warnings"].append("KPI description is missing")
        
        if not kpi_definition.sql_expression or kpi_definition.sql_expression == "-- Custom SQL expression needed":
            validation_results["errors"].append("SQL expression is required for implementation")
            validation_results["is_valid"] = False
        
        # Check business value
        if not kpi_definition.business_value:
            validation_results["warnings"].append("Business value explanation is missing")
        
        # Check measure bindings
        if not kpi_definition.measures_used and kpi_definition.kpi_type != KPIType.COUNT:
            validation_results["warnings"].append("No measures specified for non-count KPI")
        
        # Check SQL expression validity (basic check)
        sql_upper = kpi_definition.sql_expression.upper()
        if kpi_definition.kpi_type == KPIType.SUM and "SUM(" not in sql_upper:
            validation_results["warnings"].append("SUM KPI should use SUM() function in SQL")
        elif kpi_definition.kpi_type == KPIType.COUNT and "COUNT(" not in sql_upper:
            validation_results["warnings"].append("COUNT KPI should use COUNT() function in SQL")
        elif kpi_definition.kpi_type == KPIType.AVERAGE and "AVG(" not in sql_upper:
            validation_results["warnings"].append("AVERAGE KPI should use AVG() function in SQL")
        
        # Suggestions for improvement
        if kpi_definition.confidence_score < 0.7:
            validation_results["suggestions"].append("Consider refining KPI definition to increase confidence")
        
        if not kpi_definition.dimensions_used:
            validation_results["suggestions"].append("Consider adding dimensional breakdowns for more analytical value")
        
        return validation_results
    
    async def generate_kpi_documentation(self, kpi_definition: KPIDefinition, 
                                       business_context: Optional[Dict[str, Any]] = None) -> KPIDefinition:
        """
        Generate comprehensive KPI documentation with LLM-powered business explanations.
        
        This method implements the core functionality for task 6.4:
        - Add LLM-powered KPI definition formatting with business explanations
        - Create comprehensive KPI metadata with business context
        - Add SQL query explanation and documentation generation
        
        Args:
            kpi_definition: KPI definition to enhance with documentation
            business_context: Optional business context for better explanations
            
        Returns:
            Enhanced KPI definition with comprehensive documentation
        """
        logger.info(f"Generating comprehensive documentation for KPI: {kpi_definition.name}")
        
        # Create enhanced copy of the KPI definition
        enhanced_kpi = KPIDefinition(
            name=kpi_definition.name,
            description=kpi_definition.description,
            kpi_type=kpi_definition.kpi_type,
            calculation_logic=kpi_definition.calculation_logic,
            sql_expression=kpi_definition.sql_expression,
            measures_used=kpi_definition.measures_used,
            dimensions_used=kpi_definition.dimensions_used,
            fact_table=kpi_definition.fact_table,
            business_value=kpi_definition.business_value,
            confidence_score=kpi_definition.confidence_score,
            source_type=kpi_definition.source_type,
            metadata=kpi_definition.metadata or {}
        )
        
        # Try LLM-powered business explanation first
        if self.groq_service.is_available():
            try:
                business_explanation = await self._generate_llm_business_explanation(kpi_definition, business_context)
                enhanced_kpi.business_explanation = business_explanation
                logger.info(f"Generated LLM business explanation for KPI: {kpi_definition.name}")
            except Exception as e:
                logger.warning(f"LLM business explanation failed: {str(e)}")
                enhanced_kpi.business_explanation = self._generate_rule_based_business_explanation(kpi_definition)
        else:
            enhanced_kpi.business_explanation = self._generate_rule_based_business_explanation(kpi_definition)
        
        # Generate comprehensive SQL documentation with explanations
        enhanced_kpi.sql_documentation = self._generate_comprehensive_sql_documentation(kpi_definition)
        
        # Add performance and optimization notes (rule-based for now)
        enhanced_kpi.performance_notes = self._generate_performance_notes(kpi_definition)
        enhanced_kpi.optimization_suggestions = self._generate_optimization_suggestions(kpi_definition)
        
        # Add metadata enhancements for comprehensive documentation
        enhanced_kpi.metadata.update({
            "documentation_generated": True,
            "documentation_timestamp": datetime.now().isoformat(),
            "llm_enhanced": self.groq_service.is_available(),
            "documentation_completeness": self._calculate_documentation_completeness(enhanced_kpi),
            "business_context_included": business_context is not None,
            "data_sources_documented": len(enhanced_kpi.measures_used) > 0 or len(enhanced_kpi.dimensions_used) > 0
        })
        
        return enhanced_kpi
    
    async def _generate_llm_business_explanation(self, kpi_definition: KPIDefinition, 
                                               business_context: Optional[Dict[str, Any]] = None) -> str:
        """Generate LLM-powered business explanation for KPI."""
        kpi_data = {
            "name": kpi_definition.name,
            "description": kpi_definition.description,
            "kpi_type": kpi_definition.kpi_type.value,
            "calculation_logic": kpi_definition.calculation_logic,
            "measures_used": kpi_definition.measures_used,
            "dimensions_used": kpi_definition.dimensions_used,
            "fact_table": kpi_definition.fact_table,
            "business_value": kpi_definition.business_value
        }
        
        context = business_context or {}
        
        llm_response = await self.groq_service.explain_kpi_business_value(kpi_data, context)
        
        if llm_response.content and "LLM service unavailable" not in llm_response.content:
            return llm_response.content
        else:
            raise Exception("LLM service unavailable or returned empty response")
    
    def _generate_rule_based_business_explanation(self, kpi_definition: KPIDefinition) -> str:
        """Generate rule-based business explanation for KPI."""
        explanation_parts = []
        
        # Executive summary
        explanation_parts.append(f"**{kpi_definition.name}** is a {kpi_definition.kpi_type.value} KPI that {kpi_definition.description.lower()}.")
        
        # What it measures
        if kpi_definition.kpi_type == KPIType.COUNT:
            explanation_parts.append("This metric counts the total number of records or events, providing insight into volume and activity levels.")
        elif kpi_definition.kpi_type == KPIType.SUM:
            explanation_parts.append("This metric aggregates values to show total amounts, helping understand overall magnitude and scale.")
        elif kpi_definition.kpi_type == KPIType.AVERAGE:
            explanation_parts.append("This metric calculates average values, providing insight into typical performance and central tendencies.")
        elif kpi_definition.kpi_type == KPIType.RATIO:
            explanation_parts.append("This metric compares two values as a ratio, helping understand relationships and proportions.")
        elif kpi_definition.kpi_type == KPIType.PERCENTAGE:
            explanation_parts.append("This metric expresses values as percentages, making it easy to understand proportions and rates.")
        
        # Business importance
        if kpi_definition.business_value:
            explanation_parts.append(f"**Business Importance:** {kpi_definition.business_value}")
        
        # How to interpret
        explanation_parts.append("**Interpretation Guidelines:**")
        if kpi_definition.kpi_type in [KPIType.COUNT, KPIType.SUM]:
            explanation_parts.append("- Higher values generally indicate increased activity or volume")
            explanation_parts.append("- Track trends over time to identify growth or decline patterns")
        elif kpi_definition.kpi_type == KPIType.AVERAGE:
            explanation_parts.append("- Compare against historical averages to identify performance changes")
            explanation_parts.append("- Use alongside count metrics to understand both volume and intensity")
        elif kpi_definition.kpi_type in [KPIType.RATIO, KPIType.PERCENTAGE]:
            explanation_parts.append("- Values closer to target ranges indicate better performance")
            explanation_parts.append("- Monitor for significant changes that may indicate operational shifts")
        
        # Dimensional analysis
        if kpi_definition.dimensions_used:
            explanation_parts.append(f"**Dimensional Analysis:** This KPI can be analyzed across {', '.join(kpi_definition.dimensions_used)} to identify patterns and opportunities for improvement.")
        
        # Usage recommendations
        explanation_parts.append("**Recommended Usage:**")
        explanation_parts.append("- Review regularly as part of operational dashboards")
        explanation_parts.append("- Compare across time periods to identify trends")
        if kpi_definition.dimensions_used:
            explanation_parts.append("- Break down by dimensions to identify specific areas for attention")
        
        return "\n\n".join(explanation_parts)
    
    def _generate_sql_documentation(self, kpi_definition: KPIDefinition) -> str:
        """Generate SQL documentation for KPI."""
        doc_parts = []
        
        # SQL Overview
        doc_parts.append(f"-- SQL Documentation for KPI: {kpi_definition.name}")
        doc_parts.append(f"-- Description: {kpi_definition.description}")
        doc_parts.append(f"-- KPI Type: {kpi_definition.kpi_type.value}")
        doc_parts.append("")
        
        # Calculation Logic
        doc_parts.append("-- Calculation Logic:")
        doc_parts.append(f"-- {kpi_definition.calculation_logic}")
        doc_parts.append("")
        
        # SQL Expression
        doc_parts.append("-- SQL Expression:")
        doc_parts.append(kpi_definition.sql_expression)
        doc_parts.append("")
        
        # Data Sources
        if kpi_definition.measures_used or kpi_definition.dimensions_used:
            doc_parts.append("-- Data Sources:")
            doc_parts.append(f"-- Fact Table: {kpi_definition.fact_table}")
            if kpi_definition.measures_used:
                doc_parts.append(f"-- Measures: {', '.join(kpi_definition.measures_used)}")
            if kpi_definition.dimensions_used:
                doc_parts.append(f"-- Dimensions: {', '.join(kpi_definition.dimensions_used)}")
            doc_parts.append("")
        
        # Usage Notes
        doc_parts.append("-- Usage Notes:")
        doc_parts.append("-- This query should be executed against the dimensional model")
        doc_parts.append("-- Add appropriate WHERE clauses for filtering")
        doc_parts.append("-- Consider adding GROUP BY clauses for dimensional analysis")
        
        return "\n".join(doc_parts)
    
    def _generate_comprehensive_sql_documentation(self, kpi_definition: KPIDefinition) -> str:
        """Generate comprehensive SQL documentation with detailed explanations for KPI."""
        doc_parts = []
        
        # Header with comprehensive information
        doc_parts.append("=" * 80)
        doc_parts.append(f"SQL DOCUMENTATION FOR KPI: {kpi_definition.name.upper()}")
        doc_parts.append("=" * 80)
        doc_parts.append("")
        
        # KPI Overview Section
        doc_parts.append("-- KPI OVERVIEW")
        doc_parts.append(f"-- Name: {kpi_definition.name}")
        doc_parts.append(f"-- Description: {kpi_definition.description}")
        doc_parts.append(f"-- Type: {kpi_definition.kpi_type.value.upper()}")
        doc_parts.append(f"-- Business Value: {kpi_definition.business_value}")
        doc_parts.append("")
        
        # Calculation Logic Section
        doc_parts.append("-- CALCULATION LOGIC")
        doc_parts.append(f"-- Logic: {kpi_definition.calculation_logic}")
        doc_parts.append("")
        
        # Data Sources Section
        doc_parts.append("-- DATA SOURCES")
        doc_parts.append(f"-- Primary Fact Table: {kpi_definition.fact_table}")
        
        if kpi_definition.measures_used:
            doc_parts.append("-- Required Measures:")
            for measure in kpi_definition.measures_used:
                doc_parts.append(f"--   • {measure}")
        
        if kpi_definition.dimensions_used:
            doc_parts.append("-- Related Dimensions:")
            for dimension in kpi_definition.dimensions_used:
                doc_parts.append(f"--   • {dimension}")
        doc_parts.append("")
        
        # SQL Implementation Section
        doc_parts.append("-- SQL IMPLEMENTATION")
        doc_parts.append("-- Core calculation:")
        doc_parts.append(kpi_definition.sql_expression)
        doc_parts.append("")
        
        # Example Usage Section
        doc_parts.append("-- EXAMPLE USAGE")
        example_sql = self._generate_example_sql(kpi_definition)
        doc_parts.append(example_sql)
        doc_parts.append("")
        
        # Performance Considerations
        doc_parts.append("-- PERFORMANCE CONSIDERATIONS")
        performance_notes = self._generate_performance_notes(kpi_definition)
        for note in performance_notes:
            doc_parts.append(f"-- • {note}")
        doc_parts.append("")
        
        # Usage Guidelines
        doc_parts.append("-- USAGE GUIDELINES")
        doc_parts.append("-- • Execute against the dimensional model schema")
        doc_parts.append("-- • Add WHERE clauses for time period filtering")
        doc_parts.append("-- • Use GROUP BY for dimensional breakdowns")
        doc_parts.append("-- • Consider HAVING clauses for result filtering")
        if kpi_definition.dimensions_used:
            doc_parts.append(f"-- • Available dimensions for grouping: {', '.join(kpi_definition.dimensions_used)}")
        doc_parts.append("")
        
        # Footer
        doc_parts.append("=" * 80)
        doc_parts.append(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        doc_parts.append("=" * 80)
        
        return "\n".join(doc_parts)
    
    def _generate_example_sql(self, kpi_definition: KPIDefinition) -> str:
        """Generate example SQL query for the KPI."""
        example_parts = []
        
        # Basic SELECT structure
        example_parts.append("SELECT")
        
        # Add dimensions if available
        if kpi_definition.dimensions_used:
            for dim in kpi_definition.dimensions_used[:2]:  # Limit to first 2 dimensions
                example_parts.append(f"    {dim},")
        
        # Add the KPI calculation
        kpi_calc = kpi_definition.sql_expression
        example_parts.append(f"    {kpi_calc} AS {kpi_definition.name.lower().replace(' ', '_')}")
        
        # FROM clause
        example_parts.append(f"FROM {kpi_definition.fact_table}")
        
        # Add JOINs if dimensions are used
        if kpi_definition.dimensions_used:
            for dim in kpi_definition.dimensions_used[:2]:
                dim_table = f"{dim}_dim"
                join_key = f"{dim}_id"
                example_parts.append(f"LEFT JOIN {dim_table} ON {kpi_definition.fact_table}.{join_key} = {dim_table}.{join_key}")
        
        # Add WHERE clause example
        example_parts.append("WHERE")
        example_parts.append("    -- Add your filtering conditions here")
        example_parts.append("    -- Example: date_column >= '2024-01-01'")
        
        # Add GROUP BY if dimensions are used
        if kpi_definition.dimensions_used:
            example_parts.append("GROUP BY")
            group_by_cols = []
            for dim in kpi_definition.dimensions_used[:2]:
                group_by_cols.append(f"    {dim}")
            example_parts.append(",\n".join(group_by_cols))
        
        # Add ORDER BY
        if kpi_definition.dimensions_used:
            example_parts.append(f"ORDER BY {kpi_definition.dimensions_used[0]}")
        else:
            example_parts.append(f"ORDER BY {kpi_definition.name.lower().replace(' ', '_')} DESC")
        
        return "\n".join(example_parts) + ";"
    
    def _generate_performance_notes(self, kpi_definition: KPIDefinition) -> List[str]:
        """Generate performance notes for KPI calculation."""
        notes = []
        
        # Notes based on KPI type
        if kpi_definition.kpi_type == KPIType.COUNT:
            notes.append("COUNT operations are generally fast but benefit from proper indexing")
            notes.append("Consider using COUNT(*) instead of COUNT(column) when counting all rows")
        elif kpi_definition.kpi_type in [KPIType.SUM, KPIType.AVERAGE]:
            notes.append("Aggregation operations can be expensive on large datasets")
            notes.append("Consider pre-aggregating data for frequently accessed metrics")
            notes.append("Ensure numeric columns are properly indexed")
        elif kpi_definition.kpi_type in [KPIType.RATIO, KPIType.PERCENTAGE]:
            notes.append("Ratio calculations may require multiple passes over data")
            notes.append("Consider using window functions for complex ratio calculations")
            notes.append("Be careful with division by zero scenarios")
        
        # Notes based on dimensions used
        if len(kpi_definition.dimensions_used) > 2:
            notes.append("Multiple dimensions may require complex JOINs - consider performance impact")
        
        if kpi_definition.dimensions_used:
            notes.append("Ensure foreign key columns are indexed for efficient JOINs")
        
        # General performance notes
        notes.extend([
            "Add appropriate WHERE clauses to filter data early in query execution",
            "Use LIMIT clauses when testing queries on large datasets",
            "Consider partitioning large fact tables by date for better performance"
        ])
        
        return notes
    
    def _generate_optimization_suggestions(self, kpi_definition: KPIDefinition) -> List[str]:
        """Generate optimization suggestions for KPI calculation."""
        suggestions = []
        
        # Index suggestions
        if kpi_definition.fact_table:
            if kpi_definition.dimensions_used:
                for dim in kpi_definition.dimensions_used:
                    suggestions.append(f"Create index on {kpi_definition.fact_table}({dim}_id) for efficient JOINs")
            
            if kpi_definition.measures_used:
                for measure in kpi_definition.measures_used:
                    if kpi_definition.kpi_type in [KPIType.SUM, KPIType.AVERAGE]:
                        suggestions.append(f"Create index on {kpi_definition.fact_table}({measure}) for aggregation performance")
        
        # Query optimization suggestions
        suggestions.extend([
            "Use appropriate WHERE clauses to filter data early",
            "Consider materialized views for frequently accessed KPIs",
            "Use EXPLAIN PLAN to analyze query execution",
            "Consider columnstore indexes for analytical workloads"
        ])
        
        # KPI-specific optimizations
        if kpi_definition.kpi_type == KPIType.COUNT:
            suggestions.append("For large tables, consider approximate count functions if exact counts aren't required")
        elif kpi_definition.kpi_type in [KPIType.RATIO, KPIType.PERCENTAGE]:
            suggestions.append("Use CASE statements to handle division by zero scenarios")
            suggestions.append("Consider using window functions for running ratios")
        
        return suggestions
    
    def _calculate_documentation_completeness(self, kpi_definition: KPIDefinition) -> float:
        """Calculate documentation completeness score for enhanced KPI definition."""
        score = 0.0
        total_checks = 10
        
        # Core documentation elements
        if kpi_definition.name and kpi_definition.name.strip():
            score += 1
        if kpi_definition.description and kpi_definition.description.strip():
            score += 1
        if kpi_definition.business_value and kpi_definition.business_value.strip():
            score += 1
        if kpi_definition.calculation_logic and kpi_definition.calculation_logic.strip():
            score += 1
        if kpi_definition.sql_expression and kpi_definition.sql_expression.strip() != "-- Custom SQL expression needed":
            score += 1
        
        # Enhanced documentation elements
        if kpi_definition.business_explanation and kpi_definition.business_explanation.strip():
            score += 1
        if kpi_definition.sql_documentation and kpi_definition.sql_documentation.strip():
            score += 1
        if kpi_definition.performance_notes and len(kpi_definition.performance_notes) > 0:
            score += 1
        if kpi_definition.optimization_suggestions and len(kpi_definition.optimization_suggestions) > 0:
            score += 1
        
        # Data source documentation
        if kpi_definition.measures_used or kpi_definition.dimensions_used:
            score += 1
        
        return score / total_checks
    
    async def generate_optimized_sql(self, kpi_definition: KPIDefinition, 
                                   schema_context: Dict[str, Any]) -> KPIDefinition:
        """
        Generate optimized SQL queries for KPI calculations using GROQ API.
        
        This method implements core functionality for task 6.4:
        - Generate optimized SQL queries for KPI calculations using GROQ API
        - Implement automatic SQL optimization and performance suggestions
        - Add SQL query explanation and documentation generation
        
        Args:
            kpi_definition: KPI definition to generate SQL for
            schema_context: Schema context including table structures and relationships
            
        Returns:
            Enhanced KPI definition with optimized SQL and performance suggestions
        """
        logger.info(f"Generating optimized SQL for KPI: {kpi_definition.name}")
        
        # Create enhanced copy
        enhanced_kpi = KPIDefinition(
            name=kpi_definition.name,
            description=kpi_definition.description,
            kpi_type=kpi_definition.kpi_type,
            calculation_logic=kpi_definition.calculation_logic,
            sql_expression=kpi_definition.sql_expression,
            measures_used=kpi_definition.measures_used,
            dimensions_used=kpi_definition.dimensions_used,
            fact_table=kpi_definition.fact_table,
            business_value=kpi_definition.business_value,
            confidence_score=kpi_definition.confidence_score,
            source_type=kpi_definition.source_type,
            metadata=kpi_definition.metadata or {},
            business_explanation=kpi_definition.business_explanation,
            sql_documentation=kpi_definition.sql_documentation
        )
        
        # Try LLM-powered SQL generation first
        if self.groq_service.is_available():
            try:
                sql_result = await self._generate_llm_optimized_sql(kpi_definition, schema_context)
                if sql_result:
                    enhanced_kpi.sql_expression = sql_result.get("primary_sql", kpi_definition.sql_expression)
                    enhanced_kpi.alternative_sql = sql_result.get("alternative_sql")
                    enhanced_kpi.performance_notes = sql_result.get("performance_notes", [])
                    enhanced_kpi.optimization_suggestions = sql_result.get("optimization_suggestions", [])
                    enhanced_kpi.required_indexes = sql_result.get("required_indexes", [])
                    enhanced_kpi.estimated_complexity = sql_result.get("estimated_complexity", "medium")
                    
                    # Update SQL documentation with optimization notes
                    enhanced_kpi.sql_documentation = self._enhance_sql_documentation(
                        enhanced_kpi.sql_documentation or "", sql_result
                    )
                    
                    logger.info(f"Generated LLM-optimized SQL for KPI: {kpi_definition.name}")
                else:
                    # Fall back to rule-based optimization if LLM returns no results
                    enhanced_kpi = self._apply_rule_based_sql_optimization(enhanced_kpi, schema_context)
            except Exception as e:
                logger.warning(f"LLM SQL generation failed: {str(e)}")
                # Fall back to rule-based optimization
                enhanced_kpi = self._apply_rule_based_sql_optimization(enhanced_kpi, schema_context)
        else:
            # Use rule-based optimization when LLM is not available
            enhanced_kpi = self._apply_rule_based_sql_optimization(enhanced_kpi, schema_context)
        
        # Ensure we have performance notes and optimization suggestions
        if not enhanced_kpi.performance_notes:
            enhanced_kpi.performance_notes = self._generate_performance_notes(enhanced_kpi)
        
        if not enhanced_kpi.optimization_suggestions:
            enhanced_kpi.optimization_suggestions = self._generate_optimization_suggestions(enhanced_kpi)
        
        # Generate comprehensive SQL documentation if not already present
        if not enhanced_kpi.sql_documentation:
            enhanced_kpi.sql_documentation = self._generate_comprehensive_sql_documentation(enhanced_kpi)
        
        # Update metadata with optimization information
        enhanced_kpi.metadata.update({
            "sql_optimized": True,
            "optimization_timestamp": datetime.now().isoformat(),
            "llm_sql_enhanced": self.groq_service.is_available(),
            "has_alternative_sql": enhanced_kpi.alternative_sql is not None,
            "performance_notes_count": len(enhanced_kpi.performance_notes or []),
            "optimization_suggestions_count": len(enhanced_kpi.optimization_suggestions or []),
            "required_indexes_count": len(enhanced_kpi.required_indexes or [])
        })
        
        return enhanced_kpi
    
    async def _generate_llm_optimized_sql(self, kpi_definition: KPIDefinition, 
                                        schema_context: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Generate LLM-optimized SQL for KPI calculation."""
        kpi_data = {
            "name": kpi_definition.name,
            "description": kpi_definition.description,
            "kpi_type": kpi_definition.kpi_type.value,
            "calculation_logic": kpi_definition.calculation_logic,
            "current_sql": kpi_definition.sql_expression,
            "measures_used": kpi_definition.measures_used,
            "dimensions_used": kpi_definition.dimensions_used,
            "fact_table": kpi_definition.fact_table
        }
        
        llm_response = await self.groq_service.generate_kpi_sql(kpi_data, schema_context)
        
        if llm_response.suggestions and len(llm_response.suggestions) > 0:
            return llm_response.suggestions[0]
        
        return None
    
    def _apply_rule_based_sql_optimization(self, kpi_definition: KPIDefinition, 
                                         schema_context: Dict[str, Any]) -> KPIDefinition:
        """Apply rule-based SQL optimization."""
        # Basic optimization suggestions
        optimization_suggestions = []
        performance_notes = []
        required_indexes = []
        
        # Analyze current SQL
        sql_upper = kpi_definition.sql_expression.upper()
        
        # Index suggestions based on KPI type
        if kpi_definition.fact_table:
            if kpi_definition.dimensions_used:
                for dim in kpi_definition.dimensions_used:
                    required_indexes.append(f"INDEX ON {kpi_definition.fact_table}({dim})")
            
            if kpi_definition.measures_used:
                for measure in kpi_definition.measures_used:
                    if "SUM(" in sql_upper or "AVG(" in sql_upper:
                        required_indexes.append(f"INDEX ON {kpi_definition.fact_table}({measure})")
        
        # Performance notes based on KPI type
        if kpi_definition.kpi_type == KPIType.COUNT:
            performance_notes.append("COUNT operations are generally fast but can benefit from proper indexing")
            optimization_suggestions.append("Consider using COUNT(*) instead of COUNT(column) when counting all rows")
        elif kpi_definition.kpi_type in [KPIType.SUM, KPIType.AVERAGE]:
            performance_notes.append("Aggregation operations can be expensive on large datasets")
            optimization_suggestions.append("Consider pre-aggregating data for frequently accessed metrics")
        elif kpi_definition.kpi_type in [KPIType.RATIO, KPIType.PERCENTAGE]:
            performance_notes.append("Ratio calculations may require multiple passes over data")
            optimization_suggestions.append("Consider using window functions for complex ratio calculations")
        
        # General optimization suggestions
        optimization_suggestions.extend([
            "Add appropriate WHERE clauses to filter data early",
            "Use LIMIT clauses when testing queries",
            "Consider partitioning large fact tables by date"
        ])
        
        # Estimate complexity
        complexity_factors = 0
        if len(kpi_definition.dimensions_used) > 2:
            complexity_factors += 1
        if len(kpi_definition.measures_used) > 3:
            complexity_factors += 1
        if "JOIN" in sql_upper:
            complexity_factors += 1
        if any(func in sql_upper for func in ["WINDOW", "PARTITION", "CASE"]):
            complexity_factors += 1
        
        if complexity_factors == 0:
            estimated_complexity = "low"
        elif complexity_factors <= 2:
            estimated_complexity = "medium"
        else:
            estimated_complexity = "high"
        
        # Update KPI definition
        kpi_definition.performance_notes = performance_notes
        kpi_definition.optimization_suggestions = optimization_suggestions
        kpi_definition.required_indexes = required_indexes
        kpi_definition.estimated_complexity = estimated_complexity
        
        return kpi_definition
    
    def _enhance_sql_documentation(self, existing_doc: str, sql_result: Dict[str, Any]) -> str:
        """Enhance SQL documentation with optimization information."""
        doc_parts = [existing_doc] if existing_doc else []
        
        # Add optimization section
        doc_parts.append("")
        doc_parts.append("-- Performance Optimization:")
        
        if sql_result.get("performance_notes"):
            for note in sql_result["performance_notes"]:
                doc_parts.append(f"-- • {note}")
        
        if sql_result.get("required_indexes"):
            doc_parts.append("")
            doc_parts.append("-- Recommended Indexes:")
            for index in sql_result["required_indexes"]:
                doc_parts.append(f"-- {index}")
        
        if sql_result.get("estimated_complexity"):
            doc_parts.append("")
            doc_parts.append(f"-- Estimated Complexity: {sql_result['estimated_complexity']}")
        
        if sql_result.get("alternative_sql"):
            doc_parts.append("")
            doc_parts.append("-- Alternative SQL Implementation:")
            doc_parts.append(f"-- {sql_result['alternative_sql']}")
        
        return "\n".join(doc_parts)
    
    async def create_comprehensive_kpi_metadata(self, kpi_definition: KPIDefinition, 
                                              schema_context: Dict[str, Any],
                                              business_context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Create comprehensive KPI metadata with business context.
        
        This method implements core functionality for task 6.4:
        - Create comprehensive KPI metadata with business context
        - Ensure all necessary metadata for user understanding per requirement 4.4
        
        Args:
            kpi_definition: KPI definition to create metadata for
            schema_context: Schema context for technical details
            business_context: Optional business context for enhanced metadata
            
        Returns:
            Comprehensive metadata dictionary with all necessary information for user understanding
        """
        logger.info(f"Creating comprehensive metadata for KPI: {kpi_definition.name}")
        
        # Base metadata structure
        metadata = {
            "kpi_name": kpi_definition.name,
            "description": kpi_definition.description,
            "kpi_type": kpi_definition.kpi_type.value,
            "creation_timestamp": datetime.now().isoformat(),
            "source_type": kpi_definition.source_type,
            "confidence_score": kpi_definition.confidence_score,
            
            # Technical details - core requirement for 4.4 (calculation logic and data sources)
            "technical_details": {
                "fact_table": kpi_definition.fact_table,
                "measures_used": kpi_definition.measures_used,
                "dimensions_used": kpi_definition.dimensions_used,
                "calculation_logic": kpi_definition.calculation_logic,
                "sql_expression": kpi_definition.sql_expression,
                "estimated_complexity": kpi_definition.estimated_complexity or "medium",
                "alternative_sql": kpi_definition.alternative_sql,
                "data_sources_summary": self._generate_data_sources_summary(kpi_definition)
            },
            
            # Business context - enhanced for user understanding
            "business_context": {
                "business_value": kpi_definition.business_value,
                "business_explanation": kpi_definition.business_explanation or "No detailed explanation available",
                "interpretation_guidelines": self._generate_interpretation_guide(kpi_definition),
                "usage_recommendations": self._generate_usage_guidelines(kpi_definition)
            },
            
            # Performance information - optimization and performance suggestions
            "performance_info": {
                "performance_notes": kpi_definition.performance_notes or [],
                "optimization_suggestions": kpi_definition.optimization_suggestions or [],
                "required_indexes": kpi_definition.required_indexes or [],
                "alternative_sql": kpi_definition.alternative_sql,
                "complexity_analysis": self._generate_complexity_analysis(kpi_definition)
            },
            
            # Documentation - comprehensive documentation for user understanding
            "documentation": {
                "sql_documentation": kpi_definition.sql_documentation or "No SQL documentation available",
                "usage_guidelines": self._generate_usage_guidelines(kpi_definition),
                "interpretation_guide": self._generate_interpretation_guide(kpi_definition),
                "example_queries": self._generate_example_queries(kpi_definition),
                "troubleshooting_guide": self._generate_troubleshooting_guide(kpi_definition)
            },
            
            # Quality indicators - completeness and quality metrics
            "quality_indicators": {
                "has_business_explanation": bool(kpi_definition.business_explanation),
                "has_sql_documentation": bool(kpi_definition.sql_documentation),
                "has_performance_notes": bool(kpi_definition.performance_notes),
                "has_optimization_suggestions": bool(kpi_definition.optimization_suggestions),
                "has_calculation_logic": bool(kpi_definition.calculation_logic),
                "has_data_sources": bool(kpi_definition.measures_used or kpi_definition.dimensions_used),
                "completeness_score": self._calculate_completeness_score(kpi_definition),
                "documentation_completeness": self._calculate_documentation_completeness(kpi_definition),
                "meets_requirement_4_4": self._validate_requirement_4_4_compliance(kpi_definition)
            }
        }
        
        # Add business context if provided
        if business_context:
            metadata["business_context"].update({
                "domain": business_context.get("domain", "unknown"),
                "stakeholders": business_context.get("stakeholders", []),
                "reporting_frequency": business_context.get("reporting_frequency", "unknown"),
                "target_audience": business_context.get("target_audience", []),
                "business_objectives": business_context.get("business_objectives", [])
            })
        
        # Add schema context information
        if schema_context:
            metadata["technical_details"].update({
                "schema_version": schema_context.get("version", "unknown"),
                "data_sources": schema_context.get("data_sources", []),
                "last_updated": schema_context.get("last_updated", "unknown"),
                "table_relationships": schema_context.get("relationships", [])
            })
        
        # Add validation results
        validation_results = self.validate_kpi_definition(kpi_definition)
        metadata["validation"] = {
            "is_valid": validation_results["is_valid"],
            "errors": validation_results["errors"],
            "warnings": validation_results["warnings"],
            "suggestions": validation_results["suggestions"]
        }
        
        return metadata
    
    def _generate_data_sources_summary(self, kpi_definition: KPIDefinition) -> str:
        """Generate a summary of data sources used by the KPI."""
        summary_parts = []
        
        summary_parts.append(f"Primary fact table: {kpi_definition.fact_table}")
        
        if kpi_definition.measures_used:
            summary_parts.append(f"Measures: {', '.join(kpi_definition.measures_used)}")
        
        if kpi_definition.dimensions_used:
            summary_parts.append(f"Dimensions: {', '.join(kpi_definition.dimensions_used)}")
        
        if not kpi_definition.measures_used and not kpi_definition.dimensions_used:
            summary_parts.append("No specific measures or dimensions specified")
        
        return "; ".join(summary_parts)
    
    def _generate_complexity_analysis(self, kpi_definition: KPIDefinition) -> Dict[str, Any]:
        """Generate complexity analysis for the KPI."""
        analysis = {
            "estimated_complexity": kpi_definition.estimated_complexity or "medium",
            "complexity_factors": [],
            "performance_impact": "medium",
            "scalability_considerations": []
        }
        
        # Analyze complexity factors
        if len(kpi_definition.dimensions_used) > 2:
            analysis["complexity_factors"].append("Multiple dimensions require complex JOINs")
            analysis["performance_impact"] = "high"
        
        if len(kpi_definition.measures_used) > 3:
            analysis["complexity_factors"].append("Multiple measures increase calculation complexity")
        
        if kpi_definition.kpi_type in [KPIType.RATIO, KPIType.PERCENTAGE]:
            analysis["complexity_factors"].append("Ratio calculations require careful handling of edge cases")
        
        # Scalability considerations
        if kpi_definition.dimensions_used:
            analysis["scalability_considerations"].append("Performance may degrade with large dimension tables")
        
        if kpi_definition.kpi_type in [KPIType.SUM, KPIType.AVERAGE]:
            analysis["scalability_considerations"].append("Aggregation performance depends on fact table size")
        
        analysis["scalability_considerations"].append("Consider partitioning strategies for large datasets")
        
        return analysis
    
    def _generate_example_queries(self, kpi_definition: KPIDefinition) -> List[str]:
        """Generate example queries for the KPI."""
        examples = []
        
        # Basic query example
        basic_example = self._generate_example_sql(kpi_definition)
        examples.append(f"Basic calculation:\n{basic_example}")
        
        # Time-based example if applicable
        if kpi_definition.dimensions_used:
            time_example = basic_example.replace(
                "-- Example: date_column >= '2024-01-01'",
                "date_column >= '2024-01-01' AND date_column < '2024-02-01'"
            )
            examples.append(f"Monthly calculation:\n{time_example}")
        
        # Top N example
        if kpi_definition.dimensions_used:
            top_n_example = basic_example.replace(
                f"ORDER BY {kpi_definition.dimensions_used[0]}",
                f"ORDER BY {kpi_definition.name.lower().replace(' ', '_')} DESC\nLIMIT 10"
            )
            examples.append(f"Top 10 results:\n{top_n_example}")
        
        return examples
    
    def _generate_troubleshooting_guide(self, kpi_definition: KPIDefinition) -> List[str]:
        """Generate troubleshooting guide for the KPI."""
        guide = []
        
        # Common issues based on KPI type
        if kpi_definition.kpi_type == KPIType.COUNT:
            guide.extend([
                "If count is zero, check data availability in the fact table",
                "Verify WHERE clause conditions are not too restrictive",
                "Check for NULL values in key columns"
            ])
        elif kpi_definition.kpi_type in [KPIType.SUM, KPIType.AVERAGE]:
            guide.extend([
                "If results are NULL, check for missing data in measure columns",
                "Verify numeric data types for measure columns",
                "Check for outliers that might skew results"
            ])
        elif kpi_definition.kpi_type in [KPIType.RATIO, KPIType.PERCENTAGE]:
            guide.extend([
                "Check for division by zero scenarios",
                "Verify both numerator and denominator calculations",
                "Consider using NULLIF to handle zero denominators"
            ])
        
        # General troubleshooting
        guide.extend([
            "Verify table and column names match the schema",
            "Check JOIN conditions for dimension tables",
            "Use EXPLAIN PLAN to analyze query performance",
            "Validate data types and formats"
        ])
        
        return guide
    
    def _validate_requirement_4_4_compliance(self, kpi_definition: KPIDefinition) -> bool:
        """
        Validate that KPI definition meets requirement 4.4:
        'WHEN displaying KPIs, THE System SHALL show clear definitions including calculation logic and data sources'
        """
        # Check for clear definition (name and description)
        has_clear_definition = (
            bool(kpi_definition.name and kpi_definition.name.strip()) and
            bool(kpi_definition.description and kpi_definition.description.strip())
        )
        
        # Check for calculation logic
        has_calculation_logic = bool(
            kpi_definition.calculation_logic and kpi_definition.calculation_logic.strip()
        )
        
        # Check for data sources information
        has_data_sources = (
            bool(kpi_definition.fact_table and kpi_definition.fact_table.strip()) and
            (bool(kpi_definition.measures_used) or bool(kpi_definition.dimensions_used))
        )
        
        # Check for SQL expression (implementation detail)
        has_sql_expression = bool(
            kpi_definition.sql_expression and 
            kpi_definition.sql_expression.strip() and
            kpi_definition.sql_expression.strip() != "-- Custom SQL expression needed"
        )
        
        return has_clear_definition and has_calculation_logic and has_data_sources and has_sql_expression
    
    def _generate_usage_guidelines(self, kpi_definition: KPIDefinition) -> List[str]:
        """Generate usage guidelines for KPI."""
        guidelines = []
        
        # Basic usage
        guidelines.append(f"Use {kpi_definition.name} to monitor {kpi_definition.description.lower()}")
        
        # Frequency recommendations
        if kpi_definition.kpi_type in [KPIType.COUNT, KPIType.SUM]:
            guidelines.append("Review daily or weekly to track volume trends")
        elif kpi_definition.kpi_type == KPIType.AVERAGE:
            guidelines.append("Monitor regularly to identify performance shifts")
        elif kpi_definition.kpi_type in [KPIType.RATIO, KPIType.PERCENTAGE]:
            guidelines.append("Track monthly or quarterly for strategic insights")
        
        # Dimensional analysis
        if kpi_definition.dimensions_used:
            guidelines.append(f"Break down by {', '.join(kpi_definition.dimensions_used)} for detailed analysis")
        
        # Comparison recommendations
        guidelines.append("Compare against historical periods to identify trends")
        guidelines.append("Set target thresholds for proactive monitoring")
        
        return guidelines
    
    def _generate_interpretation_guide(self, kpi_definition: KPIDefinition) -> List[str]:
        """Generate interpretation guide for KPI."""
        guide = []
        
        # Value interpretation
        if kpi_definition.kpi_type == KPIType.COUNT:
            guide.append("Higher values indicate increased activity or volume")
            guide.append("Zero values may indicate system issues or lack of activity")
        elif kpi_definition.kpi_type == KPIType.SUM:
            guide.append("Higher values show increased total amounts")
            guide.append("Sudden changes may indicate data quality issues or business events")
        elif kpi_definition.kpi_type == KPIType.AVERAGE:
            guide.append("Values represent typical performance levels")
            guide.append("Significant deviations from historical averages warrant investigation")
        elif kpi_definition.kpi_type in [KPIType.RATIO, KPIType.PERCENTAGE]:
            guide.append("Values closer to optimal ranges indicate better performance")
            guide.append("Extreme values may indicate calculation errors or exceptional circumstances")
        
        # Trend interpretation
        guide.append("Consistent upward trends may indicate growth or improvement")
        guide.append("Consistent downward trends may indicate decline or issues")
        guide.append("High volatility may indicate unstable processes or external factors")
        
        return guide
    
    def _calculate_completeness_score(self, kpi_definition: KPIDefinition) -> float:
        """Calculate completeness score for KPI definition."""
        score = 0.0
        total_checks = 8
        
        # Required fields
        if kpi_definition.name:
            score += 1
        if kpi_definition.description:
            score += 1
        if kpi_definition.sql_expression and kpi_definition.sql_expression != "-- Custom SQL expression needed":
            score += 1
        if kpi_definition.business_value:
            score += 1
        
        # Enhanced documentation
        if kpi_definition.business_explanation:
            score += 1
        if kpi_definition.sql_documentation:
            score += 1
        if kpi_definition.performance_notes:
            score += 1
        if kpi_definition.optimization_suggestions:
            score += 1
        
        return score / total_checks

    async def suggest_kpis_for_tests(self, fact_tables: List[Dict[str, Any]], data_profile: Dict[str, Any]) -> Dict[str, Any]:
        """
        Wrapper method for backward compatibility with tests.
        Converts input to expected format and returns results in test-expected format.
        """
        try:
            from .modeling_engine import FactTableSuggestion, DimensionSuggestion, ConfidenceLevel
            
            # Convert fact tables dict to FactTableSuggestion objects
            fact_table_suggestions = []
            for ft_data in fact_tables:
                suggestion = FactTableSuggestion(
                    table_name=ft_data.get("table_name", "unknown"),
                    confidence_score=ft_data.get("confidence_score", 0.5),
                    confidence_level=ConfidenceLevel.MEDIUM,
                    reasoning=ft_data.get("reasoning", "Test data"),
                    measures=ft_data.get("measures", []),
                    potential_grain=[],
                    business_context="Test context",
                    source_type="test"
                )
                fact_table_suggestions.append(suggestion)
            
            # Create empty dimension suggestions for testing
            dimension_suggestions = []
            
            # Call the actual method
            kpi_collection = await self.suggest_kpis(fact_table_suggestions, dimension_suggestions)
            
            # Convert to expected format
            return {
                "kpi_collection": {
                    "basic_kpis": [
                        {
                            "kpi_name": kpi.kpi_name,
                            "calculation_type": kpi.kpi_type.value,
                            "measure_column": kpi.measure_columns[0] if kpi.measure_columns else "",
                            "description": kpi.description
                        } for kpi in kpi_collection.basic_kpis
                    ]
                },
                "fallback_used": not kpi_collection.llm_available,
                "error_message": "" if kpi_collection.llm_available else "LLM service unavailable"
            }
            
        except Exception as e:
            logger.error(f"Error in suggest_kpis_for_tests: {str(e)}")
            return {
                "kpi_collection": {"basic_kpis": []},
                "fallback_used": True,
                "error_message": str(e)
            }

    def calculate_kpi_fallback(self, kpi_definition: Dict[str, Any], sample_data: Any) -> Dict[str, Any]:
        """
        Calculate KPI using fallback rule-based logic when LLM is unavailable.
        """
        try:
            import pandas as pd
            
            # Convert to DataFrame if needed
            if not isinstance(sample_data, pd.DataFrame):
                return {
                    "fallback_used": True,
                    "error_message": "Invalid data format for KPI calculation",
                    "value": None
                }
            
            calculation_type = kpi_definition.get("calculation_type", "sum").lower()
            measure_column = kpi_definition.get("measure_column")
            
            if not measure_column or measure_column not in sample_data.columns:
                return {
                    "fallback_used": True,
                    "error_message": f"Measure column '{measure_column}' not found in data",
                    "value": None
                }
            
            # Perform calculation based on type
            if calculation_type == "sum":
                value = sample_data[measure_column].sum()
            elif calculation_type == "count":
                value = len(sample_data)
            elif calculation_type == "average" or calculation_type == "avg":
                value = sample_data[measure_column].mean()
            elif calculation_type == "min":
                value = sample_data[measure_column].min()
            elif calculation_type == "max":
                value = sample_data[measure_column].max()
            else:
                return {
                    "fallback_used": True,
                    "error_message": f"Unsupported calculation type: {calculation_type}",
                    "value": None
                }
            
            return {
                "fallback_used": True,
                "error_message": "LLM unavailable, using rule-based calculation",
                "value": float(value) if pd.notna(value) else 0.0,
                "calculation_type": calculation_type,
                "measure_column": measure_column
            }
            
        except Exception as e:
            return {
                "fallback_used": True,
                "error_message": f"KPI calculation failed: {str(e)}",
                "value": None
            }


# Global instance
kpi_engine = KPIEngine()