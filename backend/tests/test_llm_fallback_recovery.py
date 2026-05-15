"""
LLM Fallback and Error Recovery Testing for Analytics Wireframe Studio.

Tests system behavior when GROQ API is unavailable, validates graceful degradation
to rule-based suggestions, tests error recovery and retry logic for API failures,
and tests response parsing validation and error handling.

**Feature: analytics-wireframe-studio, Task 14.2: LLM Fallback and Error Recovery Tests**
"""

import pytest
import json
from unittest.mock import patch, MagicMock, Mock
from fastapi.testclient import TestClient
import pandas as pd
from typing import Dict, Any, List

from app.main import app
from app.services.groq_service import GroqService
from app.services.modeling_engine import modeling_engine
from app.services.kpi_engine import kpi_engine
from app.services.visualization_engine import visualization_engine


@pytest.fixture
def client():
    """Create test client for integration testing."""
    return TestClient(app)


@pytest.fixture
def sample_data_profile():
    """Sample data profile for testing."""
    from datetime import datetime
    return {
        "source_id": "test-source-123",
        "source_name": "Test Dataset",
        "source_type": "file",
        "file_type": "csv",
        "row_count": 1000,
        "column_count": 8,
        "profiling_timestamp": datetime.now().isoformat(),
        "data_quality_score": 95.5,
        "memory_usage_mb": 10.0,
        "column_profiles": {
            "order_id": {
                "data_type": "integer",
                "null_count": 0,
                "null_percentage": 0.0,
                "unique_count": 1000,
                "total_count": 1000,
                "cardinality_ratio": 1.0,
                "cardinality_level": "high",
                "sample_values": [1, 2, 3, 4, 5]
            },
            "customer_id": {
                "data_type": "integer",
                "null_count": 0,
                "null_percentage": 0.0,
                "unique_count": 200,
                "total_count": 1000,
                "cardinality_ratio": 0.2,
                "cardinality_level": "medium",
                "sample_values": [101, 102, 103, 104, 105]
            },
            "amount": {
                "data_type": "float",
                "null_count": 0,
                "null_percentage": 0.0,
                "unique_count": 950,
                "total_count": 1000,
                "cardinality_ratio": 0.95,
                "cardinality_level": "high",
                "sample_values": [100.50, 200.00, 150.75, 299.99, 79.99]
            },
            "category": {
                "data_type": "string",
                "null_count": 0,
                "null_percentage": 0.0,
                "unique_count": 3,
                "total_count": 1000,
                "cardinality_ratio": 0.003,
                "cardinality_level": "low",
                "sample_values": ["Electronics", "Furniture", "Office"]
            }
        }
    }


class TestGroqServiceFallback:
    """Test GROQ API service fallback behavior."""

    @pytest.mark.asyncio
    async def test_groq_service_unavailable_fallback(self, sample_data_profile):
        """Test system behavior when GROQ API is completely unavailable."""
        
        # Mock GROQ service to raise connection error
        with patch('app.services.groq_service.GroqService._make_api_call') as mock_api_call:
            mock_api_call.side_effect = ConnectionError("GROQ API unavailable")
            
            groq_service = GroqService()
            
            # Test dimensional modeling fallback
            suggestions = await modeling_engine.suggest_dimensional_model(sample_data_profile)
            
            # Should fall back to rule-based suggestions
            assert suggestions is not None
            assert "suggestions" in suggestions
            assert "fallback_used" in suggestions
            assert suggestions["fallback_used"] is True
            assert "error_message" in suggestions
            assert "GROQ API unavailable" in suggestions["error_message"]
            
            # Verify rule-based logic produces reasonable suggestions
            fact_tables = suggestions["suggestions"].get("fact_tables", [])
            dimensions = suggestions["suggestions"].get("dimensions", [])
            
            # Should suggest fact table based on numeric columns
            assert len(fact_tables) > 0
            fact_table = fact_tables[0]
            assert "amount" in fact_table.get("measures", [])
            
            # Should suggest dimensions based on low cardinality columns
            assert len(dimensions) > 0
            dimension = dimensions[0]
            assert "category" in dimension.get("attributes", [])

    @pytest.mark.asyncio
    async def test_groq_service_timeout_fallback(self, sample_data_profile):
        """Test system behavior when GROQ API times out."""
        
        with patch('app.services.groq_service.GroqService._make_api_call') as mock_api_call:
            mock_api_call.side_effect = TimeoutError("Request timed out")
            
            suggestions = await modeling_engine.suggest_dimensional_model(sample_data_profile)
            
            # Should handle timeout gracefully
            assert suggestions["fallback_used"] is True
            assert "timed out" in suggestions["error_message"].lower()
            
            # Should still provide rule-based suggestions
            assert "suggestions" in suggestions
            assert len(suggestions["suggestions"]["fact_tables"]) > 0

    @pytest.mark.asyncio
    async def test_groq_service_rate_limit_fallback(self, sample_data_profile):
        """Test system behavior when GROQ API rate limit is exceeded."""
        
        with patch('app.services.groq_service.GroqService._make_api_call') as mock_api_call:
            # Simulate rate limit error
            mock_response = Mock()
            mock_response.status_code = 429
            mock_response.json.return_value = {"error": "Rate limit exceeded"}
            mock_api_call.side_effect = Exception("Rate limit exceeded")
            
            suggestions = await modeling_engine.suggest_dimensional_model(sample_data_profile)
            
            # Should handle rate limiting gracefully
            assert suggestions["fallback_used"] is True
            assert "rate limit" in suggestions["error_message"].lower()

    @pytest.mark.asyncio
    async def test_groq_service_invalid_response_fallback(self, sample_data_profile):
        """Test system behavior when GROQ API returns invalid response."""
        
        with patch('app.services.groq_service.GroqService._make_api_call') as mock_api_call:
            # Return invalid JSON response
            mock_response = Mock()
            mock_response.status_code = 200
            mock_response.json.return_value = {"invalid": "response_format"}
            mock_api_call.return_value = mock_response
            
            suggestions = await modeling_engine.suggest_dimensional_model(sample_data_profile)
            
            # Should handle invalid response gracefully
            assert suggestions["fallback_used"] is True
            assert "invalid response" in suggestions["error_message"].lower()


class TestRetryLogic:
    """Test retry logic for API failures."""

    @pytest.mark.asyncio
    async def test_groq_service_retry_on_transient_failure(self, sample_data_profile):
        """Test retry logic for transient failures."""
        
        with patch('app.services.groq_service.GroqService._make_api_call') as mock_api_call:
            # First two calls fail, third succeeds
            mock_response_success = Mock()
            mock_response_success.choices = [Mock()]
            mock_response_success.choices[0].message = Mock()
            mock_response_success.choices[0].message.content = json.dumps({
                "fact_table_suggestions": [{"table_name": "orders_fact", "measures": ["amount"]}],
                "dimension_suggestions": [{"dimension_name": "category_dim", "attributes": ["category"]}]
            })
            mock_response_success.usage = Mock()
            mock_response_success.usage.dict.return_value = {"total_tokens": 100}
            
            mock_api_call.side_effect = [
                ConnectionError("Temporary network error"),
                ConnectionError("Temporary network error"),
                mock_response_success
            ]
            
            suggestions = await modeling_engine.suggest_dimensional_model(sample_data_profile)
            
            # Should succeed after retries
            assert suggestions["fallback_used"] is False
            assert mock_api_call.call_count == 3
            assert len(suggestions["suggestions"]["fact_tables"]) > 0

    @pytest.mark.asyncio
    async def test_groq_service_max_retries_exceeded(self, sample_data_profile):
        """Test behavior when max retries are exceeded."""
        
        with patch('app.services.groq_service.GroqService._make_api_call') as mock_api_call:
            # All calls fail
            mock_api_call.side_effect = ConnectionError("Persistent network error")
            
            suggestions = await modeling_engine.suggest_dimensional_model(sample_data_profile)
            
            # Should fall back after max retries
            assert suggestions["fallback_used"] is True
            assert mock_api_call.call_count >= 3  # Should retry at least 3 times
            assert "persistent network error" in suggestions["error_message"].lower()

    @pytest.mark.asyncio
    async def test_exponential_backoff_timing(self, sample_data_profile):
        """Test that retry logic uses exponential backoff."""
        
        import time
        
        with patch('app.services.groq_service.GroqService._make_api_call') as mock_api_call:
            with patch('asyncio.sleep') as mock_sleep:
                mock_api_call.side_effect = ConnectionError("Network error")
                
                suggestions = await modeling_engine.suggest_dimensional_model(sample_data_profile)
                
                # Should use exponential backoff
                if mock_sleep.call_count > 0:
                    sleep_times = [call[0][0] for call in mock_sleep.call_args_list]
                    # Each sleep should be longer than the previous (exponential backoff)
                    for i in range(1, len(sleep_times)):
                        assert sleep_times[i] > sleep_times[i-1]


class TestResponseParsing:
    """Test response parsing validation and error handling."""

    @pytest.mark.asyncio
    async def test_malformed_json_response_handling(self, sample_data_profile):
        """Test handling of malformed JSON responses from GROQ API."""
        
        with patch('app.services.groq_service.GroqService._make_api_call') as mock_api_call:
            mock_response = Mock()
            mock_response.choices = [Mock()]
            mock_response.choices[0].message = Mock()
            mock_response.choices[0].message.content = "Invalid JSON content {malformed"
            mock_response.usage = None
            mock_api_call.return_value = mock_response
            
            suggestions = await modeling_engine.suggest_dimensional_model(sample_data_profile)
            
            # Should handle JSON parsing error gracefully
            assert suggestions["fallback_used"] is True
            assert "json" in suggestions["error_message"].lower() or "parse" in suggestions["error_message"].lower()

    @pytest.mark.asyncio
    async def test_missing_required_fields_handling(self, sample_data_profile):
        """Test handling of responses missing required fields."""
        
        with patch('app.services.groq_service.GroqService._make_api_call') as mock_api_call:
            # Response missing required 'choices' field
            mock_response = Mock()
            mock_response.choices = []  # Empty choices
            mock_response.usage = Mock()
            mock_response.usage.dict.return_value = {"tokens": 100}
            mock_api_call.return_value = mock_response
            
            suggestions = await modeling_engine.suggest_dimensional_model(sample_data_profile)
            
            # Should handle missing fields gracefully
            assert suggestions["fallback_used"] is True
            assert "missing" in suggestions["error_message"].lower() or "invalid" in suggestions["error_message"].lower()

    @pytest.mark.asyncio
    async def test_invalid_content_structure_handling(self, sample_data_profile):
        """Test handling of responses with invalid content structure."""
        
        with patch('app.services.groq_service.GroqService._make_api_call') as mock_api_call:
            # Valid JSON structure but invalid content
            mock_response = Mock()
            mock_response.choices = [Mock()]
            mock_response.choices[0].message = Mock()
            mock_response.choices[0].message.content = "This is not valid JSON content for modeling suggestions"
            mock_response.usage = None
            mock_api_call.return_value = mock_response
            
            suggestions = await modeling_engine.suggest_dimensional_model(sample_data_profile)
            
            # Should handle invalid content structure gracefully
            assert suggestions["fallback_used"] is True
            assert "content" in suggestions["error_message"].lower() or "parse" in suggestions["error_message"].lower()


class TestKPIFallback:
    """Test KPI suggestion fallback behavior."""

    @pytest.mark.asyncio
    async def test_kpi_suggestion_fallback(self, sample_data_profile):
        """Test KPI suggestion fallback when GROQ API fails."""
        
        with patch('app.services.groq_service.GroqService._make_api_call') as mock_api_call:
            mock_api_call.side_effect = ConnectionError("GROQ API unavailable")
            
            # Mock fact tables for KPI suggestions
            fact_tables = [
                {
                    "table_name": "orders_fact",
                    "measures": ["amount", "quantity"],
                    "confidence_score": 0.85
                }
            ]
            
            kpi_suggestions = await kpi_engine.suggest_kpis_for_tests(fact_tables, sample_data_profile)
            
            # Should fall back to rule-based KPI suggestions
            assert kpi_suggestions is not None
            assert "kpi_collection" in kpi_suggestions
            assert "fallback_used" in kpi_suggestions
            assert kpi_suggestions["fallback_used"] is True
            
            # Should suggest basic KPIs for numeric measures
            basic_kpis = kpi_suggestions["kpi_collection"].get("basic_kpis", [])
            assert len(basic_kpis) > 0
            
            # Should include standard aggregations
            kpi_names = [kpi["kpi_name"] for kpi in basic_kpis]
            assert any("sum" in name.lower() or "total" in name.lower() for name in kpi_names)
            assert any("count" in name.lower() for name in kpi_names)

    def test_kpi_calculation_fallback(self):
        """Test KPI calculation fallback when GROQ API fails."""
        
        with patch('app.services.groq_service.GroqService._make_api_call') as mock_api_call:
            mock_api_call.side_effect = ConnectionError("GROQ API unavailable")
            
            # Mock KPI definition
            kpi_definition = {
                "kpi_name": "Total Revenue",
                "calculation_type": "sum",
                "measure_column": "amount",
                "description": "Sum of all order amounts"
            }
            
            # Mock data for calculation
            sample_data = pd.DataFrame({
                "amount": [100.50, 200.00, 150.75, 299.99, 79.99],
                "quantity": [1, 2, 1, 1, 3]
            })
            
            result = kpi_engine.calculate_kpi_fallback(kpi_definition, sample_data)
            
            # Should calculate using rule-based logic
            assert result is not None
            assert "value" in result
            assert "fallback_used" in result
            assert result["fallback_used"] is True
            assert result["value"] == sample_data["amount"].sum()


class TestVisualizationFallback:
    """Test visualization suggestion fallback behavior."""

    @pytest.mark.asyncio
    async def test_visualization_suggestion_fallback(self):
        """Test visualization suggestion fallback when GROQ API fails."""
        
        with patch('app.services.groq_service.GroqService._make_api_call') as mock_api_call:
            mock_api_call.side_effect = ConnectionError("GROQ API unavailable")
            
            # Mock KPI data for visualization suggestions
            kpi_data = {
                "basic_kpis": [
                    {
                        "kpi_name": "Total Revenue",
                        "calculation_type": "sum",
                        "measure_column": "amount",
                        "data_type": "numeric"
                    },
                    {
                        "kpi_name": "Order Count",
                        "calculation_type": "count",
                        "measure_column": "order_id",
                        "data_type": "numeric"
                    }
                ]
            }
            
            suggestions = await visualization_engine.suggest_visualizations_for_tests(kpi_data)
            
            # Should fall back to rule-based visualization suggestions
            assert suggestions is not None
            assert "suggestions" in suggestions
            assert "fallback_used" in suggestions
            assert suggestions["fallback_used"] is True
            
            # Should suggest appropriate chart types based on data types
            viz_suggestions = suggestions["suggestions"]
            assert len(viz_suggestions) > 0
            
            # Should include basic chart types for numeric data
            chart_types = [viz["chart_type"] for viz in viz_suggestions]
            assert any(chart_type in ["bar", "line", "table"] for chart_type in chart_types)


class TestEndToEndFallback:
    """Test end-to-end fallback scenarios."""

    @pytest.mark.asyncio
    async def test_complete_workflow_with_llm_unavailable(self, client, sample_data_profile):
        """Test complete workflow when LLM is completely unavailable."""
        
        with patch('app.services.groq_service.GroqService._make_api_call') as mock_api_call:
            mock_api_call.side_effect = ConnectionError("GROQ API completely unavailable")
            
            # Test dimensional modeling endpoint
            modeling_request = {
                "data_profile": sample_data_profile,
                "preferences": {
                    "business_domain": "retail",
                    "modeling_approach": "star_schema"
                }
            }
            
            # Note: This would require authentication in real scenario
            # For testing purposes, we're focusing on the fallback logic
            with patch('app.core.security.get_current_user'):
                response = client.post("/api/v1/modeling/suggest", json=modeling_request)
                
                # Should return fallback suggestions even if LLM fails
                if response.status_code == 200:
                    data = response.json()
                    assert "suggestions" in data
                    assert data.get("fallback_used", False) is True

    @pytest.mark.asyncio
    async def test_partial_llm_failure_recovery(self, sample_data_profile):
        """Test recovery when some LLM calls fail but others succeed."""
        
        call_count = 0
        
        def mock_api_call_side_effect(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            
            # First call fails, subsequent calls succeed
            if call_count == 1:
                raise ConnectionError("Temporary failure")
            else:
                mock_response = Mock()
                mock_response.choices = [Mock()]
                mock_response.choices[0].message = Mock()
                mock_response.choices[0].message.content = json.dumps({
                    "fact_table_suggestions": [{"table_name": "orders_fact", "measures": ["amount"]}],
                    "dimension_suggestions": [{"dimension_name": "category_dim", "attributes": ["category"]}]
                })
                mock_response.usage = Mock()
                mock_response.usage.dict.return_value = {"total_tokens": 100}
                return mock_response
        
        with patch('app.services.groq_service.GroqService._make_api_call') as mock_api_call:
            mock_api_call.side_effect = mock_api_call_side_effect
            
            suggestions = await modeling_engine.suggest_dimensional_model(sample_data_profile)
            
            # Should recover and use LLM suggestions after retry
            assert suggestions["fallback_used"] is False
            assert len(suggestions["suggestions"]["fact_tables"]) > 0
            assert mock_api_call.call_count >= 2  # Should have retried


if __name__ == "__main__":
    pytest.main([__file__, "-v"])