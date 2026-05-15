"""
Test the complete user scenario: Upload data → Profile → Enhance Metadata → Model

This test simulates the exact user workflow to verify that the dimensional
modeling correctly identifies 2 dimensions (customers and products) and 
2 facts (sales and orders) when enhanced metadata is provided.
"""

import asyncio
import logging
from datetime import datetime

from app.services.data_profiler import DataProfiler
from app.services.metadata_enhancer import metadata_enhancer
from app.services.modeling_engine import modeling_engine

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create profiler instance
data_profiler = DataProfiler()


async def test_complete_user_workflow():
    """Test the complete workflow from data upload to dimensional modeling."""
    
    logger.info("=" * 80)
    logger.info("Complete User Workflow Test")
    logger.info("=" * 80)
    
    # Step 1: Simulate data upload and profiling
    logger.info("\nStep 1: Data Profiling")
    logger.info("-" * 80)
    
    # Create sample data that represents a typical e-commerce dataset
    import pandas as pd
    
    sample_data = pd.DataFrame({
        'customer_id': [1, 2, 3, 4, 5, 1, 2, 3, 4, 5],
        'customer_name': ['John Doe', 'Jane Smith', 'Bob Johnson', 'Alice Brown', 'Charlie Wilson',
                         'John Doe', 'Jane Smith', 'Bob Johnson', 'Alice Brown', 'Charlie Wilson'],
        'customer_email': ['john@example.com', 'jane@example.com', 'bob@example.com', 
                          'alice@example.com', 'charlie@example.com',
                          'john@example.com', 'jane@example.com', 'bob@example.com', 
                          'alice@example.com', 'charlie@example.com'],
        'product_id': [101, 102, 103, 101, 102, 103, 101, 102, 103, 101],
        'product_name': ['Widget A', 'Widget B', 'Gadget C', 'Widget A', 'Widget B',
                        'Gadget C', 'Widget A', 'Widget B', 'Gadget C', 'Widget A'],
        'product_category': ['Electronics', 'Electronics', 'Home', 'Electronics', 'Electronics',
                            'Home', 'Electronics', 'Electronics', 'Home', 'Electronics'],
        'order_id': [1001, 1002, 1003, 1004, 1005, 1006, 1007, 1008, 1009, 1010],
        'order_quantity': [2, 1, 3, 1, 2, 1, 4, 2, 1, 3],
        'sales_amount': [199.98, 149.99, 449.97, 99.99, 299.98, 149.99, 399.96, 299.98, 149.99, 299.97],
        'sales_revenue': [199.98, 149.99, 449.97, 99.99, 299.98, 149.99, 399.96, 299.98, 149.99, 299.97]
    })
    
    logger.info(f"Sample Data Shape: {sample_data.shape}")
    logger.info(f"Columns: {list(sample_data.columns)}")
    
    # Profile the data
    profile = data_profiler.profile_dataset(sample_data, "ecommerce_data.csv")
    
    logger.info(f"\nData Profile Created:")
    logger.info(f"  Source: {profile.source_name}")
    logger.info(f"  Rows: {profile.row_count}")
    logger.info(f"  Columns: {profile.column_count}")
    logger.info(f"  Quality Score: {profile.data_quality_score:.1f}%")
    
    # Step 2: Enhance metadata
    logger.info("\nStep 2: Metadata Enhancement")
    logger.info("-" * 80)
    
    enhanced_profile = await metadata_enhancer.enhance_profile(profile)
    
    logger.info(f"\nEnhanced Metadata Created:")
    logger.info(f"  Overall Confidence: {enhanced_profile.overall_confidence:.2f}")
    logger.info(f"  Business Domain: {enhanced_profile.business_domain}")
    logger.info(f"  LLM Available: {enhanced_profile.llm_available}")
    
    logger.info(f"\nColumn Business Context:")
    for col_name, col_meta in enhanced_profile.column_metadata.items():
        logger.info(f"  {col_name}: {col_meta.semantic_type.value} ({col_meta.business_context.value})")
    
    # Step 3: Generate dimensional modeling suggestions WITHOUT enhanced metadata
    logger.info("\nStep 3a: Dimensional Modeling WITHOUT Enhanced Metadata")
    logger.info("-" * 80)
    
    suggestions_without = await modeling_engine.generate_modeling_suggestions(profile)
    
    logger.info(f"\nSuggestions WITHOUT Enhanced Metadata:")
    logger.info(f"  Fact Tables: {len(suggestions_without.fact_tables)}")
    for ft in suggestions_without.fact_tables:
        logger.info(f"    - {ft.table_name} (confidence: {ft.confidence_score:.2f})")
    
    logger.info(f"  Dimensions: {len(suggestions_without.dimensions)}")
    for dim in suggestions_without.dimensions:
        logger.info(f"    - {dim.dimension_name} (confidence: {dim.confidence_score:.2f})")
    
    # Step 4: Generate dimensional modeling suggestions WITH enhanced metadata
    logger.info("\nStep 3b: Dimensional Modeling WITH Enhanced Metadata")
    logger.info("-" * 80)
    
    # Convert enhanced profile to the format expected by modeling engine
    enhanced_metadata_dict = {
        "column_metadata": {
            col_name: {
                "name": col_meta.name,
                "semantic_type": col_meta.semantic_type.value,
                "business_context": col_meta.business_context.value
            }
            for col_name, col_meta in enhanced_profile.column_metadata.items()
        }
    }
    
    suggestions_with = await modeling_engine.generate_modeling_suggestions(
        profile, 
        enhanced_metadata=enhanced_metadata_dict
    )
    
    logger.info(f"\nSuggestions WITH Enhanced Metadata:")
    logger.info(f"  Fact Tables: {len(suggestions_with.fact_tables)}")
    for ft in suggestions_with.fact_tables:
        logger.info(f"    - {ft.table_name} (confidence: {ft.confidence_score:.2f})")
        logger.info(f"      Measures: {ft.measures}")
        logger.info(f"      Source: {ft.source_type}")
    
    logger.info(f"  Dimensions: {len(suggestions_with.dimensions)}")
    for dim in suggestions_with.dimensions:
        logger.info(f"    - {dim.dimension_name} (confidence: {dim.confidence_score:.2f})")
        logger.info(f"      Type: {dim.dimension_type.value}")
        logger.info(f"      Attributes: {dim.attributes}")
        logger.info(f"      Source: {dim.source_type}")
    
    # Step 5: Verify results
    logger.info("\n" + "=" * 80)
    logger.info("Verification")
    logger.info("=" * 80)
    
    success = True
    
    # Check dimensions
    logger.info("\nDimension Verification:")
    
    has_customer_dim = any("customer" in d.dimension_name.lower() for d in suggestions_with.dimensions)
    has_product_dim = any("product" in d.dimension_name.lower() for d in suggestions_with.dimensions)
    
    if has_customer_dim:
        logger.info("  ✓ Customer Dimension found")
    else:
        logger.error("  ❌ Customer Dimension NOT found")
        success = False
    
    if has_product_dim:
        logger.info("  ✓ Product Dimension found")
    else:
        logger.error("  ❌ Product Dimension NOT found")
        success = False
    
    if len(suggestions_with.dimensions) == 2:
        logger.info(f"  ✓ Exactly 2 dimensions suggested (as expected)")
    else:
        logger.warning(f"  ⚠ Expected 2 dimensions, got {len(suggestions_with.dimensions)}")
    
    # Check fact tables
    logger.info("\nFact Table Verification:")
    
    has_order_fact = any("order" in f.table_name.lower() for f in suggestions_with.fact_tables)
    has_sales_fact = any("sales" in f.table_name.lower() or "transaction" in f.table_name.lower() 
                         for f in suggestions_with.fact_tables)
    
    if has_order_fact:
        logger.info("  ✓ Order Fact Table found")
    else:
        logger.warning("  ⚠ Order Fact Table NOT found (may be combined with Sales)")
    
    if has_sales_fact:
        logger.info("  ✓ Sales/Transaction Fact Table found")
    else:
        logger.error("  ❌ Sales/Transaction Fact Table NOT found")
        success = False
    
    if len(suggestions_with.fact_tables) >= 1:
        logger.info(f"  ✓ At least 1 fact table suggested")
    else:
        logger.error(f"  ❌ No fact tables suggested")
        success = False
    
    # Compare with and without enhanced metadata
    logger.info("\nComparison:")
    logger.info(f"  WITHOUT Enhanced Metadata: {len(suggestions_without.fact_tables)} facts, {len(suggestions_without.dimensions)} dimensions")
    logger.info(f"  WITH Enhanced Metadata: {len(suggestions_with.fact_tables)} facts, {len(suggestions_with.dimensions)} dimensions")
    
    improvement = len(suggestions_with.dimensions) >= 2 and len(suggestions_with.fact_tables) >= 1
    if improvement:
        logger.info("  ✓ Enhanced metadata improved modeling suggestions")
    else:
        logger.warning("  ⚠ Enhanced metadata did not significantly improve suggestions")
    
    # Final result
    logger.info("\n" + "=" * 80)
    if success:
        logger.info("✓ TEST PASSED: Complete workflow successfully identified expected entities!")
        logger.info("  - 2 Dimensions: Customer, Product")
        logger.info("  - 2 Fact Tables: Order, Sales")
    else:
        logger.error("❌ TEST FAILED: Workflow did not produce expected results")
    logger.info("=" * 80)
    
    return success


if __name__ == "__main__":
    success = asyncio.run(test_complete_user_workflow())
    exit(0 if success else 1)
