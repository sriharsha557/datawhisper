"""
Test relationship detection to ensure correct column matching.

This test verifies that relationships are detected based on exact column matches,
not partial matches. For example:
- customer_id should match customer_id (CORRECT)
- customer_region should NOT match customer_id (INCORRECT)
"""

import asyncio
import logging
from datetime import datetime

from app.services.data_profiler import DataProfile, ColumnProfile, ColumnType, CardinalityInfo, CardinalityLevel
from app.services.modeling_engine import modeling_engine, FactTableSuggestion, DimensionSuggestion, ConfidenceLevel, DimensionType

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def create_test_profile():
    """Create a profile with columns that could cause incorrect matching."""
    
    column_profiles = {
        # Fact table columns
        "customer_id": ColumnProfile(
            name="customer_id",
            data_type=ColumnType.NUMERIC,
            null_count=0,
            null_percentage=0.0,
            cardinality=CardinalityInfo(
                unique_count=100,
                total_count=1000,
                cardinality_ratio=0.1,
                level=CardinalityLevel.MEDIUM,
                top_values=[]
            ),
            sample_values=[1, 2, 3]
        ),
        "customer_region": ColumnProfile(
            name="customer_region",
            data_type=ColumnType.CATEGORICAL,
            null_count=0,
            null_percentage=0.0,
            cardinality=CardinalityInfo(
                unique_count=5,
                total_count=1000,
                cardinality_ratio=0.005,
                level=CardinalityLevel.LOW,
                top_values=[]
            ),
            sample_values=["North", "South", "East"]
        ),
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
            sample_values=[101, 102, 103]
        ),
        "product_category": ColumnProfile(
            name="product_category",
            data_type=ColumnType.CATEGORICAL,
            null_count=0,
            null_percentage=0.0,
            cardinality=CardinalityInfo(
                unique_count=10,
                total_count=1000,
                cardinality_ratio=0.01,
                level=CardinalityLevel.LOW,
                top_values=[]
            ),
            sample_values=["Electronics", "Clothing"]
        ),
        "sales_amount": ColumnProfile(
            name="sales_amount",
            data_type=ColumnType.NUMERIC,
            null_count=0,
            null_percentage=0.0,
            cardinality=CardinalityInfo(
                unique_count=500,
                total_count=1000,
                cardinality_ratio=0.5,
                level=CardinalityLevel.MEDIUM,
                top_values=[]
            ),
            sample_values=[99.99, 149.99]
        )
    }
    
    return DataProfile(
        source_name="sales_data.csv",
        row_count=1000,
        column_count=len(column_profiles),
        column_profiles=column_profiles,
        data_quality_score=95.0,
        profiling_timestamp=datetime.now().isoformat()
    )


def test_relationship_matching():
    """Test that relationship detection matches columns correctly."""
    
    logger.info("=" * 80)
    logger.info("Testing Relationship Column Matching")
    logger.info("=" * 80)
    
    # Create test data
    profile = create_test_profile()
    
    # Create fact table suggestion
    fact_table = FactTableSuggestion(
        table_name="Sales_Transactions",
        confidence_score=0.8,
        confidence_level=ConfidenceLevel.HIGH,
        reasoning="Test fact table",
        measures=["sales_amount"],
        potential_grain=["customer_id", "product_id"],
        business_context="Sales transactions",
        source_type="test"
    )
    
    # Create dimension suggestions
    customer_dimension = DimensionSuggestion(
        dimension_name="Customer Dimension",
        confidence_score=0.9,
        confidence_level=ConfidenceLevel.HIGH,
        reasoning="Test customer dimension",
        attributes=["customer_id", "customer_region"],
        primary_key="customer_id",
        dimension_type=DimensionType.CUSTOMER,
        business_context="Customer data",
        source_type="test"
    )
    
    product_dimension = DimensionSuggestion(
        dimension_name="Product Dimension",
        confidence_score=0.9,
        confidence_level=ConfidenceLevel.HIGH,
        reasoning="Test product dimension",
        attributes=["product_id", "product_category"],
        primary_key="product_id",
        dimension_type=DimensionType.PRODUCT,
        business_context="Product data",
        source_type="test"
    )
    
    # Detect relationships
    logger.info("\nDetecting relationships...")
    relationships = modeling_engine.detect_relationships(
        [fact_table],
        [customer_dimension, product_dimension],
        profile
    )
    
    logger.info(f"\nDetected {len(relationships)} relationships:")
    for rel in relationships:
        logger.info(f"  {rel.from_table}.{rel.from_column} → {rel.to_table}.{rel.to_column}")
    
    # Verify results
    logger.info("\n" + "=" * 80)
    logger.info("VERIFICATION")
    logger.info("=" * 80)
    
    success = True
    errors = []
    
    # Check: Should have exactly 2 relationships (customer_id and product_id)
    if len(relationships) != 2:
        errors.append(f"Expected 2 relationships, got {len(relationships)}")
        success = False
    else:
        logger.info("✓ Correct number of relationships: 2")
    
    # Check: Should have customer_id → customer_id relationship
    has_customer_rel = any(
        rel.from_column == "customer_id" and rel.to_column == "customer_id"
        for rel in relationships
    )
    if not has_customer_rel:
        errors.append("Missing correct customer_id → customer_id relationship")
        success = False
    else:
        logger.info("✓ Correct customer relationship: customer_id → customer_id")
    
    # Check: Should have product_id → product_id relationship
    has_product_rel = any(
        rel.from_column == "product_id" and rel.to_column == "product_id"
        for rel in relationships
    )
    if not has_product_rel:
        errors.append("Missing correct product_id → product_id relationship")
        success = False
    else:
        logger.info("✓ Correct product relationship: product_id → product_id")
    
    # Check: Should NOT have customer_region → customer_id relationship
    has_wrong_customer_rel = any(
        rel.from_column == "customer_region" and rel.to_column == "customer_id"
        for rel in relationships
    )
    if has_wrong_customer_rel:
        errors.append("INCORRECT relationship detected: customer_region → customer_id")
        success = False
    else:
        logger.info("✓ No incorrect customer_region → customer_id relationship")
    
    # Check: Should NOT have product_category → product_id relationship
    has_wrong_product_rel = any(
        rel.from_column == "product_category" and rel.to_column == "product_id"
        for rel in relationships
    )
    if has_wrong_product_rel:
        errors.append("INCORRECT relationship detected: product_category → product_id")
        success = False
    else:
        logger.info("✓ No incorrect product_category → product_id relationship")
    
    # Final result
    logger.info("\n" + "=" * 80)
    if success:
        logger.info("✅ TEST PASSED: Relationship matching is correct!")
        logger.info("\nExpected Relationships:")
        logger.info("  ✓ Sales_Transactions.customer_id → Customer Dimension.customer_id")
        logger.info("  ✓ Sales_Transactions.product_id → Product Dimension.product_id")
        logger.info("\nActual Relationships:")
        for rel in relationships:
            logger.info(f"  ✓ {rel.from_table}.{rel.from_column} → {rel.to_table}.{rel.to_column}")
    else:
        logger.error("❌ TEST FAILED: Relationship matching has errors")
        for error in errors:
            logger.error(f"  - {error}")
    logger.info("=" * 80)
    
    return success


if __name__ == "__main__":
    success = test_relationship_matching()
    exit(0 if success else 1)
