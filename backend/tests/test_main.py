"""
Tests for the main FastAPI application.
"""

import pytest
from fastapi.testclient import TestClient


def test_root_endpoint(client: TestClient):
    """Test the root endpoint returns correct response."""
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["message"] == "Analytics Wireframe Studio API"
    assert data["version"] == "1.0.0"
    assert data["status"] == "healthy"


def test_health_check_endpoint(client: TestClient):
    """Test the health check endpoint."""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["service"] == "analytics-wireframe-studio"
    assert data["version"] == "1.0.0"