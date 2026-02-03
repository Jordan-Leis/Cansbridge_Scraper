
import time
import os
import json
from google import genai
from dotenv import load_dotenv

load_dotenv()

api_key = os.getenv('GEMINI_API_KEY')
if not api_key:
    print("No API key found. Please set GEMINI_API_KEY.")
    exit(1)

client = genai.Client(api_key=api_key)

companies = [
    "Anthropic",
    "Databricks",
    "Stripe",
    "Canva",
    "SpaceX"
]

def single_enrich(company):
    prompt = f"""Research this company: {company} (current state)

Determine:
1. Primary industry
2. Company tier/quality
3. Brief description
4. Relevant career fields

Respond in JSON."""
    
    start = time.time()
    try:
        response = client.models.generate_content(
            model='gemini-2.5-flash',
            contents=prompt,
            config={'tools': [{'google_search': {}}]}
        )
        duration = time.time() - start
        return duration, response.text
    except Exception as e:
        return 0, str(e)

def batch_enrich(company_list):
    prompt = f"""Research these companies: {', '.join(company_list)} (current state)

For EACH company, determine:
1. Primary industry
2. Company tier/quality
3. Brief description
4. Relevant career fields

Respond in a JSON LIST of objects, where each object contains the company name and the details.
Exampel format:
[
  {{ "name": "Company A", "industry": "...", ... }},
  ...
]"""
    
    start = time.time()
    try:
        response = client.models.generate_content(
            model='gemini-2.5-flash',
            contents=prompt,
            config={'tools': [{'google_search': {}}]}
        )
        duration = time.time() - start
        return duration, response.text
    except Exception as e:
        return 0, str(e)

print(f"Testing Single Requests for {len(companies)} companies...")
total_single_time = 0
for company in companies:
    dur, res = single_enrich(company)
    print(f"  {company}: {dur:.2f}s")
    total_single_time += dur
print(f"Total Single Time: {total_single_time:.2f}s")

print(f"\nTesting Batch Request for {len(companies)} companies...")
batch_dur, batch_res = batch_enrich(companies)
print(f"Batch Time: {batch_dur:.2f}s")

print(f"\nSpeedup: {total_single_time / batch_dur:.1f}x")
print("Batch Response Preview:", batch_res[:200].replace('\n', ' '))
