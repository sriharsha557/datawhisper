#!/usr/bin/env python3
"""
Debug script to see raw LLM responses.
"""

import asyncio
import json
from app.services.groq_service import groq_service

async def test_llm_debug():
    """Debug LLM responses."""
    print("Debugging LLM Responses")
    print("=" * 25)
    
    if not groq_service.is_available():
        print("❌ GROQ service not available")
        return
    
    try:
        # Test fact table suggestions with debug
        print("\n🔍 Testing Fact Table Suggestions (Debug)...")
        dataset_info = {
            "source_name": "sample_orders",
            "row_count": 1000,
            "column_count": 5,
            "data_quality_score": 85.5
        }
        
        column_profiles = {
            "order_id": {
                "data_type": "numeric",
                "null_percentage": 0.0,
                "unique_count": 1000,
                "cardinality_level": "high",
                "sample_values": ["1", "2", "3", "4", "5"]
            },
            "order_amount": {
                "data_type": "numeric", 
                "null_percentage": 0.5,
                "unique_count": 800,
                "cardinality_level": "high",
                "sample_values": ["99.99", "149.50", "75.25"]
            },
            "customer_id": {
                "data_type": "numeric",
                "null_percentage": 0.0,
                "unique_count": 200,
                "cardinality_level": "medium",
                "sample_values": ["101", "102", "103"]
            }
        }
        
        # Get the prompt template
        from app.services.groq_service import PromptType
        prompt_template = groq_service.prompt_templates[PromptType.FACT_TABLE_DETECTION]
        
        # Format the prompt
        prompt = prompt_template.format(
            dataset_info=json.dumps(dataset_info, indent=2),
            column_profiles=json.dumps(column_profiles, indent=2)
        )
        
        print("Prompt being sent to LLM:")
        print("-" * 40)
        print(prompt[:500] + "..." if len(prompt) > 500 else prompt)
        print("-" * 40)
        
        # Make direct API call
        response = await groq_service._make_api_call(prompt)
        raw_content = response.choices[0].message.content
        
        print("\nRaw LLM Response:")
        print("-" * 40)
        print(raw_content)
        print("-" * 40)
        
        # Try to parse as JSON
        try:
            parsed = json.loads(raw_content)
            print("\nParsed JSON:")
            print(json.dumps(parsed, indent=2))
        except json.JSONDecodeError as e:
            print(f"\n❌ JSON Parse Error: {e}")
            print("Response is not valid JSON")
        
        # Test the full service method
        print("\n🔍 Testing Full Service Method...")
        fact_response = await groq_service.suggest_fact_tables(dataset_info, column_profiles)
        print(f"Service Response:")
        print(f"  Content: {fact_response.content[:200]}...")
        print(f"  Confidence: {fact_response.confidence_score}")
        print(f"  Suggestions Count: {len(fact_response.suggestions)}")
        print(f"  Reasoning: {fact_response.reasoning}")
        
        print("\n✅ Debug test completed!")
        
    except Exception as e:
        print(f"❌ Error during debug: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_llm_debug())