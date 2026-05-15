#!/usr/bin/env python3
"""
Test script to verify LLM integration for dimensional modeling.
"""

import asyncio
import json
from app.services.modeling_engine import modeling_engine
from app.services.data_profiler import DataProfile, ColumnProfile, ColumnType, CardinalityLevel, CardinalityInfo

def create_sample_profile():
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
            sample_values=["1", "2", "3", "4", "5"]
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
            sample_values=["101", "102", "103", "104", "105"]
        ),
        "product_name": ColumnProfile(
            name="product_name",
            data_type=ColumnType.CATEGORICAL,
            null_count=0,
            null_percentage=0.0,
            cardinality=CardinalityInfo(
                unique_count=50,
                total_count=1000,
                cardinality_ratio=0.05,
                level=CardinalityLevel.LOW,
                top_values=["Widget A", "Widget B", "Gadget X"]
            ),
            sample_values=["Widget A", "Widget B", "Gadget X", "Tool Y", "Device Z"]
        ),
        "order_amount": ColumnProfile(
            name="order_amount",
            data_type=ColumnType.NUMERIC,
            null_count=5,
            null_percentage=0.5,
            cardinality=CardinalityInfo(
                unique_count=800,
                total_count=1000,
                cardinality_ratio=0.8,
                level=CardinalityLevel.HIGH,
                top_values=[]
            ),
            sample_values=["99.99", "149.50", "75.25", "200.00", "50.00"]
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
            sample_values=["2024-01-15", "2024-02-20", "2024-03-10", "2024-04-05", "2024-05-12"],
            date_format="YYYY-MM-DD"
        )
    }
    
    # Create data profile
    profile = DataProfile(
        source_name="sample_orders",
        source_type="csv",
        row_count=1000,
        column_count=5,
        column_profiles=column_profiles,
        data_quality_score=85.5,
        profiling_timestamp="2024-12-28T10:00:00Z",
        memory_usage_mb=2.5
    )
    
    return profile

async def test_llm_modeling():
    """Test LLM-powered modeling suggestions."""
    print("Testing LLM Integration for Dimensional Modeling")
    print("=" * 50)
    
    # Check if LLM is available
    print(f"LLM Available: {modeling_engine.groq_service.is_available()}")
    
    if not modeling_engine.groq_service.is_available():
        print("❌ LLM service is not available. Please check GROQ API key configuration.")
        return
    
    # Create sample data profile
    profile = create_sample_profile()
    print(f"Created sample profile: {profile.source_name}")
    print(f"Columns: {list(profile.column_profiles.keys())}")
    
    try:
        # Test fact table suggestions
        print("\n🔍 Testing Fact Table Suggestions...")
        fact_suggestions = await modeling_engine.suggest_fact_tables(profile)
        print(f"Generated {len(fact_suggestions)} fact table suggestions:")
        
        for i, suggestion in enumerate(fact_suggestions, 1):
            print(f"  {i}. {suggestion.table_name}")
            print(f"     Confidence: {suggestion.confidence_score:.2f} ({suggestion.confidence_level})")
            print(f"     Source: {suggestion.source_type}")
            print(f"     Measures: {suggestion.measures}")
            print(f"     Reasoning: {suggestion.reasoning[:100]}...")
            print()
        
        # Test dimension suggestions
        print("🔍 Testing Dimension Suggestions...")
        dimension_suggestions = await modeling_engine.suggest_dimensions(profile)
        print(f"Generated {len(dimension_suggestions)} dimension suggestions:")
        
        for i, suggestion in enumerate(dimension_suggestions, 1):
            print(f"  {i}. {suggestion.dimension_name}")
            print(f"     Confidence: {suggestion.confidence_score:.2f} ({suggestion.confidence_level})")
            print(f"     Source: {suggestion.source_type}")
            print(f"     Type: {suggestion.dimension_type}")
            print(f"     Attributes: {suggestion.attributes}")
            print(f"     Reasoning: {suggestion.reasoning[:100]}...")
            print()
        
        # Test time dimension
        print("🔍 Testing Time Dimension Detection...")
        time_suggestion = await modeling_engine.detect_time_dimension(profile)
        if time_suggestion:
            print(f"Time dimension detected:")
            print(f"  Primary column: {time_suggestion.primary_date_column}")
            print(f"  Confidence: {time_suggestion.confidence_score:.2f}")
            print(f"  Source: {time_suggestion.source_type}")
            print(f"  Granularity: {time_suggestion.recommended_granularity}")
            print(f"  Reasoning: {time_suggestion.reasoning[:100]}...")
        else:
            print("No time dimension detected")
        
        # Test complete modeling suggestions
        print("\n🔍 Testing Complete Modeling Suggestions...")
        complete_suggestions = await modeling_engine.generate_modeling_suggestions(profile)
        print(f"Overall confidence: {complete_suggestions.overall_confidence:.2f}")
        print(f"LLM available: {complete_suggestions.llm_available}")
        print(f"Analysis notes: {complete_suggestions.analysis_notes}")
        
        print("\n✅ LLM integration test completed successfully!")
        
    except Exception as e:
        print(f"❌ Error during LLM testing: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_llm_modeling())