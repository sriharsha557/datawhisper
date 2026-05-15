"""
Basic test to verify data source and profiling endpoints work.
"""

import pytest
from fastapi.testclient import TestClient
from app.main import app
import io
import pandas as pd

client = TestClient(app)


def test_health_check():
    """Test basic health check."""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_data_sources_health():
    """Test data sources service health check."""
    response = client.get("/api/v1/data-sources/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["service"] == "data-sources"


def test_profiling_health():
    """Test profiling service health check."""
    response = client.get("/api/v1/profiling/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["service"] == "profiling"


def test_list_data_sources_empty():
    """Test listing data sources when empty."""
    response = client.get("/api/v1/data-sources/")
    assert response.status_code == 200
    assert response.json() == []


def test_upload_csv_file():
    """Test uploading a CSV file."""
    # Create a simple CSV file
    csv_content = "name,age,city\nAlice,30,NYC\nBob,25,LA\nCharlie,35,Chicago"
    
    response = client.post(
        "/api/v1/data-sources/upload",
        files={"file": ("test.csv", io.BytesIO(csv_content.encode()), "text/csv")},
        params={"name": "test_data"}
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "test_data"
    assert data["source_type"] == "file"
    assert data["file_type"] == "csv"
    assert data["row_count"] == 3
    assert data["column_count"] == 3
    assert data["status"] == "ready"
    
    return data["id"]


def test_upload_empty_file():
    """Test uploading an empty file."""
    response = client.post(
        "/api/v1/data-sources/upload",
        files={"file": ("empty.csv", io.BytesIO(b""), "text/csv")}
    )
    
    assert response.status_code == 400
    data = response.json()
    assert "error" in data
    assert "empty" in data["error"].lower()


def test_upload_invalid_file():
    """Test uploading an invalid file."""
    response = client.post(
        "/api/v1/data-sources/upload",
        files={"file": ("invalid.txt", io.BytesIO(b"random binary data"), "text/plain")}
    )
    
    assert response.status_code == 400
    data = response.json()
    assert "error" in data


def test_get_data_source():
    """Test getting data source information."""
    # First upload a file
    csv_content = "name,age\nAlice,30\nBob,25"
    response = client.post(
        "/api/v1/data-sources/upload",
        files={"file": ("test.csv", io.BytesIO(csv_content.encode()), "text/csv")},
        params={"name": "test_source"}
    )
    
    source_id = response.json()["id"]
    
    # Get the source
    response = client.get(f"/api/v1/data-sources/{source_id}")
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == source_id
    assert data["name"] == "test_source"
    assert data["source_type"] == "file"


def test_get_nonexistent_source():
    """Test getting a nonexistent data source."""
    response = client.get("/api/v1/data-sources/nonexistent")
    assert response.status_code == 404
    data = response.json()
    assert "error" in data


def test_data_preview():
    """Test getting data preview."""
    # First upload a file
    csv_content = "name,age,city\nAlice,30,NYC\nBob,25,LA\nCharlie,35,Chicago"
    response = client.post(
        "/api/v1/data-sources/upload",
        files={"file": ("test.csv", io.BytesIO(csv_content.encode()), "text/csv")},
        params={"name": "preview_test"}
    )
    
    source_id = response.json()["id"]
    
    # Get preview
    response = client.get(f"/api/v1/profiling/{source_id}/preview")
    assert response.status_code == 200
    data = response.json()
    assert data["source_id"] == source_id
    assert data["row_count"] == 3
    assert data["column_count"] == 3
    assert len(data["columns"]) == 3
    assert len(data["rows"]) == 3
    assert data["total_rows_in_source"] == 3


def test_data_preview_limit():
    """Test data preview with limit."""
    # Create a larger CSV
    rows = ["name,age"] + [f"Person{i},{20+i}" for i in range(100)]
    csv_content = "\n".join(rows)
    
    response = client.post(
        "/api/v1/data-sources/upload",
        files={"file": ("large.csv", io.BytesIO(csv_content.encode()), "text/csv")},
        params={"name": "large_data"}
    )
    
    source_id = response.json()["id"]
    
    # Get preview with limit
    response = client.get(f"/api/v1/profiling/{source_id}/preview?limit=10")
    assert response.status_code == 200
    data = response.json()
    assert data["row_count"] == 10
    assert data["total_rows_in_source"] == 100


def test_analyze_profile():
    """Test data profiling analysis."""
    # First upload a file
    csv_content = "name,age,city\nAlice,30,NYC\nBob,25,LA\nCharlie,35,Chicago"
    response = client.post(
        "/api/v1/data-sources/upload",
        files={"file": ("test.csv", io.BytesIO(csv_content.encode()), "text/csv")},
        params={"name": "profile_test"}
    )
    
    source_id = response.json()["id"]
    
    # Analyze profile
    response = client.post(
        "/api/v1/profiling/analyze",
        json={"source_id": source_id, "name": "test_profile"}
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["source_id"] == source_id
    assert data["row_count"] == 3
    assert data["column_count"] == 3
    assert len(data["columns"]) == 3
    assert data["status"] == "completed"
    
    # Check column profiles
    for col in data["columns"]:
        assert "name" in col
        assert "data_type" in col
        assert "null_percentage" in col
        assert "cardinality" in col


def test_analyze_nonexistent_source():
    """Test profiling a nonexistent source."""
    response = client.post(
        "/api/v1/profiling/analyze",
        json={"source_id": "nonexistent"}
    )
    
    assert response.status_code == 404
    data = response.json()
    assert "error" in data


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
