"""
Company intelligence using Gemini with Google Search grounding.
Automatically classifies companies and caches results.
"""
from google import genai
from google.genai import types
from typing import Dict, Optional, List, Tuple
import json
import os
from pathlib import Path
import time
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed

CACHE_FILE = 'data/company_cache.json'

class CompanyIntelligence:
    """Get company information using Gemini with grounding."""
    
    def __init__(self, api_key: str):
        """Initialize with Gemini API key."""
        self.client = genai.Client(api_key=api_key)
        self.cache = {}
        self.cache_lock = threading.Lock()  # Lock for cache operations
        self.load_cache()
        
        # Rate limiting
        self.requests_per_minute = 300  # Increased to ~300 RPM
        self.request_count = 0
        self.minute_start = time.time()
        self.rate_limit_lock = threading.Lock()  # Lock for rate limiting
    
    def load_cache(self):
        """Load cached company data."""
        os.makedirs('data', exist_ok=True)
        if os.path.exists(CACHE_FILE):
            try:
                with open(CACHE_FILE, 'r') as f:
                    self.cache = json.load(f)
                print(f"Loaded {len(self.cache)} cached companies")
            except Exception as e:
                print(f"Error loading cache: {e}")
                self.cache = {}
    
    def save_cache(self):
        """Save cache to disk."""
        try:
            with open(CACHE_FILE, 'w') as f:
                json.dump(self.cache, f, indent=2)
        except Exception as e:
            print(f"Error saving cache: {e}")
    
    def _rate_limit(self):
        """
        Enforce rate limiting (Non-blocking / Sleep outside lock).
        """
        sleep_duration = 0
        
        with self.rate_limit_lock:
            current_time = time.time()
            
            # Reset counter if a minute has passed
            if current_time - self.minute_start >= 60:
                self.request_count = 0
                self.minute_start = current_time
            
            # Check if we need to wait
            if self.request_count >= self.requests_per_minute:
                sleep_duration = 60 - (current_time - self.minute_start) + 0.5  # Buffer
                # We do NOT reset here; we wait then reset in next loop or let next call handle it.
                # Actually, simplest is to sleep then reset local state?
                # Better: just sleep, then return. The next call will reset.
            else:
                self.request_count += 1
        
        # SLEEP OUTSIDE THE LOCK
        if sleep_duration > 0:
            if sleep_duration > 1.0:
                print(f"Rate limit hit. Sleeping {sleep_duration:.1f}s...")
            time.sleep(sleep_duration)
            
            # After sleeping, we technically need to count this request.
            # Recursive call is safest way to retry acquiring a slot.
            self._rate_limit()
    
    def get_company_info(self, company_name: str, year: Optional[int] = None) -> Dict:
        """
        Get company information with caching.
        
        Args:
            company_name: Name of the company
            year: Optional year for historical context (e.g., cohort year)
            
        Returns:
            Dictionary with company information
        """
        if not company_name or company_name.strip() == '':
            return None
        
        # Skip generic terms
        generic_terms = ['unemployed', 'student', 'n/a', 'none', 'unknown', '']
        if company_name.lower().strip() in generic_terms:
            return None
        
        # Check cache
        cache_key = f"{company_name.lower().strip()}_{year or 'current'}"
        with self.cache_lock:
            if cache_key in self.cache:
                return self.cache[cache_key]
        
        # Query Gemini with grounding
        # print(f"Looking up: {company_name}" + (f" ({year})" if year else ""))
        info = self._query_gemini(company_name, year)
        
        # Cache the result
        if info:
            with self.cache_lock:
                self.cache[cache_key] = info
                # Only save periodically or at end to avoid IO bottleneck
        
        return info
    
    
    def _query_gemini_batch(self, company_tuples: List[Tuple[str, Optional[int]]]) -> Dict:
        """
        Query Gemini for multiple companies at once.
        Returns: { 'company_key': info_dict, ... }
        """
        self._rate_limit()
        
        # Deduplicate names for the prompt
        unique_reqs = []
        seen = set()
        for name, year in company_tuples:
            key = f"{name}_{year}"
            if key not in seen:
                unique_reqs.append((name, year))
                seen.add(key)
        
        # Construct Prompt
        company_list_str = "\n".join([f"- {name} (Context: {year or 'Current'})" for name, year in unique_reqs])
        
        prompt = f"""Research these companies and classify them for recruitment targeting:

{company_list_str}

For EACH company, return a JSON object with these exact keys:
1. "name": Company name from list
2. "industry": Primary industry
3. "tier": faang | unicorn | established | startup | agency | unknown
4. "description": 1 sentence summary
5. "fits": Object with High/Med/Low/None scores for:
   - "Tech": (Is it a technology company or hiring engineers?)

Example Fit: "Tech": "High" (for Google), "Tech": "Low" (for a Law Firm)

Respond with a JSON LIST of objects.
"""

        try:
            response = self.client.models.generate_content(
                model='gemini-2.5-flash',
                contents=prompt,
                config={'tools': [{'google_search': {}}]}
            )
            
            return self._parse_batch_response(response.text, unique_reqs)
            
        except Exception as e:
            print(f"Batch Query Error: {e}")
            return {}

    def _parse_batch_response(self, text: str, requested: List) -> Dict:
        """Parse batch JSON response."""
        results = {}
        try:
            if text.startswith('```'):
                text = text.split('\n', 1)[1]
                if text.endswith('```'):
                    text = text.rsplit('\n', 1)[0]
            
            data = json.loads(text)
            if not isinstance(data, list):
                if isinstance(data, dict) and 'companies' in data:
                    data = data['companies']
                else:
                    data = [data]
            
            # Map by normalized name
            lookup = {d.get('name', '').lower().strip(): d for d in data}
            
            for name, year in requested:
                key = f"{name.lower().strip()}_{year or 'current'}"
                cache_key = f"{name.lower().strip()}_{year or 'current'}"
                
                # Find best match
                match = lookup.get(name.lower().strip())
                if not match:
                    # Fuzzy fallback or just empty
                    match = {}
                
                info = {
                    'industry': match.get('industry', 'unknown'),
                    'tier': match.get('tier', 'unknown'),
                    'description': match.get('description', name),
                    'fits': match.get('fits', {}), # Store the fits!
                    'confidence': 0.8 if match else 0.0
                }
                results[cache_key] = info
                
        except Exception as e:
            print(f"Parse Error: {e}")
            
        return results
    
    def _parse_response(self, response_text: str) -> Dict:
        """Parse JSON response from Gemini."""
        try:
            # Remove markdown code blocks if present
            if response_text.startswith('```'):
                lines = response_text.split('\n')
                response_text = '\n'.join(lines[1:-1])
            
            data = json.loads(response_text)
            
            # Validate required fields
            return {
                'industry': data.get('industry', 'unknown'),
                'tier': data.get('tier', 'unknown'),
                'description': data.get('description', ''),
                'relevant_fields': data.get('relevant_fields', []),
                'confidence': float(data.get('confidence', 0.5)),
                'notable': data.get('notable')
            }
        except Exception as e:
            print(f"Error parsing response: {e}")
            print(f"Response: {response_text[:200]}")
            return {
                'industry': 'unknown',
                'tier': 'unknown',
                'description': '',
                'relevant_fields': [],
                'confidence': 0.0,
                'notable': None
            }
    
    def enrich_person(self, person: Dict) -> Dict:
        """Add company intelligence to person profile."""
        # Enrich internship company
        if person.get('Cansbridge Internship Company'):
            person['internship_company_info'] = self.get_company_info(
                person['Cansbridge Internship Company'],
                person.get('cohort_year')
            )
        
        # Enrich current company
        if person.get('Current Company'):
            person['current_company_info'] = self.get_company_info(
                person['Current Company']
            )
        
        return person
    
    def batch_enrich(self, alumni: List[Dict], progress_callback=None) -> List[Dict]:
        """
        Batch enrich alumni using Batch Prompting + Parallelism.
        """
        total = len(alumni)
        print(f"\nEnriching {total} alumni profiles (Batch Mode + 30 Threads)...")
        
        # 1. Identify companies needed
        # We need to map {company_name: [list_of_person_indices]} to update them later
        # OR just iterate alumni and group by distinct companies?
        # Simpler: Just group alumni into chunks of 5 and process.
        # If multiple alumni have same company, we might query it twice. That's fine for now (cache catches it).
        
        # Actually, best validation is to look at cache first.
        
        # Let's chunk the list of Alumni objects
        chunk_size = 5
        chunks = [alumni[i:i + chunk_size] for i in range(0, total, chunk_size)]
        
        with ThreadPoolExecutor(max_workers=30) as executor:
            # Submit batches
            future_to_batch = {
                executor.submit(self._process_batch, batch): i 
                for i, batch in enumerate(chunks)
            }
            
            completed_count = 0
            
            for future in as_completed(future_to_batch):
                try:
                    # _process_batch modifies people in-place
                    future.result()
                    
                    completed_count += len(chunks[future_to_batch[future]])
                    
                    if progress_callback:
                        progress_callback(completed_count, total, f"Enriching... ({completed_count}/{total})")
                    elif completed_count % 25 == 0:
                        print(f"Enriched {completed_count}/{total}")
                        
                    # Periodic save
                    if completed_count % 50 == 0:
                        with self.cache_lock:
                            self.save_cache()
                            
                except Exception as e:
                    print(f"Batch Error: {e}")
        
        # Final save
        with self.cache_lock:
            self.save_cache()
            
        print(f"✓ Enrichment complete. {len(self.cache)} companies cached.")
        return alumni

    def _process_batch(self, batch: List[Dict]):
        """Process a batch of 5 alumni."""
        # 1. Collect unique companies in this batch not in cache
        companies_to_query = set()
        for person in batch:
            # Check Internship Company
            ic = person.get('Cansbridge Internship Company')
            if ic and not self._is_cached(ic, person.get('cohort_year')):
                companies_to_query.add((ic, person.get('cohort_year')))
            
            # Check Current Company
            cc = person.get('Current Company')
            if cc and not self._is_cached(cc, None):
                companies_to_query.add((cc, None))
        
        # 2. Query Gemini for missing companies (Batch Query)
        if companies_to_query:
            # Convert set to list for indexing
            query_list = list(companies_to_query)
            batch_results = self._query_gemini_batch(query_list)
            
            # Update cache
            with self.cache_lock:
                for key, info in batch_results.items():
                    self.cache[key] = info
        
        # 3. Apply info to valid persons (from cache)
        for person in batch:
            self.enrich_person(person)
            
    def _is_cached(self, company: str, year: Optional[int]) -> bool:
        if not company: return True
        key = f"{company.strip().lower()}_{year or 'current'}"
        with self.cache_lock:
            return key in self.cache
