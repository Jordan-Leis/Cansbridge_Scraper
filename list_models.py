#!/usr/bin/env python3
"""
Script to list available Gemini models and find the right one for generateContent.
"""
import os
import sys
from dotenv import load_dotenv
from google import genai

# Load environment
load_dotenv()

api_key = os.getenv('GEMINI_API_KEY')
if not api_key:
    print("Error: GEMINI_API_KEY not found in .env file")
    sys.exit(1)

print("Connecting to Gemini API...")
client = genai.Client(api_key=api_key)

print("\n" + "="*70)
print("Available Gemini Models")
print("="*70 + "\n")

try:
    # List all models
    models = client.models.list()
    
    generateContent_models = []
    
    for model in models:
        print(f"Model: {model.name}")
        print(f"  Display Name: {model.display_name}")
        print(f"  Description: {model.description[:100]}..." if len(model.description) > 100 else f"  Description: {model.description}")
        
        # Check if it supports generateContent
        if hasattr(model, 'supported_generation_methods'):
            methods = model.supported_generation_methods
            print(f"  Supported Methods: {', '.join(methods)}")
            
            if 'generateContent' in methods:
                generateContent_models.append(model.name)
                print(f"  ✓ Supports generateContent")
        
        print()
    
    print("="*70)
    print("Models that support generateContent:")
    print("="*70)
    for model_name in generateContent_models:
        print(f"  • {model_name}")
    
    if generateContent_models:
        print(f"\n✅ Recommended model to use: {generateContent_models[0]}")
    else:
        print("\n⚠️  No models found that support generateContent")
        
except Exception as e:
    print(f"Error listing models: {e}")
    import traceback
    traceback.print_exc()
