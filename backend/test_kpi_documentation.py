#!/usr/bin/env python3
"""
Test script for KPI documentation and SQL generation functionality.
"""

import asyncio
import sys
import os

# Add the backend directory to the Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'app'))

from app.services.kpi_engine import KPIEngine, KPIDefinition, KPIType


async def test_kpi_documentation():
    """Test KPI documentation generation."""
    print("Testing KPI Documentation Generation...")
    
    # Create KPI engine
    kpi_engine = KPIEngine()
    
    # Create a sample KPI definition
    sample_kpi = KPIDefinition(
        name="Total Sales Revenue",
        description="Sum of all sales revenue across all transactions",
        kpi_type=KPIType.SUM,
        calculation_logic="Sum all revenue amounts from sales transactions",
        sql_expression="SUM(revenue_amount)",
        measures_used=["revenue_amount"],
        dimensions_used=["customer_id", "product_id"],
        fact_table="sales_fact",
        business_value="Primary indicator of business performance and growth",
        confidence_score=0.9,
        source_type="test"
    )
    
    print(f"Original KPI: {sample_kpi.name}")
    print(f"Description: {sample_kpi.description}")
    print(f"SQL: {sample_kpi.sql_expression}")
    print()
    
    # Test business explanation generation
    print("Generating business documentation...")
    business_context = {
        "domain": "sales",
        "stakeholders": ["sales_manager", "ceo"],
        "reporting_frequency": "daily"
    }
    
    try:
        documented_kpi = await kpi_engine.generate_kpi_documentation(sample_kpi, business_context)
        print("✓ Business documentation generated successfully")
        print(f"Business Explanation Length: {len(documented_kpi.business_explanation or '')}")
        print(f"SQL Documentation Length: {len(documented_kpi.sql_documentation or '')}")
        print()
        
        if documented_kpi.business_explanation:
            print("Business Explanation Preview:")
            print(documented_kpi.business_explanation[:200] + "..." if len(documented_kpi.business_explanation) > 200 else documented_kpi.business_explanation)
            print()
    except Exception as e:
        print(f"✗ Business documentation failed: {str(e)}")
        print()
    
    # Test SQL optimization
    print("Generating optimized SQL...")
    schema_context = {
        "tables": {
            "sales_fact": {
                "columns": ["revenue_amount", "customer_id", "product_id", "transaction_date"],
                "indexes": ["customer_id", "product_id"]
            }
        },
        "relationships": [
            {"from": "sales_fact.customer_id", "to": "customer_dim.customer_id"},
            {"from": "sales_fact.product_id", "to": "product_dim.product_id"}
        ]
    }
    
    try:
        optimized_kpi = await kpi_engine.generate_optimized_sql(sample_kpi, schema_context)
        print("✓ SQL optimization completed successfully")
        print(f"Performance Notes: {len(optimized_kpi.performance_notes or [])}")
        print(f"Optimization Suggestions: {len(optimized_kpi.optimization_suggestions or [])}")
        print(f"Required Indexes: {len(optimized_kpi.required_indexes or [])}")
        print(f"Estimated Complexity: {optimized_kpi.estimated_complexity}")
        print()
        
        if optimized_kpi.performance_notes:
            print("Performance Notes:")
            for note in optimized_kpi.performance_notes[:3]:  # Show first 3
                print(f"  • {note}")
            print()
    except Exception as e:
        print(f"✗ SQL optimization failed: {str(e)}")
        print()
    
    # Test comprehensive metadata generation
    print("Generating comprehensive metadata...")
    try:
        # Use the documented KPI for metadata generation
        final_kpi = documented_kpi if 'documented_kpi' in locals() else sample_kpi
        metadata = await kpi_engine.create_comprehensive_kpi_metadata(
            final_kpi, schema_context, business_context
        )
        print("✓ Comprehensive metadata generated successfully")
        print(f"Metadata sections: {list(metadata.keys())}")
        print(f"Completeness score: {metadata['quality_indicators']['completeness_score']:.2f}")
        print()
        
        # Show some metadata details
        print("Quality Indicators:")
        for key, value in metadata['quality_indicators'].items():
            print(f"  {key}: {value}")
        print()
        
    except Exception as e:
        print(f"✗ Comprehensive metadata generation failed: {str(e)}")
        print()
    
    print("KPI Documentation Test Complete!")


if __name__ == "__main__":
    asyncio.run(test_kpi_documentation())