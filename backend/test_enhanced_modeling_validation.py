"""
Test enhanced validation and error reporting for modeling endpoints.
"""

import json
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_enhanced_validation_and_error_reporting():
    """Test enhanced validation and error reporting features."""
    
    print("Testing enhanced validation and error reporting...")
    
    # Test 1: Missing data profile (Pydantic validation)
    print("\n1. Testing missing data profile validation")
    
    invalid_payload = {
        # Missing data_profile entirely
        "preferences": {}
    }
    
    response = client.post("/api/v1/modeling/suggest", json=invalid_payload)
    assert response.status_code == 422  # Pydantic validation error
    error_detail = response.json()["detail"]
    assert any("data_profile" in str(error).lower() for error in error_detail)
    print(f"✓ Missing data profile validation working")
    
    # Test 2: Missing column profiles (Custom validation)
    print("\n2. Testing missing column profiles validation")
    
    missing_columns_payload = {
        "data_profile": {
            "source_name": "test",
            "row_count": 1000,
            "column_count": 1,
            # Missing column_profiles
        },
        "preferences": {}
    }
    
    response = client.post("/api/v1/modeling/suggest", json=missing_columns_payload)
    print(f"Status: {response.status_code}, Response: {response.text}")
    assert response.status_code == 400
    error_detail = response.json()["detail"]
    assert "column profile" in error_detail.lower() or "required" in error_detail.lower()
    print(f"✓ Missing column profiles validation working: {error_detail}")
    
    # Test 3: Invalid data types in column profiles
    print("\n3. Testing invalid data type validation")
    
    invalid_type_payload = {
        "data_profile": {
            "source_name": "test",
            "row_count": 1000,
            "column_count": 1,
            "column_profiles": {
                "test_col": {
                    "data_type": "invalid_type",  # Invalid data type
                    "null_percentage": 0.0,
                    "unique_count": 100,
                    "total_count": 1000,
                    "cardinality_ratio": 0.1,
                    "cardinality_level": "medium",
                    "top_values": [],
                    "sample_values": []
                }
            }
        }
    }
    
    response = client.post("/api/v1/modeling/suggest", json=invalid_type_payload)
    assert response.status_code == 400
    error_detail = response.json()["detail"]
    assert "invalid" in error_detail.lower()
    print(f"✓ Invalid data type validation working: {error_detail}")
    
    # Test 4: Empty schema name validation
    print("\n4. Testing empty schema name validation")
    
    empty_name_payload = {
        "fact_tables": [
            {
                "table_name": "test_fact",
                "confidence_score": 0.8,
                "confidence_level": "high",
                "measures": ["amount"],
                "potential_grain": ["id"]
            }
        ],
        "dimensions": [],
        "schema_name": "",  # Empty schema name
        "optimization_level": "standard"
    }
    
    response = client.post("/api/v1/modeling/generate-schema", json=empty_name_payload)
    assert response.status_code == 400
    error_detail = response.json()["detail"]
    assert "schema name" in error_detail.lower()
    print(f"✓ Empty schema name validation working: {error_detail}")
    
    # Test 5: Invalid optimization level
    print("\n5. Testing invalid optimization level validation")
    
    invalid_optimization_payload = {
        "fact_tables": [
            {
                "table_name": "test_fact",
                "confidence_score": 0.8,
                "confidence_level": "high",
                "measures": ["amount"],
                "potential_grain": ["id"]
            }
        ],
        "dimensions": [],
        "schema_name": "Test Schema",
        "optimization_level": "invalid_level"  # Invalid optimization level
    }
    
    response = client.post("/api/v1/modeling/generate-schema", json=invalid_optimization_payload)
    assert response.status_code == 400
    error_detail = response.json()["detail"]
    assert "optimization level" in error_detail.lower()
    print(f"✓ Invalid optimization level validation working: {error_detail}")
    
    # Test 6: Enhanced schema validation with comprehensive results
    print("\n6. Testing enhanced schema validation")
    
    # Create a schema with various validation issues
    problematic_schema_payload = {
        "fact_tables": [
            {
                "table_name": "problematic_fact",
                "confidence_score": 0.8,
                "confidence_level": "high",
                "measures": [],  # No measures - should trigger warning
                "potential_grain": []  # No grain - should trigger error
            }
        ],
        "dimensions": [
            {
                "dimension_name": "problematic_dim",
                "confidence_score": 0.7,
                "confidence_level": "medium",
                "attributes": [],  # No attributes - should trigger warning
                "primary_key": "",  # No primary key - should trigger error
                "dimension_type": "generic"
            }
        ],
        "schema_name": "Problematic Schema",
        "optimization_level": "standard"
    }
    
    response = client.post("/api/v1/modeling/generate-schema", json=problematic_schema_payload)
    assert response.status_code == 200  # Should still generate but with validation issues
    
    schema_data = response.json()
    validation_results = schema_data["validation_results"]
    
    # Check that validation caught the issues
    assert not validation_results["is_valid"]  # Should be invalid due to critical issues
    assert validation_results["critical_issues"] > 0
    assert validation_results["minor_issues"] > 0
    assert len(validation_results["errors"]) > 0
    assert len(validation_results["warnings"]) > 0
    
    print(f"✓ Enhanced validation working:")
    print(f"  - Valid: {validation_results['is_valid']}")
    print(f"  - Validation score: {validation_results['validation_score']}")
    print(f"  - Critical issues: {validation_results['critical_issues']}")
    print(f"  - Minor issues: {validation_results['minor_issues']}")
    print(f"  - Errors: {len(validation_results['errors'])}")
    print(f"  - Warnings: {len(validation_results['warnings'])}")
    print(f"  - Recommendations: {len(validation_results['recommendations'])}")
    
    # Test 7: Empty UUID validation
    print("\n7. Testing empty UUID validation")
    
    response = client.get("/api/v1/modeling/%20/schema")  # URL encoded space
    assert response.status_code == 400
    error_detail = response.json()["detail"]
    assert "schema id" in error_detail.lower() or "uuid" in error_detail.lower()
    print(f"✓ Empty UUID validation working: {error_detail}")
    
    # Test 8: Malformed UUID validation
    print("\n8. Testing malformed UUID validation")
    
    response = client.get("/api/v1/modeling/not-a-uuid/schema")
    assert response.status_code == 400
    error_detail = response.json()["detail"]
    assert "uuid" in error_detail.lower()
    print(f"✓ Malformed UUID validation working: {error_detail}")
    
    print("\n✓ All enhanced validation and error reporting tests passed!")
    return True


if __name__ == "__main__":
    try:
        success = test_enhanced_validation_and_error_reporting()
        if success:
            print("\n🎉 Enhanced validation and error reporting working correctly!")
    except Exception as e:
        print(f"\n❌ Enhanced validation test failed: {str(e)}")
        import traceback
        traceback.print_exc()