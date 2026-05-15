"""
Test to verify that duplicate relationships are not created.
"""
import pytest
import asyncio
from datetime import datetime
from backend.app.services.modeling_engine import ModelingEngine, FactTableSuggestion, DimensionSuggestion, DimensionType, ConfidenceLevel
from backend.app.services.data_profiler import DataProfile, ColumnProfile, ColumnType, CardinalityLevel, CardinalityInfo


@pytest.mark.asyncio
async def test_no_duplicate_relationships():
    """
    Test that when multiple fact tables reference the same dimensions,
    no duplicate relationships are created.
    """
    engine = ModelingEngine()
    
    # Create a profile with columns that could be in multiple fact tables
    profile = DataProfile(
        source_name="multi_entity_data",
        row_count=1000,
        column_count=8,
        data_quality_score=90.0,
        profiling_timestamp=datetime.now().isoformat(),
        column_profiles={
            # Order-related columns
            "order_id": ColumnProfile(
                name="order_id",
                data_type=ColumnType.NUMERIC,
                null_count=0,
                null_percentage=0.0,
                cardinality=CardinalityInfo(
                    unique_count=500,
                    total_count=1000,
                    cardinality_ratio=0.5,
                    level=CardinalityLevel.HIGH,
                    top_values=[]
                ),
                unique_values=["1", "2", "3"]
            ),
            "order_total": ColumnProfile(
                name="order_total",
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
                unique_values=["100.00", "200.00", "300.00"]
            ),
            # Product-related columns
            "product_id": ColumnProfile(
                name="product_id",
                data_type=ColumnType.NUMERIC,
                null_count=0,
                null_percentage=0.0,
                cardinality=CardinalityInfo(
                    unique_count=50,
                    total_count=1000,
                    cardinality_ratio=0.05,
                    level=CardinalityLevel.MEDIUM,
                    top_values=[]
                ),
                unique_values=["101", "102", "103"]
            ),
            # Sales-related columns
            "sale_amount": ColumnProfile(
                name="sale_amount",
                data_type=ColumnType.NUMERIC,
                null_count=0,
                null_percentage=0.0,
                cardinality=CardinalityInfo(
                    unique_count=900,
                    total_count=1000,
                    cardinality_ratio=0.9,
                    level=CardinalityLevel.HIGH,
                    top_values=[]
                ),
                unique_values=["50.00", "75.00", "100.00"]
            ),
            "quantity": ColumnProfile(
                name="quantity",
                data_type=ColumnType.NUMERIC,
                null_count=0,
                null_percentage=0.0,
                cardinality=CardinalityInfo(
                    unique_count=20,
                    total_count=1000,
                    cardinality_ratio=0.02,
                    level=CardinalityLevel.LOW,
                    top_values=[]
                ),
                unique_values=["1", "2", "3"]
            )
        }
    )
    
    # Create two fact tables that share some foreign keys
    sales_fact = FactTableSuggestion(
        table_name="Sales_Fact",
        confidence_score=0.85,
        confidence_level=ConfidenceLevel.HIGH,
        reasoning="Sales transactions",
        measures=["sale_amount", "quantity"],
        potential_grain=["order_id", "product_id"],
        business_context="Sales fact table",
        source_type="entity_aware"
    )
    
    order_fact = FactTableSuggestion(
        table_name="Order_Fact",
        confidence_score=0.90,
        confidence_level=ConfidenceLevel.HIGH,
        reasoning="Order transactions",
        measures=["order_total"],
        potential_grain=["order_id", "product_id"],
        business_context="Order fact table",
        source_type="entity_aware"
    )
    
    # Create dimensions
    order_dim = DimensionSuggestion(
        dimension_name="Order_Dim",
        confidence_score=0.85,
        confidence_level=ConfidenceLevel.HIGH,
        reasoning="Order dimension",
        attributes=["order_id"],
        primary_key="order_id",
        dimension_type=DimensionType.GENERIC,
        business_context="Order attributes",
        source_type="entity_aware"
    )
    
    product_dim = DimensionSuggestion(
        dimension_name="Product_Dim",
        confidence_score=0.85,
        confidence_level=ConfidenceLevel.HIGH,
        reasoning="Product dimension",
        attributes=["product_id"],
        primary_key="product_id",
        dimension_type=DimensionType.PRODUCT,
        business_context="Product attributes",
        source_type="entity_aware"
    )
    
    # Detect relationships
    relationships = engine.detect_relationships(
        fact_tables=[sales_fact, order_fact],
        dimensions=[order_dim, product_dim],
        profile=profile
    )
    
    print(f"\nDetected {len(relationships)} relationships:")
    for rel in relationships:
        print(f"  {rel.from_table}.{rel.from_column} → {rel.to_table}.{rel.to_column}")
    
    # Check for duplicates
    relationship_keys = set()
    duplicates = []
    
    for rel in relationships:
        rel_key = (rel.from_table, rel.from_column, rel.to_table, rel.to_column)
        if rel_key in relationship_keys:
            duplicates.append(rel_key)
            print(f"\n❌ DUPLICATE FOUND: {rel.from_table}.{rel.from_column} → {rel.to_table}.{rel.to_column}")
        relationship_keys.add(rel_key)
    
    # Assert no duplicates
    assert len(duplicates) == 0, f"Found {len(duplicates)} duplicate relationships: {duplicates}"
    
    # Expected relationships:
    # Sales_Fact.order_id → Order_Dim.order_id
    # Sales_Fact.product_id → Product_Dim.product_id
    # Order_Fact.order_id → Order_Dim.order_id
    # Order_Fact.product_id → Product_Dim.product_id
    # Total: 4 unique relationships
    
    assert len(relationships) == 4, f"Expected 4 relationships, got {len(relationships)}"
    
    # Verify each fact table has relationships to both dimensions
    sales_relationships = [r for r in relationships if r.from_table == "Sales_Fact"]
    order_relationships = [r for r in relationships if r.from_table == "Order_Fact"]
    
    assert len(sales_relationships) == 2, f"Sales_Fact should have 2 relationships, got {len(sales_relationships)}"
    assert len(order_relationships) == 2, f"Order_Fact should have 2 relationships, got {len(order_relationships)}"
    
    print("\n✓ No duplicate relationships detected")
    print(f"✓ Sales_Fact has {len(sales_relationships)} relationships")
    print(f"✓ Order_Fact has {len(order_relationships)} relationships")
    print("✓ All relationships are unique")
    
    return True


if __name__ == "__main__":
    asyncio.run(test_no_duplicate_relationships())
