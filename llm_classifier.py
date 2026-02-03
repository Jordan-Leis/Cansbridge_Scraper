"""
LLM-powered classification using Gemini API.
Optimized for free tier with rate limiting.
"""
from google import genai
from google.genai import types
import json
import time
from typing import List, Dict, Optional
import os


class LLMClassifier:
    """Classifies alumni using Gemini API."""
    
    def __init__(self, api_key: str, target_field: str = "SWE"):
        """
        Initialize classifier.
        
        Args:
            api_key: Gemini API key
            target_field: Career field to classify for
        """
        self.target_field = target_field
        
        # Initialize Genai client
        self.client = genai.Client(api_key=api_key)
        
        # Rate limiting (60 RPM with paid credits)
        self.requests_per_minute = 60
        self.last_request_time = 0
        self.request_count = 0
        self.minute_start = time.time()
    
    def classify_batch(self, alumni: List[Dict], prioritize_faang: bool = True) -> List[Dict]:
        """
        Classify a batch of alumni using Batch Prompting (10 at a time).
        """
        # Sort to prioritize FAANG/startup if requested
        if prioritize_faang:
            alumni = sorted(alumni, 
                          key=lambda x: (x.get('is_faang', False), x.get('is_startup', False), x.get('heuristic_score', 0)),
                          reverse=True)
        
        total = len(alumni)
        print(f"Classifying {total} alumni in batches of 10...")
        
        classified = []
        chunk_size = 10
        chunks = [alumni[i:i + chunk_size] for i in range(0, total, chunk_size)]
        
        for i, batch in enumerate(chunks):
            self._rate_limit()
            
            print(f"Processing batch {i+1}/{len(chunks)} ({len(batch)} candidates)...")
            
            # 1. Build Batch Prompt
            batch_results = self._classify_batch_prompt(batch)
            
            # 2. Map results back to people
            for person in batch:
                # Find result for this person by Name
                # (Simple matching by name, or use index if prompt respects order)
                # Let's assume prompt returns list in order or we look up by name.
                p_name = person.get('Name', 'Unknown')
                
                # Default empty result
                result = {
                    'match': False,
                    'confidence': 0,
                    'reasoning': 'Batch processing error or missing',
                    'achievement': ''
                }
                
                # Look up in results
                if p_name in batch_results:
                    result = batch_results[p_name]
                
                person['llm_match'] = result['match']
                person['llm_confidence'] = result['confidence']
                person['llm_reasoning'] = result['reasoning']
                person['achievement'] = result.get('achievement', '')
                
                classified.append(person)
                
                # Check match for console output
                if result['match']:
                     print(f"  ✓ MATCH: {p_name} ({result['confidence']}%)")
        
        return classified

    def _classify_batch_prompt(self, batch: List[Dict]) -> Dict[str, Dict]:
        """Send one prompt for a batch of candidates."""
        
        # Helper to format person text
        def format_person(p):
             return f"""
- ID: {p.get('Name')}
  - Cohort: {p.get('Cohort')} ({p.get('years_since_cohort')} yrs ago)
  - Internship: {p.get('Cansbridge Internship Company')} (Role: {p.get('Cansbridge Internship Role', 'Unknown')})
  - Current: {p.get('Current Position')} @ {p.get('Current Company')}
  - Degree: {p.get('Degree(s)')}
"""

        candidates_text = "\n".join([format_person(p) for p in batch])
        
        prompt = f"""Evaluate these Cansbridge fellows for networking potential in: Software Engineering & Technology.

CRITICAL: The user wants to connect primarily based on their ASIA INTERNSHIP relevance to Tech/SWE.

CANDIDATES:
{candidates_text}

For EACH candidate, determine if they are a "Match" (worth connecting with) based on:
1. Relevance of ASIA INTERNSHIP to Tech/SWE (High priority)
2. Cohort recency (Fresher = better)
3. Strength of current role

Return a JSON OBJECT where keys are the specific "ID" names provided above.
Format:
{{
  "Name of Candidate": {{
      "match": true/false,
      "confidence": 0-100,
      "reasoning": "brief reason",
      "achievement": "one key highlight"
  }},
  ...
}}
"""
        try:
            response = self.client.models.generate_content(
                model='gemini-2.5-flash',
                contents=prompt
            )
            
            text = response.text.replace('```json', '').replace('```', '').strip()
            data = json.loads(text)
            return data
            
        except Exception as e:
            print(f"Batch LLM Error: {e}")
            return {}
    
    def _classify_person(self, person: Dict) -> Dict:
        """Classify a single person."""
        prompt = self._build_classification_prompt(person)
        
        try:
            response = self.client.models.generate_content(
                model='gemini-2.5-flash',
                contents=prompt
            )
            result = self._parse_response(response.text)
        except Exception as e:
            print(f"Error classifying {person.get('Name', 'Unknown')}: {e}")
            result = {
                'match': False,
                'confidence': 0,
                'reasoning': f'Error: {str(e)}',
                'achievement': ''
            }
        
        return result
    
    def _build_classification_prompt(self, person: Dict) -> str:
        """Build internship-focused classification prompt for Gemini."""
        name = person.get('Name', 'Unknown')
        
        # PRIORITY: Internship data
        internship_company = person.get('Cansbridge Internship Company', 'N/A')
        cohort = person.get('Cohort', 'N/A')
        cohort_year = person.get('cohort_year')
        years_ago = person.get('years_since_cohort', '?')
        
        # Secondary: Current role
        current_position = person.get('Current Position', 'N/A')
        current_company = person.get('Current Company', 'N/A')
        
        # Background
        past_jobs = person.get('Past Jobs (Position @ Company)', 'N/A')
        degree = person.get('Degree(s)', 'N/A')
        fellowships = person.get('Other Fellowships/Programs', 'N/A')

        prompt = f"""Evaluate these Cansbridge fellows for networking potential in: Software Engineering & Technology.

CRITICAL CONTEXT: The user wants to connect with this person primarily to learn about 
their ASIA INTERNSHIP company and potentially get a referral. The internship placement 
is the most important factor for relevance.

Fellow Profile:
- Name: {name}
- Cohort: {cohort} ({years_ago} years ago)
- **ASIA INTERNSHIP**: {internship_company}
- Current Role: {current_position} @ {current_company}
- Past Jobs: {past_jobs}
- Degree: {degree}
- Fellowships: {fellowships}

Target Field: Software Engineering, Data Science, or Technical roles at Tech Companies.

Evaluation Tasks:
1. How relevant was their ASIA INTERNSHIP to Software Engineering/Tech? (Primary factor)
2. How recent is their cohort? ({years_ago} years ago - fresher = better connections)
3. How strong is their current position for additional networking value?
4. Overall: Is this person worth reaching out to for Tech connections/advice?

Respond in this exact JSON format (no markdown, just JSON):
{{
  "match": true or false,
  "confidence": 0-100,
  "reasoning": "1-2 sentences focusing on INTERNSHIP relevance and cohort recency",
  "achievement": "specific accomplishment from their internship OR current role to mention in outreach"
}}

IMPORTANT: Boost confidence for:
- Recent cohorts (2023-2024) - they have fresh connections
- Internships at top tech companies (FAANG, Unicorns)
- Fellows who stayed at their internship company (insider connections)"""
        
        return prompt
    
    def _parse_response(self, response_text: str) -> Dict:
        """Parse Gemini response."""
        try:
            # Try to extract JSON from response
            # Sometimes Gemini includes markdown code blocks
            response_text = response_text.strip()
            
            # Remove markdown code blocks if present
            if response_text.startswith('```'):
                lines = response_text.split('\n')
                response_text = '\n'.join(lines[1:-1])
            
            # Parse JSON
            data = json.loads(response_text)
            
            # Validate
            return {
                'match': bool(data.get('match', False)),
                'confidence': int(data.get('confidence', 0)),
                'reasoning': str(data.get('reasoning', '')),
                'achievement': str(data.get('achievement', ''))
            }
        except Exception as e:
            # Fallback parsing
            print(f"JSON parse error: {e}. Response: {response_text[:200]}")
            return {
                'match': False,
                'confidence': 0,
                'reasoning': f'Parse error: {str(e)}',
                'achievement': ''
            }
    
    def _rate_limit(self):
        """Implement rate limiting for free tier."""
        current_time = time.time()
        
        # Reset counter every minute
        if current_time - self.minute_start >= 60:
            self.request_count = 0
            self.minute_start = current_time
        
        # If we've hit the limit, wait
        if self.request_count >= self.requests_per_minute:
            sleep_time = 60 - (current_time - self.minute_start) + 1
            if sleep_time > 0:
                print(f"Rate limit. Sleeping {sleep_time:.1f}s...")
                time.sleep(sleep_time)
                self.request_count = 0
                self.minute_start = time.time()
        
        self.request_count += 1
