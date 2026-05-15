"""
Integration test for the new modeling workflow endpoints using FastAPI TestClient.
"""

import json
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_modeling_workflow_integration():
    """Test the complete modeling workflow through HTTP endpoints."""
    
    print("Testing modeling workflow integration...")
    
    # Sample data profile for testing
    sample_profile = {
        "source_name": "sales_data",
        "row_count": 10000,
        "column_count": 8,
        "data_quality_score": 92.5,
        "column_profiles": {
            "order_id": {
                "data_type": "numeric",
                "null_percentage": 0.0,
                "unique_count": 10000,
                "total_count": 10000,
                "cardinality_ratio": 1.0,
                "cardinality_level": "high",
                "top_values": [1, 2, 3, 4, 5],
                "sample_values": [1, 2, 3, 4, 5]
            },
            "amount": {
                "data_type": "numeric",
                "null_percentage": 0.0,
                "unique_count": 8500,
                "total_count": 10000,
                "cardinality_ratio": 0.85,
                "cardinality_level": "high",
                "top_values": [99.99, 149.99, 199.99, 299.99, 399.99],
                "sample_values": [99.99, 149.99, 199.99, 299.99, 399.99]
            },
            "category": {
                "data_type": "categorical",
                "null_percentage": 0.0,
                "unique_count": 10,
                "total_count": 10000,
                "cardinality_ratio": 0.001,
                "cardinality_level": "low",
                "top_values": ["Electronics", "Clothing", "Books", "Home", "Sports"],
                "sample_values": ["Electronics", "Clothing", "Books", "Home", "Sports"]
            },
            "order_date": {
                "data_type": "date",
                "null_percentage": 0.0,
                "unique_count": 365,
                "total_count": 10000,
                "cardinality_ratio": 0.0365,
                "cardinality_level": "medium",
                "top_values": ["2023-01-01", "2023-01-02", "2023-01-03", "2023-01-04", "2023-01-05"],
                "sample_values": ["2023-01-01", "2023-01-02", "2023-01-03", "2023-01-04", "2023-01-05"]
            }
        }
    }
    
    # Test 1: POST /api/v1/modeling/suggest
    print("\n1. Testing POST /api/v1/modeling/suggest")
    
    suggest_payload = {
        "data_profile": sample_profile,
        "preferences": {"prefer_llm": True, "confidence_threshold": 0.5}
    }
    
    response = client.post("/api/v1/modeling/suggest", json=suggest_payload)
    
    assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
    
    suggestions_data = response.json()
    print(f"✓ Suggestions endpoint working")
    print(f"  - Status: {response.status_code}")
    print(f"  - Overall confidence: {suggestions_data['overall_confidence']}")
    print(f"  - Suggestion count: {suggestions_data['suggestion_count']}")
    
    # Test 2: POST /api/v1/modeling/generate-schema
    print("\n2. Testing POST /api/v1/modeling/generate-schema")
    
    schema_payload = {
        "fact_tables": suggestions_data['suggestions']['fact_tables'],
        "dimensions": suggestions_data['suggestions']['dimensions'],
        "schema_name": "Test Integration Schema",
        "optimization_level": "standard"
    }
    
    response = client.post("/api/v1/modeling/generate-schema", json=schema_payload)
    
    assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
    
    schema_data = response.json()
    schema_id = schema_data['schema_id']
    print(f"✓ Schema generation endpoint working")
    print(f"  - Status: {response.status_code}")
    print(f"  - Schema ID: {schema_id}")
    print(f"  - Generation method: {schema_data['generation_method']}")
    
    # Test 3: GET /api/v1/modeling/{id}/schema
    print("\n3. Testing GET /api/v1/modeling/{id}/schema")
    
    response = client.get(f"/api/v1/modeling/{schema_id}/schema")
    
    assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
    
    retrieval_data = response.json()
    print(f"✓ Schema retrieval endpoint working")
    print(f"  - Status: {response.status_code}")
    print(f"  - Schema ID: {retrieval_data['schema_id']}")
    print(f"  - Schema name: {retrieval_data['schema']['schema_name']}")
    
    # Test 4: Error handling - non-existent schema
    print("\n4. Testing error handling")
    
    # Use a valid UUID format that doesn't exist
    non_existent_uuid = "00000000-0000-0000-0000-000000000000"
    response = client.get(f"/api/v1/modeling/{non_existent_uuid}/schema")
    
    assert response.status_code == 404, f"Expected 404, got {response.status_code}: {response.text}"
    print(f"✓ Error handling working correctly")
    print(f"  - Status: {response.status_code}")
    
    # Test 4b: Invalid UUID format
    print("\n4b. Testing invalid UUID format")
    
    response = client.get("/api/v1/modeling/invalid-uuid-format/schema")
    
    assert response.status_code == 400, f"Expected 400, got {response.status_code}: {response.text}"
    print(f"✓ UUID validation working correctly")
    print(f"  - Status: {response.status_code}")
    
    # Test 5: Health check
    print("\n5. Testing health check")
    
    response = client.get("/api/v1/modeling/health")
    
    assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
    
    health_data = response.json()
    print(f"✓ Health check working")
    print(f"  - Status: {response.status_code}")
    print(f"  - Service: {health_data['service']}")
    print(f"  - LLM available: {health_data['llm_available']}")
    
    print("\n✓ All integration tests passed!")
    return True


if __name__ == "__main__":
    try:
        success = test_modeling_workflow_integration()
        if success:
            print("\n🎉 All modeling endpoints are working correctly through HTTP!")
    except Exception as e:
        print(f"\n❌ Integration test failed: {str(e)}")
        import traceback
        traceback.print_exc()