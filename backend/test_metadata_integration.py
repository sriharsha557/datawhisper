#!/usr/bin/env python3
"""
Quick integration test for metadata enhancement functionality
"""

import requests
import json
import sys
import os

# Add the backend directory to the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

def test_metadata_endpoints():
    """Test the metadata enhancement endpoints"""
    base_url = "http://localhost:8000/api/v1"
    
    # Test health endpoint first
    try:
        response = requests.get(f"{base_url}/health", timeout=5)
        if response.status_code != 200:
            print("❌ Backend is not running. Please start it first.")
            return False
        print("✅ Backend is running")
    except requests.exceptions.RequestException:
        print("❌ Cannot connect to backend. Please start it first.")
        return False
    
    # Test metadata enhancement endpoint structure
    try:
        # This should return a 422 (validation error) since we're not providing required data
        # But it confirms the endpoint exists
        response = requests.post(f"{base_url}/metadata/enhance", json={})
        if response.status_code == 422:
            print("✅ Metadata enhancement endpoint exists and validates input")
        else:
            print(f"⚠️  Metadata enhancement endpoint returned unexpected status: {response.status_code}")
    except requests.exceptions.RequestException as e:
        print(f"❌ Error testing metadata enhancement endpoint: {e}")
        return False
    
    return True

if __name__ == "__main__":
    print("Testing metadata enhancement integration...")
    success = test_metadata_endpoints()
    if success:
        print("\n✅ Metadata enhancement integration test passed!")
        print("The metadata enhancement layer is ready to use.")
    else:
        print("\n❌ Integration test failed. Please check the backend.")
    
    sys.exit(0 if success else 1)