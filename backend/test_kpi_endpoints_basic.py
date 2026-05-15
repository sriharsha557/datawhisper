"""
Basic test for KPI endpoints to verify implementation.
"""

import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_kpi_suggest_endpoint_basic():
    """Test basic KPI suggestion endpoint functionality."""
    # Test data with minimal fact table and dimension
    request_data = {
        "fact_tables": [
            {
                "table_name": "sales_fact",
                "confidence_score": 0.8,
                "confidence_level": "high",
                "reasoning": "Contains numeric measures",
                "measures": ["revenue", "quantity"],
                "potential_grain": ["date", "product_id"],
                "business_context": "Sales transactions",
                "source_type": "user_input"
            }
        ],
        "dimensions": [
            {
                "dimension_name": "product_dim",
                "confidence_score": 0.7,
                "confidence_level": "medium",
                "reasoning": "Product lookup table",
                "attributes": ["product_name", "category"],
                "primary_key": "product_id",
                "dimension_type": "generic",
                "business_context": "Product information",
                "source_type": "user_input"
            }
        ],
        "business_context": "E-commerce sales analysis"
    }
    
    response = client.post("/api/v1/kpis/suggest", json=request_data)
    
    # Should return 200 OK
    assert response.status_code == 200
    
    # Check response structure
    data = response.json()
    assert "kpi_collection" in data
    assert "suggestion_count" in data
    assert "business_domain" in data
    assert "overall_confidence" in data
    assert "llm_available" in data
    assert "generation_notes" in data
    
    # Should have some KPI suggestions
    assert data["suggestion_count"] > 0
    
    # Check KPI collection structure
    kpi_collection = data["kpi_collection"]
    assert "basic_kpis" in kpi_collection
    assert "advanced_kpis" in kpi_collection
    assert "custom_kpis" in kpi_collection
    
    print(f"✓ KPI suggestion endpoint working - generated {data['suggestion_count']} KPIs")


def test_kpi_define_endpoint_basic():
    """Test basic KPI definition endpoint functionality."""
    request_data = {
        "kpi_name": "Total Revenue",
        "business_objective": "Track total sales revenue to measure business performance",
        "available_measures": ["revenue", "quantity"],
        "available_dimensions": ["date", "product_id"],
        "calculation_hints": "Sum all revenue values",
        "business_context": "E-commerce sales tracking",
        "fact_tables": [
            {
                "table_name": "sales_fact",
                "confidence_score": 0.8,
                "confidence_level": "high",
                "reasoning": "Contains numeric measures",
                "measures": ["revenue", "quantity"],
                "potential_grain": ["date", "product_id"],
                "business_context": "Sales transactions",
                "source_type": "user_input"
            }
        ]
    }
    
    response = client.post("/api/v1/kpis/define", json=request_data)
    
    # Should return 200 OK
    assert response.status_code == 200
    
    # Check response structure
    data = response.json()
    assert "kpi_id" in data
    assert "kpi_definition" in data
    assert "validation_results" in data
    assert "metadata" in data
    assert "created_at" in data
    
    # Check KPI definition structure
    kpi_def = data["kpi_definition"]
    assert kpi_def["name"] == "Total Revenue"
    assert "sql_expression" in kpi_def
    assert "business_value" in kpi_def
    assert "confidence_score" in kpi_def
    
    # Check validation results
    validation = data["validation_results"]
    assert "is_valid" in validation
    assert "errors" in validation
    assert "warnings" in validation
    
    kpi_id = data["kpi_id"]
    print(f"✓ KPI definition endpoint working - created KPI with ID: {kpi_id}")
    
    return kpi_id


def test_kpi_sql_endpoint_basic():
    """Test KPI SQL retrieval endpoint."""
    # First create a KPI
    kpi_id = test_kpi_define_endpoint_basic()
    
    # Then get its SQL
    response = client.get(f"/api/v1/kpis/{kpi_id}/sql")
    
    # Should return 200 OK
    assert response.status_code == 200
    
    # Check response structure
    data = response.json()
    assert "kpi_id" in data
    assert "sql_expression" in data
    assert "sql_documentation" in data
    assert "performance_notes" in data
    assert "optimization_suggestions" in data
    assert "estimated_complexity" in data
    
    assert data["kpi_id"] == kpi_id
    assert len(data["sql_expression"]) > 0
    
    print(f"✓ KPI SQL endpoint working - retrieved SQL for KPI: {kpi_id}")


def test_kpi_calculate_endpoint_basic():
    """Test KPI calculation endpoint."""
    # First create a KPI
    kpi_id = test_kpi_define_endpoint_basic()
    
    # Then calculate it
    request_data = {
        "filters": {"date": "2024-01-01"},
        "time_period": {"start": "2024-01-01", "end": "2024-01-31"},
        "dimensions": ["product_id"]
    }
    
    response = client.post(f"/api/v1/kpis/{kpi_id}/calculate", json=request_data)
    
    # Should return 200 OK
    assert response.status_code == 200
    
    # Check response structure
    data = response.json()
    assert "kpi_id" in data
    assert "calculation_results" in data
    assert "execution_time_ms" in data
    assert "cached" in data
    
    assert data["kpi_id"] == kpi_id
    assert data["cached"] == False  # First calculation should not be cached
    
    # Check calculation results structure
    results = data["calculation_results"]
    assert "kpi_name" in results
    assert "total_value" in results
    assert "execution_status" in results
    
    print(f"✓ KPI calculation endpoint working - calculated KPI: {kpi_id}")


def test_kpi_results_endpoint_basic():
    """Test KPI results retrieval endpoint."""
    # First create and calculate a KPI
    kpi_id = test_kpi_define_endpoint_basic()
    
    # Calculate it first
    calc_request = {
        "filters": {"date": "2024-01-01"},
        "dimensions": ["product_id"]
    }
    client.post(f"/api/v1/kpis/{kpi_id}/calculate", json=calc_request)
    
    # Then get cached results
    response = client.get(f"/api/v1/kpis/{kpi_id}/results")
    
    # Should return 200 OK
    assert response.status_code == 200
    
    # Check response structure
    data = response.json()
    assert "kpi_id" in data
    assert "results" in data
    assert "cache_timestamp" in data
    assert "is_fresh" in data
    assert "cache_age_minutes" in data
    
    assert data["kpi_id"] == kpi_id
    assert data["is_fresh"] == True  # Should be fresh since just calculated
    
    print(f"✓ KPI results endpoint working - retrieved results for KPI: {kpi_id}")


if __name__ == "__main__":
    print("Testing KPI endpoints...")
    test_kpi_suggest_endpoint_basic()
    test_kpi_define_endpoint_basic()
    test_kpi_sql_endpoint_basic()
    test_kpi_calculate_endpoint_basic()
    test_kpi_results_endpoint_basic()
    print("✓ All KPI endpoint tests passed!")