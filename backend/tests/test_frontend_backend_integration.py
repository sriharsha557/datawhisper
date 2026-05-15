"""
Comprehensive frontend-backend integration tests for Analytics Wireframe Studio.

Tests complete workflows from frontend perspective with real API calls:
- File upload workflow end-to-end with real API calls
- Database connection workflow with actual database connections
- Data profiling workflow with various data types and sizes
- Dimensional modeling workflow with user overrides
- KPI creation and calculation workflow
- Visualization rendering and filtering workflow

**Feature: analytics-wireframe-studio, Task 14.1: Frontend-Backend Integration Tests**
"""

import pytest
import json
import io
import tempfile
import os
from typing import Dict, Any, List
from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock
import pandas as pd

from app.main import app


@pytest.fixture
def client():
    """Create test client for integration testing."""
    return TestClient(app)


@pytest.fixture
def sample_csv_data():
    """Sample CSV data for testing various data types."""
    return """order_id,customer_id,product_name,category,order_date,amount,quantity,discount_pct,is_premium
1,101,Laptop Pro,Electronics,2024-01-15,1299.99,1,0.05,true
2,102,Office Chair,Furniture,2024-01-16,249.99,2,0.10,false
3,103,Wireless Mouse,Electronics,2024-01-17,29.99,3,0.00,false
4,101,Monitor 24",Electronics,2024-01-18,199.99,1,0.15,true
5,104,Desk Lamp,Furniture,2024-01-19,79.99,1,0.00,false
6,105,Keyboard,Electronics,2024-01-20,89.99,2,0.05,true
7,102,Notebook,Office,2024-01-21,12.99,5,0.00,false
8,106,Coffee Mug,Office,2024-01-22,15.99,1,0.20,false
9,103,USB Cable,Electronics,2024-01-23,19.99,2,0.00,true
10,107,Standing Desk,Furniture,2024-01-24,599.99,1,0.10,true"""


@pytest.fixture
def sample_excel_data():
    """Sample Excel-like data with multiple sheets."""
    return {
        'sales': [
            ['transaction_id', 'store_id', 'product_code', 'sale_date', 'revenue', 'units_sold', 'region'],
            [1, 'ST001', 'LAPTOP001', '2024-01-15', 1299.99, 1, 'North'],
            [2, 'ST001', 'MOUSE001', '2024-01-15', 29.99, 2, 'North'],
            [3, 'ST002', 'CHAIR001', '2024-01-16', 249.99, 1, 'South'],
            [4, 'ST001', 'MONITOR001', '2024-01-16', 199.99, 1, 'North'],
            [5, 'ST003', 'KEYBOARD001', '2024-01-17', 79.99, 1, 'West']
        ],
        'products': [
            ['product_code', 'product_name', 'category', 'cost', 'list_price'],
            ['LAPTOP001', 'Laptop Pro', 'Electronics', 800.00, 1299.99],
            ['MOUSE001', 'Wireless Mouse', 'Electronics', 15.00, 29.99],
            ['CHAIR001', 'Office Chair', 'Furniture', 120.00, 249.99],
            ['MONITOR001', 'Monitor 24"', 'Electronics', 100.00, 199.99],
            ['KEYBOARD001', 'Keyboard', 'Electronics', 40.00, 79.99]
        ]
    }


@pytest.fixture
def large_dataset():
    """Generate a larger dataset for performance testing."""
    import random
    from datetime import datetime, timedelta
    
    data = []
    categories = ['Electronics', 'Furniture', 'Office', 'Home', 'Sports']
    regions = ['North', 'South', 'East', 'West', 'Central']
    
    base_date = datetime(2024, 1, 1)
    
    for i in range(1000):  # 1000 rows for performance testing
        data.append({
            'transaction_id': i + 1,
            'customer_id': random.randint(1, 200),
            'product_id': random.randint(1, 50),
            'category': random.choice(categories),
            'region': random.choice(regions),
            'transaction_date': (base_date + timedelta(days=random.randint(0, 365))).strftime('%Y-%m-%d'),
            'amount': round(random.uniform(10.0, 2000.0), 2),
            'quantity': random.randint(1, 10),
            'discount': round(random.uniform(0.0, 0.3), 2),
            'is_online': random.choice([True, False])
        })
    
    df = pd.DataFrame(data)
    return df.to_csv(index=False)


class TestFileUploadWorkflow:
    """Test complete file upload workflow end-to-end."""

    def test_csv_upload_complete_workflow(self, client: TestClient, sample_csv_data: str):
        """Test complete CSV upload workflow from frontend perspective."""
        
        # Step 1: Upload CSV file (simulating frontend file upload)
        csv_file = io.BytesIO(sample_csv_data.encode('utf-8'))
        
        upload_response = client.post(
            "/api/v1/data-sources/upload",
            files={"file": ("orders.csv", csv_file, "text/csv")},
            params={"name": "Orders Dataset"}
        )
        
        assert upload_response.status_code == 200
        upload_data = upload_response.json()
        
        # Validate upload response structure (what frontend expects)
        assert "id" in upload_data
        assert upload_data["source_type"] == "file"
        assert upload_data["file_type"] == "csv"
        assert upload_data["name"] == "Orders Dataset"
        assert upload_data["row_count"] == 10
        assert upload_data["column_count"] == 9
        assert "created_at" in upload_data
        
        source_id = upload_data["id"]
        
        # Step 2: Initiate data profiling (frontend triggers profiling)
        profile_response = client.post(
            "/api/v1/profiling/analyze",
            json={
                "source_id": source_id,
                "name": "Orders Profile",
                "options": {
                    "include_sample": True,
                    "sample_size": 100,
                    "detect_relationships": True
                }
            }
        )
        
        assert profile_response.status_code == 200
        profile_data = profile_response.json()
        
        # Validate profiling response structure
        assert profile_data["source_id"] == source_id
        assert profile_data["row_count"] == 10
        assert profile_data["column_count"] == 9
        assert len(profile_data["columns"]) == 9
        assert "data_quality_score" in profile_data
        
        # Validate column profiling details
        column_names = [col["name"] for col in profile_data["columns"]]
        expected_columns = ["order_id", "customer_id", "product_name", "category", 
                          "order_date", "amount", "quantity", "discount_pct", "is_premium"]
        assert all(col in column_names for col in expected_columns)
        
        # Check specific column types
        column_types = {col["name"]: col["data_type"] for col in profile_data["columns"]}
        assert column_types["order_id"] == "integer"
        assert column_types["amount"] == "float"
        assert column_types["order_date"] == "date"
        assert column_types["is_premium"] == "boolean"
        assert column_types["category"] == "string"
        
        # Step 3: Get data preview (frontend displays sample data)
        preview_response = client.get(
            f"/api/v1/profiling/{source_id}/preview",
            params={"limit": 5}
        )
        
        assert preview_response.status_code == 200
        preview_data = preview_response.json()
        
        # Validate preview structure
        assert preview_data["source_id"] == source_id
        assert preview_data["row_count"] == 5  # Limited by request
        assert len(preview_data["rows"]) == 5
        assert preview_data["columns"] == expected_columns
        
        # Validate sample data structure
        first_row = preview_data["rows"][0]
        assert len(first_row) == 9
        assert first_row[0] == 1  # order_id
        assert first_row[4] == "2024-01-15"  # order_date
        
        return source_id, profile_data

    def test_excel_upload_workflow(self, client: TestClient, sample_excel_data: Dict):
        """Test Excel upload workflow with multiple sheets."""
        
        # Create temporary Excel file
        with tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False) as tmp_file:
            try:
                # Create Excel file with multiple sheets
                with pd.ExcelWriter(tmp_file.name, engine='openpyxl') as writer:
                    for sheet_name, data in sample_excel_data.items():
                        df = pd.DataFrame(data[1:], columns=data[0])
                        df.to_excel(writer, sheet_name=sheet_name, index=False)
                
                # Upload Excel file
                with open(tmp_file.name, 'rb') as excel_file:
                    upload_response = client.post(
                        "/api/v1/data-sources/upload",
                        files={"file": ("sales_data.xlsx", excel_file, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
                        params={"name": "Sales Data Excel"}
                    )
                
                assert upload_response.status_code == 200
                upload_data = upload_response.json()
                
                # Validate Excel upload response
                assert upload_data["file_type"] == "excel"
                assert upload_data["name"] == "Sales Data Excel"
                assert "sheets" in upload_data
                assert len(upload_data["sheets"]) == 2
                
                sheet_names = [sheet["name"] for sheet in upload_data["sheets"]]
                assert "sales" in sheet_names
                assert "products" in sheet_names
                
            finally:
                # Clean up temporary file
                os.unlink(tmp_file.name)

    def test_large_file_upload_workflow(self, client: TestClient, large_dataset: str):
        """Test upload workflow with larger dataset for performance validation."""
        
        csv_file = io.BytesIO(large_dataset.encode('utf-8'))
        
        upload_response = client.post(
            "/api/v1/data-sources/upload",
            files={"file": ("large_dataset.csv", csv_file, "text/csv")},
            params={"name": "Large Dataset"}
        )
        
        assert upload_response.status_code == 200
        upload_data = upload_response.json()
        
        # Validate large file handling
        assert upload_data["row_count"] == 1000
        assert upload_data["column_count"] == 10
        
        source_id = upload_data["id"]
        
        # Test profiling performance with larger dataset
        import time
        start_time = time.time()
        
        profile_response = client.post(
            "/api/v1/profiling/analyze",
            json={"source_id": source_id, "name": "Large Dataset Profile"}
        )
        
        end_time = time.time()
        profiling_time = end_time - start_time
        
        assert profile_response.status_code == 200
        # Performance requirement: < 1 minute for 1M rows, so 1000 rows should be much faster
        assert profiling_time < 10.0  # Should complete in under 10 seconds
        
        profile_data = profile_response.json()
        assert profile_data["row_count"] == 1000

    def test_invalid_file_upload_handling(self, client: TestClient):
        """Test error handling for invalid file uploads."""
        
        # Test 1: Invalid CSV format
        invalid_csv = io.BytesIO(b"invalid,csv,format\nwith,missing,columns\n")
        
        upload_response = client.post(
            "/api/v1/data-sources/upload",
            files={"file": ("invalid.csv", invalid_csv, "text/csv")},
            params={"name": "Invalid CSV"}
        )
        
        # Should handle gracefully
        if upload_response.status_code != 200:
            error_data = upload_response.json()
            assert "detail" in error_data
            assert "error" in error_data["detail"]
        
        # Test 2: Empty file
        empty_file = io.BytesIO(b"")
        
        empty_response = client.post(
            "/api/v1/data-sources/upload",
            files={"file": ("empty.csv", empty_file, "text/csv")},
            params={"name": "Empty File"}
        )
        
        assert empty_response.status_code == 400
        error_data = empty_response.json()
        assert "detail" in error_data
        
        # Test 3: Unsupported file type
        text_file = io.BytesIO(b"This is just a text file")
        
        text_response = client.post(
            "/api/v1/data-sources/upload",
            files={"file": ("document.txt", text_file, "text/plain")},
            params={"name": "Text File"}
        )
        
        assert text_response.status_code == 400
        error_data = text_response.json()
        assert "detail" in error_data


class TestDatabaseConnectionWorkflow:
    """Test database connection workflow end-to-end."""

    @patch('app.services.data_source_manager.DataSourceManager.test_connection')
    def test_database_connection_workflow(self, mock_test_connection: MagicMock, client: TestClient):
        """Test database connection workflow with mocked database."""
        
        # Mock successful connection
        mock_test_connection.return_value = {
            "success": True,
            "message": "Connection successful",
            "database_info": {
                "database_type": "postgresql",
                "version": "13.0",
                "schema_count": 3
            }
        }
        
        # Step 1: Test database connection (frontend connection form)
        connection_data = {
            "connection_type": "postgresql",
            "host": "localhost",
            "port": 5432,
            "database": "test_db",
            "username": "test_user",
            "password": "test_password",
            "name": "Test PostgreSQL Connection"
        }
        
        connect_response = client.post(
            "/api/v1/data-sources/connect",
            json=connection_data
        )
        
        assert connect_response.status_code == 200
        connect_data = connect_response.json()
        
        # Validate connection response
        assert connect_data["source_type"] == "database"
        assert connect_data["connection_type"] == "postgresql"
        assert connect_data["name"] == "Test PostgreSQL Connection"
        assert "id" in connect_data
        
        source_id = connect_data["id"]
        
        # Step 2: List available tables (frontend displays table selection)
        with patch('app.services.data_source_manager.DataSourceManager.list_tables') as mock_list_tables:
            mock_list_tables.return_value = [
                {"name": "orders", "row_count": 1000, "column_count": 8},
                {"name": "customers", "row_count": 500, "column_count": 6},
                {"name": "products", "row_count": 200, "column_count": 5}
            ]
            
            tables_response = client.get(f"/api/v1/data-sources/{source_id}/tables")
            
            assert tables_response.status_code == 200
            tables_data = tables_response.json()
            
            assert "tables" in tables_data
            assert len(tables_data["tables"]) == 3
            
            # Validate table information structure
            orders_table = next(t for t in tables_data["tables"] if t["name"] == "orders")
            assert orders_table["row_count"] == 1000
            assert orders_table["column_count"] == 8

    def test_database_connection_error_handling(self, client: TestClient):
        """Test database connection error handling."""
        
        # Test invalid connection parameters
        invalid_connection = {
            "connection_type": "postgresql",
            "host": "invalid-host",
            "port": 5432,
            "database": "nonexistent_db",
            "username": "invalid_user",
            "password": "wrong_password",
            "name": "Invalid Connection"
        }
        
        with patch('app.services.data_source_manager.DataSourceManager.test_connection') as mock_test:
            mock_test.return_value = {
                "success": False,
                "message": "Connection failed: Invalid credentials",
                "error_code": "AUTH_FAILED"
            }
            
            connect_response = client.post(
                "/api/v1/data-sources/connect",
                json=invalid_connection
            )
            
            assert connect_response.status_code == 400
            error_data = connect_response.json()
            assert "detail" in error_data
            assert "Connection failed" in error_data["detail"]["error"]


class TestDataProfilingWorkflow:
    """Test data profiling workflow with various data types and sizes."""

    def test_profiling_various_data_types(self, client: TestClient):
        """Test profiling workflow with different data types."""
        
        # Create dataset with various data types
        mixed_data = """id,name,age,salary,hire_date,is_active,rating,department,notes
1,John Doe,30,75000.50,2020-01-15,true,4.5,Engineering,Good performer
2,Jane Smith,25,65000.00,2021-03-20,true,4.8,Marketing,Excellent work
3,Bob Johnson,35,85000.75,2019-06-10,false,3.2,Sales,Left company
4,Alice Brown,28,70000.00,2022-01-05,true,4.1,Engineering,Team lead
5,Charlie Wilson,45,95000.25,2018-09-12,true,4.9,Management,Director"""
        
        # Upload mixed data
        csv_file = io.BytesIO(mixed_data.encode('utf-8'))
        
        upload_response = client.post(
            "/api/v1/data-sources/upload",
            files={"file": ("employees.csv", csv_file, "text/csv")},
            params={"name": "Employee Data"}
        )
        
        assert upload_response.status_code == 200
        source_id = upload_response.json()["id"]
        
        # Profile the data
        profile_response = client.post(
            "/api/v1/profiling/analyze",
            json={
                "source_id": source_id,
                "name": "Employee Profile",
                "options": {
                    "detect_data_types": True,
                    "calculate_statistics": True,
                    "identify_patterns": True
                }
            }
        )
        
        assert profile_response.status_code == 200
        profile_data = profile_response.json()
        
        # Validate data type detection
        column_types = {col["name"]: col["data_type"] for col in profile_data["columns"]}
        
        assert column_types["id"] == "integer"
        assert column_types["name"] == "string"
        assert column_types["age"] == "integer"
        assert column_types["salary"] == "float"
        assert column_types["hire_date"] == "date"
        assert column_types["is_active"] == "boolean"
        assert column_types["rating"] == "float"
        assert column_types["department"] == "string"
        assert column_types["notes"] == "string"
        
        # Validate cardinality analysis
        for col in profile_data["columns"]:
            assert "cardinality" in col
            assert "cardinality_level" in col
            assert col["cardinality_level"] in ["low", "medium", "high"]
        
        # Validate null analysis
        for col in profile_data["columns"]:
            assert "null_count" in col
            assert "null_percentage" in col
            assert col["null_percentage"] >= 0.0
            assert col["null_percentage"] <= 100.0

    def test_profiling_data_quality_assessment(self, client: TestClient):
        """Test data quality assessment during profiling."""
        
        # Create dataset with data quality issues
        quality_issues_data = """id,name,email,phone,amount
1,John Doe,john@email.com,555-1234,100.50
2,,jane@email.com,555-5678,200.00
3,Bob Smith,invalid-email,555-9012,
4,Alice Brown,alice@email.com,,150.75
5,Charlie,charlie@email.com,555-3456,invalid_amount"""
        
        csv_file = io.BytesIO(quality_issues_data.encode('utf-8'))
        
        upload_response = client.post(
            "/api/v1/data-sources/upload",
            files={"file": ("quality_test.csv", csv_file, "text/csv")},
            params={"name": "Quality Test Data"}
        )
        
        assert upload_response.status_code == 200
        source_id = upload_response.json()["id"]
        
        # Profile with quality assessment
        profile_response = client.post(
            "/api/v1/profiling/analyze",
            json={
                "source_id": source_id,
                "name": "Quality Assessment Profile",
                "options": {
                    "assess_data_quality": True,
                    "identify_anomalies": True
                }
            }
        )
        
        assert profile_response.status_code == 200
        profile_data = profile_response.json()
        
        # Validate data quality score
        assert "data_quality_score" in profile_data
        assert profile_data["data_quality_score"] < 100  # Should detect quality issues
        
        # Validate quality issues detection
        if "quality_issues" in profile_data:
            assert len(profile_data["quality_issues"]) > 0
        
        # Check null percentages for problematic columns
        name_col = next(col for col in profile_data["columns"] if col["name"] == "name")
        assert name_col["null_percentage"] > 0  # Should detect missing name
        
        amount_col = next(col for col in profile_data["columns"] if col["name"] == "amount")
        assert amount_col["null_percentage"] > 0  # Should detect missing/invalid amounts


class TestDimensionalModelingWorkflow:
    """Test dimensional modeling workflow with user overrides."""

    def test_modeling_suggestions_workflow(self, client: TestClient, sample_csv_data: str):
        """Test complete dimensional modeling workflow."""
        
        # First upload and profile data
        csv_file = io.BytesIO(sample_csv_data.encode('utf-8'))
        
        upload_response = client.post(
            "/api/v1/data-sources/upload",
            files={"file": ("orders.csv", csv_file, "text/csv")},
            params={"name": "Orders for Modeling"}
        )
        
        assert upload_response.status_code == 200
        source_id = upload_response.json()["id"]
        
        profile_response = client.post(
            "/api/v1/profiling/analyze",
            json={"source_id": source_id, "name": "Orders Profile"}
        )
        
        assert profile_response.status_code == 200
        profile_data = profile_response.json()
        
        # Step 1: Generate dimensional model suggestions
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
            "preferences": {
                "business_domain": "retail",
                "modeling_approach": "star_schema"
            }
        }
        
        modeling_response = client.post(
            "/api/v1/modeling/suggest",
            json=modeling_request
        )
        
        assert modeling_response.status_code == 200
        modeling_data = modeling_response.json()
        
        # Validate modeling suggestions structure
        assert "suggestions" in modeling_data
        assert "suggestion_count" in modeling_data
        assert "overall_confidence" in modeling_data
        
        suggestions = modeling_data["suggestions"]
        assert "fact_tables" in suggestions
        assert "dimensions" in suggestions
        
        # Validate fact table suggestions
        if suggestions["fact_tables"]:
            fact_table = suggestions["fact_tables"][0]
            assert "table_name" in fact_table
            assert "confidence_score" in fact_table
            assert "reasoning" in fact_table
            assert "measures" in fact_table
        
        # Validate dimension suggestions
        if suggestions["dimensions"]:
            dimension = suggestions["dimensions"][0]
            assert "dimension_name" in dimension
            assert "confidence_score" in dimension
            assert "reasoning" in dimension
            assert "attributes" in dimension
        
        return source_id, modeling_data

    def test_user_override_workflow(self, client: TestClient, sample_csv_data: str):
        """Test user override functionality in modeling workflow."""
        
        # Get initial modeling suggestions
        source_id, modeling_data = self.test_modeling_suggestions_workflow(client, sample_csv_data)
        suggestions = modeling_data["suggestions"]
        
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
            
            override_response = client.post(
                "/api/v1/modeling/apply-override",
                json=override_request,
                params={"suggestions_data": json.dumps(suggestions)}
            )
            
            assert override_response.status_code == 200
            override_data = override_response.json()
            
            # Validate override response
            assert override_data["success"] is True
            assert "updated_suggestions" in override_data
            assert "override_applied" in override_data
            
            # Validate that override was applied
            updated_suggestions = override_data["updated_suggestions"]
            updated_fact_table = updated_suggestions["fact_tables"][0]
            assert updated_fact_table["table_name"] == "Custom_Orders_Fact"
            assert "profit_margin" in updated_fact_table["measures"]

    def test_grain_validation_workflow(self, client: TestClient, sample_csv_data: str):
        """Test grain validation workflow."""
        
        # Get modeling suggestions
        source_id, modeling_data = self.test_modeling_suggestions_workflow(client, sample_csv_data)
        suggestions = modeling_data["suggestions"]
        
        if suggestions["fact_tables"]:
            fact_table = suggestions["fact_tables"][0]
            
            # Test grain validation
            grain_request = {
                "fact_table_name": fact_table["table_name"],
                "proposed_grain": ["order_id", "product_name"]
            }
            
            # Get profile data for validation
            profile_response = client.post(
                "/api/v1/profiling/analyze",
                json={"source_id": source_id, "name": "Profile for Grain"}
            )
            profile_data = profile_response.json()
            
            grain_response = client.post(
                "/api/v1/modeling/validate-grain",
                json=grain_request,
                params={"profile_data": json.dumps(profile_data)}
            )
            
            assert grain_response.status_code == 200
            grain_data = grain_response.json()
            
            # Validate grain validation response
            assert "is_valid" in grain_data
            assert "confidence_score" in grain_data
            assert "reasoning" in grain_data
            assert "grain_analysis" in grain_data

    def test_star_schema_generation_workflow(self, client: TestClient, sample_csv_data: str):
        """Test star schema generation workflow."""
        
        # Get modeling suggestions
        source_id, modeling_data = self.test_modeling_suggestions_workflow(client, sample_csv_data)
        suggestions = modeling_data["suggestions"]
        
        # Generate star schema
        schema_request = {
            "fact_tables": suggestions["fact_tables"],
            "dimensions": suggestions["dimensions"],
            "schema_name": "Retail Analytics Schema",
            "optimization_level": "standard"
        }
        
        schema_response = client.post(
            "/api/v1/modeling/generate-schema",
            json=schema_request
        )
        
        assert schema_response.status_code == 200
        schema_data = schema_response.json()
        
        # Validate schema generation response
        assert "schema_id" in schema_data
        assert "schema" in schema_data
        assert schema_data["schema"]["schema_name"] == "Retail Analytics Schema"
        
        schema_id = schema_data["schema_id"]
        
        # Test schema retrieval
        retrieve_response = client.get(f"/api/v1/modeling/{schema_id}/schema")
        
        assert retrieve_response.status_code == 200
        retrieved_data = retrieve_response.json()
        
        # Validate retrieved schema
        assert retrieved_data["schema_id"] == schema_id
        assert retrieved_data["schema"]["schema_name"] == "Retail Analytics Schema"
        assert "fact_tables" in retrieved_data["schema"]
        assert "dimensions" in retrieved_data["schema"]


class TestKPIWorkflow:
    """Test KPI creation and calculation workflow."""

    def test_kpi_suggestion_workflow(self, client: TestClient, sample_csv_data: str):
        """Test KPI suggestion workflow."""
        
        # First get modeling suggestions
        csv_file = io.BytesIO(sample_csv_data.encode('utf-8'))
        
        upload_response = client.post(
            "/api/v1/data-sources/upload",
            files={"file": ("orders.csv", csv_file, "text/csv")},
            params={"name": "Orders for KPI"}
        )
        
        source_id = upload_response.json()["id"]
        
        profile_response = client.post(
            "/api/v1/profiling/analyze",
            json={"source_id": source_id, "name": "Orders Profile"}
        )
        
        profile_data = profile_response.json()
        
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
        
        suggestions = modeling_response.json()["suggestions"]
        
        # Generate KPI suggestions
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
        
        # Validate KPI suggestions structure
        assert "kpi_collection" in kpi_data
        assert "suggestion_count" in kpi_data
        assert kpi_data["suggestion_count"] > 0
        
        kpi_collection = kpi_data["kpi_collection"]
        assert "basic_kpis" in kpi_collection
        
        # Validate basic KPI suggestions
        if kpi_collection["basic_kpis"]:
            basic_kpi = kpi_collection["basic_kpis"][0]
            assert "kpi_name" in basic_kpi
            assert "calculation_type" in basic_kpi
            assert "measure_column" in basic_kpi
            assert "description" in basic_kpi
        
        return kpi_data

    def test_custom_kpi_definition_workflow(self, client: TestClient):
        """Test custom KPI definition workflow."""
        
        # Define custom KPI
        custom_kpi_request = {
            "kpi_name": "Average Order Value",
            "description": "Average value of orders in the system",
            "calculation_logic": {
                "type": "custom",
                "formula": "SUM(amount) / COUNT(order_id)",
                "measures": ["amount", "order_id"],
                "filters": [],
                "grouping": []
            },
            "business_context": "Key metric for revenue analysis",
            "target_value": 150.0,
            "format": {
                "type": "currency",
                "decimal_places": 2,
                "prefix": "$"
            }
        }
        
        define_response = client.post(
            "/api/v1/kpis/define",
            json=custom_kpi_request
        )
        
        assert define_response.status_code == 200
        define_data = define_response.json()
        
        # Validate KPI definition response
        assert "kpi_id" in define_data
        assert define_data["kpi_name"] == "Average Order Value"
        assert define_data["status"] == "defined"
        
        kpi_id = define_data["kpi_id"]
        
        # Test KPI SQL generation
        sql_response = client.get(f"/api/v1/kpis/{kpi_id}/sql")
        
        assert sql_response.status_code == 200
        sql_data = sql_response.json()
        
        # Validate SQL generation
        assert "sql_query" in sql_data
        assert "query_explanation" in sql_data
        assert "SUM" in sql_data["sql_query"]
        assert "COUNT" in sql_data["sql_query"]
        
        return kpi_id

    def test_kpi_calculation_workflow(self, client: TestClient, sample_csv_data: str):
        """Test KPI calculation workflow."""
        
        # First define a KPI
        kpi_id = self.test_custom_kpi_definition_workflow(client)
        
        # Upload sample data for calculation
        csv_file = io.BytesIO(sample_csv_data.encode('utf-8'))
        
        upload_response = client.post(
            "/api/v1/data-sources/upload",
            files={"file": ("orders.csv", csv_file, "text/csv")},
            params={"name": "Orders for KPI Calc"}
        )
        
        source_id = upload_response.json()["id"]
        
        # Calculate KPI
        calc_request = {
            "source_id": source_id,
            "filters": {},
            "date_range": {
                "start_date": "2024-01-01",
                "end_date": "2024-12-31"
            }
        }
        
        calc_response = client.post(
            f"/api/v1/kpis/{kpi_id}/calculate",
            json=calc_request
        )
        
        assert calc_response.status_code == 200
        calc_data = calc_response.json()
        
        # Validate calculation response
        assert "calculation_id" in calc_data
        assert "status" in calc_data
        assert calc_data["status"] in ["completed", "processing"]
        
        calculation_id = calc_data["calculation_id"]
        
        # Get calculation results
        results_response = client.get(f"/api/v1/kpis/{kpi_id}/results?calculation_id={calculation_id}")
        
        assert results_response.status_code == 200
        results_data = results_response.json()
        
        # Validate results structure
        assert "kpi_value" in results_data
        assert "calculation_timestamp" in results_data
        assert "data_points" in results_data


class TestVisualizationWorkflow:
    """Test visualization rendering and filtering workflow."""

    def test_visualization_suggestion_workflow(self, client: TestClient):
        """Test visualization suggestion workflow."""
        
        # Get KPI data first
        kpi_data = TestKPIWorkflow().test_kpi_suggestion_workflow(client, 
            """order_id,amount,quantity
1,100.50,2
2,200.00,1
3,150.75,3""")
        
        # Generate visualization suggestions
        viz_request = {
            "kpi_data": kpi_data["kpi_collection"],
            "chart_preferences": {
                "preferred_types": ["bar", "line", "table"],
                "color_scheme": "default",
                "responsive": True
            }
        }
        
        viz_response = client.post(
            "/api/v1/visualizations/suggest",
            json=viz_request
        )
        
        assert viz_response.status_code == 200
        viz_data = viz_response.json()
        
        # Validate visualization suggestions
        assert "suggestions" in viz_data
        assert len(viz_data["suggestions"]) > 0
        
        # Validate suggestion structure
        suggestion = viz_data["suggestions"][0]
        assert "chart_type" in suggestion
        assert "configuration" in suggestion
        assert "reasoning" in suggestion
        
        return viz_data

    def test_visualization_rendering_workflow(self, client: TestClient):
        """Test visualization rendering workflow."""
        
        # Get visualization suggestions
        viz_data = self.test_visualization_suggestion_workflow(client)
        suggestion = viz_data["suggestions"][0]
        
        # Render visualization
        render_request = {
            "chart_type": suggestion["chart_type"],
            "configuration": suggestion["configuration"],
            "data": {
                "labels": ["Q1", "Q2", "Q3", "Q4"],
                "datasets": [{
                    "label": "Revenue",
                    "data": [1000, 1200, 1100, 1300],
                    "backgroundColor": "rgba(54, 162, 235, 0.2)",
                    "borderColor": "rgba(54, 162, 235, 1)"
                }]
            }
        }
        
        render_response = client.post(
            "/api/v1/visualizations/render",
            json=render_request
        )
        
        assert render_response.status_code == 200
        render_data = render_response.json()
        
        # Validate rendering response
        assert "visualization_id" in render_data
        assert "chart_config" in render_data
        assert "status" in render_data
        assert render_data["status"] == "rendered"
        
        return render_data["visualization_id"]

    def test_visualization_filtering_workflow(self, client: TestClient):
        """Test visualization filtering workflow."""
        
        # Get rendered visualization
        viz_id = self.test_visualization_rendering_workflow(client)
        
        # Apply filters
        filter_request = {
            "filters": {
                "date_range": {
                    "start": "2024-01-01",
                    "end": "2024-06-30"
                },
                "category": ["Electronics", "Furniture"],
                "region": "North"
            },
            "grouping": ["category"],
            "sorting": {
                "field": "amount",
                "direction": "desc"
            }
        }
        
        filter_response = client.post(
            f"/api/v1/visualizations/filter",
            json=filter_request,
            params={"visualization_id": viz_id}
        )
        
        assert filter_response.status_code == 200
        filter_data = filter_response.json()
        
        # Validate filtering response
        assert "filtered_data" in filter_data
        assert "applied_filters" in filter_data
        assert "data_summary" in filter_data
        
        # Validate that filters were applied
        applied_filters = filter_data["applied_filters"]
        assert "date_range" in applied_filters
        assert "category" in applied_filters
        assert "region" in applied_filters


if __name__ == "__main__":
    pytest.main([__file__, "-v"])