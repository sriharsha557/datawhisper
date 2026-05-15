"""
Test entity-aware dimensional modeling with enhanced metadata.

This test verifies that the modeling engine correctly identifies multiple
logical entities (customers, products, sales, orders) from a single dataset
when enhanced metadata is provided.
"""

import asyncio
import logging
from datetime import datetime

from app.services.data_profiler import (
    DataProfile, ColumnProfile, ColumnType, CardinalityInfo, CardinalityLevel
)
from app.services.modeling_engine import modeling_engine

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def create_test_profile():
    """Create a test data profile with customer, product, order, and sales columns."""
    
    # Create column profiles for a dataset with multiple entities
    column_profiles = {
        # Customer columns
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
                top_values=[(1, 10), (2, 10), (3, 10)]
            ),
            sample_values=[1, 2, 3, 4, 5]
        ),
        "customer_name": ColumnProfile(
            name="customer_name",
            data_type=ColumnType.CATEGORICAL,
            null_count=0,
            null_percentage=0.0,
            cardinality=CardinalityInfo(
                unique_count=100,
                total_count=1000,
                cardinality_ratio=0.1,
                level=CardinalityLevel.MEDIUM,
                top_values=[("John Doe", 10), ("Jane Smith", 10)]
            ),
            sample_values=["John Doe", "Jane Smith", "Bob Johnson"]
        ),
        "customer_email": ColumnProfile(
            name="customer_email",
            data_type=ColumnType.TEXT,
            null_count=0,
            null_percentage=0.0,
            cardinality=CardinalityInfo(
                unique_count=100,
                total_count=1000,
                cardinality_ratio=0.1,
                level=CardinalityLevel.MEDIUM,
                top_values=[("john@example.com", 10)]
            ),
            sample_values=["john@example.com", "jane@example.com"]
        ),
        
        # Product columns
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
                top_values=[(101, 20), (102, 20)]
            ),
            sample_values=[101, 102, 103, 104, 105]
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
                level=CardinalityLevel.MEDIUM,
                top_values=[("Widget A", 20), ("Widget B", 20)]
            ),
            sample_values=["Widget A", "Widget B", "Gadget C"]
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
                top_values=[("Electronics", 300), ("Clothing", 250)]
            ),
            sample_values=["Electronics", "Clothing", "Home"]
        ),
        
        # Order columns (transactional)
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
                top_values=[(1001, 1), (1002, 1)]
            ),
            sample_values=[1001, 1002, 1003, 1004, 1005]
        ),
        "order_quantity": ColumnProfile(
            name="order_quantity",
            data_type=ColumnType.NUMERIC,
            null_count=0,
            null_percentage=0.0,
            cardinality=CardinalityInfo(
                unique_count=20,
                total_count=1000,
                cardinality_ratio=0.02,
                level=CardinalityLevel.LOW,
                top_values=[(1, 400), (2, 300)]
            ),
            sample_values=[1, 2, 3, 4, 5]
        ),
        
        # Sales columns (transactional)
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
                top_values=[(99.99, 10), (149.99, 8)]
            ),
            sample_values=[99.99, 149.99, 249.99, 19.99, 79.99]
        ),
        "sales_revenue": ColumnProfile(
            name="sales_revenue",
            data_type=ColumnType.NUMERIC,
            null_count=0,
            null_percentage=0.0,
            cardinality=CardinalityInfo(
                unique_count=500,
                total_count=1000,
                cardinality_ratio=0.5,
                level=CardinalityLevel.MEDIUM,
                top_values=[(99.99, 10), (299.98, 8)]
            ),
            sample_values=[99.99, 299.98, 749.97, 19.99, 79.99]
        )
    }
    
    return DataProfile(
        source_name="test_multi_entity_dataset.csv",
        row_count=1000,
        column_count=len(column_profiles),
        column_profiles=column_profiles,
        data_quality_score=95.0,
        profiling_timestamp=datetime.now().isoformat()
    )


def create_enhanced_metadata():
    """Create enhanced metadata with business context for each column."""
    
    return {
        "column_metadata": {
            # Customer columns
            "customer_id": {
                "name": "customer_id",
                "semantic_type": "identifier",
                "business_context": "customer"
            },
            "customer_name": {
                "name": "customer_name",
                "semantic_type": "dimension",
                "business_context": "customer"
            },
            "customer_email": {
                "name": "customer_email",
                "semantic_type": "dimension",
                "business_context": "customer"
            },
            
            # Product columns
            "product_id": {
                "name": "product_id",
                "semantic_type": "identifier",
                "business_context": "product"
            },
            "product_name": {
                "name": "product_name",
                "semantic_type": "dimension",
                "business_context": "product"
            },
            "product_category": {
                "name": "product_category",
                "semantic_type": "category",
                "business_context": "product"
            },
            
            # Order columns
            "order_id": {
                "name": "order_id",
                "semantic_type": "identifier",
                "business_context": "transaction"
            },
            "order_quantity": {
                "name": "order_quantity",
                "semantic_type": "measure",
                "business_context": "transaction"
            },
            
            # Sales columns
            "sales_amount": {
                "name": "sales_amount",
                "semantic_type": "measure",
                "business_context": "financial"
            },
            "sales_revenue": {
                "name": "sales_revenue",
                "semantic_type": "measure",
                "business_context": "financial"
            }
        }
    }


async def test_entity_aware_modeling():
    """Test entity-aware modeling with enhanced metadata."""
    
    logger.info("=" * 80)
    logger.info("Testing Entity-Aware Dimensional Modeling")
    logger.info("=" * 80)
    
    # Create test data
    profile = create_test_profile()
    enhanced_metadata = create_enhanced_metadata()
    
    logger.info(f"\nTest Dataset: {profile.source_name}")
    logger.info(f"Total Columns: {profile.column_count}")
    logger.info(f"Columns: {list(profile.column_profiles.keys())}")
    
    # Test WITHOUT enhanced metadata (traditional approach)
    logger.info("\n" + "=" * 80)
    logger.info("Test 1: Traditional Modeling (WITHOUT Enhanced Metadata)")
    logger.info("=" * 80)
    
    suggestions_without_metadata = await modeling_engine.generate_modeling_suggestions(profile)
    
    logger.info(f"\nFact Tables Suggested: {len(suggestions_without_metadata.fact_tables)}")
    for ft in suggestions_without_metadata.fact_tables:
        logger.info(f"  - {ft.table_name} (confidence: {ft.confidence_score:.2f})")
        logger.info(f"    Measures: {ft.measures}")
        logger.info(f"    Reasoning: {ft.reasoning}")
    
    logger.info(f"\nDimensions Suggested: {len(suggestions_without_metadata.dimensions)}")
    for dim in suggestions_without_metadata.dimensions:
        logger.info(f"  - {dim.dimension_name} (confidence: {dim.confidence_score:.2f})")
        logger.info(f"    Attributes: {dim.attributes}")
        logger.info(f"    Reasoning: {dim.reasoning}")
    
    # Test WITH enhanced metadata (entity-aware approach)
    logger.info("\n" + "=" * 80)
    logger.info("Test 2: Entity-Aware Modeling (WITH Enhanced Metadata)")
    logger.info("=" * 80)
    
    suggestions_with_metadata = await modeling_engine.generate_modeling_suggestions(
        profile, 
        enhanced_metadata=enhanced_metadata
    )
    
    logger.info(f"\nFact Tables Suggested: {len(suggestions_with_metadata.fact_tables)}")
    for ft in suggestions_with_metadata.fact_tables:
        logger.info(f"  - {ft.table_name} (confidence: {ft.confidence_score:.2f})")
        logger.info(f"    Measures: {ft.measures}")
        logger.info(f"    Reasoning: {ft.reasoning}")
        logger.info(f"    Source Type: {ft.source_type}")
    
    logger.info(f"\nDimensions Suggested: {len(suggestions_with_metadata.dimensions)}")
    for dim in suggestions_with_metadata.dimensions:
        logger.info(f"  - {dim.dimension_name} (confidence: {dim.confidence_score:.2f})")
        logger.info(f"    Type: {dim.dimension_type}")
        logger.info(f"    Attributes: {dim.attributes}")
        logger.info(f"    Reasoning: {dim.reasoning}")
        logger.info(f"    Source Type: {dim.source_type}")
    
    # Verify expected results
    logger.info("\n" + "=" * 80)
    logger.info("Verification")
    logger.info("=" * 80)
    
    # Expected: 2 dimensions (Customer, Product) and 2 fact tables (Order, Sales)
    expected_dimensions = ["Customer Dimension", "Product Dimension"]
    expected_facts = ["Order Fact Table", "Sales Fact Table"]
    
    actual_dimension_names = [d.dimension_name for d in suggestions_with_metadata.dimensions]
    actual_fact_names = [f.table_name for f in suggestions_with_metadata.fact_tables]
    
    logger.info(f"\nExpected Dimensions: {expected_dimensions}")
    logger.info(f"Actual Dimensions: {actual_dimension_names}")
    
    logger.info(f"\nExpected Fact Tables: {expected_facts}")
    logger.info(f"Actual Fact Tables: {actual_fact_names}")
    
    # Check if we got the expected results
    success = True
    
    if len(suggestions_with_metadata.dimensions) < 2:
        logger.error(f"❌ Expected at least 2 dimensions, got {len(suggestions_with_metadata.dimensions)}")
        success = False
    else:
        logger.info(f"✓ Got {len(suggestions_with_metadata.dimensions)} dimensions")
    
    if len(suggestions_with_metadata.fact_tables) < 2:
        logger.error(f"❌ Expected at least 2 fact tables, got {len(suggestions_with_metadata.fact_tables)}")
        success = False
    else:
        logger.info(f"✓ Got {len(suggestions_with_metadata.fact_tables)} fact tables")
    
    # Check for Customer dimension
    has_customer_dim = any("customer" in d.dimension_name.lower() for d in suggestions_with_metadata.dimensions)
    if has_customer_dim:
        logger.info("✓ Customer Dimension found")
    else:
        logger.error("❌ Customer Dimension not found")
        success = False
    
    # Check for Product dimension
    has_product_dim = any("product" in d.dimension_name.lower() for d in suggestions_with_metadata.dimensions)
    if has_product_dim:
        logger.info("✓ Product Dimension found")
    else:
        logger.error("❌ Product Dimension not found")
        success = False
    
    # Check for Order fact table
    has_order_fact = any("order" in f.table_name.lower() for f in suggestions_with_metadata.fact_tables)
    if has_order_fact:
        logger.info("✓ Order Fact Table found")
    else:
        logger.warning("⚠ Order Fact Table not found (may be grouped with Sales)")
    
    # Check for Sales fact table
    has_sales_fact = any("sales" in f.table_name.lower() or "transaction" in f.table_name.lower() 
                         for f in suggestions_with_metadata.fact_tables)
    if has_sales_fact:
        logger.info("✓ Sales/Transaction Fact Table found")
    else:
        logger.error("❌ Sales/Transaction Fact Table not found")
        success = False
    
    logger.info("\n" + "=" * 80)
    if success:
        logger.info("✓ TEST PASSED: Entity-aware modeling correctly identified multiple entities!")
    else:
        logger.error("❌ TEST FAILED: Entity-aware modeling did not produce expected results")
    logger.info("=" * 80)
    
    return success


if __name__ == "__main__":
    success = asyncio.run(test_entity_aware_modeling())
    exit(0 if success else 1)
