"""
GROQ API service for LLM-powered analytics intelligence.
"""

import asyncio
import json
import logging
from typing import Dict, Any, Optional, List
from dataclasses import dataclass
from enum import Enum

from groq import Groq
from groq.types.chat import ChatCompletion

from ..core.config import settings

logger = logging.getLogger(__name__)


class PromptType(Enum):
    """Types of prompts for different modeling tasks."""
    FACT_TABLE_DETECTION = "fact_table_detection"
    DIMENSION_DETECTION = "dimension_detection"
    TIME_DIMENSION_DETECTION = "time_dimension_detection"
    STAR_SCHEMA_GENERATION = "star_schema_generation"
    RELATIONSHIP_INFERENCE = "relationship_inference"
    KPI_SUGGESTION = "kpi_suggestion"


@dataclass
class LLMResponse:
    """Structured response from LLM."""
    content: str
    confidence_score: float
    reasoning: str
    suggestions: List[Dict[str, Any]]
    metadata: Dict[str, Any]


@dataclass
class GroqAPIError(Exception):
    """Custom exception for GROQ API errors."""
    message: str
    error_code: Optional[str] = None
    retry_after: Optional[int] = None


class GroqService:
    """Service for interacting with GROQ API for dimensional modeling tasks."""
    
    def __init__(self):
        """Initialize GROQ service with configuration."""
        if not settings.GROQ_API_KEY:
            logger.warning("GROQ API key not configured. LLM features will be disabled.")
            self.client = None
        else:
            self.client = Groq(api_key=settings.GROQ_API_KEY)
        
        self.prompt_templates = self._load_prompt_templates()
    
    def _load_prompt_templates(self) -> Dict[PromptType, str]:
        """Load prompt templates for different modeling tasks."""
        return {
            PromptType.FACT_TABLE_DETECTION: """
You are an expert data architect analyzing a dataset for dimensional modeling.

Dataset Information:
{dataset_info}

Column Profiles:
{column_profiles}

Task: Identify potential fact tables from this dataset.

A fact table typically:
- Contains numeric measures (quantities, amounts, counts)
- Has foreign keys to dimension tables
- Represents business events or transactions
- Has a defined grain (level of detail)

Analyze the provided data and suggest which tables/views could serve as fact tables.
For each suggestion, provide:
1. Table name
2. Confidence score (0.0-1.0)
3. Reasoning for the suggestion
4. Identified measures (numeric columns)
5. Potential grain definition
6. Business context interpretation

Respond in JSON format:
{{
    "fact_table_suggestions": [
        {{
            "table_name": "string",
            "confidence_score": 0.0-1.0,
            "reasoning": "string",
            "measures": ["column1", "column2"],
            "potential_grain": ["grain_column1", "grain_column2"],
            "business_context": "string"
        }}
    ],
    "overall_confidence": 0.0-1.0,
    "analysis_notes": "string"
}}
""",
            
            PromptType.DIMENSION_DETECTION: """
You are an expert data architect analyzing a dataset for dimensional modeling.

Dataset Information:
{dataset_info}

Column Profiles:
{column_profiles}

Task: Identify potential dimension tables from this dataset.

A dimension table typically:
- Contains descriptive attributes (categorical data)
- Has a primary key
- Provides context for facts
- Contains relatively static reference data
- Has lower cardinality compared to fact tables

Analyze the provided data and suggest which tables/columns could serve as dimensions.
For each suggestion, provide:
1. Dimension name
2. Confidence score (0.0-1.0)
3. Reasoning for the suggestion
4. Attributes (descriptive columns)
5. Primary key candidate
6. Dimension type (e.g., Customer, Product, Geography, Time)

Respond in JSON format:
{{
    "dimension_suggestions": [
        {{
            "dimension_name": "string",
            "confidence_score": 0.0-1.0,
            "reasoning": "string",
            "attributes": ["attr1", "attr2"],
            "primary_key": "string",
            "dimension_type": "string",
            "business_context": "string"
        }}
    ],
    "overall_confidence": 0.0-1.0,
    "analysis_notes": "string"
}}
""",
            
            PromptType.TIME_DIMENSION_DETECTION: """
You are an expert data architect analyzing date/time columns for dimensional modeling.

Dataset Information:
{dataset_info}

Date/Time Columns:
{date_columns}

Task: Analyze date/time columns and suggest time dimension structure.

For time dimensions, consider:
- Date hierarchies (Year > Quarter > Month > Day)
- Business calendar vs fiscal calendar
- Time-based attributes (weekday, holiday flags, etc.)
- Granularity requirements

Analyze the provided date columns and suggest:
1. Time dimension structure
2. Hierarchies to include
3. Additional time attributes
4. Granularity recommendations

Respond in JSON format:
{{
    "time_dimension": {{
        "primary_date_column": "string",
        "confidence_score": 0.0-1.0,
        "reasoning": "string",
        "hierarchies": [
            {{
                "name": "string",
                "levels": ["Year", "Quarter", "Month", "Day"]
            }}
        ],
        "additional_attributes": [
            {{
                "name": "string",
                "description": "string",
                "data_type": "string"
            }}
        ],
        "recommended_granularity": "string"
    }},
    "analysis_notes": "string"
}}
""",
            
            PromptType.STAR_SCHEMA_GENERATION: """
You are an expert data architect creating a star schema design.

Fact Tables:
{fact_tables}

Dimensions:
{dimensions}

Task: Generate an optimal star schema design with proper relationships.

Consider:
- Fact-to-dimension relationships
- Foreign key mappings
- Schema optimization
- Business logic validation

Create a comprehensive star schema design including:
1. Schema structure
2. Relationships between tables
3. Metadata and documentation
4. Optimization recommendations

Respond in JSON format:
{{
    "star_schema": {{
        "schema_name": "string",
        "fact_tables": [
            {{
                "name": "string",
                "measures": ["measure1", "measure2"],
                "foreign_keys": [
                    {{
                        "column": "string",
                        "references_table": "string",
                        "references_column": "string"
                    }}
                ],
                "grain": ["grain_col1", "grain_col2"]
            }}
        ],
        "dimension_tables": [
            {{
                "name": "string",
                "primary_key": "string",
                "attributes": ["attr1", "attr2"],
                "type": "string"
            }}
        ],
        "relationships": [
            {{
                "from_table": "string",
                "from_column": "string",
                "to_table": "string",
                "to_column": "string",
                "relationship_type": "string"
            }}
        ]
    }},
    "optimization_suggestions": ["string"],
    "documentation": "string",
    "confidence_score": 0.0-1.0
}}
""",
            
            PromptType.RELATIONSHIP_INFERENCE: """
You are an expert data architect analyzing relationships between tables.

Schema Context:
{schema_context}

Data Context:
{data_context}

Task: Infer and validate relationships between fact and dimension tables.

Analyze the provided schema and data characteristics to:
1. Identify missing relationships
2. Validate existing relationships
3. Suggest relationship improvements
4. Provide confidence scores

Respond in JSON format:
{{
    "relationship_suggestions": [
        {{
            "from_table": "string",
            "from_column": "string",
            "to_table": "string",
            "to_column": "string",
            "relationship_type": "string",
            "confidence_score": 0.0-1.0,
            "reasoning": "string"
        }}
    ],
    "validation_results": [
        {{
            "relationship": "string",
            "is_valid": true/false,
            "issues": ["string"],
            "recommendations": ["string"]
        }}
    ],
    "overall_confidence": 0.0-1.0
}}
""",
            
            PromptType.KPI_SUGGESTION: """
You are an expert business analyst suggesting KPIs for dimensional models.

Fact Tables:
{fact_tables}

Dimensions:
{dimensions}

Business Context:
{business_context}

Task: Suggest relevant KPIs based on the dimensional model.

Consider:
- Business metrics that can be calculated from available measures
- Dimensional analysis possibilities
- Industry-standard KPIs
- Custom business logic requirements
- Context-aware suggestions based on business domain recognition

Suggest KPIs including:
1. Basic aggregations (SUM, COUNT, AVG)
2. Ratios and percentages
3. Time-based calculations
4. Dimensional breakdowns
5. Business-specific metrics

For each KPI, provide:
- Clear business name and description
- Precise calculation logic
- Measures and dimensions used
- Business value explanation
- Confidence in the suggestion

Respond in JSON format:
{{
    "kpi_suggestions": [
        {{
            "name": "string",
            "description": "string",
            "calculation": "string",
            "measures_used": ["string"],
            "dimensions_used": ["string"],
            "business_value": "string",
            "confidence_score": 0.0-1.0,
            "kpi_type": "sum|count|average|ratio|percentage|growth_rate|custom",
            "business_domain": "sales|marketing|finance|operations|hr|customer_service|supply_chain|generic"
        }}
    ],
    "calculation_examples": [
        {{
            "kpi_name": "string",
            "sql_example": "string",
            "explanation": "string"
        }}
    ],
    "business_domain_detected": "string",
    "overall_confidence": 0.0-1.0
}}
"""
        }
    
    async def _make_api_call(self, prompt: str, max_retries: int = None) -> ChatCompletion:
        """Make API call to GROQ with retry logic and error handling."""
        if not self.client:
            raise GroqAPIError("GROQ API client not initialized. Check API key configuration.")
        
        max_retries = max_retries or settings.GROQ_MAX_RETRIES
        retry_delay = settings.GROQ_RETRY_DELAY
        
        for attempt in range(max_retries + 1):
            try:
                response = self.client.chat.completions.create(
                    model=settings.GROQ_MODEL,
                    messages=[
                        {
                            "role": "system",
                            "content": "You are an expert data architect specializing in dimensional modeling and analytics. Provide accurate, well-reasoned responses in the requested JSON format."
                        },
                        {
                            "role": "user",
                            "content": prompt
                        }
                    ],
                    max_tokens=settings.GROQ_MAX_TOKENS,
                    temperature=settings.GROQ_TEMPERATURE,
                    timeout=settings.GROQ_TIMEOUT
                )
                return response
                
            except Exception as e:
                logger.warning(f"GROQ API call attempt {attempt + 1} failed: {str(e)}")
                
                if attempt == max_retries:
                    raise GroqAPIError(f"GROQ API call failed after {max_retries + 1} attempts: {str(e)}")
                
                # Exponential backoff
                await asyncio.sleep(retry_delay * (2 ** attempt))
    
    def _parse_llm_response(self, response: ChatCompletion, prompt_type: PromptType) -> LLMResponse:
        """Parse and validate LLM response."""
        try:
            content = response.choices[0].message.content
            
            # Try to extract JSON from markdown code blocks
            import re
            json_match = re.search(r'```json\s*\n(.*?)\n```', content, re.DOTALL)
            if json_match:
                json_content = json_match.group(1)
            else:
                # Try to find JSON without markdown
                json_match = re.search(r'\{.*\}', content, re.DOTALL)
                if json_match:
                    json_content = json_match.group(0)
                else:
                    json_content = content
            
            # Try to parse as JSON
            try:
                parsed_content = json.loads(json_content)
            except json.JSONDecodeError:
                # If not valid JSON, treat as plain text
                parsed_content = {"content": content}
            
            # Extract confidence score if available
            confidence_score = parsed_content.get("confidence_score", parsed_content.get("overall_confidence", 0.5))
            if isinstance(confidence_score, str):
                try:
                    confidence_score = float(confidence_score)
                except ValueError:
                    confidence_score = 0.5
            
            # Extract reasoning
            reasoning = parsed_content.get("reasoning", parsed_content.get("analysis_notes", ""))
            
            # Extract suggestions based on prompt type
            suggestions = []
            if prompt_type == PromptType.FACT_TABLE_DETECTION:
                suggestions = parsed_content.get("fact_table_suggestions", [])
            elif prompt_type == PromptType.DIMENSION_DETECTION:
                suggestions = parsed_content.get("dimension_suggestions", [])
            elif prompt_type == PromptType.TIME_DIMENSION_DETECTION:
                suggestions = [parsed_content.get("time_dimension", {})]
            elif prompt_type == PromptType.STAR_SCHEMA_GENERATION:
                suggestions = [parsed_content.get("star_schema", {})]
            
            return LLMResponse(
                content=content,
                confidence_score=confidence_score,
                reasoning=reasoning,
                suggestions=suggestions,
                metadata={
                    "prompt_type": prompt_type.value,
                    "model": settings.GROQ_MODEL,
                    "usage": response.usage.dict() if response.usage else {}
                }
            )
            
        except Exception as e:
            logger.error(f"Error parsing LLM response: {str(e)}")
            return LLMResponse(
                content=response.choices[0].message.content if response.choices else "",
                confidence_score=0.0,
                reasoning=f"Error parsing response: {str(e)}",
                suggestions=[],
                metadata={"error": str(e)}
            )
    
    async def suggest_fact_tables(self, dataset_info: Dict[str, Any], column_profiles: Dict[str, Any]) -> LLMResponse:
        """Suggest fact tables using LLM analysis."""
        prompt = self.prompt_templates[PromptType.FACT_TABLE_DETECTION].format(
            dataset_info=json.dumps(dataset_info, indent=2),
            column_profiles=json.dumps(column_profiles, indent=2)
        )
        
        try:
            response = await self._make_api_call(prompt)
            return self._parse_llm_response(response, PromptType.FACT_TABLE_DETECTION)
        except GroqAPIError as e:
            logger.error(f"Failed to get fact table suggestions: {e.message}")
            return self._create_fallback_response(PromptType.FACT_TABLE_DETECTION, str(e))
    
    async def suggest_dimensions(self, dataset_info: Dict[str, Any], column_profiles: Dict[str, Any]) -> LLMResponse:
        """Suggest dimension tables using LLM analysis."""
        prompt = self.prompt_templates[PromptType.DIMENSION_DETECTION].format(
            dataset_info=json.dumps(dataset_info, indent=2),
            column_profiles=json.dumps(column_profiles, indent=2)
        )
        
        try:
            response = await self._make_api_call(prompt)
            return self._parse_llm_response(response, PromptType.DIMENSION_DETECTION)
        except GroqAPIError as e:
            logger.error(f"Failed to get dimension suggestions: {e.message}")
            return self._create_fallback_response(PromptType.DIMENSION_DETECTION, str(e))
    
    async def suggest_time_dimension(self, dataset_info: Dict[str, Any], date_columns: List[Dict[str, Any]]) -> LLMResponse:
        """Suggest time dimension structure using LLM analysis."""
        prompt = self.prompt_templates[PromptType.TIME_DIMENSION_DETECTION].format(
            dataset_info=json.dumps(dataset_info, indent=2),
            date_columns=json.dumps(date_columns, indent=2)
        )
        
        try:
            response = await self._make_api_call(prompt)
            return self._parse_llm_response(response, PromptType.TIME_DIMENSION_DETECTION)
        except GroqAPIError as e:
            logger.error(f"Failed to get time dimension suggestions: {e.message}")
            return self._create_fallback_response(PromptType.TIME_DIMENSION_DETECTION, str(e))
    
    async def generate_star_schema(self, fact_tables: List[Dict[str, Any]], dimensions: List[Dict[str, Any]]) -> LLMResponse:
        """Generate star schema design using LLM analysis."""
        prompt = self.prompt_templates[PromptType.STAR_SCHEMA_GENERATION].format(
            fact_tables=json.dumps(fact_tables, indent=2),
            dimensions=json.dumps(dimensions, indent=2)
        )
        
        try:
            response = await self._make_api_call(prompt)
            return self._parse_llm_response(response, PromptType.STAR_SCHEMA_GENERATION)
        except GroqAPIError as e:
            logger.error(f"Failed to generate star schema: {e.message}")
            return self._create_fallback_response(PromptType.STAR_SCHEMA_GENERATION, str(e))
    
    async def generate_star_schema(self, fact_tables: List[Dict[str, Any]], dimensions: List[Dict[str, Any]]) -> LLMResponse:
        """Generate star schema design using LLM analysis."""
        prompt = self.prompt_templates[PromptType.STAR_SCHEMA_GENERATION].format(
            fact_tables=json.dumps(fact_tables, indent=2),
            dimensions=json.dumps(dimensions, indent=2)
        )
        
        try:
            response = await self._make_api_call(prompt)
            return self._parse_llm_response(response, PromptType.STAR_SCHEMA_GENERATION)
        except GroqAPIError as e:
            logger.error(f"Failed to generate star schema: {e.message}")
            return self._create_fallback_response(PromptType.STAR_SCHEMA_GENERATION, str(e))
    
    async def suggest_kpis(self, fact_tables: List[Dict[str, Any]], dimensions: List[Dict[str, Any]], 
                          business_context: str = "General business analytics") -> LLMResponse:
        """Suggest KPIs using LLM analysis."""
        prompt = self.prompt_templates[PromptType.KPI_SUGGESTION].format(
            fact_tables=json.dumps(fact_tables, indent=2),
            dimensions=json.dumps(dimensions, indent=2),
            business_context=business_context
        )
        
        try:
            response = await self._make_api_call(prompt)
            return self._parse_llm_response(response, PromptType.KPI_SUGGESTION)
        except GroqAPIError as e:
            logger.error(f"Failed to get KPI suggestions: {e.message}")
            return self._create_fallback_response(PromptType.KPI_SUGGESTION, str(e))
    
    async def generate_kpi_sql(self, kpi_definition: Dict[str, Any], schema_context: Dict[str, Any]) -> LLMResponse:
        """Generate optimized SQL for KPI calculation."""
        prompt = f"""
You are an expert SQL developer generating optimized queries for KPI calculations.

KPI Definition:
{json.dumps(kpi_definition, indent=2)}

Schema Context:
{json.dumps(schema_context, indent=2)}

Task: Generate optimized SQL query for KPI calculation with performance considerations.

Requirements:
1. Write efficient SQL that calculates the KPI accurately
2. Include proper JOINs between fact and dimension tables
3. Add appropriate WHERE clauses for filtering
4. Consider indexing and performance optimization
5. Include comments explaining the calculation logic
6. Provide alternative query approaches if applicable

Respond in JSON format:
{{
    "primary_sql": "string",
    "alternative_sql": "string",
    "explanation": "string",
    "performance_notes": ["string"],
    "required_indexes": ["string"],
    "estimated_complexity": "low|medium|high",
    "confidence_score": 0.0-1.0
}}
"""
        
        try:
            response = await self._make_api_call(prompt)
            return self._parse_llm_response(response, PromptType.KPI_SUGGESTION)  # Reuse existing type
        except GroqAPIError as e:
            logger.error(f"Failed to generate KPI SQL: {e.message}")
            return self._create_fallback_response(PromptType.KPI_SUGGESTION, str(e))
    
    async def explain_kpi_business_value(self, kpi_definition: Dict[str, Any], 
                                        business_context: Dict[str, Any]) -> LLMResponse:
        """Generate business value explanation for KPI."""
        prompt = f"""
You are an expert business analyst explaining KPI business value to stakeholders.

KPI Definition:
{json.dumps(kpi_definition, indent=2)}

Business Context:
{json.dumps(business_context, indent=2)}

Task: Provide comprehensive business value explanation for this KPI.

Your explanation should:
- Be understandable to business stakeholders (avoid technical jargon)
- Explain what the KPI measures and why it matters
- Describe how it supports business decision-making
- Provide examples of how to interpret the results
- Suggest actionable insights that can be derived
- Mention any limitations or considerations

Structure your response with:
1. Executive summary of the KPI
2. Business importance and relevance
3. How to interpret the results
4. Actionable insights it provides
5. Limitations and considerations
6. Recommended usage and frequency

Provide a clear, comprehensive explanation that builds business understanding.
"""
        
        try:
            response = await self._make_api_call(prompt)
            return self._parse_llm_response(response, PromptType.KPI_SUGGESTION)  # Reuse existing type
        except GroqAPIError as e:
            logger.error(f"Failed to explain KPI business value: {e.message}")
            return self._create_fallback_response(PromptType.KPI_SUGGESTION, str(e))
    
    async def validate_grain_definition(self, fact_context: Dict[str, Any], column_context: Dict[str, Any]) -> LLMResponse:
        """Validate grain definition using LLM understanding."""
        prompt = f"""
You are an expert data architect validating grain definitions for fact tables.

Fact Table Context:
{json.dumps(fact_context, indent=2)}

Column Context:
{json.dumps(column_context, indent=2)}

Task: Validate the proposed grain definition for this fact table.

A proper grain definition should:
- Uniquely identify each row in the fact table
- Be at the appropriate level of detail for business analysis
- Use columns that are stable and meaningful
- Not include measures or calculated fields

Analyze the proposed grain and provide:
1. Validation result (valid/invalid)
2. Specific errors if invalid
3. Warnings for potential issues
4. Suggested improvements
5. Confidence in the validation

Respond in JSON format:
{{
    "validation_result": {{
        "is_valid": true/false,
        "confidence_score": 0.0-1.0,
        "errors": ["string"],
        "warnings": ["string"],
        "improvements": ["string"],
        "reasoning": "string"
    }}
}}
"""
        
        try:
            response = await self._make_api_call(prompt)
            return self._parse_llm_response(response, PromptType.FACT_TABLE_DETECTION)  # Reuse existing type
        except GroqAPIError as e:
            logger.error(f"Failed to validate grain definition: {e.message}")
            return self._create_fallback_response(PromptType.FACT_TABLE_DETECTION, str(e))
    
    async def suggest_schema_refinements(self, schema_context: Dict[str, Any], data_context: Dict[str, Any]) -> LLMResponse:
        """Suggest schema refinements using LLM analysis."""
        prompt = f"""
You are an expert data architect reviewing a dimensional model for improvements.

Current Schema:
{json.dumps(schema_context, indent=2)}

Data Context:
{json.dumps(data_context, indent=2)}

Task: Suggest refinements and improvements to the dimensional model.

Consider:
- Unused columns that could enhance the model
- Missing dimensions or measures
- Grain definition improvements
- Relationship optimizations
- Performance considerations
- Business value enhancements

Provide specific, actionable suggestions with:
1. Type of refinement
2. Target element
3. Detailed suggestion
4. Business reasoning
5. Implementation steps
6. Confidence score

Respond in JSON format:
{{
    "refinement_suggestions": [
        {{
            "refinement_type": "string",
            "target_element": "string",
            "suggestion": "string",
            "reasoning": "string",
            "confidence_score": 0.0-1.0,
            "implementation_steps": ["string"]
        }}
    ],
    "overall_assessment": "string",
    "priority_recommendations": ["string"]
}}
"""
        
        try:
            response = await self._make_api_call(prompt)
            return self._parse_llm_response(response, PromptType.DIMENSION_DETECTION)  # Reuse existing type
        except GroqAPIError as e:
            logger.error(f"Failed to suggest schema refinements: {e.message}")
            return self._create_fallback_response(PromptType.DIMENSION_DETECTION, str(e))
    
    async def explain_modeling_decisions(self, explanation_context: Dict[str, Any]) -> LLMResponse:
        """Generate comprehensive explanation for modeling decisions."""
        prompt = f"""
You are an expert data architect explaining dimensional modeling decisions to business users.

Modeling Context:
{json.dumps(explanation_context, indent=2)}

Task: Provide a clear, comprehensive explanation of the modeling decisions made.

Your explanation should:
- Be understandable to business users (avoid excessive technical jargon)
- Explain the reasoning behind each major decision
- Highlight confidence levels and uncertainties
- Mention any user overrides and their impact
- Provide context for why certain approaches were chosen
- Include recommendations for next steps

Structure your explanation with:
1. Executive summary of the model
2. Fact table decisions and reasoning
3. Dimension decisions and reasoning
4. Key relationships and their importance
5. Confidence assessment
6. User input impact (if any)
7. Recommendations for improvement

Provide a well-structured, narrative explanation that builds understanding.
"""
        
        try:
            response = await self._make_api_call(prompt)
            return self._parse_llm_response(response, PromptType.STAR_SCHEMA_GENERATION)  # Reuse existing type
        except GroqAPIError as e:
            logger.error(f"Failed to explain modeling decisions: {e.message}")
            return self._create_fallback_response(PromptType.STAR_SCHEMA_GENERATION, str(e))
    
    def _create_fallback_response(self, prompt_type: PromptType, error_message: str) -> LLMResponse:
        """Create fallback response when LLM is unavailable."""
        return LLMResponse(
            content=f"LLM service unavailable: {error_message}",
            confidence_score=0.0,
            reasoning=f"Fallback response due to LLM service error: {error_message}",
            suggestions=[],
            metadata={
                "fallback": True,
                "error": error_message,
                "prompt_type": prompt_type.value
            }
        )
    
    def is_available(self) -> bool:
        """Check if GROQ service is available."""
        return self.client is not None
    
    async def generate_response(self, prompt: str) -> str:
        """Generate a response using GROQ API for general prompts."""
        if not self.client:
            raise GroqAPIError("GROQ API client not initialized. Check API key configuration.")
        
        try:
            response = await self._make_api_call(prompt)
            return response.choices[0].message.content
        except Exception as e:
            logger.error(f"Failed to generate response: {str(e)}")
            raise GroqAPIError(f"Failed to generate response: {str(e)}")
    
    async def health_check(self) -> Dict[str, Any]:
        """Perform health check on GROQ service."""
        if not self.client:
            return {
                "status": "unavailable",
                "message": "GROQ API key not configured"
            }
        
        try:
            # Simple test call
            test_response = await self._make_api_call("Test connection", max_retries=1)
            return {
                "status": "available",
                "model": settings.GROQ_MODEL,
                "message": "GROQ service is operational"
            }
        except Exception as e:
            return {
                "status": "error",
                "message": f"GROQ service error: {str(e)}"
            }


# Global instance
groq_service = GroqService()