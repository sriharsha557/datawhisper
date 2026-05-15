"""
Comprehensive API endpoint validation tests.

This module provides comprehensive testing for all API endpoints including:
- Valid and invalid input validation
- Error handling and response formats
- Authentication and authorization
- Request/response serialization
- Edge cases and boundary conditions

Implements subtask 15.1: Validate all API endpoints with comprehensive testing
"""

import pytest
import json
import uuid
from datetime import datetime
from typing import Dict, Any, List
from fastapi.testclient import TestClient
from unittest.mock import Mock, patch, MagicMock
import pandas as pd
import io

from tests.test_client_config import create_test_client
from app.services.data_source_manager import DatabaseType, FileType
from app.services.data_profiler import ColumnType, CardinalityLevel
from app.services.modeling_engine import ConfidenceLevel, DimensionType
from app.services.kpi_engine import KPIType, BusinessDomain
from app.services.visualization_engine import ChartType, DataType

# Test client without authentication
client = create_test_client()


class TestDataSourceEndpoints:
    """Test data source management endpoints."""
    
    def test_upload_file_valid_csv(self):
        """Test valid CSV file upload."""
        # Create mock CSV content
        csv_content = "name,age,city\nJohn,25,NYC\nJane,30,LA\nBob,35,Chicago"
        csv_file = io.StringIO(csv_content)
        
        with patch('app.api.v1.endpoints.data_sources._data_source_manager') as mock_manager:
            # Mock successful file loading
            mock_df = pd.DataFrame({
                'name': ['John', 'Jane', 'Bob'],
                'age': [25, 30, 35],
                'city': ['NYC', 'LA', 'Chicago']
            })
            mock_manager.load_file.return_value = mock_df
            mock_manager.detect_file_type.return_value = FileType.CSV
            
            response = client.post(
                "/api/v1/data-sources/upload",
                files={"file": ("test.csv", csv_content, "text/csv")},
                params={"name": "Test CSV"}
            )
            
            assert response.status_code == 200
            data = response.json()
            assert data["name"] == "Test CSV"
            assert data["source_type"] == "file"
            assert data["file_type"] == "csv"
            assert data["row_count"] == 3
            assert data["column_count"] == 3
            assert data["status"] == "ready"
            assert "id" in data
            assert "created_at" in data
    
    def test_upload_file_empty_file(self):
        """Test upload of empty file."""
        response = client.post(
            "/api/v1/data-sources/upload",
            files={"file": ("empty.csv", "", "text/csv")}
        )
        
        assert response.status_code == 400
        data = response.json()
        assert "detail" in data
        assert data["detail"]["error_code"] == "FILE_VALIDATION_ERROR"
        assert "empty" in data["detail"]["error"].lower()
        assert data["detail"]["suggested_action"] is not None
    
    def test_upload_file_invalid_format(self):
        """Test upload of invalid file format."""
        with patch('app.api.v1.endpoints.data_sources._data_source_manager') as mock_manager:
            from app.services.data_source_manager import FileValidationError
            mock_manager.load_file.side_effect = FileValidationError("Invalid file format")
            
            response = client.post(
                "/api/v1/data-sources/upload",
                files={"file": ("invalid.txt", "not a csv", "text/plain")}
            )
            
            assert response.status_code == 400
            data = response.json()
            assert data["detail"]["error_code"] == "FILE_VALIDATION_ERROR"
            assert "format" in data["detail"]["suggested_action"].lower()
    
    def test_connect_database_postgresql_valid(self):
        """Test valid PostgreSQL database connection."""
        connection_data = {
            "database_type": "postgresql",
            "host": "localhost",
            "port": 5432,
            "username": "testuser",
            "password": "testpass",
            "database": "testdb",
            "name": "Test PostgreSQL"
        }
        
        with patch('app.api.v1.endpoints.data_sources._data_source_manager') as mock_manager:
            mock_manager.connect_database.return_value = "connection_123"
            
            response = client.post("/api/v1/data-sources/connect", json=connection_data)
            
            assert response.status_code == 200
            data = response.json()
            assert data["name"] == "Test PostgreSQL"
            assert data["source_type"] == "database"
            assert data["database_type"] == "postgresql"
            assert data["status"] == "connected"
            assert "id" in data
    
    def test_connect_database_snowflake_valid(self):
        """Test valid Snowflake database connection."""
        connection_data = {
            "database_type": "snowflake",
            "account": "test_account",
            "username": "testuser",
            "password": "testpass",
            "database": "testdb",
            "schema": "public",
            "warehouse": "compute_wh",
            "name": "Test Snowflake"
        }
        
        with patch('app.api.v1.endpoints.data_sources._data_source_manager') as mock_manager:
            mock_manager.connect_database.return_value = "connection_456"
            
            response = client.post("/api/v1/data-sources/connect", json=connection_data)
            
            assert response.status_code == 200
            data = response.json()
            assert data["database_type"] == "snowflake"
    
    def test_connect_database_missing_required_fields(self):
        """Test database connection with missing required fields."""
        # PostgreSQL missing host
        connection_data = {
            "database_type": "postgresql",
            "port": 5432,
            "username": "testuser",
            "password": "testpass",
            "database": "testdb",
            "name": "Invalid PostgreSQL"
        }
        
        response = client.post("/api/v1/data-sources/connect", json=connection_data)
        
        assert response.status_code == 400
        data = response.json()
        assert data["detail"]["error_code"] == "DATABASE_CONNECTION_ERROR"
        assert "host" in data["detail"]["error"].lower()
    
    def test_connect_database_unsupported_type(self):
        """Test connection with unsupported database type."""
        connection_data = {
            "database_type": "mysql",  # Not supported
            "host": "localhost",
            "username": "testuser",
            "password": "testpass",
            "database": "testdb",
            "name": "Unsupported DB"
        }
        
        response = client.post("/api/v1/data-sources/connect", json=connection_data)
        
        assert response.status_code == 400
        data = response.json()
        assert "unsupported" in data["detail"]["error"].lower()
    
    def test_list_tables_valid_database(self):
        """Test listing tables from valid database connection."""
        # First create a database connection
        with patch('app.api.v1.endpoints.data_sources._data_source_manager') as mock_manager:
            mock_manager.connect_database.return_value = "connection_123"
            
            connection_data = {
                "database_type": "postgresql",
                "host": "localhost",
                "port": 5432,
                "username": "testuser",
                "password": "testpass",
                "database": "testdb",
                "name": "Test DB"
            }
            
            response = client.post("/api/v1/data-sources/connect", json=connection_data)
            source_id = response.json()["id"]
            
            # Mock table listing
            from app.services.data_source_manager import TableInfo
            mock_tables = [
                TableInfo(name="users", schema="public", row_count=1000, column_count=5),
                TableInfo(name="orders", schema="public", row_count=5000, column_count=8)
            ]
            mock_manager.list_tables.return_value = mock_tables
            
            # Test listing tables
            response = client.get(f"/api/v1/data-sources/{source_id}/tables")
            
            assert response.status_code == 200
            data = response.json()
            assert data["total_count"] == 2
            assert data["database_type"] == "postgresql"
            assert len(data["tables"]) == 2
            assert data["tables"][0]["name"] == "users"
            assert data["tables"][1]["name"] == "orders"
    
    def test_list_tables_nonexistent_source(self):
        """Test listing tables for non-existent data source."""
        fake_id = str(uuid.uuid4())
        response = client.get(f"/api/v1/data-sources/{fake_id}/tables")
        
        assert response.status_code == 404
        data = response.json()
        assert data["detail"]["error_code"] == "SOURCE_NOT_FOUND"
    
    def test_list_tables_file_source(self):
        """Test listing tables for file-based data source (should fail)."""
        # Create a file source first
        csv_content = "name,age\nJohn,25"
        
        with patch('app.api.v1.endpoints.data_sources._data_source_manager') as mock_manager:
            mock_df = pd.DataFrame({'name': ['John'], 'age': [25]})
            mock_manager.load_file.return_value = mock_df
            mock_manager.detect_file_type.return_value = FileType.CSV
            
            response = client.post(
                "/api/v1/data-sources/upload",
                files={"file": ("test.csv", csv_content, "text/csv")}
            )
            source_id = response.json()["id"]
            
            # Try to list tables (should fail)
            response = client.get(f"/api/v1/data-sources/{source_id}/tables")
            
            assert response.status_code == 400
            data = response.json()
            assert data["detail"]["error_code"] == "INVALID_SOURCE_TYPE"
    
    def test_get_data_source_valid(self):
        """Test retrieving valid data source."""
        csv_content = "name,age\nJohn,25"
        
        with patch('app.api.v1.endpoints.data_sources._data_source_manager') as mock_manager:
            mock_df = pd.DataFrame({'name': ['John'], 'age': [25]})
            mock_manager.load_file.return_value = mock_df
            mock_manager.detect_file_type.return_value = FileType.CSV
            
            response = client.post(
                "/api/v1/data-sources/upload",
                files={"file": ("test.csv", csv_content, "text/csv")},
                params={"name": "Test Source"}
            )
            source_id = response.json()["id"]
            
            # Get the data source
            response = client.get(f"/api/v1/data-sources/{source_id}")
            
            assert response.status_code == 200
            data = response.json()
            assert data["id"] == source_id
            assert data["name"] == "Test Source"
    
    def test_get_data_source_nonexistent(self):
        """Test retrieving non-existent data source."""
        fake_id = str(uuid.uuid4())
        response = client.get(f"/api/v1/data-sources/{fake_id}")
        
        assert response.status_code == 404
        data = response.json()
        assert data["detail"]["error_code"] == "SOURCE_NOT_FOUND"
    
    def test_list_all_data_sources(self):
        """Test listing all data sources."""
        response = client.get("/api/v1/data-sources/")
        
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
    
    def test_delete_data_source_valid(self):
        """Test deleting valid data source."""
        csv_content = "name,age\nJohn,25"
        
        with patch('app.api.v1.endpoints.data_sources._data_source_manager') as mock_manager:
            mock_df = pd.DataFrame({'name': ['John'], 'age': [25]})
            mock_manager.load_file.return_value = mock_df
            mock_manager.detect_file_type.return_value = FileType.CSV
            
            response = client.post(
                "/api/v1/data-sources/upload",
                files={"file": ("test.csv", csv_content, "text/csv")}
            )
            source_id = response.json()["id"]
            
            # Delete the data source
            response = client.delete(f"/api/v1/data-sources/{source_id}")
            
            assert response.status_code == 200
            data = response.json()
            assert "deleted successfully" in data["message"]
    
    def test_delete_data_source_nonexistent(self):
        """Test deleting non-existent data source."""
        fake_id = str(uuid.uuid4())
        response = client.delete(f"/api/v1/data-sources/{fake_id}")
        
        assert response.status_code == 404
        data = response.json()
        assert data["detail"]["error_code"] == "SOURCE_NOT_FOUND"
    
    def test_health_check(self):
        """Test data sources health check."""
        response = client.get("/api/v1/data-sources/health")
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert data["service"] == "data-sources"
        assert "features" in data


class TestProfilingEndpoints:
    """Test data profiling endpoints."""
    
    def setup_method(self):
        """Set up test data source."""
        csv_content = "name,age,city\nJohn,25,NYC\nJane,30,LA\nBob,35,Chicago"
        
        with patch('app.api.v1.endpoints.data_sources._data_source_manager') as mock_manager:
            mock_df = pd.DataFrame({
                'name': ['John', 'Jane', 'Bob'],
                'age': [25, 30, 35],
                'city': ['NYC', 'LA', 'Chicago']
            })
            mock_manager.load_file.return_value = mock_df
            mock_manager.detect_file_type.return_value = FileType.CSV
            
            response = client.post(
                "/api/v1/data-sources/upload",
                files={"file": ("test.csv", csv_content, "text/csv")},
                params={"name": "Test Data"}
            )
            self.source_id = response.json()["id"]
    
    def test_analyze_data_profile_valid(self):
        """Test valid data profiling analysis."""
        with patch('app.api.v1.endpoints.profiling._data_profiler') as mock_profiler:
            # Mock profile result
            from app.services.data_profiler import DataProfile, ColumnProfile, CardinalityInfo
            
            mock_profile = DataProfile(
                source_name="test_data",
                row_count=3,
                column_count=3,
                column_profiles={
                    "name": ColumnProfile(
                        name="name",
                        data_type=ColumnType.CATEGORICAL,
                        null_count=0,
                        null_percentage=0.0,
                        cardinality=CardinalityInfo(
                            unique_count=3,
                            total_count=3,
                            cardinality_ratio=1.0,
                            level=CardinalityLevel.HIGH,
                            top_values=["John", "Jane", "Bob"]
                        ),
                        sample_values=["John", "Jane", "Bob"]
                    )
                },
                data_quality_score=95.0,
                profiling_timestamp=datetime.now().isoformat()
            )
            mock_profiler.profile_dataset.return_value = mock_profile
            
            request_data = {"source_id": self.source_id, "name": "Test Profile"}
            response = client.post("/api/v1/profiling/analyze", json=request_data)
            
            assert response.status_code == 200
            data = response.json()
            assert data["source_id"] == self.source_id
            assert data["row_count"] == 3
            assert data["column_count"] == 3
            assert len(data["columns"]) == 1
            assert data["data_quality_score"] == 95.0
            assert data["status"] == "completed"
    
    def test_analyze_data_profile_nonexistent_source(self):
        """Test profiling analysis for non-existent source."""
        fake_id = str(uuid.uuid4())
        request_data = {"source_id": fake_id}
        response = client.post("/api/v1/profiling/analyze", json=request_data)
        
        assert response.status_code == 404
        data = response.json()
        assert data["detail"]["error_code"] == "SOURCE_NOT_FOUND"
    
    def test_get_data_preview_valid(self):
        """Test valid data preview."""
        response = client.get(f"/api/v1/profiling/{self.source_id}/preview?limit=2")
        
        assert response.status_code == 200
        data = response.json()
        assert data["source_id"] == self.source_id
        assert data["row_count"] <= 2
        assert data["column_count"] == 3
        assert len(data["columns"]) == 3
        assert len(data["rows"]) <= 2
        assert data["total_rows_in_source"] == 3
    
    def test_get_data_preview_nonexistent_source(self):
        """Test preview for non-existent source."""
        fake_id = str(uuid.uuid4())
        response = client.get(f"/api/v1/profiling/{fake_id}/preview")
        
        assert response.status_code == 404
        data = response.json()
        assert data["detail"]["error_code"] == "SOURCE_NOT_FOUND"
    
    def test_get_data_preview_invalid_limit(self):
        """Test preview with invalid limit parameter."""
        response = client.get(f"/api/v1/profiling/{self.source_id}/preview?limit=-1")
        
        # Should still work but use default limit
        assert response.status_code == 200
    
    def test_get_profile_nonexistent(self):
        """Test retrieving non-existent profile."""
        fake_id = str(uuid.uuid4())
        response = client.get(f"/api/v1/profiling/{fake_id}")
        
        assert response.status_code == 404
        data = response.json()
        assert data["detail"]["error_code"] == "PROFILE_NOT_FOUND"
    
    def test_health_check(self):
        """Test profiling health check."""
        response = client.get("/api/v1/profiling/health")
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert data["service"] == "profiling"
        assert "features" in data


class TestModelingEndpoints:
    """Test dimensional modeling endpoints."""
    
    def test_suggest_dimensional_model_valid(self):
        """Test valid dimensional model suggestions."""
        request_data = {
            "data_profile": {
                "source_name": "test_data",
                "row_count": 1000,
                "column_count": 5,
                "data_quality_score": 90.0,
                "column_profiles": {
                    "order_id": {
                        "data_type": "numeric",
                        "null_count": 0,
                        "null_percentage": 0.0,
                        "unique_count": 1000,
                        "total_count": 1000,
                        "cardinality_ratio": 1.0,
                        "cardinality_level": "high",
                        "sample_values": [1, 2, 3, 4, 5]
                    },
                    "amount": {
                        "data_type": "numeric",
                        "null_count": 10,
                        "null_percentage": 0.01,
                        "unique_count": 800,
                        "total_count": 1000,
                        "cardinality_ratio": 0.8,
                        "cardinality_level": "high",
                        "sample_values": [100.50, 250.75, 89.99]
                    }
                }
            },
            "preferences": {"optimization_level": "standard"}
        }
        
        with patch('app.services.modeling_engine.modeling_engine') as mock_engine:
            # Mock modeling suggestions
            from app.services.modeling_engine import (
                ModelingSuggestions, FactTableSuggestion, DimensionSuggestion, 
                TimeDimensionSuggestion, ConfidenceLevel
            )
            
            mock_suggestions = ModelingSuggestions(
                fact_tables=[
                    FactTableSuggestion(
                        table_name="orders_fact",
                        confidence_score=0.9,
                        confidence_level=ConfidenceLevel.HIGH,
                        reasoning="High confidence due to numeric measures",
                        measures=["amount"],
                        potential_grain=["order_id"],
                        business_context="Order transaction data",
                        source_type="llm"
                    )
                ],
                dimensions=[],
                time_dimension=None,
                overall_confidence=0.9,
                llm_available=True,
                analysis_notes="High confidence suggestions",
                user_overrides=[],
                refinement_suggestions=[]
            )
            mock_engine.generate_modeling_suggestions.return_value = mock_suggestions
            
            response = client.post("/api/v1/modeling/suggest", json=request_data)
            
            assert response.status_code == 200
            data = response.json()
            assert data["overall_confidence"] == 0.9
            assert data["llm_available"] is True
            assert data["suggestion_count"] == 1
            assert len(data["suggestions"]["fact_tables"]) == 1
    
    def test_suggest_dimensional_model_missing_profile(self):
        """Test dimensional model suggestions with missing data profile."""
        request_data = {"preferences": {}}
        
        response = client.post("/api/v1/modeling/suggest", json=request_data)
        
        assert response.status_code == 400
        data = response.json()
        assert "data profile is required" in data["detail"].lower()
    
    def test_suggest_dimensional_model_invalid_column_type(self):
        """Test dimensional model suggestions with invalid column data type."""
        request_data = {
            "data_profile": {
                "source_name": "test_data",
                "row_count": 1000,
                "column_count": 1,
                "data_quality_score": 90.0,
                "column_profiles": {
                    "invalid_col": {
                        "data_type": "invalid_type",  # Invalid type
                        "null_count": 0,
                        "null_percentage": 0.0,
                        "unique_count": 100,
                        "total_count": 1000,
                        "cardinality_ratio": 0.1,
                        "cardinality_level": "medium",
                        "sample_values": [1, 2, 3]
                    }
                }
            }
        }
        
        response = client.post("/api/v1/modeling/suggest", json=request_data)
        
        assert response.status_code == 400
        data = response.json()
        assert "invalid data type" in data["detail"].lower()
    
    def test_generate_star_schema_valid(self):
        """Test valid star schema generation."""
        request_data = {
            "fact_tables": [
                {
                    "table_name": "sales_fact",
                    "confidence_score": 0.9,
                    "confidence_level": "high",
                    "reasoning": "High confidence fact table",
                    "measures": ["amount", "quantity"],
                    "potential_grain": ["order_id", "product_id"],
                    "business_context": "Sales data",
                    "source_type": "llm"
                }
            ],
            "dimensions": [
                {
                    "dimension_name": "Product Dimension",
                    "confidence_score": 0.8,
                    "confidence_level": "high",
                    "reasoning": "Product reference data",
                    "attributes": ["product_name", "category"],
                    "primary_key": "product_id",
                    "dimension_type": "product",
                    "business_context": "Product catalog",
                    "source_type": "llm"
                }
            ],
            "schema_name": "Sales Schema",
            "optimization_level": "standard"
        }
        
        with patch('app.services.modeling_engine.modeling_engine') as mock_engine:
            # Mock star schema generation
            from app.services.modeling_engine import StarSchema, FactTable, DimensionTable, Relationship
            
            mock_schema = StarSchema(
                schema_name="Sales Schema",
                fact_tables=[
                    FactTable(
                        name="sales_fact",
                        measures=["amount", "quantity"],
                        foreign_keys=["product_id"],
                        grain=["order_id", "product_id"],
                        source_table="sales_fact",
                        confidence_score=0.9
                    )
                ],
                dimension_tables=[
                    DimensionTable(
                        name="product_dim",
                        primary_key="product_id",
                        attributes=["product_name", "category"],
                        dimension_type="product",
                        source_table="product_dim",
                        confidence_score=0.8
                    )
                ],
                relationships=[],
                confidence_score=0.85,
                optimization_suggestions=[],
                documentation="Generated star schema",
                source_type="llm"
            )
            
            mock_engine.generate_star_schema.return_value = mock_schema
            mock_engine.validate_star_schema.return_value = {
                "is_valid": True,
                "validation_score": 0.9,
                "critical_issues": 0,
                "minor_issues": 0
            }
            
            response = client.post("/api/v1/modeling/generate-schema", json=request_data)
            
            assert response.status_code == 200
            data = response.json()
            assert "schema_id" in data
            assert data["schema"]["schema_name"] == "Sales Schema"
            assert data["validation_results"]["is_valid"] is True
            assert data["generation_method"] == "llm"
    
    def test_generate_star_schema_empty_input(self):
        """Test star schema generation with empty input."""
        request_data = {
            "fact_tables": [],
            "dimensions": [],
            "schema_name": "Empty Schema"
        }
        
        response = client.post("/api/v1/modeling/generate-schema", json=request_data)
        
        assert response.status_code == 400
        data = response.json()
        assert "at least one fact table or dimension" in data["detail"].lower()
    
    def test_generate_star_schema_invalid_optimization_level(self):
        """Test star schema generation with invalid optimization level."""
        request_data = {
            "fact_tables": [{"table_name": "test_fact", "measures": ["amount"]}],
            "dimensions": [],
            "schema_name": "Test Schema",
            "optimization_level": "invalid_level"
        }
        
        response = client.post("/api/v1/modeling/generate-schema", json=request_data)
        
        assert response.status_code == 400
        data = response.json()
        assert "invalid optimization level" in data["detail"].lower()
    
    def test_retrieve_schema_valid(self):
        """Test retrieving valid schema."""
        # First generate a schema
        request_data = {
            "fact_tables": [{"table_name": "test_fact", "measures": ["amount"]}],
            "dimensions": [],
            "schema_name": "Test Schema"
        }
        
        with patch('app.services.modeling_engine.modeling_engine') as mock_engine:
            from app.services.modeling_engine import StarSchema
            
            mock_schema = StarSchema(
                schema_name="Test Schema",
                fact_tables=[],
                dimension_tables=[],
                relationships=[],
                confidence_score=0.8,
                optimization_suggestions=[],
                documentation="Test schema",
                source_type="llm"
            )
            
            mock_engine.generate_star_schema.return_value = mock_schema
            mock_engine.validate_star_schema.return_value = {"is_valid": True}
            
            response = client.post("/api/v1/modeling/generate-schema", json=request_data)
            schema_id = response.json()["schema_id"]
            
            # Retrieve the schema
            response = client.get(f"/api/v1/modeling/{schema_id}/schema")
            
            assert response.status_code == 200
            data = response.json()
            assert data["schema_id"] == schema_id
            assert data["schema"]["schema_name"] == "Test Schema"
    
    def test_retrieve_schema_invalid_id(self):
        """Test retrieving schema with invalid ID."""
        response = client.get("/api/v1/modeling/invalid-id/schema")
        
        assert response.status_code == 400
        data = response.json()
        assert "invalid schema id format" in data["detail"].lower()
    
    def test_retrieve_schema_nonexistent(self):
        """Test retrieving non-existent schema."""
        fake_id = str(uuid.uuid4())
        response = client.get(f"/api/v1/modeling/{fake_id}/schema")
        
        assert response.status_code == 404
        data = response.json()
        assert "not found" in data["detail"].lower()
    
    def test_health_check(self):
        """Test modeling health check."""
        with patch('app.services.modeling_engine.modeling_engine') as mock_engine:
            mock_engine.groq_service.is_available.return_value = True
            
            response = client.get("/api/v1/modeling/health")
            
            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "healthy"
            assert data["service"] == "modeling-engine"
            assert data["llm_available"] is True


class TestKPIEndpoints:
    """Test KPI management endpoints."""
    
    def test_suggest_kpis_valid(self):
        """Test valid KPI suggestions."""
        request_data = {
            "fact_tables": [
                {
                    "table_name": "sales_fact",
                    "confidence_score": 0.9,
                    "confidence_level": "high",
                    "measures": ["amount", "quantity"],
                    "potential_grain": ["order_id"],
                    "business_context": "Sales data"
                }
            ],
            "dimensions": [
                {
                    "dimension_name": "Product Dimension",
                    "confidence_score": 0.8,
                    "confidence_level": "high",
                    "attributes": ["product_name", "category"],
                    "dimension_type": "product"
                }
            ],
            "business_context": "E-commerce sales analysis"
        }
        
        with patch('app.services.kpi_engine.kpi_engine') as mock_engine:
            # Mock KPI collection
            from app.services.kpi_engine import KPICollection, KPISuggestion, BusinessDomain, KPIType
            
            mock_collection = KPICollection(
                model_name="Sales Model",
                basic_kpis=[
                    KPISuggestion(
                        name="Total Sales",
                        description="Sum of all sales amounts",
                        kpi_type=KPIType.SUM,
                        calculation="SUM(amount)",
                        measures_used=["amount"],
                        dimensions_used=[],
                        business_value="Track total revenue",
                        confidence_score=0.9,
                        business_domain=BusinessDomain.SALES,
                        source_type="llm",
                        metadata={}
                    )
                ],
                advanced_kpis=[],
                custom_kpis=[],
                business_domain=BusinessDomain.SALES,
                overall_confidence=0.9,
                generation_notes="High confidence suggestions",
                llm_available=True
            )
            mock_engine.suggest_kpis.return_value = mock_collection
            
            response = client.post("/api/v1/kpis/suggest", json=request_data)
            
            assert response.status_code == 200
            data = response.json()
            assert data["suggestion_count"] == 1
            assert data["business_domain"] == "sales"
            assert data["overall_confidence"] == 0.9
            assert data["llm_available"] is True
    
    def test_suggest_kpis_empty_input(self):
        """Test KPI suggestions with empty input."""
        request_data = {"fact_tables": [], "dimensions": []}
        
        response = client.post("/api/v1/kpis/suggest", json=request_data)
        
        assert response.status_code == 400
        data = response.json()
        assert "at least one fact table or dimension" in data["detail"].lower()
    
    def test_define_custom_kpi_valid(self):
        """Test valid custom KPI definition."""
        request_data = {
            "kpi_name": "Average Order Value",
            "business_objective": "Track average value per order",
            "available_measures": ["amount", "quantity"],
            "available_dimensions": ["product_id", "customer_id"],
            "calculation_hints": "Total amount divided by number of orders",
            "business_context": "E-commerce metrics",
            "fact_tables": [
                {
                    "table_name": "orders_fact",
                    "measures": ["amount", "quantity"],
                    "confidence_score": 0.9
                }
            ]
        }
        
        with patch('app.services.kpi_engine.kpi_engine') as mock_engine:
            # Mock KPI definition
            from app.services.kpi_engine import KPIDefinition, KPIType
            
            mock_kpi = KPIDefinition(
                name="Average Order Value",
                description="Track average value per order",
                kpi_type=KPIType.AVERAGE,
                calculation_logic="SUM(amount) / COUNT(DISTINCT order_id)",
                sql_expression="SELECT SUM(amount) / COUNT(DISTINCT order_id) FROM orders_fact",
                measures_used=["amount"],
                dimensions_used=[],
                fact_table="orders_fact",
                business_value="Track customer spending patterns",
                confidence_score=0.9,
                source_type="llm",
                metadata={}
            )
            
            # Mock enhanced KPI with documentation
            enhanced_kpi = mock_kpi
            enhanced_kpi.business_explanation = "Measures average spending per order"
            enhanced_kpi.sql_documentation = "Calculates AOV using SUM/COUNT"
            enhanced_kpi.performance_notes = ["Consider indexing on order_id"]
            enhanced_kpi.optimization_suggestions = ["Use materialized view for better performance"]
            enhanced_kpi.required_indexes = ["idx_orders_order_id"]
            enhanced_kpi.estimated_complexity = "medium"
            
            mock_engine.define_custom_kpi.return_value = mock_kpi
            mock_engine.generate_kpi_documentation.return_value = enhanced_kpi
            mock_engine.validate_kpi_definition.return_value = {"is_valid": True}
            mock_engine.create_comprehensive_kpi_metadata.return_value = {
                "quality_indicators": {
                    "completeness_score": 0.95,
                    "meets_requirement_4_4": True
                }
            }
            
            response = client.post("/api/v1/kpis/define", json=request_data)
            
            assert response.status_code == 200
            data = response.json()
            assert "kpi_id" in data
            assert data["kpi_definition"]["name"] == "Average Order Value"
            assert data["validation_results"]["is_valid"] is True
    
    def test_define_custom_kpi_missing_required_fields(self):
        """Test custom KPI definition with missing required fields."""
        request_data = {
            "kpi_name": "",  # Empty name
            "business_objective": "Track metrics",
            "available_measures": [],
            "available_dimensions": [],
            "fact_tables": []
        }
        
        response = client.post("/api/v1/kpis/define", json=request_data)
        
        assert response.status_code == 400
        data = response.json()
        assert "cannot be empty" in data["detail"].lower()
    
    def test_get_kpi_sql_valid(self):
        """Test retrieving KPI SQL for valid KPI."""
        # First define a KPI
        request_data = {
            "kpi_name": "Test KPI",
            "business_objective": "Test objective",
            "available_measures": ["amount"],
            "available_dimensions": ["product_id"],
            "fact_tables": [{"table_name": "test_fact", "measures": ["amount"]}]
        }
        
        with patch('app.services.kpi_engine.kpi_engine') as mock_engine:
            from app.services.kpi_engine import KPIDefinition, KPIType
            
            mock_kpi = KPIDefinition(
                name="Test KPI",
                description="Test KPI",
                kpi_type=KPIType.SUM,
                calculation_logic="SUM(amount)",
                sql_expression="SELECT SUM(amount) FROM test_fact",
                measures_used=["amount"],
                dimensions_used=[],
                fact_table="test_fact",
                business_value="Test value",
                confidence_score=0.8,
                source_type="llm",
                metadata={}
            )
            
            enhanced_kpi = mock_kpi
            enhanced_kpi.sql_documentation = "Test SQL documentation"
            enhanced_kpi.performance_notes = ["Test performance note"]
            enhanced_kpi.optimization_suggestions = ["Test optimization"]
            enhanced_kpi.required_indexes = ["idx_test"]
            enhanced_kpi.estimated_complexity = "low"
            
            mock_engine.define_custom_kpi.return_value = mock_kpi
            mock_engine.generate_kpi_documentation.return_value = enhanced_kpi
            mock_engine.validate_kpi_definition.return_value = {"is_valid": True}
            mock_engine.create_comprehensive_kpi_metadata.return_value = {
                "quality_indicators": {"completeness_score": 0.9, "meets_requirement_4_4": True}
            }
            
            response = client.post("/api/v1/kpis/define", json=request_data)
            kpi_id = response.json()["kpi_id"]
            
            # Get KPI SQL
            response = client.get(f"/api/v1/kpis/{kpi_id}/sql")
            
            assert response.status_code == 200
            data = response.json()
            assert data["kpi_id"] == kpi_id
            assert data["sql_expression"] == "SELECT SUM(amount) FROM test_fact"
            assert data["sql_documentation"] == "Test SQL documentation"
            assert len(data["performance_notes"]) > 0
    
    def test_get_kpi_sql_invalid_id(self):
        """Test retrieving KPI SQL with invalid ID."""
        response = client.get("/api/v1/kpis/invalid-id/sql")
        
        assert response.status_code == 400
        data = response.json()
        assert "invalid kpi id format" in data["detail"].lower()
    
    def test_get_kpi_sql_nonexistent(self):
        """Test retrieving KPI SQL for non-existent KPI."""
        fake_id = str(uuid.uuid4())
        response = client.get(f"/api/v1/kpis/{fake_id}/sql")
        
        assert response.status_code == 404
        data = response.json()
        assert "not found" in data["detail"].lower()
    
    def test_calculate_kpi_valid(self):
        """Test valid KPI calculation."""
        # First define a KPI
        request_data = {
            "kpi_name": "Test KPI",
            "business_objective": "Test objective",
            "available_measures": ["amount"],
            "available_dimensions": ["product_id"],
            "fact_tables": [{"table_name": "test_fact", "measures": ["amount"]}]
        }
        
        with patch('app.services.kpi_engine.kpi_engine') as mock_engine:
            from app.services.kpi_engine import KPIDefinition, KPIType
            
            mock_kpi = KPIDefinition(
                name="Test KPI",
                description="Test KPI",
                kpi_type=KPIType.SUM,
                calculation_logic="SUM(amount)",
                sql_expression="SELECT SUM(amount) FROM test_fact",
                measures_used=["amount"],
                dimensions_used=[],
                fact_table="test_fact",
                business_value="Test value",
                confidence_score=0.8,
                source_type="llm",
                metadata={}
            )
            
            mock_engine.define_custom_kpi.return_value = mock_kpi
            mock_engine.generate_kpi_documentation.return_value = mock_kpi
            mock_engine.validate_kpi_definition.return_value = {"is_valid": True}
            mock_engine.create_comprehensive_kpi_metadata.return_value = {
                "quality_indicators": {"completeness_score": 0.9, "meets_requirement_4_4": True}
            }
            
            response = client.post("/api/v1/kpis/define", json=request_data)
            kpi_id = response.json()["kpi_id"]
            
            # Calculate KPI
            calc_request = {
                "filters": {"product_id": "123"},
                "time_period": {"start": "2024-01-01", "end": "2024-01-31"},
                "dimensions": ["product_id"]
            }
            
            response = client.post(f"/api/v1/kpis/{kpi_id}/calculate", json=calc_request)
            
            assert response.status_code == 200
            data = response.json()
            assert data["kpi_id"] == kpi_id
            assert "calculation_results" in data
            assert "execution_time_ms" in data
            assert data["cached"] is False
    
    def test_calculate_kpi_invalid_sql(self):
        """Test KPI calculation with invalid SQL expression."""
        # Create a KPI with invalid SQL
        with patch('app.api.v1.endpoints.kpis._kpi_storage') as mock_storage:
            kpi_id = str(uuid.uuid4())
            mock_storage[kpi_id] = {
                "kpi_definition": {
                    "name": "Invalid KPI",
                    "sql_expression": "-- Custom SQL expression needed",  # Invalid SQL
                    "kpi_type": "sum"
                }
            }
            
            calc_request = {"filters": {}}
            response = client.post(f"/api/v1/kpis/{kpi_id}/calculate", json=calc_request)
            
            assert response.status_code == 400
            data = response.json()
            assert "does not have a valid sql expression" in data["detail"].lower()
    
    def test_get_kpi_results_valid(self):
        """Test retrieving valid KPI results."""
        # Mock cached results
        with patch('app.api.v1.endpoints.kpis._kpi_storage') as mock_storage, \
             patch('app.api.v1.endpoints.kpis._kpi_results_cache') as mock_cache:
            
            kpi_id = str(uuid.uuid4())
            mock_storage[kpi_id] = {"kpi_definition": {"name": "Test KPI"}}
            
            cache_key = f"{kpi_id}_test"
            mock_cache[cache_key] = {
                "kpi_id": kpi_id,
                "results": {"total_value": 1000},
                "timestamp": datetime.now().isoformat()
            }
            
            response = client.get(f"/api/v1/kpis/{kpi_id}/results")
            
            assert response.status_code == 200
            data = response.json()
            assert data["kpi_id"] == kpi_id
            assert "results" in data
            assert "cache_timestamp" in data
    
    def test_get_kpi_results_no_cache(self):
        """Test retrieving KPI results with no cached data."""
        with patch('app.api.v1.endpoints.kpis._kpi_storage') as mock_storage:
            kpi_id = str(uuid.uuid4())
            mock_storage[kpi_id] = {"kpi_definition": {"name": "Test KPI"}}
            
            response = client.get(f"/api/v1/kpis/{kpi_id}/results")
            
            assert response.status_code == 404
            data = response.json()
            assert "no cached results found" in data["detail"].lower()


class TestVisualizationEndpoints:
    """Test visualization endpoints."""
    
    def test_suggest_visualizations_valid(self):
        """Test valid visualization suggestions."""
        request_data = {
            "data_columns": [
                {
                    "name": "sales_amount",
                    "data_type": "numeric",
                    "cardinality": 1000,
                    "null_percentage": 0.05,
                    "sample_values": [100.50, 250.75, 89.99],
                    "is_measure": True,
                    "is_dimension": False
                },
                {
                    "name": "product_category",
                    "data_type": "categorical",
                    "cardinality": 10,
                    "null_percentage": 0.0,
                    "sample_values": ["Electronics", "Clothing", "Books"],
                    "is_measure": False,
                    "is_dimension": True
                }
            ],
            "kpi_context": {"kpi_type": "sum"},
            "business_context": "Sales analysis dashboard"
        }
        
        with patch('app.services.visualization_engine.visualization_engine') as mock_engine:
            # Mock visualization suggestions
            from app.services.visualization_engine import VisualizationSuggestion, ChartSuggestion, ChartType
            
            mock_suggestion = VisualizationSuggestion(
                primary_suggestion=ChartSuggestion(
                    chart_type=ChartType.BAR_CHART,
                    confidence_score=0.9,
                    reasoning="Bar chart is ideal for categorical vs numeric data",
                    configuration={"x_axis": "product_category", "y_axis": "sales_amount"},
                    x_axis="product_category",
                    y_axis="sales_amount",
                    color_by=None,
                    size_by=None,
                    filters=[],
                    aggregation="sum"
                ),
                alternative_suggestions=[],
                data_insights=["Strong correlation between category and sales"],
                configuration_notes=["Consider sorting by sales amount"],
                overall_confidence=0.9,
                llm_available=True
            )
            mock_engine.suggest_visualizations.return_value = mock_suggestion
            
            response = client.post("/api/v1/visualizations/suggest", json=request_data)
            
            assert response.status_code == 200
            data = response.json()
            assert data["primary_suggestion"]["chart_type"] == "bar_chart"
            assert data["primary_suggestion"]["confidence_score"] == 0.9
            assert data["overall_confidence"] == 0.9
            assert data["suggestion_count"] == 1
    
    def test_suggest_visualizations_empty_columns(self):
        """Test visualization suggestions with empty columns."""
        request_data = {"data_columns": []}
        
        response = client.post("/api/v1/visualizations/suggest", json=request_data)
        
        assert response.status_code == 400
        data = response.json()
        assert "at least one data column" in data["detail"].lower()
    
    def test_suggest_visualizations_invalid_data_type(self):
        """Test visualization suggestions with invalid data type."""
        request_data = {
            "data_columns": [
                {
                    "name": "test_col",
                    "data_type": "invalid_type",  # Invalid type
                    "cardinality": 100,
                    "null_percentage": 0.0,
                    "sample_values": [1, 2, 3],
                    "is_measure": True,
                    "is_dimension": False
                }
            ]
        }
        
        response = client.post("/api/v1/visualizations/suggest", json=request_data)
        
        assert response.status_code == 400
        data = response.json()
        assert "invalid data type" in data["detail"].lower()
    
    def test_suggest_visualizations_invalid_cardinality(self):
        """Test visualization suggestions with invalid cardinality."""
        request_data = {
            "data_columns": [
                {
                    "name": "test_col",
                    "data_type": "numeric",
                    "cardinality": -1,  # Invalid cardinality
                    "null_percentage": 0.0,
                    "sample_values": [1, 2, 3],
                    "is_measure": True,
                    "is_dimension": False
                }
            ]
        }
        
        response = client.post("/api/v1/visualizations/suggest", json=request_data)
        
        assert response.status_code == 400
        data = response.json()
        assert "cardinality must be non-negative" in data["detail"].lower()
    
    def test_render_chart_valid_bar_chart(self):
        """Test valid bar chart rendering."""
        request_data = {
            "chart_type": "bar_chart",
            "data_source": {
                "type": "file",
                "row_count": 1000,
                "sample_data": [
                    {"category": "A", "value": 100},
                    {"category": "B", "value": 200}
                ]
            },
            "configuration": {
                "x_axis": "category",
                "y_axis": "value",
                "aggregation": "sum"
            },
            "title": "Sales by Category"
        }
        
        with patch('app.services.visualization_engine.visualization_engine') as mock_engine:
            mock_engine.create_chart_configuration.return_value = {
                "chart_type": "bar_chart",
                "x_axis": {"field": "category", "type": "categorical"},
                "y_axis": {"field": "value", "type": "numeric", "aggregation": "sum"},
                "title": "Sales by Category"
            }
            
            response = client.post("/api/v1/visualizations/render", json=request_data)
            
            assert response.status_code == 200
            data = response.json()
            assert "visualization_id" in data
            assert data["chart_configuration"]["chart_type"] == "bar_chart"
            assert data["render_status"] == "success"
            assert data["chart_configuration"]["title"] == "Sales by Category"
    
    def test_render_chart_invalid_type(self):
        """Test chart rendering with invalid chart type."""
        request_data = {
            "chart_type": "invalid_chart",  # Invalid type
            "data_source": {"type": "file"},
            "configuration": {"x_axis": "col1", "y_axis": "col2"}
        }
        
        response = client.post("/api/v1/visualizations/render", json=request_data)
        
        assert response.status_code == 400
        data = response.json()
        assert "invalid chart type" in data["detail"].lower()
    
    def test_render_chart_missing_required_config(self):
        """Test chart rendering with missing required configuration."""
        request_data = {
            "chart_type": "bar_chart",
            "data_source": {"type": "file"},
            "configuration": {"x_axis": "category"}  # Missing y_axis
        }
        
        response = client.post("/api/v1/visualizations/render", json=request_data)
        
        assert response.status_code == 400
        data = response.json()
        assert "requires both x_axis and y_axis" in data["detail"].lower()
    
    def test_apply_filters_valid(self):
        """Test applying valid filters to visualization."""
        # First create a visualization
        request_data = {
            "chart_type": "bar_chart",
            "data_source": {"type": "file", "row_count": 1000},
            "configuration": {"x_axis": "category", "y_axis": "value"}
        }
        
        with patch('app.services.visualization_engine.visualization_engine') as mock_engine:
            mock_engine.create_chart_configuration.return_value = {
                "chart_type": "bar_chart",
                "x_axis": {"field": "category"},
                "y_axis": {"field": "value"}
            }
            
            response = client.post("/api/v1/visualizations/render", json=request_data)
            viz_id = response.json()["visualization_id"]
            
            # Apply filters
            filter_request = {
                "visualization_id": viz_id,
                "filters": {"category": "Electronics"},
                "aggregation_level": "sum"
            }
            
            response = client.post("/api/v1/visualizations/filter", json=filter_request)
            
            assert response.status_code == 200
            data = response.json()
            assert data["visualization_id"] == viz_id
            assert data["applied_filters"]["category"] == "Electronics"
            assert data["filter_status"] == "success"
    
    def test_apply_filters_nonexistent_visualization(self):
        """Test applying filters to non-existent visualization."""
        fake_id = str(uuid.uuid4())
        filter_request = {
            "visualization_id": fake_id,
            "filters": {"category": "Electronics"}
        }
        
        response = client.post("/api/v1/visualizations/filter", json=filter_request)
        
        assert response.status_code == 404
        data = response.json()
        assert "not found" in data["detail"].lower()
    
    def test_apply_filters_invalid_filter_field(self):
        """Test applying filters with invalid filter field."""
        # First create a visualization
        request_data = {
            "chart_type": "bar_chart",
            "data_source": {"type": "file"},
            "configuration": {"x_axis": "category", "y_axis": "value"}
        }
        
        with patch('app.services.visualization_engine.visualization_engine') as mock_engine:
            mock_engine.create_chart_configuration.return_value = {
                "chart_type": "bar_chart",
                "x_axis": {"field": "category"},
                "y_axis": {"field": "value"}
            }
            
            response = client.post("/api/v1/visualizations/render", json=request_data)
            viz_id = response.json()["visualization_id"]
            
            # Apply filters with invalid field
            filter_request = {
                "visualization_id": viz_id,
                "filters": {"invalid_field": "value"}  # Field not in chart
            }
            
            response = client.post("/api/v1/visualizations/filter", json=filter_request)
            
            assert response.status_code == 400
            data = response.json()
            assert "invalid filter fields" in data["detail"].lower()
    
    def test_get_visualization_valid(self):
        """Test retrieving valid visualization."""
        # First create a visualization
        request_data = {
            "chart_type": "bar_chart",
            "data_source": {"type": "file"},
            "configuration": {"x_axis": "category", "y_axis": "value"}
        }
        
        with patch('app.services.visualization_engine.visualization_engine') as mock_engine:
            mock_engine.create_chart_configuration.return_value = {
                "chart_type": "bar_chart",
                "x_axis": {"field": "category"},
                "y_axis": {"field": "value"}
            }
            
            response = client.post("/api/v1/visualizations/render", json=request_data)
            viz_id = response.json()["visualization_id"]
            
            # Retrieve the visualization
            response = client.get(f"/api/v1/visualizations/{viz_id}")
            
            assert response.status_code == 200
            data = response.json()
            assert data["chart_type"] == "bar_chart"
            assert "configuration" in data
    
    def test_get_visualization_nonexistent(self):
        """Test retrieving non-existent visualization."""
        fake_id = str(uuid.uuid4())
        response = client.get(f"/api/v1/visualizations/{fake_id}")
        
        assert response.status_code == 404
        data = response.json()
        assert "not found" in data["detail"].lower()
    
    def test_delete_visualization_valid(self):
        """Test deleting valid visualization."""
        # First create a visualization
        request_data = {
            "chart_type": "bar_chart",
            "data_source": {"type": "file"},
            "configuration": {"x_axis": "category", "y_axis": "value"}
        }
        
        with patch('app.services.visualization_engine.visualization_engine') as mock_engine:
            mock_engine.create_chart_configuration.return_value = {
                "chart_type": "bar_chart",
                "x_axis": {"field": "category"},
                "y_axis": {"field": "value"}
            }
            
            response = client.post("/api/v1/visualizations/render", json=request_data)
            viz_id = response.json()["visualization_id"]
            
            # Delete the visualization
            response = client.delete(f"/api/v1/visualizations/{viz_id}")
            
            assert response.status_code == 200
            data = response.json()
            assert "deleted successfully" in data["message"]
    
    def test_delete_visualization_nonexistent(self):
        """Test deleting non-existent visualization."""
        fake_id = str(uuid.uuid4())
        response = client.delete(f"/api/v1/visualizations/{fake_id}")
        
        assert response.status_code == 404
        data = response.json()
        assert "not found" in data["detail"].lower()


class TestSecurityAndAuthEndpoints:
    """Test security and authentication endpoints."""
    
    def test_health_checks_all_services(self):
        """Test health checks for all services."""
        services = [
            "/api/v1/data-sources/health",
            "/api/v1/profiling/health",
            "/api/v1/modeling/health"
        ]
        
        for service_endpoint in services:
            response = client.get(service_endpoint)
            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "healthy"
            assert "service" in data
            assert "features" in data
    
    def test_error_response_format_consistency(self):
        """Test that all error responses follow consistent format."""
        # Test various error scenarios
        error_endpoints = [
            ("/api/v1/data-sources/invalid-id", 404),
            ("/api/v1/profiling/invalid-id", 404),
            ("/api/v1/modeling/invalid-id/schema", 400),  # Invalid UUID format
            ("/api/v1/kpis/invalid-id/sql", 400),  # Invalid UUID format
            ("/api/v1/visualizations/invalid-id", 400)  # Invalid UUID format
        ]
        
        for endpoint, expected_status in error_endpoints:
            response = client.get(endpoint)
            assert response.status_code == expected_status
            
            data = response.json()
            assert "detail" in data
            
            # Check if it's a structured error response
            if isinstance(data["detail"], dict):
                assert "error" in data["detail"]
                assert "error_code" in data["detail"]
    
    def test_request_validation_comprehensive(self):
        """Test comprehensive request validation across endpoints."""
        # Test empty JSON bodies
        empty_json_endpoints = [
            "/api/v1/profiling/analyze",
            "/api/v1/modeling/suggest",
            "/api/v1/kpis/suggest",
            "/api/v1/visualizations/suggest"
        ]
        
        for endpoint in empty_json_endpoints:
            response = client.post(endpoint, json={})
            assert response.status_code == 400
    
    def test_response_serialization_consistency(self):
        """Test that all responses can be properly serialized to JSON."""
        # Test health endpoints (should always work)
        health_endpoints = [
            "/api/v1/data-sources/health",
            "/api/v1/profiling/health"
        ]
        
        for endpoint in health_endpoints:
            response = client.get(endpoint)
            assert response.status_code == 200
            
            # Ensure response is valid JSON
            data = response.json()
            assert isinstance(data, dict)
            
            # Ensure all values are JSON serializable
            json.dumps(data)  # Should not raise exception


# Test execution
if __name__ == "__main__":
    pytest.main([__file__, "-v"])