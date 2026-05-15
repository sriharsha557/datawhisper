#!/usr/bin/env python3
"""
Test script to directly test GROQ API calls.
"""

import asyncio
from app.services.groq_service import groq_service

async def test_groq_direct():
    """Test GROQ API directly."""
    print("Testing GROQ API Direct Calls")
    print("=" * 30)
    
    print(f"GROQ Service Available: {groq_service.is_available()}")
    
    if not groq_service.is_available():
        print("❌ GROQ service not available")
        return
    
    try:
        # Test health check
        print("\n🔍 Testing Health Check...")
        health = await groq_service.health_check()
        print(f"Health Status: {health}")
        
        # Test simple response generation
        print("\n🔍 Testing Simple Response Generation...")
        response = await groq_service.generate_response("What is dimensional modeling?")
        print(f"Response: {response[:200]}...")
        
        # Test fact table suggestions
        print("\n🔍 Testing Fact Table Suggestions...")
        dataset_info = {
            "source_name": "sample_orders",
            "row_count": 1000,
            "column_count": 5,
            "data_quality_score": 85.5
        }
        
        column_profiles = {
            "order_id": {
                "data_type": "numeric",
                "null_percentage": 0.0,
                "unique_count": 1000,
                "cardinality_level": "high",
                "sample_values": ["1", "2", "3", "4", "5"]
            },
            "order_amount": {
                "data_type": "numeric", 
                "null_percentage": 0.5,
                "unique_count": 800,
                "cardinality_level": "high",
                "sample_values": ["99.99", "149.50", "75.25"]
            },
            "customer_id": {
                "data_type": "numeric",
                "null_percentage": 0.0,
                "unique_count": 200,
                "cardinality_level": "medium",
                "sample_values": ["101", "102", "103"]
            }
        }
        
        fact_response = await groq_service.suggest_fact_tables(dataset_info, column_profiles)
        print(f"Fact Table Response:")
        print(f"  Confidence: {fact_response.confidence_score}")
        print(f"  Suggestions: {len(fact_response.suggestions)}")
        print(f"  Reasoning: {fact_response.reasoning[:100]}...")
        
        if fact_response.suggestions:
            for i, suggestion in enumerate(fact_response.suggestions):
                print(f"    {i+1}. {suggestion}")
        
        print("\n✅ GROQ API test completed successfully!")
        
    except Exception as e:
        print(f"❌ Error during GROQ testing: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_groq_direct())