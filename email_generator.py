"""
Personalized email generation using Gemini.
"""
from google import genai
from google.genai import types
from typing import Dict, Optional
import time
import os


class EmailGenerator:
    """Generates personalized cold emails."""
    
    def __init__(self, api_key: str, your_name: str, your_cohort: str, meeting_link: str):
        """
        Initialize email generator.
        
        Args:
            api_key: Gemini API key
            your_name: Your name
            your_cohort: Your Cansbridge cohort year
            meeting_link: Your meeting booking link
        """
        self.your_name = your_name
        self.your_cohort = your_cohort
        self.meeting_link = meeting_link
        
        # Initialize Genai client
        self.client = genai.Client(api_key=api_key)
        
        # Rate limiting (60 RPM with paid credits)
        self.requests_per_minute = 60
        self.request_count = 0
        self.minute_start = time.time()
    
    def generate_email(self, person: Dict, target_field: str = "SWE") -> Dict[str, str]:
        """
        Generate personalized internship-focused email.
        
        Returns:
            Dict with 'subject' and 'body'
        """
        self._rate_limit()
        
        name = person.get('Name', 'there')
        first_name = name.split()[0] if name != 'there' else 'there'
        
        # Internship data (PRIORITY)
        internship_company = person.get('Cansbridge Internship Company', '')
        cohort = person.get('Cohort', 'Unknown')
        cohort_year = person.get('cohort_year')
        stayed_at_internship = person.get('stayed_at_internship', False)
        
        # Current data (secondary)
        current_position = person.get('Current Position', '')
        current_company = person.get('Current Company', '')
        achievement = person.get('achievement', '')
        
        # Determine email angle based on career path
        if stayed_at_internship and internship_company:
            angle = "stayed"  # They went full-time at internship company
            company_to_mention = internship_company
        elif internship_company:
            angle = "moved"  # They interned there but moved on
            company_to_mention = internship_company
        else:
            angle = "general"  # No internship data
            company_to_mention = current_company
        
        prompt = f"""Generate a SHORT, warm email from a fellow Cansbridger to request a coffee chat.

Context:
- Recipient: {name}
- Their Cohort: {cohort}
- **Their ASIA INTERNSHIP**: {internship_company} (most important!)
- Current: {current_position} at {current_company}
- Career path: {angle}
- Achievement to mention: {achievement}
- Sender: {self.your_name} (Cohort {self.your_cohort})
- Connection: Both Cansbridge fellows - focus on their INTERNSHIP placement

Subject Line: Generate separately

Body Requirements:
1. VERY SHORT - max 3-4 sentences
2. First line: "I'm a fellow Cansbridger (cohort {self.your_cohort})" - NOT "alum"
3. Focus on their ASIA INTERNSHIP at {internship_company if internship_company else current_company}
4. Path-specific approach:
   - If stayed: "saw you went full-time at {internship_company} after your fellowship"
   - If moved: "saw you interned at {internship_company} during your fellowship in {cohort}"
   - If no internship data: focus on current role
5. Ask for 20-min coffee chat
6. Warm but not overly formal

Generate email body ONLY (no subject):\n"""
        
        try:
            response = self.client.models.generate_content(
                model='gemini-2.5-flash',
                contents=prompt
            )
            body = response.text.strip()
            
            # Generate subject line based on internship
            if internship_company:
                subject = f"Cansbridge {cohort} → {internship_company}"
            elif current_company:
                subject = f"Fellow Cansbridger - {current_company}"
            else:
                subject = f"Fellow Cansbridger (Cohort {cohort})"
            
            # Ensure meeting link is in the email
            if self.meeting_link not in body:
                body = body.replace(f"Best,\n{self.your_name}", 
                                  f"Calendar: {self.meeting_link}\n\nBest,\n{self.your_name}")
                # Try alternate closings
                if self.meeting_link not in body:
                    body += f"\n\nCalendar: {self.meeting_link}"
            
            return {
                'subject': subject,
                'body': body
            }
            
        except Exception as e:
            print(f"Error generating email for {name}: {e}")
            # Fallback template using user's requested language
            fallback_body = f"""Hi {first_name},

I'm a fellow Cansbridger (cohort {self.your_cohort}) and saw you interned at {internship_company or current_company} during your fellowship.

Would you be open to a quick 20-minute coffee chat about your experience?

Calendar: {self.meeting_link}

Best,
{self.your_name}"""
            
            return {
                'subject': f"Cansbridge {cohort} → {internship_company or 'Connection'}",
                'body': fallback_body
            }
    
    def _rate_limit(self):
        """Rate limiting (60 RPM)."""
        current_time = time.time()
        
        if current_time - self.minute_start >= 60:
            self.request_count = 0
            self.minute_start = current_time
        
        if self.request_count >= self.requests_per_minute:
            sleep_time = 60 - (current_time - self.minute_start) + 1
            if sleep_time > 0:
                print(f"Rate limit. Sleeping {sleep_time:.1f}s...")
                time.sleep(sleep_time)
                self.request_count = 0
                self.minute_start = time.time()
        
        self.request_count += 1
