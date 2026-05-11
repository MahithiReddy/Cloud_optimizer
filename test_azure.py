#!/usr/bin/env python3
"""Test Azure OpenAI configuration"""

import os
from dotenv import load_dotenv

# Load environment
load_dotenv()

# Test Azure credentials are loaded
api_key = os.getenv('AZURE_OPENAI_API_KEY')
endpoint = os.getenv('AZURE_OPENAI_ENDPOINT')
deployment = os.getenv('AZURE_OPENAI_DEPLOYMENT_NAME')

print("=" * 50)
print("AZURE CONFIGURATION TEST")
print("=" * 50)
print(f" API Key found: {bool(api_key)}")
print(f" Endpoint found: {bool(endpoint)}")
print(f" Deployment found: {bool(deployment)}")

if api_key and endpoint:
    from openai import AzureOpenAI
    try:
        client = AzureOpenAI(
            api_key=api_key,
            api_version="2024-02-01",
            azure_endpoint=endpoint
        )
        print("\n Azure OpenAI Client Created Successfully!")
        print(f"  Endpoint: {endpoint}")
        print(f"  Deployment: {deployment}")
        
        # Test the model with a real prompt
        print("\n" + "=" * 50)
        print("TESTING MODEL WITH REAL PROMPT")
        print("=" * 50)
        
        test_prompt = "Analyze this AWS infrastructure data and suggest 2 cost optimization opportunities: CPU utilization is 25%, daily cost is $150, and carbon footprint is 80kg CO2. Return response as JSON."
        
        print(f"\nSending test prompt to model...")
        print(f"Prompt: {test_prompt[:80]}...\n")
        
        response = client.chat.completions.create(
            model=deployment,
            messages=[
                {"role": "system", "content": "You are an AWS optimization expert. Respond with valid JSON."},
                {"role": "user", "content": test_prompt}
            ],
            max_tokens=500,
            temperature=1.0
        )
        
        response_text = response.choices[0].message.content
        print(" Response received from Azure OpenAI:")
        print("-" * 50)
        print(response_text)
        print("-" * 50)
        
        print("\n MODEL IS WORKING PERFECTLY!")
        print(f"   Tokens used: {response.usage.prompt_tokens + response.usage.completion_tokens}")
        
    except Exception as e:
        print(f"\n Error: {e}")
        print(f"Details: {type(e).__name__}")
else:
    print("\n Missing credentials")
