"""
Pytest configuration and fixtures for Analytics Wireframe Studio tests.
"""

import pytest
from fastapi.testclient import TestClient
from hypothesis import settings

from app.main import app

# Configure Hypothesis for property-based testing
settings.register_profile("default", max_examples=3, deadline=5000)
settings.load_profile("default")


@pytest.fixture
def client():
    """Create a test client for the FastAPI application."""
    return TestClient(app)


@pytest.fixture
def sample_csv_data():
    """Sample CSV data for testing."""
    return """id,name,age,salary,department
1,John Doe,30,50000,Engineering
2,Jane Smith,25,45000,Marketing
3,Bob Johnson,35,60000,Engineering
4,Alice Brown,28,48000,Sales
5,Charlie Wilson,32,55000,Engineering"""


@pytest.fixture
def sample_excel_data():
    """Sample Excel-like data structure for testing."""
    return {
        'Sheet1': [
            ['id', 'product', 'price', 'category'],
            [1, 'Laptop', 999.99, 'Electronics'],
            [2, 'Mouse', 29.99, 'Electronics'],
            [3, 'Desk', 299.99, 'Furniture'],
            [4, 'Chair', 199.99, 'Furniture']
        ]
    }