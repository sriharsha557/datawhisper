"""
Integration tests for complete Analytics Wireframe Studio workflows.

Tests complete flows from data upload to visualization, including:
- Data upload to visualization workflow
- Error handling across all components  
- User override and LLM collaboration capabilities
- LLM response quality and consistency validation

**Feature: analytics-wireframe-studio, Task 14.3: Integration Tests**
"""

import pytest
import json
import io
from typing import Dict, Any, List
from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock

from app.main import app


@pytest.fixture
def client():
    """Create test client without security middleware."""
    from fastapi import FastAPI
    from fastapi.middleware.cors import CORSMiddleware
    from app.core.config import settings
    from app.api.v1.api import api_router
    
    # Create test app without security middleware
    test_app = FastAPI(
        title="Test Analytics Wireframe Studio API",
        description="Test version without security middleware",
        version="1.0.0"
    )
    
    # Add CORS middleware only
    test_app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    # Include API router
    test_app.include_router(api_router, prefix=settings.API_V1_STR)
    
    @test_app.get("/health")
    async def health_check():
        return {"status": "healthy", "service": "test-analytics-wireframe-studio", "version": "1.0.0"}
    
    return TestClient(test_app)


@pytest.fixture
def sample_csv_content():
    """Sample CSV content for testing."""
    return """order_id,customer_id,product_id,order_date,amount,quantity,category
1,101,201,2024-01-15,299.99,1,Electronics
2,102,202,2024-01-16,49.99,2,Books
3,103,203,2024-01-17,199.99,1,Clothing
4,101,204,2024-01-18,89.99,3,Electronics
5,104,205,2024-01-19,159.99,1,Home"""


@pytest.fixture
def sample_excel_content():
    """Sample Excel-like data for testing."""
    return {
        'sales_data': [
            ['transaction_id', 'store_id', 'product_name', 'sale_date', 'revenue', 'units_sold'],
            [1, 'ST001', 'Laptop Pro', '2024-01-15', 1299.99, 1],
            [2, 'ST001', 'Wireless Mouse', '2024-01-15', 29.99, 2],
            [3, 'ST002', 'Office Chair', '2024-01-16', 249.99, 1],
            [4, 'ST001', 'Monitor 24"', '2024-01-16', 199.99, 1],
            [5, 'ST003', 'Keyboard', '2024-01-17', 79.99, 1]
        ]
    }


# Remove the middleware mock since we're using a test app without middleware
# @pytest.fixture(autouse=True)
# def mock_security_middleware():
#     """Mock security middleware to bypass authentication for testing."""

class TestCompleteWorkflows:
    """Test complete end-to-end workflows."""

    def test_complete_csv_workflow(self, client: TestClient, sample_csv_content: str):
        """
        Test complete workflow from CSV upload to visualization.
        
        This test validates the entire pipeline:
        1. Upload CSV file
        2. Profile the data
        3. Generate dimensional model suggestions
        4. Generate star schema
        5. Create KPI suggestions
        6. Generate visualization suggestions
        """
        # Step 1: Upload CSV file
        csv_file = io.BytesIO(sample_csv_content.encode('utf-8'))
        
        upload_response = client.post(
            "/api/v1/data-sources/upload",
            files={"file": ("test_orders.csv", csv_file, "text/csv")},
            params={"name": "Test Orders Data"}
        )
        
        assert upload_response.status_code == 200
        upload_data = upload_response.json()
        assert upload_data["source_type"] == "file"
        assert upload_data["file_type"] == "csv"
        assert upload_data["row_count"] == 5
        assert upload_data["column_count"] == 7
        
        source_id = upload_data["id"]
        
        # Step 2: Profile the data
        profile_response = client.post(
            "/api/v1/profiling/analyze",
            json={"source_id": source_id, "name": "Test Profile"}
        )
        
        assert profile_response.status_code == 200
        profile_data = profile_response.json()
        assert profile_data["row_count"] == 5
        assert profile_data["column_count"] == 7
        assert len(profile_data["columns"]) == 7
        
        # Verify column profiling
        column_names = [col["name"] for col in profile_data["columns"]]
        expected_columns = ["order_id", "customer_id", "product_id", "order_date", "amount", "quantity", "category"]
        assert all(col in column_names for col in expected_columns)
        
        # Step 3: Get data preview
        preview_response = client.get(f"/api/v1/profiling/{source_id}/preview?limit=10")
        
        assert preview_response.status_code == 200
        preview_data = preview_response.json()
        assert preview_data["row_count"] == 5
        assert len(preview_data["rows"]) == 5
        assert preview_data["columns"] == expected_columns
        
        # Step 4: Generate dimensional model suggestions
        modeling_request = {
            "data_profile": {
                "source_name": profile_data["source_name"],
                "row_count": profile_data["row_count"],
                "column_count": profile_data["column_count"],
                "column_profiles": {
                    col["name"]: {
                        "data_type": col["data_type"],
                        "null_count": col["null_count"],
                        "null_percentage": col["null_percentage"],
                        "unique_count": col["cardinality"],
                        "total_count": profile_data["row_count"],
                        "cardinality_ratio": col["cardinality"] / profile_data["row_count"],
                        "cardinality_level": col["cardinality_level"],
                        "sample_values": col["sample_values"]
                    }
                    for col in profile_data["columns"]
                }
            },
            "preferences": {"business_domain": "retail"}
        }
        
        modeling_response = client.post(
            "/api/v1/modeling/suggest",
            json=modeling_request
        )
        
        assert modeling_response.status_code == 200
        modeling_data = modeling_response.json()
        assert "suggestions" in modeling_data
        assert modeling_data["suggestion_count"] > 0
        assert modeling_data["overall_confidence"] > 0
        
        suggestions = modeling_data["suggestions"]
        assert "fact_tables" in suggestions
        assert "dimensions" in suggestions
        
        # Step 5: Generate star schema
        schema_request = {
            "fact_tables": suggestions["fact_tables"],
            "dimensions": suggestions["dimensions"],
            "schema_name": "Test Retail Schema",
            "optimization_level": "standard"
        }
        
        schema_response = client.post(
            "/api/v1/modeling/generate-schema",
            json=schema_request
        )
        
        assert schema_response.status_code == 200
        schema_data = schema_response.json()
        assert "schema_id" in schema_data
        assert "schema" in schema_data
        assert schema_data["schema"]["schema_name"] == "Test Retail Schema"
        
        schema_id = schema_data["schema_id"]
        
        # Step 6: Retrieve generated schema
        retrieve_response = client.get(f"/api/v1/modeling/{schema_id}/schema")
        
        assert retrieve_response.status_code == 200
        retrieved_data = retrieve_response.json()
        assert retrieved_data["schema_id"] == schema_id
        assert retrieved_data["schema"]["schema_name"] == "Test Retail Schema"
        
        # Step 7: Generate KPI suggestions
        kpi_request = {
            "fact_tables": suggestions["fact_tables"],
            "dimensions": suggestions["dimensions"],
            "business_context": "retail sales analysis"
        }
        
        kpi_response = client.post(
            "/api/v1/kpis/suggest",
            json=kpi_request
        )
        
        assert kpi_response.status_code == 200
        kpi_data = kpi_response.json()
        assert "kpi_collection" in kpi_data
        assert kpi_data["suggestion_count"] > 0
        
        # Step 8: Generate visualization suggestions
        viz_request = {
            "kpi_data": kpi_data["kpi_collection"],
            "chart_preferences": {"preferred_types": ["bar", "line", "table"]}
        }
        
        viz_response = client.post(
            "/api/v1/visualizations/suggest",
            json=viz_request
        )
        
        assert viz_response.status_code == 200
        viz_data = viz_response.json()
        assert "suggestions" in viz_data
        assert len(viz_data["suggestions"]) > 0

    def test_error_handling_across_components(self, client: TestClient):
        """
        Test error handling across all system components.
        
        Validates that errors are properly handled and descriptive
        error messages are returned at each stage of the workflow.
        """
        # Test 1: Invalid file upload
        invalid_file = io.BytesIO(b"invalid,csv,content\n")
        
        upload_response = client.post(
            "/api/v1/data-sources/upload",
            files={"file": ("empty.csv", invalid_file, "text/csv")}
        )
        
        # Should handle gracefully with descriptive error
        if upload_response.status_code != 200:
            error_data = upload_response.json()
            assert "detail" in error_data
            # For authenticated requests, we expect proper error structure
        
        # Test 2: Profile non-existent data source
        profile_response = authenticated_client.post(
            "/api/v1/profiling/analyze",
            json={"source_id": "non-existent-id"}
        )
        
        assert profile_response.status_code == 404
        error_data = profile_response.json()
        assert "detail" in error_data
        assert "not found" in error_data["detail"]["error"].lower()
        
        # Test 3: Invalid modeling request
        invalid_modeling_response = authenticated_client.post(
            "/api/v1/modeling/suggest",
            json={"data_profile": {}}  # Missing required fields
        )
        
        assert invalid_modeling_response.status_code == 400
        error_data = invalid_modeling_response.json()
        assert "detail" in error_data
        
        # Test 4: Invalid schema generation
        invalid_schema_response = authenticated_client.post(
            "/api/v1/modeling/generate-schema",
            json={"schema_name": ""}  # Empty schema name
        )
        
        assert invalid_schema_response.status_code == 400
        error_data = invalid_schema_response.json()
        assert "detail" in error_data
        
        # Test 5: Retrieve non-existent schema
        retrieve_response = authenticated_client.get("/api/v1/modeling/non-existent-id/schema")
        
        assert retrieve_response.status_code == 400  # Invalid UUID format
        error_data = retrieve_response.json()
        assert "detail" in error_data

    def test_user_override_workflow(self, authenticated_client: TestClient, sample_csv_content: str):
        """
        Test user override and LLM collaboration capabilities.
        
        Validates that users can override system suggestions and that
        the system properly tracks and applies these overrides.
        """
        # First, set up data and get initial suggestions
        csv_file = io.BytesIO(sample_csv_content.encode('utf-8'))
        
        upload_response = authenticated_client.post(
            "/api/v1/data-sources/upload",
            files={"file": ("test_data.csv", csv_file, "text/csv")}
        )
        
        assert upload_response.status_code == 200
        source_id = upload_response.json()["id"]
        
        # Profile the data
        profile_response = authenticated_client.post(
            "/api/v1/profiling/analyze",
            json={"source_id": source_id}
        )
        
        assert profile_response.status_code == 200
        profile_data = profile_response.json()
        
        # Get modeling suggestions
        modeling_request = {
            "data_profile": {
                "source_name": profile_data["source_name"],
                "row_count": profile_data["row_count"],
                "column_count": profile_data["column_count"],
                "column_profiles": {
                    col["name"]: {
                        "data_type": col["data_type"],
                        "null_count": col["null_count"],
                        "null_percentage": col["null_percentage"],
                        "unique_count": col["cardinality"],
                        "total_count": profile_data["row_count"],
                        "cardinality_ratio": col["cardinality"] / profile_data["row_count"],
                        "cardinality_level": col["cardinality_level"],
                        "sample_values": col["sample_values"]
                    }
                    for col in profile_data["columns"]
                }
            }
        }
        
        modeling_response = authenticated_client.post(
            "/api/v1/modeling/suggest",
            json=modeling_request
        )
        
        assert modeling_response.status_code == 200
        suggestions = modeling_response.json()["suggestions"]
        
        # Test user override application
        if suggestions["fact_tables"]:
            original_fact_table = suggestions["fact_tables"][0]
            
            override_request = {
                "override_type": "fact_table",
                "original_suggestion": original_fact_table,
                "user_modification": {
                    "table_name": "Custom_Orders_Fact",
                    "measures": ["amount", "quantity", "profit_margin"],
                    "reasoning": "Added profit_margin as a key business measure"
                },
                "user_reasoning": "Business requires profit analysis capabilities",
                "confidence_impact": 0.1
            }
            
            override_response = authenticated_client.post(
                "/api/v1/modeling/apply-override",
                json=override_request,
                params={"suggestions_data": json.dumps(suggestions)}
            )
            
            assert override_response.status_code == 200
            override_data = override_response.json()
            assert override_data["success"] is True
            assert "updated_suggestions" in override_data
        
        # Test grain validation
        if suggestions["fact_tables"]:
            fact_table = suggestions["fact_tables"][0]
            
            grain_request = {
                "fact_table_name": fact_table["table_name"],
                "proposed_grain": ["order_id", "product_id"]
            }
            
            grain_response = authenticated_client.post(
                "/api/v1/modeling/validate-grain",
                json=grain_request,
                params={"profile_data": json.dumps(profile_data)}
            )
            
            assert grain_response.status_code == 200
            grain_data = grain_response.json()
            assert "is_valid" in grain_data
            assert "confidence_score" in grain_data
            assert "reasoning" in grain_data
        
        # Test schema refinement suggestions
        refinement_request = {
            "schema_name": "Test Schema",
            "fact_tables": suggestions["fact_tables"],
            "dimension_tables": suggestions["dimensions"]
        }
        
        refinement_response = authenticated_client.post(
            "/api/v1/modeling/suggest-refinements",
            json=refinement_request,
            params={"profile_data": json.dumps(profile_data)}
        )
        
        assert refinement_response.status_code == 200
        refinement_data = refinement_response.json()
        assert "suggestions" in refinement_data
        assert "total_suggestions" in refinement_data
        
        # Test decision explanation
        explanation_request = {
            "decision_type": "complete_model",
            "context": {"business_domain": "retail"}
        }
        
        explanation_response = authenticated_client.post(
            "/api/v1/modeling/explain-decisions",
            json=explanation_request,
            params={"suggestions_data": json.dumps(suggestions)}
        )
        
        assert explanation_response.status_code == 200
        explanation_data = explanation_response.json()
        assert "explanation" in explanation_data
        assert len(explanation_data["explanation"]) > 0
        assert "generated_by" in explanation_data

    @patch('app.services.groq_service.GroqService.is_available')
    @patch('app.services.groq_service.GroqService._make_api_call')
    def test_llm_response_quality_and_consistency(
        self, 
        mock_make_api_call: MagicMock,
        mock_is_available: MagicMock,
        authenticated_client: TestClient, 
        sample_csv_content: str
    ):
        """
        Test LLM response quality and consistency validation.
        
        Validates that LLM responses are consistent, well-formatted,
        and provide appropriate confidence scores and reasoning.
        """
        # Mock LLM availability and responses
        mock_is_available.return_value = True
        
        # Mock consistent LLM responses - need to mock the ChatCompletion object
        from unittest.mock import Mock
        
        mock_completion = Mock()
        mock_completion.choices = [Mock()]
        mock_completion.choices[0].message = Mock()
        mock_completion.choices[0].message.content = json.dumps({
            "fact_tables": [{
                "table_name": "orders_fact",
                "confidence_score": 0.85,
                "reasoning": "Contains numeric measures (amount, quantity) and transaction patterns",
                "measures": ["amount", "quantity"],
                "potential_grain": ["order_id", "product_id"]
            }],
            "dimensions": [{
                "dimension_name": "product_dimension",
                "confidence_score": 0.80,
                "reasoning": "Contains categorical attributes suitable for analysis",
                "attributes": ["product_id", "category"],
                "primary_key": "product_id"
            }],
            "overall_confidence": 0.82
        })
        
        mock_make_api_call.return_value = mock_completion
        
        # Set up test data
        csv_file = io.BytesIO(sample_csv_content.encode('utf-8'))
        
        upload_response = authenticated_client.post(
            "/api/v1/data-sources/upload",
            files={"file": ("test_data.csv", csv_file, "text/csv")}
        )
        
        assert upload_response.status_code == 200
        source_id = upload_response.json()["id"]
        
        # Profile the data
        profile_response = authenticated_client.post(
            "/api/v1/profiling/analyze",
            json={"source_id": source_id}
        )
        
        assert profile_response.status_code == 200
        profile_data = profile_response.json()
        
        # Test LLM modeling suggestions consistency
        modeling_request = {
            "data_profile": {
                "source_name": profile_data["source_name"],
                "row_count": profile_data["row_count"],
                "column_count": profile_data["column_count"],
                "column_profiles": {
                    col["name"]: {
                        "data_type": col["data_type"],
                        "null_count": col["null_count"],
                        "null_percentage": col["null_percentage"],
                        "unique_count": col["cardinality"],
                        "total_count": profile_data["row_count"],
                        "cardinality_ratio": col["cardinality"] / profile_data["row_count"],
                        "cardinality_level": col["cardinality_level"],
                        "sample_values": col["sample_values"]
                    }
                    for col in profile_data["columns"]
                }
            }
        }
        
        # Make multiple requests to test consistency
        responses = []
        for _ in range(3):
            modeling_response = authenticated_client.post(
                "/api/v1/modeling/suggest",
                json=modeling_request
            )
            assert modeling_response.status_code == 200
            responses.append(modeling_response.json())
        
        # Validate response consistency
        for response in responses:
            assert response["llm_available"] is True
            assert response["overall_confidence"] > 0.5
            assert response["suggestion_count"] > 0
            
            suggestions = response["suggestions"]
            assert "fact_tables" in suggestions
            assert "dimensions" in suggestions
            
            # Validate fact table suggestions quality
            for fact_table in suggestions["fact_tables"]:
                assert "confidence_score" in fact_table
                assert "reasoning" in fact_table
                assert fact_table["confidence_score"] >= 0.0
                assert fact_table["confidence_score"] <= 1.0
                assert len(fact_table["reasoning"]) > 10  # Meaningful reasoning
            
            # Validate dimension suggestions quality
            for dimension in suggestions["dimensions"]:
                assert "confidence_score" in dimension
                assert "reasoning" in dimension
                assert dimension["confidence_score"] >= 0.0
                assert dimension["confidence_score"] <= 1.0
                assert len(dimension["reasoning"]) > 10  # Meaningful reasoning

    def test_concurrent_user_workflows(self, authenticated_client: TestClient, sample_csv_content: str):
        """
        Test concurrent user workflows to ensure system stability.
        
        Validates that multiple users can work with the system
        simultaneously without interference or data corruption.
        """
        import threading
        import time
        
        results = []
        errors = []
        
        def user_workflow(user_id: int):
            """Simulate a complete user workflow."""
            try:
                # Upload data with unique name
                csv_file = io.BytesIO(sample_csv_content.encode('utf-8'))
                
                upload_response = client.post(
                    "/api/v1/data-sources/upload",
                    files={"file": (f"user_{user_id}_data.csv", csv_file, "text/csv")},
                    params={"name": f"User {user_id} Data"}
                )
                
                if upload_response.status_code != 200:
                    errors.append(f"User {user_id}: Upload failed")
                    return
                
                source_id = upload_response.json()["id"]
                
                # Profile data
                profile_response = client.post(
                    "/api/v1/profiling/analyze",
                    json={"source_id": source_id, "name": f"User {user_id} Profile"}
                )
                
                if profile_response.status_code != 200:
                    errors.append(f"User {user_id}: Profiling failed")
                    return
                
                profile_data = profile_response.json()
                
                # Generate modeling suggestions
                modeling_request = {
                    "data_profile": {
                        "source_name": profile_data["source_name"],
                        "row_count": profile_data["row_count"],
                        "column_count": profile_data["column_count"],
                        "column_profiles": {
                            col["name"]: {
                                "data_type": col["data_type"],
                                "null_count": col["null_count"],
                                "null_percentage": col["null_percentage"],
                                "unique_count": col["cardinality"],
                                "total_count": profile_data["row_count"],
                                "cardinality_ratio": col["cardinality"] / profile_data["row_count"],
                                "cardinality_level": col["cardinality_level"],
                                "sample_values": col["sample_values"]
                            }
                            for col in profile_data["columns"]
                        }
                    }
                }
                
                modeling_response = client.post(
                    "/api/v1/modeling/suggest",
                    json=modeling_request
                )
                
                if modeling_response.status_code != 200:
                    errors.append(f"User {user_id}: Modeling failed")
                    return
                
                results.append({
                    "user_id": user_id,
                    "source_id": source_id,
                    "success": True
                })
                
            except Exception as e:
                errors.append(f"User {user_id}: Exception - {str(e)}")
        
        # Create multiple concurrent user threads
        threads = []
        num_users = 3
        
        for user_id in range(num_users):
            thread = threading.Thread(target=user_workflow, args=(user_id,))
            threads.append(thread)
        
        # Start all threads
        for thread in threads:
            thread.start()
        
        # Wait for all threads to complete
        for thread in threads:
            thread.join(timeout=30)  # 30 second timeout
        
        # Validate results
        assert len(errors) == 0, f"Concurrent workflow errors: {errors}"
        assert len(results) == num_users, f"Expected {num_users} successful workflows, got {len(results)}"
        
        # Validate that each user got unique source IDs
        source_ids = [result["source_id"] for result in results]
        assert len(set(source_ids)) == num_users, "Source IDs should be unique per user"

    def test_health_checks_integration(self, authenticated_client: TestClient):
        """
        Test health checks across all service components.
        
        Validates that all service health endpoints are working
        and returning appropriate status information.
        """
        # Test main application health
        health_response = authenticated_client.get("/health")
        assert health_response.status_code == 200
        health_data = health_response.json()
        assert health_data["status"] == "healthy"
        
        # Test data sources health
        ds_health_response = authenticated_client.get("/api/v1/data-sources/health")
        assert ds_health_response.status_code == 200
        ds_health_data = ds_health_response.json()
        assert ds_health_data["status"] == "healthy"
        assert "features" in ds_health_data
        
        # Test profiling health
        prof_health_response = authenticated_client.get("/api/v1/profiling/health")
        assert prof_health_response.status_code == 200
        prof_health_data = prof_health_response.json()
        assert prof_health_data["status"] == "healthy"
        assert "features" in prof_health_data
        
        # Test modeling health
        model_health_response = authenticated_client.get("/api/v1/modeling/health")
        assert model_health_response.status_code == 200
        model_health_data = model_health_response.json()
        assert model_health_data["status"] == "healthy"
        assert "features" in model_health_data
        
        # Test KPI health
        kpi_health_response = authenticated_client.get("/api/v1/kpis/health")
        assert kpi_health_response.status_code == 200
        kpi_health_data = kpi_health_response.json()
        assert kpi_health_data["status"] == "healthy"
        assert "features" in kpi_health_data
        
        # Test visualization health
        viz_health_response = authenticated_client.get("/api/v1/visualizations/health")
        assert viz_health_response.status_code == 200
        viz_health_data = viz_health_response.json()
        assert viz_health_data["status"] == "healthy"
        assert "features" in viz_health_data


class TestErrorRecoveryWorkflows:
    """Test error recovery and resilience workflows."""
    
    @pytest.fixture
    def client(self):
        """Create test client."""
        return TestClient(app)
    
    def test_partial_failure_recovery(self, authenticated_client: TestClient):
        """
        Test system recovery from partial failures.
        
        Validates that the system can recover gracefully when
        some components fail while others continue working.
        """
        # Test with malformed but parseable data
        malformed_csv = """id,name,value
1,Test,100
2,Test2,
3,,200
4,Test4,invalid_number"""
        
        csv_file = io.BytesIO(malformed_csv.encode('utf-8'))
        
        upload_response = authenticated_client.post(
            "/api/v1/data-sources/upload",
            files={"file": ("malformed.csv", csv_file, "text/csv")}
        )
        
        # Should succeed despite data quality issues
        assert upload_response.status_code == 200
        source_id = upload_response.json()["id"]
        
        # Profiling should handle malformed data gracefully
        profile_response = authenticated_client.post(
            "/api/v1/profiling/analyze",
            json={"source_id": source_id}
        )
        
        assert profile_response.status_code == 200
        profile_data = profile_response.json()
        
        # Should detect data quality issues
        assert profile_data["data_quality_score"] < 100
        
        # System should still be able to generate suggestions
        modeling_request = {
            "data_profile": {
                "source_name": profile_data["source_name"],
                "row_count": profile_data["row_count"],
                "column_count": profile_data["column_count"],
                "column_profiles": {
                    col["name"]: {
                        "data_type": col["data_type"],
                        "null_count": col["null_count"],
                        "null_percentage": col["null_percentage"],
                        "unique_count": col["cardinality"],
                        "total_count": profile_data["row_count"],
                        "cardinality_ratio": col["cardinality"] / profile_data["row_count"],
                        "cardinality_level": col["cardinality_level"],
                        "sample_values": col["sample_values"]
                    }
                    for col in profile_data["columns"]
                }
            }
        }
        
        modeling_response = authenticated_client.post(
            "/api/v1/modeling/suggest",
            json=modeling_request
        )
        
        # Should succeed with lower confidence due to data quality
        assert modeling_response.status_code == 200
        modeling_data = modeling_response.json()
        assert modeling_data["overall_confidence"] >= 0  # Should not fail completely

    @patch('app.services.groq_service.GroqService.is_available')
    def test_llm_fallback_workflow(self, mock_is_available: MagicMock, authenticated_client: TestClient):
        """
        Test workflow when LLM service is unavailable.
        
        Validates that the system falls back to rule-based approaches
        when LLM services are not available.
        """
        # Mock LLM unavailability
        mock_is_available.return_value = False
        
        # Upload test data
        csv_content = """id,name,amount,date
1,Product A,100,2024-01-01
2,Product B,200,2024-01-02"""
        
        csv_file = io.BytesIO(csv_content.encode('utf-8'))
        
        upload_response = authenticated_client.post(
            "/api/v1/data-sources/upload",
            files={"file": ("test.csv", csv_file, "text/csv")}
        )
        
        assert upload_response.status_code == 200
        source_id = upload_response.json()["id"]
        
        # Profile data
        profile_response = authenticated_client.post(
            "/api/v1/profiling/analyze",
            json={"source_id": source_id}
        )
        
        assert profile_response.status_code == 200
        profile_data = profile_response.json()
        
        # Generate modeling suggestions (should use rule-based fallback)
        modeling_request = {
            "data_profile": {
                "source_name": profile_data["source_name"],
                "row_count": profile_data["row_count"],
                "column_count": profile_data["column_count"],
                "column_profiles": {
                    col["name"]: {
                        "data_type": col["data_type"],
                        "null_count": col["null_count"],
                        "null_percentage": col["null_percentage"],
                        "unique_count": col["cardinality"],
                        "total_count": profile_data["row_count"],
                        "cardinality_ratio": col["cardinality"] / profile_data["row_count"],
                        "cardinality_level": col["cardinality_level"],
                        "sample_values": col["sample_values"]
                    }
                    for col in profile_data["columns"]
                }
            }
        }
        
        modeling_response = authenticated_client.post(
            "/api/v1/modeling/suggest",
            json=modeling_request
        )
        
        assert modeling_response.status_code == 200
        modeling_data = modeling_response.json()
        
        # Should indicate LLM is not available but still provide suggestions
        assert modeling_data["llm_available"] is False
        assert modeling_data["suggestion_count"] > 0  # Rule-based suggestions should still work
        
        # Test decision explanation with fallback
        explanation_request = {
            "decision_type": "complete_model",
            "context": {}
        }
        
        explanation_response = authenticated_client.post(
            "/api/v1/modeling/explain-decisions",
            json=explanation_request,
            params={"suggestions_data": json.dumps(modeling_data["suggestions"])}
        )
        
        assert explanation_response.status_code == 200
        explanation_data = explanation_response.json()
        assert explanation_data["generated_by"] == "rule_based"
        assert len(explanation_data["explanation"]) > 0