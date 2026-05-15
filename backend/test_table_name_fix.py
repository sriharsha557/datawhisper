"""
Test to verify that malformed table names are not generated.
"""
import pytest
import asyncio
from datetime import datetime
from backend.app.services.modeling_engine import ModelingEngine
from backend.app.services.data_profiler import DataProfile, ColumnProfile, ColumnType, CardinalityLevel, CardinalityInfo


@pytest.mark.asyncio
async def test_no_malformed_table_names():
    """
    Test that entity-aware modeling does not generate malformed table names
    like 'Metricframe_Operational_Modelfact' or 'Metricframe_Operational_Model_Dimensiondimension'.
    """
    engine = ModelingEngine()
    
    # Create a mock profile with a source name that could cause issues
    profile = DataProfile(
        source_name="Metricframe_Operational_Model",
        row_count=1000,
        column_count=3,
        data_quality_score=85.0,
        profiling_timestamp=datetime.now().isoformat(),
        column_profiles={
            "metric_id": ColumnProfile(
                name="metric_id",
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
                unique_values=["1", "2", "3"]
            ),
            "metric_value": ColumnProfile(
                name="metric_value",
                data_type=ColumnType.NUMERIC,
                null_count=10,
                null_percentage=1.0,
                cardinality=CardinalityInfo(
                    unique_count=500,
                    total_count=1000,
                    cardinality_ratio=0.5,
                    level=CardinalityLevel.MEDIUM,
                    top_values=[]
                ),
                unique_values=["100", "200", "300"]
            ),
            "category": ColumnProfile(
                name="category",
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
                unique_values=["A", "B", "C"]
            )
        }
    )
    
    # Create enhanced metadata that might trigger the issue
    enhanced_metadata = {
        "dataset_description": "Test dataset",
        "business_domain": "Operations",
        "column_metadata": {
            "metric_id": {
                "display_name": "Metric ID",
                "description": "Unique identifier",
                "semantic_type": "identifier",
                "business_context": "unknown"
            },
            "metric_value": {
                "display_name": "Metric Value",
                "description": "Measurement value",
                "semantic_type": "measure",
                "business_context": "unknown"
            },
            "category": {
                "display_name": "Category",
                "description": "Category classification",
                "semantic_type": "dimension",
                "business_context": "unknown"
            }
        }
    }
    
    # Generate suggestions
    suggestions = await engine.generate_modeling_suggestions(profile, enhanced_metadata=enhanced_metadata)
    
    # Check that no malformed table names are generated
    for fact_table in suggestions.fact_tables:
        table_name = fact_table.table_name
        print(f"Fact table name: {table_name}")
        
        # Should not contain the source table name as part of the entity name
        assert "Metricframe_Operational_Model" not in table_name, \
            f"Fact table name '{table_name}' contains source table name"
        
        # Should not have malformed suffixes
        assert not table_name.endswith("fact"), \
            f"Fact table name '{table_name}' has malformed 'fact' suffix (should be 'Fact' or '_Fact')"
        assert not table_name.endswith("Modelfact"), \
            f"Fact table name '{table_name}' has malformed 'Modelfact' suffix"
    
    for dimension in suggestions.dimensions:
        dim_name = dimension.dimension_name
        print(f"Dimension name: {dim_name}")
        
        # Should not contain the source table name as part of the entity name
        assert "Metricframe_Operational_Model" not in dim_name, \
            f"Dimension name '{dim_name}' contains source table name"
        
        # Should not have malformed suffixes
        assert not dim_name.endswith("dimension"), \
            f"Dimension name '{dim_name}' has malformed 'dimension' suffix (should be 'Dimension' or '_Dim')"
        assert not dim_name.endswith("Dimensiondimension"), \
            f"Dimension name '{dim_name}' has malformed 'Dimensiondimension' suffix"
        assert not dim_name.endswith("Model_Dimensiondimension"), \
            f"Dimension name '{dim_name}' has malformed 'Model_Dimensiondimension' suffix"
    
    print(f"\n✓ Generated {len(suggestions.fact_tables)} fact tables and {len(suggestions.dimensions)} dimensions")
    print("✓ No malformed table names detected")
    
    return True


if __name__ == "__main__":
    asyncio.run(test_no_malformed_table_names())
