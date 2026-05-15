#!/usr/bin/env python3
"""
Test script for modeling API endpoints.
"""

import asyncio
import json
import sys
import os
from datetime import datetime

# Add the backend directory to the Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import httpx


async def test_modeling_api():
    """Test the modeling API endpoints."""
    print("Testing Modeling API Endpoints")
    print("=" * 50)
    
    base_url = "http://localhost:8000/api/v1/modeling"
    
    async with httpx.AsyncClient() as client:
        # Test 1: Health check
        print("\n1. Testing health check...")
        try:
            response = await client.get(f"{base_url}/health")
            if response.status_code == 200:
                health_data = response.json()
                print(f"   ✓ Health check passed")
                print(f"   - Status: {health_data['status']}")
                print(f"   - LLM Available: {health_data['llm_available']}")
                print(f"   - Features: {list(health_data['features'].keys())}")
            else:
                print(f"   ✗ Health check failed: {response.status_code}")
        except Exception as e:
            print(f"   ✗ Health check error: {str(e)}")
        
        # Test 2: User override
        print("\n2. Testing user override...")
        try:
            override_request = {
                "override_type": "fact_table",
                "original_suggestion": {
                    "table_name": "orders",
                    "measures": ["amount"],
                    "potential_grain": ["order_id"]
                },
                "user_modification": {
                    "table_name": "sales_fact",
                    "measures": ["amount", "quantity"],
                    "business_context": "User-defined sales fact table"
                },
                "user_reasoning": "Renamed for clarity and added quantity measure",
                "confidence_impact": 0.1
            }
            
            response = await client.post(
                f"{base_url}/apply-override",
                json=override_request,
                params={"suggestions_data": "{}"}
            )
            
            if response.status_code == 200:
                override_data = response.json()
                print(f"   ✓ User override applied successfully")
                print(f"   - Success: {override_data['success']}")
                print(f"   - New confidence: {override_data.get('new_confidence', 'N/A')}")
                print(f"   - Message: {override_data['message']}")
            else:
                print(f"   ✗ User override failed: {response.status_code}")
                print(f"   - Error: {response.text}")
        except Exception as e:
            print(f"   ✗ User override error: {str(e)}")
        
        # Test 3: Grain validation
        print("\n3. Testing grain validation...")
        try:
            grain_request = {
                "fact_table_name": "sales_fact",
                "proposed_grain": ["order_id", "product_id"]
            }
            
            response = await client.post(
                f"{base_url}/validate-grain",
                json=grain_request,
                params={"profile_data": "{}"}
            )
            
            if response.status_code == 200:
                grain_data = response.json()
                print(f"   ✓ Grain validation completed")
                print(f"   - Is valid: {grain_data['is_valid']}")
                print(f"   - Confidence: {grain_data['confidence_score']:.2f}")
                print(f"   - Errors: {len(grain_data['validation_errors'])}")
                print(f"   - Warnings: {len(grain_data['validation_warnings'])}")
                print(f"   - Reasoning: {grain_data['reasoning'][:100]}...")
            else:
                print(f"   ✗ Grain validation failed: {response.status_code}")
                print(f"   - Error: {response.text}")
        except Exception as e:
            print(f"   ✗ Grain validation error: {str(e)}")
        
        # Test 4: Schema refinement suggestions
        print("\n4. Testing schema refinement suggestions...")
        try:
            refinement_request = {
                "schema_name": "sales_schema",
                "fact_tables": [
                    {
                        "name": "sales_fact",
                        "measures": ["amount", "quantity"],
                        "grain": ["order_id", "product_id"]
                    }
                ],
                "dimension_tables": [
                    {
                        "name": "product_dim",
                        "primary_key": "product_id",
                        "attributes": ["product_name", "category"]
                    }
                ]
            }
            
            response = await client.post(
                f"{base_url}/suggest-refinements",
                json=refinement_request,
                params={"profile_data": "{}"}
            )
            
            if response.status_code == 200:
                refinement_data = response.json()
                print(f"   ✓ Schema refinement suggestions generated")
                print(f"   - Total suggestions: {refinement_data['total_suggestions']}")
                for i, suggestion in enumerate(refinement_data['suggestions'][:2]):  # Show first 2
                    print(f"   - Suggestion {i+1}: {suggestion['refinement_type']}")
                    print(f"     Target: {suggestion['target_element']}")
                    print(f"     Confidence: {suggestion['confidence_score']:.2f}")
            else:
                print(f"   ✗ Schema refinement failed: {response.status_code}")
                print(f"   - Error: {response.text}")
        except Exception as e:
            print(f"   ✗ Schema refinement error: {str(e)}")
        
        # Test 5: Modeling decision explanation
        print("\n5. Testing modeling decision explanation...")
        try:
            explanation_request = {
                "decision_type": "complete_model",
                "context": {
                    "user_requested": True,
                    "analysis_type": "comprehensive"
                }
            }
            
            response = await client.post(
                f"{base_url}/explain-decisions",
                json=explanation_request,
                params={"suggestions_data": "{}"}
            )
            
            if response.status_code == 200:
                explanation_data = response.json()
                print(f"   ✓ Modeling decision explanation generated")
                print(f"   - Explanation length: {explanation_data['explanation_length']} characters")
                print(f"   - Generated by: {explanation_data['generated_by']}")
                print(f"   - First 150 characters: {explanation_data['explanation'][:150]}...")
            else:
                print(f"   ✗ Decision explanation failed: {response.status_code}")
                print(f"   - Error: {response.text}")
        except Exception as e:
            print(f"   ✗ Decision explanation error: {str(e)}")
    
    print("\n" + "=" * 50)
    print("Modeling API Testing Complete!")


if __name__ == "__main__":
    asyncio.run(test_modeling_api())