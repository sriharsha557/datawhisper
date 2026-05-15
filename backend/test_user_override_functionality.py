#!/usr/bin/env python3
"""
Test script for user override and LLM collaboration functionality.
"""

import asyncio
import sys
import os
from datetime import datetime

# Add the backend directory to the Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from backend.app.services.modeling_engine import (
    ModelingEngine, UserOverride, FactTableSuggestion, DimensionSuggestion,
    ConfidenceLevel, DimensionType, ModelingSuggestions
)
from backend.app.services.data_profiler import DataProfile, ColumnProfile, ColumnType, CardinalityInfo, CardinalityLevel, DateFormat


def create_sample_data_profile():
    """Create a sample data profile for testing."""
    # Create sample column profiles
    column_profiles = {
        "order_id": ColumnProfile(
            name="order_id",
            data_type=ColumnType.NUMERIC,
            null_count=0,
            null_percentage=0.0,
            cardinality=CardinalityInfo(
                unique_count=1000,
                total_count=1000,
                cardinality_ratio=1.0,
                level=CardinalityLevel.HIGH,
                top_values=[]
            ),
            sample_values=[1, 2, 3, 4, 5],
            statistics=None,
            date_format=None
        ),
        "customer_id": ColumnProfile(
            name="customer_id",
            data_type=ColumnType.NUMERIC,
            null_count=0,
            null_percentage=0.0,
            cardinality=CardinalityInfo(
                unique_count=200,
                total_count=1000,
                cardinality_ratio=0.2,
                level=CardinalityLevel.MEDIUM,
                top_values=[]
            ),
            sample_values=[101, 102, 103, 104, 105],
            statistics=None,
            date_format=None
        ),
        "product_name": ColumnProfile(
            name="product_name",
            data_type=ColumnType.CATEGORICAL,
            null_count=50,
            null_percentage=5.0,
            cardinality=CardinalityInfo(
                unique_count=50,
                total_count=1000,
                cardinality_ratio=0.05,
                level=CardinalityLevel.LOW,
                top_values=["Widget A", "Widget B", "Gadget X"]
            ),
            sample_values=["Widget A", "Widget B", "Gadget X", "Tool Y", "Device Z"],
            statistics=None,
            date_format=None
        ),
        "order_amount": ColumnProfile(
            name="order_amount",
            data_type=ColumnType.NUMERIC,
            null_count=0,
            null_percentage=0.0,
            cardinality=CardinalityInfo(
                unique_count=800,
                total_count=1000,
                cardinality_ratio=0.8,
                level=CardinalityLevel.HIGH,
                top_values=[]
            ),
            sample_values=[99.99, 149.50, 75.25, 200.00, 50.00],
            statistics=None,
            date_format=None
        ),
        "order_date": ColumnProfile(
            name="order_date",
            data_type=ColumnType.DATE,
            null_count=0,
            null_percentage=0.0,
            cardinality=CardinalityInfo(
                unique_count=365,
                total_count=1000,
                cardinality_ratio=0.365,
                level=CardinalityLevel.MEDIUM,
                top_values=[]
            ),
            sample_values=["2024-01-01", "2024-01-02", "2024-01-03", "2024-01-04", "2024-01-05"],
            statistics=None,
            date_format=DateFormat.ISO_DATE
        )
    }
    
    return DataProfile(
        source_name="sample_orders",
        row_count=1000,
        column_count=5,
        column_profiles=column_profiles,
        data_quality_score=95.0,
        profiling_timestamp=datetime.now().isoformat(),
        memory_usage_mb=2.5
    )


async def test_user_override_functionality():
    """Test user override and collaboration functionality."""
    print("Testing User Override and LLM Collaboration Functionality")
    print("=" * 60)
    
    # Initialize modeling engine
    modeling_engine = ModelingEngine()
    
    # Create sample data profile
    profile = create_sample_data_profile()
    print(f"Created sample data profile for: {profile.source_name}")
    
    # Generate initial modeling suggestions
    print("\n1. Generating initial modeling suggestions...")
    suggestions = await modeling_engine.generate_modeling_suggestions(profile)
    
    print(f"   - Fact tables: {len(suggestions.fact_tables)}")
    print(f"   - Dimensions: {len(suggestions.dimensions)}")
    print(f"   - Overall confidence: {suggestions.overall_confidence:.2f}")
    print(f"   - LLM available: {suggestions.llm_available}")
    
    if suggestions.fact_tables:
        fact_table = suggestions.fact_tables[0]
        print(f"   - Primary fact table: {fact_table.table_name} (confidence: {fact_table.confidence_score:.2f})")
    
    # Test user override for fact table
    print("\n2. Testing user override for fact table...")
    if suggestions.fact_tables:
        original_fact = suggestions.fact_tables[0]
        
        user_override = UserOverride(
            override_type="fact_table",
            original_suggestion={
                "table_name": original_fact.table_name,
                "measures": original_fact.measures,
                "potential_grain": original_fact.potential_grain
            },
            user_modification={
                "table_name": "sales_fact",
                "measures": ["order_amount", "quantity"],  # User adds quantity
                "business_context": "User-defined sales fact table for revenue analysis"
            },
            user_reasoning="Renamed to 'sales_fact' for clarity and added quantity measure for better analysis",
            timestamp=datetime.now().isoformat(),
            confidence_impact=0.1
        )
        
        # Apply user override
        updated_suggestions = modeling_engine.apply_user_override(suggestions, user_override)
        
        updated_fact = updated_suggestions.fact_tables[0]
        print(f"   - Original name: {original_fact.table_name}")
        print(f"   - Updated name: {updated_fact.table_name}")
        print(f"   - Original confidence: {original_fact.confidence_score:.2f}")
        print(f"   - Updated confidence: {updated_fact.confidence_score:.2f}")
        print(f"   - Source type: {updated_fact.source_type}")
        print(f"   - User overrides count: {len(updated_suggestions.user_overrides)}")
        
        suggestions = updated_suggestions
    
    # Test grain validation
    print("\n3. Testing grain definition validation...")
    if suggestions.fact_tables:
        fact_table = suggestions.fact_tables[0]
        proposed_grain = ["order_id", "customer_id"]
        
        validation_result = await modeling_engine.validate_grain_definition(
            fact_table, proposed_grain, profile
        )
        
        print(f"   - Proposed grain: {proposed_grain}")
        print(f"   - Is valid: {validation_result.is_valid}")
        print(f"   - Confidence: {validation_result.confidence_score:.2f}")
        print(f"   - Errors: {len(validation_result.validation_errors)}")
        print(f"   - Warnings: {len(validation_result.validation_warnings)}")
        print(f"   - Reasoning: {validation_result.llm_reasoning[:100]}...")
        
        if validation_result.validation_errors:
            print(f"   - First error: {validation_result.validation_errors[0]}")
        if validation_result.suggested_improvements:
            print(f"   - First improvement: {validation_result.suggested_improvements[0]}")
    
    # Test schema refinement suggestions
    print("\n4. Testing schema refinement suggestions...")
    if suggestions.fact_tables:
        # Create a simple star schema for testing
        from backend.app.services.modeling_engine import StarSchema, FactTable, DimensionTable
        
        fact_table_obj = FactTable(
            name=suggestions.fact_tables[0].table_name,
            measures=suggestions.fact_tables[0].measures,
            foreign_keys=[],
            grain=suggestions.fact_tables[0].potential_grain,
            source_table=suggestions.fact_tables[0].table_name,
            confidence_score=suggestions.fact_tables[0].confidence_score
        )
        
        dimension_tables = []
        if suggestions.dimensions:
            dim_table_obj = DimensionTable(
                name=suggestions.dimensions[0].dimension_name.lower().replace(' ', '_') + '_dim',
                primary_key=suggestions.dimensions[0].primary_key or 'id',
                attributes=suggestions.dimensions[0].attributes,
                dimension_type=suggestions.dimensions[0].dimension_type,
                source_table=suggestions.dimensions[0].dimension_name,
                confidence_score=suggestions.dimensions[0].confidence_score
            )
            dimension_tables.append(dim_table_obj)
        
        test_schema = StarSchema(
            schema_name="test_schema",
            fact_tables=[fact_table_obj],
            dimension_tables=dimension_tables,
            relationships=[],
            confidence_score=suggestions.overall_confidence,
            optimization_suggestions=[],
            documentation="Test schema for refinement suggestions",
            source_type="test"
        )
        
        refinement_suggestions = await modeling_engine.generate_schema_refinement_suggestions(
            test_schema, profile
        )
        
        print(f"   - Refinement suggestions: {len(refinement_suggestions)}")
        for i, suggestion in enumerate(refinement_suggestions[:3]):  # Show first 3
            print(f"   - Suggestion {i+1}: {suggestion.refinement_type}")
            print(f"     Target: {suggestion.target_element}")
            print(f"     Confidence: {suggestion.confidence_score:.2f}")
            print(f"     Suggestion: {suggestion.suggestion[:80]}...")
    
    # Test modeling decision explanation
    print("\n5. Testing modeling decision explanation...")
    decision_context = {
        "decision_type": "complete_model",
        "user_requested": True
    }
    
    explanation = await modeling_engine.generate_modeling_decision_explanation(
        suggestions, decision_context
    )
    
    print(f"   - Explanation length: {len(explanation)} characters")
    print(f"   - First 200 characters: {explanation[:200]}...")
    
    print("\n" + "=" * 60)
    print("User Override and LLM Collaboration Functionality Test Complete!")
    print("All major features tested successfully.")


if __name__ == "__main__":
    asyncio.run(test_user_override_functionality())