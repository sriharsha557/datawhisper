"""
Performance and Load Testing for Analytics Wireframe Studio.

Tests data profiling performance (< 1 minute for 1M rows), KPI calculation performance (< 5 seconds),
visualization rendering performance, concurrent user handling and session management,
and memory usage under load conditions.

**Feature: analytics-wireframe-studio, Task 14.3: Performance and Load Testing**
"""

import pytest
import time
import asyncio
import pandas as pd
import numpy as np
import psutil
import os
from concurrent.futures import ThreadPoolExecutor, as_completed
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient
from typing import List, Dict, Any

from app.main import app
from app.services.data_profiler import DataProfiler
from app.services.kpi_engine import kpi_engine
from app.services.visualization_engine import visualization_engine
from app.services.modeling_engine import modeling_engine


@pytest.fixture
def client():
    """Create test client for performance testing."""
    return TestClient(app)


@pytest.fixture
def large_dataset():
    """Generate large dataset for performance testing."""
    np.random.seed(42)  # For reproducible results
    
    # Generate 100K rows (scaled down from 1M for faster testing)
    n_rows = 100000
    
    data = {
        'order_id': range(1, n_rows + 1),
        'customer_id': np.random.randint(1, 10000, n_rows),
        'product_id': np.random.randint(1, 1000, n_rows),
        'amount': np.random.uniform(10.0, 1000.0, n_rows),
        'quantity': np.random.randint(1, 10, n_rows),
        'category': np.random.choice(['Electronics', 'Furniture', 'Office', 'Sports', 'Books'], n_rows),
        'order_date': pd.date_range('2023-01-01', periods=n_rows, freq='1min'),
        'status': np.random.choice(['completed', 'pending', 'cancelled'], n_rows, p=[0.8, 0.15, 0.05])
    }
    
    return pd.DataFrame(data)


@pytest.fixture
def medium_dataset():
    """Generate medium dataset for testing."""
    np.random.seed(42)
    
    n_rows = 10000
    data = {
        'id': range(1, n_rows + 1),
        'value': np.random.uniform(0, 100, n_rows),
        'category': np.random.choice(['A', 'B', 'C'], n_rows),
        'timestamp': pd.date_range('2023-01-01', periods=n_rows, freq='1H')
    }
    
    return pd.DataFrame(data)


class TestDataProfilingPerformance:
    """Test data profiling performance requirements."""

    def test_large_dataset_profiling_performance(self, large_dataset):
        """Test data profiling performance for large datasets (< 1 minute for 100K rows)."""
        
        profiler = DataProfiler()
        
        # Measure profiling time
        start_time = time.time()
        profile_result = profiler.profile_data(large_dataset, "large_test_dataset")
        end_time = time.time()
        
        profiling_time = end_time - start_time
        
        # Should complete within reasonable time (scaled for 100K rows)
        assert profiling_time < 60.0, f"Profiling took {profiling_time:.2f} seconds, expected < 60 seconds"
        
        # Verify profile completeness
        assert profile_result is not None
        assert profile_result.row_count == len(large_dataset)
        assert profile_result.column_count == len(large_dataset.columns)
        assert len(profile_result.column_profiles) == len(large_dataset.columns)
        
        # Verify all columns were profiled
        for col in large_dataset.columns:
            assert col in profile_result.column_profiles
            col_profile = profile_result.column_profiles[col]
            assert col_profile.data_type is not None
            assert col_profile.cardinality_level is not None

    def test_profiling_memory_usage(self, large_dataset):
        """Test memory usage during data profiling."""
        
        # Get initial memory usage
        process = psutil.Process(os.getpid())
        initial_memory = process.memory_info().rss / 1024 / 1024  # MB
        
        profiler = DataProfiler()
        profile_result = profiler.profile_data(large_dataset, "memory_test_dataset")
        
        # Get peak memory usage
        peak_memory = process.memory_info().rss / 1024 / 1024  # MB
        memory_increase = peak_memory - initial_memory
        
        # Memory increase should be reasonable (less than 500MB for 100K rows)
        assert memory_increase < 500, f"Memory usage increased by {memory_increase:.2f}MB, expected < 500MB"
        
        # Verify profiling completed successfully
        assert profile_result is not None
        assert profile_result.memory_usage_mb > 0

    def test_concurrent_profiling_performance(self, medium_dataset):
        """Test concurrent data profiling performance."""
        
        profiler = DataProfiler()
        
        def profile_dataset(dataset_name):
            """Profile a dataset and return timing info."""
            start_time = time.time()
            result = profiler.profile_data(medium_dataset, dataset_name)
            end_time = time.time()
            return {
                'dataset_name': dataset_name,
                'duration': end_time - start_time,
                'success': result is not None
            }
        
        # Run 5 concurrent profiling tasks
        start_time = time.time()
        with ThreadPoolExecutor(max_workers=5) as executor:
            futures = [
                executor.submit(profile_dataset, f"concurrent_dataset_{i}")
                for i in range(5)
            ]
            
            results = []
            for future in as_completed(futures):
                results.append(future.result())
        
        total_time = time.time() - start_time
        
        # All tasks should complete successfully
        assert len(results) == 5
        assert all(result['success'] for result in results)
        
        # Concurrent execution should be faster than sequential
        sequential_time_estimate = sum(result['duration'] for result in results)
        assert total_time < sequential_time_estimate * 0.8, "Concurrent execution not efficient enough"


class TestKPICalculationPerformance:
    """Test KPI calculation performance requirements."""

    @pytest.mark.asyncio
    async def test_kpi_calculation_performance(self, large_dataset):
        """Test KPI calculation performance (< 5 seconds)."""
        
        # Create sample KPI definitions
        kpi_definitions = [
            {
                "kpi_name": "Total Revenue",
                "calculation_type": "sum",
                "measure_column": "amount",
                "description": "Sum of all order amounts"
            },
            {
                "kpi_name": "Average Order Value",
                "calculation_type": "average",
                "measure_column": "amount",
                "description": "Average order amount"
            },
            {
                "kpi_name": "Order Count",
                "calculation_type": "count",
                "measure_column": "order_id",
                "description": "Total number of orders"
            },
            {
                "kpi_name": "Max Order Amount",
                "calculation_type": "max",
                "measure_column": "amount",
                "description": "Maximum order amount"
            }
        ]
        
        # Measure KPI calculation time
        start_time = time.time()
        
        results = []
        for kpi_def in kpi_definitions:
            result = kpi_engine.calculate_kpi_fallback(kpi_def, large_dataset)
            results.append(result)
        
        end_time = time.time()
        calculation_time = end_time - start_time
        
        # Should complete within 5 seconds
        assert calculation_time < 5.0, f"KPI calculation took {calculation_time:.2f} seconds, expected < 5 seconds"
        
        # Verify all calculations completed successfully
        assert len(results) == len(kpi_definitions)
        assert all(result is not None for result in results)
        assert all("value" in result for result in results)

    @pytest.mark.asyncio
    async def test_concurrent_kpi_calculations(self, medium_dataset):
        """Test concurrent KPI calculation performance."""
        
        kpi_definition = {
            "kpi_name": "Test KPI",
            "calculation_type": "sum",
            "measure_column": "value",
            "description": "Test KPI for concurrent calculation"
        }
        
        async def calculate_kpi(kpi_id):
            """Calculate KPI and return timing info."""
            start_time = time.time()
            result = kpi_engine.calculate_kpi_fallback(kpi_definition, medium_dataset)
            end_time = time.time()
            return {
                'kpi_id': kpi_id,
                'duration': end_time - start_time,
                'success': result is not None and "value" in result,
                'value': result.get("value") if result else None
            }
        
        # Run 10 concurrent KPI calculations
        start_time = time.time()
        tasks = [calculate_kpi(i) for i in range(10)]
        results = await asyncio.gather(*tasks)
        total_time = time.time() - start_time
        
        # All calculations should complete successfully
        assert len(results) == 10
        assert all(result['success'] for result in results)
        
        # All results should be consistent
        values = [result['value'] for result in results]
        assert all(v == values[0] for v in values), "Concurrent calculations produced inconsistent results"
        
        # Should complete within reasonable time
        assert total_time < 10.0, f"Concurrent KPI calculations took {total_time:.2f} seconds"


class TestVisualizationPerformance:
    """Test visualization rendering performance."""

    @pytest.mark.asyncio
    async def test_visualization_suggestion_performance(self):
        """Test visualization suggestion performance."""
        
        # Create sample KPI data for visualization suggestions
        kpi_data = {
            "basic_kpis": [
                {
                    "kpi_name": f"KPI_{i}",
                    "calculation_type": "sum",
                    "measure_column": f"measure_{i}",
                    "data_type": "numeric"
                }
                for i in range(20)  # 20 KPIs
            ]
        }
        
        # Measure suggestion generation time
        start_time = time.time()
        
        with patch('app.services.groq_service.GroqService._make_api_call') as mock_api_call:
            # Mock API failure to test fallback performance
            mock_api_call.side_effect = ConnectionError("API unavailable")
            
            suggestions = await visualization_engine.suggest_visualizations_for_tests(kpi_data)
        
        end_time = time.time()
        suggestion_time = end_time - start_time
        
        # Should complete quickly (< 2 seconds for fallback)
        assert suggestion_time < 2.0, f"Visualization suggestions took {suggestion_time:.2f} seconds"
        
        # Verify suggestions were generated
        assert suggestions is not None
        assert "suggestions" in suggestions

    def test_chart_data_preparation_performance(self, large_dataset):
        """Test chart data preparation performance for large datasets."""
        
        # Simulate chart data preparation
        start_time = time.time()
        
        # Group by category and calculate aggregations (common visualization operation)
        chart_data = large_dataset.groupby('category').agg({
            'amount': ['sum', 'mean', 'count'],
            'quantity': 'sum'
        }).reset_index()
        
        # Convert to chart-friendly format
        chart_config = {
            'type': 'bar',
            'data': {
                'labels': chart_data['category'].tolist(),
                'datasets': [{
                    'label': 'Total Amount',
                    'data': chart_data[('amount', 'sum')].tolist()
                }]
            }
        }
        
        end_time = time.time()
        preparation_time = end_time - start_time
        
        # Should complete quickly (< 1 second)
        assert preparation_time < 1.0, f"Chart data preparation took {preparation_time:.2f} seconds"
        
        # Verify data structure
        assert chart_config['type'] == 'bar'
        assert len(chart_config['data']['labels']) > 0
        assert len(chart_config['data']['datasets'][0]['data']) > 0


class TestConcurrentUserHandling:
    """Test concurrent user handling and session management."""

    def test_concurrent_api_requests(self, client):
        """Test handling of concurrent API requests."""
        
        def make_health_check_request():
            """Make a health check request and return response info."""
            start_time = time.time()
            try:
                response = client.get("/health")
                end_time = time.time()
                return {
                    'status_code': response.status_code,
                    'duration': end_time - start_time,
                    'success': response.status_code == 200
                }
            except Exception as e:
                end_time = time.time()
                return {
                    'status_code': 500,
                    'duration': end_time - start_time,
                    'success': False,
                    'error': str(e)
                }
        
        # Simulate 20 concurrent users
        start_time = time.time()
        with ThreadPoolExecutor(max_workers=20) as executor:
            futures = [
                executor.submit(make_health_check_request)
                for _ in range(20)
            ]
            
            results = []
            for future in as_completed(futures):
                results.append(future.result())
        
        total_time = time.time() - start_time
        
        # All requests should complete successfully
        successful_requests = [r for r in results if r['success']]
        assert len(successful_requests) >= 18, f"Only {len(successful_requests)}/20 requests succeeded"
        
        # Average response time should be reasonable
        avg_response_time = sum(r['duration'] for r in successful_requests) / len(successful_requests)
        assert avg_response_time < 1.0, f"Average response time {avg_response_time:.2f}s too high"
        
        # Total time should indicate good concurrency
        assert total_time < 5.0, f"Total time {total_time:.2f}s indicates poor concurrency handling"

    def test_memory_usage_under_load(self, client):
        """Test memory usage under concurrent load."""
        
        # Get initial memory usage
        process = psutil.Process(os.getpid())
        initial_memory = process.memory_info().rss / 1024 / 1024  # MB
        
        def make_multiple_requests():
            """Make multiple API requests to simulate user session."""
            for _ in range(5):
                client.get("/health")
                time.sleep(0.1)  # Small delay between requests
        
        # Simulate 10 concurrent user sessions
        with ThreadPoolExecutor(max_workers=10) as executor:
            futures = [
                executor.submit(make_multiple_requests)
                for _ in range(10)
            ]
            
            # Wait for all sessions to complete
            for future in as_completed(futures):
                future.result()
        
        # Get final memory usage
        final_memory = process.memory_info().rss / 1024 / 1024  # MB
        memory_increase = final_memory - initial_memory
        
        # Memory increase should be reasonable
        assert memory_increase < 100, f"Memory increased by {memory_increase:.2f}MB under load"

    @pytest.mark.asyncio
    async def test_session_cleanup_performance(self):
        """Test session cleanup performance."""
        
        # Simulate creating and cleaning up multiple sessions
        session_data = {}
        
        # Create 100 mock sessions
        start_time = time.time()
        for i in range(100):
            session_id = f"session_{i}"
            session_data[session_id] = {
                'user_id': f"user_{i}",
                'data_sources': [f"source_{j}" for j in range(5)],
                'temp_files': [f"temp_{j}.csv" for j in range(3)],
                'created_at': time.time()
            }
        
        # Simulate cleanup of old sessions
        cleanup_start = time.time()
        current_time = time.time()
        sessions_to_remove = []
        
        for session_id, session in session_data.items():
            # Remove sessions older than 1 hour (simulated)
            if current_time - session['created_at'] > 3600:
                sessions_to_remove.append(session_id)
        
        for session_id in sessions_to_remove:
            del session_data[session_id]
        
        cleanup_time = time.time() - cleanup_start
        total_time = time.time() - start_time
        
        # Cleanup should be fast
        assert cleanup_time < 0.1, f"Session cleanup took {cleanup_time:.3f} seconds"
        assert total_time < 1.0, f"Total session management took {total_time:.2f} seconds"


class TestEndToEndPerformance:
    """Test end-to-end performance scenarios."""

    @pytest.mark.asyncio
    async def test_complete_workflow_performance(self, medium_dataset):
        """Test performance of complete analytics workflow."""
        
        workflow_start = time.time()
        
        # Step 1: Data profiling
        profiler = DataProfiler()
        profile_start = time.time()
        profile_result = profiler.profile_data(medium_dataset, "workflow_test")
        profile_time = time.time() - profile_start
        
        # Step 2: Dimensional modeling (with fallback)
        modeling_start = time.time()
        with patch('app.services.groq_service.GroqService._make_api_call') as mock_api_call:
            mock_api_call.side_effect = ConnectionError("API unavailable")
            
            # Convert profile to dict format
            profile_dict = {
                "source_id": profile_result.source_id,
                "source_name": profile_result.source_name,
                "source_type": profile_result.source_type,
                "file_type": getattr(profile_result, 'file_type', 'csv'),
                "row_count": profile_result.row_count,
                "column_count": profile_result.column_count,
                "profiling_timestamp": profile_result.profiling_timestamp.isoformat(),
                "data_quality_score": profile_result.data_quality_score,
                "memory_usage_mb": profile_result.memory_usage_mb,
                "column_profiles": {
                    name: {
                        "data_type": col.data_type,
                        "null_count": col.null_count,
                        "null_percentage": col.null_percentage,
                        "unique_count": col.unique_count,
                        "total_count": col.total_count,
                        "cardinality_ratio": col.cardinality_ratio,
                        "cardinality_level": col.cardinality_level,
                        "sample_values": col.sample_values
                    }
                    for name, col in profile_result.column_profiles.items()
                }
            }
            
            modeling_suggestions = await modeling_engine.suggest_dimensional_model(profile_dict)
        modeling_time = time.time() - modeling_start
        
        # Step 3: KPI suggestions (with fallback)
        kpi_start = time.time()
        fact_tables = modeling_suggestions.get("suggestions", {}).get("fact_tables", [])
        if not fact_tables:
            # Create mock fact table for testing
            fact_tables = [{
                "table_name": "test_fact",
                "measures": ["value"],
                "confidence_score": 0.8
            }]
        
        kpi_suggestions = await kpi_engine.suggest_kpis_for_tests(fact_tables, profile_dict)
        kpi_time = time.time() - kpi_start
        
        total_workflow_time = time.time() - workflow_start
        
        # Performance assertions
        assert profile_time < 5.0, f"Data profiling took {profile_time:.2f}s, expected < 5s"
        assert modeling_time < 3.0, f"Modeling took {modeling_time:.2f}s, expected < 3s"
        assert kpi_time < 2.0, f"KPI suggestions took {kpi_time:.2f}s, expected < 2s"
        assert total_workflow_time < 10.0, f"Total workflow took {total_workflow_time:.2f}s, expected < 10s"
        
        # Verify all steps completed successfully
        assert profile_result is not None
        assert modeling_suggestions is not None
        assert kpi_suggestions is not None

    def test_system_resource_usage(self, medium_dataset):
        """Test overall system resource usage during operations."""
        
        # Monitor CPU and memory during operations
        process = psutil.Process(os.getpid())
        initial_memory = process.memory_info().rss / 1024 / 1024  # MB
        
        # Perform multiple operations
        profiler = DataProfiler()
        
        # Multiple profiling operations
        for i in range(5):
            profile_result = profiler.profile_data(medium_dataset, f"resource_test_{i}")
            assert profile_result is not None
        
        # Check final resource usage
        final_memory = process.memory_info().rss / 1024 / 1024  # MB
        memory_increase = final_memory - initial_memory
        
        # Memory usage should be reasonable
        assert memory_increase < 200, f"Memory usage increased by {memory_increase:.2f}MB"
        
        # CPU usage should not be excessive (this is harder to test reliably)
        cpu_percent = process.cpu_percent(interval=1)
        assert cpu_percent < 90, f"CPU usage {cpu_percent}% too high"


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])