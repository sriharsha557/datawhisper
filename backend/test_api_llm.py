#!/usr/bin/env python3
"""
Test script to verify API returns correct LLM availability status.
"""

import requests
import json

def test_modeling_api():
    """Test the modeling API endpoint."""
    print("Testing Modeling API LLM Integration")
    print("=" * 40)
    
    # Sample data profile in the format expected by the API
    sample_profile = {
        "source_name": "test_orders",
        "row_count": 1000,
        "column_count": 5,
        "column_profiles": {
            "order_id": {
                "name": "order_id",
                "data_type": "numeric",
                "null_count": 0,
                "null_percentage": 0.0,
                "cardinality": {
                    "unique_count": 1000,
                    "total_count": 1000,
                    "cardinality_ratio": 1.0,
                    "level": "high",
                    "top_values": []
                },
                "sample_values": ["1", "2", "3", "4", "5"]
            },
            "order_amount": {
                "name": "order_amount",
                "data_type": "numeric",
                "null_count": 5,
                "null_percentage": 0.5,
                "cardinality": {
                    "unique_count": 800,
                    "total_count": 1000,
                    "cardinality_ratio": 0.8,
                    "level": "high",
                    "top_values": []
                },
                "sample_values": ["99.99", "149.50", "75.25", "200.00", "50.00"]
            },
            "customer_id": {
                "name": "customer_id",
                "data_type": "numeric",
                "null_count": 0,
                "null_percentage": 0.0,
                "cardinality": {
                    "unique_count": 200,
                    "total_count": 1000,
                    "cardinality_ratio": 0.2,
                    "level": "medium",
                    "top_values": []
                },
                "sample_values": ["101", "102", "103", "104", "105"]
            }
        },
        "data_quality_score": 85.5,
        "profiling_timestamp": "2024-12-28T10:00:00Z"
    }
    
    # API endpoint
    url = "http://localhost:8000/api/v1/modeling/suggest"
    
    # Request payload
    payload = {
        "data_profile": sample_profile,
        "preferences": {}
    }
    
    try:
        print("Making API request...")
        response = requests.post(url, json=payload, timeout=30)
        
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            
            print("\n✅ API Response:")
            print(f"  LLM Available: {data.get('llm_available', 'Not specified')}")
            print(f"  Overall Confidence: {data.get('overall_confidence', 'Not specified')}")
            print(f"  Suggestion Count: {data.get('suggestion_count', 'Not specified')}")
            print(f"  Analysis Notes: {data.get('analysis_notes', 'Not specified')}")
            
            # Check fact table suggestions
            fact_tables = data.get('suggestions', {}).get('fact_tables', [])
            print(f"\n  Fact Tables ({len(fact_tables)}):")
            for i, ft in enumerate(fact_tables[:3], 1):  # Show first 3
                print(f"    {i}. {ft.get('table_name', 'Unknown')} - {ft.get('source_type', 'Unknown')} (confidence: {ft.get('confidence_score', 0):.2f})")
            
            # Check dimension suggestions
            dimensions = data.get('suggestions', {}).get('dimensions', [])
            print(f"\n  Dimensions ({len(dimensions)}):")
            for i, dim in enumerate(dimensions[:3], 1):  # Show first 3
                print(f"    {i}. {dim.get('dimension_name', 'Unknown')} - {dim.get('source_type', 'Unknown')} (confidence: {dim.get('confidence_score', 0):.2f})")
            
            # Verify LLM integration
            if data.get('llm_available'):
                llm_suggestions = [ft for ft in fact_tables if ft.get('source_type') == 'llm']
                llm_dimensions = [dim for dim in dimensions if dim.get('source_type') == 'llm']
                print(f"\n  LLM-powered suggestions: {len(llm_suggestions)} fact tables, {len(llm_dimensions)} dimensions")
                
                if llm_suggestions or llm_dimensions:
                    print("  ✅ LLM integration working correctly!")
                else:
                    print("  ⚠️  LLM available but no LLM-powered suggestions returned")
            else:
                print("  ⚠️  LLM not available - using rule-based suggestions only")
            
        else:
            print(f"❌ API Error: {response.status_code}")
            print(f"Response: {response.text}")
            
    except requests.exceptions.RequestException as e:
        print(f"❌ Request Error: {str(e)}")
        print("Make sure the backend server is running on http://localhost:8000")
    except Exception as e:
        print(f"❌ Unexpected Error: {str(e)}")

if __name__ == "__main__":
    test_modeling_api()