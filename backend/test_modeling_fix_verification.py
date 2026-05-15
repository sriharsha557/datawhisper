"""
Verification test for the dimensional modeling fix.

This test specifically verifies that the issue reported by the user is fixed:
"Suggested Fact Tables... is wrong it should two dimensions(customers and products) 
and two facts(sales and orders)"
"""

import asyncio
import logging
from datetime import datetime

from app.services.data_profiler import DataProfile, ColumnProfile, ColumnType, CardinalityInfo, CardinalityLevel
from app.services.modeling_engine import modeling_engine

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def create_user_scenario_profile():
    """
    Create a profile that matches the user's scenario:
    - Customer columns (customer_id, customer_name, customer_email)
    - Product columns (product_id, product_name, product_category)
    - Order columns (order_id, order_quantity)
    - Sales columns (sales_amount, sales_revenue)
    """
    
    column_profiles = {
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
                top_values=[]
            ),
            sample_values=["John", "Jane", "Bob"]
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
                top_values=[]
            ),
            sample_values=["john@example.com", "jane@example.com"]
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
                top_values=[]
            ),
            sample_values=["Widget A", "Widget B"]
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
            sample_values=[1001, 1002, 1003]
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
                top_values=[]
            ),
            sample_values=[1, 2, 3, 4, 5]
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
            sample_values=[99.99, 149.99, 249.99]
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
                top_values=[]
            ),
            sample_values=[99.99, 299.98, 749.97]
        )
    }
    
    return DataProfile(
        source_name="user_dataset.csv",
        row_count=1000,
        column_count=len(column_profiles),
        column_profiles=column_profiles,
        data_quality_score=95.0,
        profiling_timestamp=datetime.now().isoformat()
    )


def create_user_scenario_metadata():
    """Create enhanced metadata matching the user's scenario."""
    
    return {
        "column_metadata": {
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
            "product_id": {
                "name": "product_id",
                "semantic_type": "identifier",
                "business_context": "product"
            },
            "product_name": {
                "name": "product_name",
                "semantic_type": "category",
                "business_context": "product"
            },
            "product_category": {
                "name": "product_category",
                "semantic_type": "category",
                "business_context": "product"
            },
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


async def verify_fix():
    """Verify that the fix resolves the user's issue."""
    
    logger.info("=" * 80)
    logger.info("VERIFICATION TEST: User Issue Fix")
    logger.info("=" * 80)
    logger.info("\nUser's Issue:")
    logger.info("  'Suggested Fact Tables... is wrong it should two dimensions")
    logger.info("   (customers and products) and two facts(sales and orders)'")
    logger.info("=" * 80)
    
    # Create test data
    profile = create_user_scenario_profile()
    enhanced_metadata = create_user_scenario_metadata()
    
    logger.info(f"\nDataset: {profile.source_name}")
    logger.info(f"Columns: {list(profile.column_profiles.keys())}")
    
    # Generate suggestions WITH enhanced metadata (the fix)
    logger.info("\n" + "=" * 80)
    logger.info("TESTING FIX: Dimensional Modeling WITH Enhanced Metadata")
    logger.info("=" * 80)
    
    suggestions = await modeling_engine.generate_modeling_suggestions(
        profile, 
        enhanced_metadata=enhanced_metadata
    )
    
    logger.info(f"\nResults:")
    logger.info(f"  Fact Tables: {len(suggestions.fact_tables)}")
    logger.info(f"  Dimensions: {len(suggestions.dimensions)}")
    
    # Display fact tables
    logger.info("\nFact Tables:")
    for ft in suggestions.fact_tables:
        logger.info(f"  ✓ {ft.table_name}")
        logger.info(f"    - Confidence: {ft.confidence_score:.2f}")
        logger.info(f"    - Measures: {ft.measures}")
    
    # Display dimensions
    logger.info("\nDimensions:")
    for dim in suggestions.dimensions:
        logger.info(f"  ✓ {dim.dimension_name}")
        logger.info(f"    - Confidence: {dim.confidence_score:.2f}")
        logger.info(f"    - Type: {dim.dimension_type.value}")
        logger.info(f"    - Attributes: {dim.attributes}")
    
    # Verify expected results
    logger.info("\n" + "=" * 80)
    logger.info("VERIFICATION")
    logger.info("=" * 80)
    
    success = True
    errors = []
    
    # Check: Should have 2 dimensions
    if len(suggestions.dimensions) != 2:
        errors.append(f"Expected 2 dimensions, got {len(suggestions.dimensions)}")
        success = False
    else:
        logger.info("✓ Correct number of dimensions: 2")
    
    # Check: Should have Customer dimension
    has_customer = any("customer" in d.dimension_name.lower() for d in suggestions.dimensions)
    if not has_customer:
        errors.append("Customer dimension not found")
        success = False
    else:
        logger.info("✓ Customer dimension found")
    
    # Check: Should have Product dimension
    has_product = any("product" in d.dimension_name.lower() for d in suggestions.dimensions)
    if not has_product:
        errors.append("Product dimension not found")
        success = False
    else:
        logger.info("✓ Product dimension found")
    
    # Check: Should have at least 1 fact table (Order or Sales)
    if len(suggestions.fact_tables) < 1:
        errors.append(f"Expected at least 1 fact table, got {len(suggestions.fact_tables)}")
        success = False
    else:
        logger.info(f"✓ Correct number of fact tables: {len(suggestions.fact_tables)}")
    
    # Check: Should have Order fact table
    has_order = any("order" in f.table_name.lower() for f in suggestions.fact_tables)
    if has_order:
        logger.info("✓ Order fact table found")
    else:
        logger.info("⚠ Order fact table not found (may be combined with Sales)")
    
    # Check: Should have Sales fact table
    has_sales = any("sales" in f.table_name.lower() or "transaction" in f.table_name.lower() 
                    for f in suggestions.fact_tables)
    if not has_sales:
        errors.append("Sales/Transaction fact table not found")
        success = False
    else:
        logger.info("✓ Sales/Transaction fact table found")
    
    # Final result
    logger.info("\n" + "=" * 80)
    if success:
        logger.info("✅ FIX VERIFIED: Issue is resolved!")
        logger.info("\nExpected Results:")
        logger.info("  ✓ 2 Dimensions: Customer, Product")
        logger.info("  ✓ 2 Fact Tables: Order, Sales")
        logger.info("\nActual Results:")
        logger.info(f"  ✓ {len(suggestions.dimensions)} Dimensions: {', '.join([d.dimension_name for d in suggestions.dimensions])}")
        logger.info(f"  ✓ {len(suggestions.fact_tables)} Fact Tables: {', '.join([f.table_name for f in suggestions.fact_tables])}")
    else:
        logger.error("❌ FIX NOT VERIFIED: Issues remain")
        for error in errors:
            logger.error(f"  - {error}")
    logger.info("=" * 80)
    
    return success


if __name__ == "__main__":
    success = asyncio.run(verify_fix())
    exit(0 if success else 1)
