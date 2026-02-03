"""
Internship-first heuristic filtering with 100-point scoring system.
Prioritizes Asia internship relevance and cohort recency.
"""
from typing import Dict, List, Tuple
from domains import DOMAIN_CONFIG

# Cohort recency scoring (20 points max)
COHORT_RECENCY_SCORES = {
    2024: 20,
    2023: 18,
    2022: 15,
    2021: 12,
    2020: 9,
    2019: 6,
    2018: 3,
    2017: 0,
}


class HeuristicFilter:
    """Internship-first filtering with domain-specific scoring."""
    
    def __init__(self, target_field: str = "SWE", min_score: float = 0.2):
        """
        Initialize filter.
        
        Args:
            target_field: Career field (SWE, Product, Growth, NGO, Consulting, Agriculture)
            min_score: Minimum score to pass filter (0-1 scale, will be converted to 0-100)
        """
        self.target_field = target_field
        self.min_score = min_score * 100  # Convert to 100-point scale
        
        # Load domain config
        if target_field not in DOMAIN_CONFIG:
            raise ValueError(f"Unknown field: {target_field}. Available: {list(DOMAIN_CONFIG.keys())}")
        
        self.config = DOMAIN_CONFIG[target_field]
        self.field_name = self.config['name']
    
    def filter_alumni(self, alumni: List[Dict]) -> List[Dict]:
        """
        Filter alumni using internship-first scoring.
        
        Returns:
            List of alumni who pass the threshold, sorted by score (highest first)
        """
        scored_alumni = []
        
        for person in alumni:
            score, details = self._calculate_score(person)
            
            if score >= self.min_score:
                person['heuristic_score'] = round(score, 1)
                person['score_details'] = details
                scored_alumni.append(person)
        
        # Sort by score (highest first)
        scored_alumni.sort(key=lambda x: x['heuristic_score'], reverse=True)
        
        return scored_alumni
    
    def _calculate_score(self, person: Dict) -> Tuple[float, Dict]:
        """
        Calculate 100-point relevancy score.
        
        Breakdown:
        - Internship relevance: 0-45 points (company 0-25, role 0-20)
        - Cohort recency: 0-20 points
        - Current role: 0-20 points
        - Additional signals: 0-15 points
        
        Returns:
            (score, details_dict)
        """
        score = 0
        details = {
            'internship_company_score': 0,
            'internship_role_score': 0,
            'recency_score': 0,
            'current_role score': 0,
            'additional_score': 0,
            'stayed_at_internship': False,
        }
        
        # 1. INTERNSHIP RELEVANCE (0-45 points) - MOST IMPORTANT
        internship_company = str(person.get('Cansbridge Internship Company', '')).strip()
        
        if internship_company:
            company_score = self._score_company(internship_company, 'internship')
            
            details['internship_company_score'] = company_score
            score += company_score
        
        # 1.5 STRICT ROLE CHECK (For specialist fields)
        # We calculate role score separately first to see if we should auto-reject
        internship_role = str(person.get('Cansbridge Internship Role', '')).strip()
        internship_role_score = 0
        if internship_role:
            internship_role_score = self._score_role(internship_role, 'internship')
            details['internship_role_score'] = internship_role_score
            score += internship_role_score

 
        
        # 2. COHORT RECENCY (0-20 points) - CRITICAL
        cohort_year = person.get('cohort_year')
        if cohort_year:
            recency_score = COHORT_RECENCY_SCORES.get(cohort_year, 0)
            details['recency_score'] = recency_score
            score += recency_score
        
        # 3. CURRENT ROLE RELEVANCE (0-20 points)
        current_company = str(person.get('Current Company', '')).strip()
        current_position = str(person.get('Current Position', '')).strip()
        
        current_role_score = 0
        if current_position:
            current_role_score = self._score_role(current_position, 'current')
            
            # Apply company multiplier
            if current_company:
                multiplier = self._get_company_multiplier(current_company)
                current_role_score = min(current_role_score * multiplier, 20)
            
            details['current_role_score'] = current_role_score
            score += current_role_score
            

        
        # Bonus for staying at internship company
        if person.get('stayed_at_internship'):
            score += 5
            details['stayed_at_internship'] = True
        
        # 4. ADDITIONAL SIGNALS (0-15 points)
        additional = self._score_additional_signals(person)
        details['additional_score'] = additional
        score += additional
        
        return min(score, 100), details
    
    def _score_company(self, company_name: str, context: str = 'internship') -> float:
        """Score company relevance (0-25 points for internship, 0-15 for current)."""
        company_lower = company_name.lower()
        max_score = 25 if context == 'internship' else 15
        
        companies_dict = self.config['internship_companies'] if context == 'internship' else self.config['current_companies']
        
        # Check each tier
        for tier, companies in companies_dict.items():
            for company in companies:
                if company.lower() in company_lower or company_lower in company.lower():
                    if tier in ['faang', 'tier1', 'mbb']:
                        return max_score
                    elif tier in ['unicorn', 'tier2', 'big4']:
                        return max_score * 0.88
                    elif tier in ['established', 'social_enterprise', 'boutique', 'high_growth']:
                        return max_score * 0.72
                    elif tier in ['agtech', 'research', 'food_tech', 'dtc_brands']:
                        return max_score * 0.8
                    else:
                        return max_score * 0.6
        
        return max_score * 0.2
    
    def _score_role(self, role_title: str, context: str = 'internship') -> float:
        """Score role relevance (0-20 points for internship, 0-15 for current)."""
        role_lower = role_title.lower()
        
        max_score = 20 if context == 'internship' else 15
        
        roles_dict = self.config['internship_roles'] if context == 'internship' else self.config['current_roles']
        
        for category, roles in roles_dict.items():
            for role in roles:
                if role.lower() in role_lower:
                    if category in ['swe', 'ml_data', 'high', 'core', 'pm', 'technical']:
                        return max_score
                    elif category in ['product_tech', 'medium', 'analytics', 'apm']:
                        return max_score * 0.75
                    elif category in ['support', 'content', 'analyst', 'operations']:
                        return max_score * 0.6
                    else:
                        return max_score * 0.4
        
        return 0
    
    def _get_company_multiplier(self, company_name: str) -> float:
        """Get multiplier for current company (1.0-1.5x)."""
        company_lower = company_name.lower()
        companies_dict = self.config['current_companies']
        
        for tier, companies in companies_dict.items():
            if tier in ['faang', 'tier1', 'mbb']:
                for company in companies:
                    if company.lower() in company_lower:
                        return 1.5
        
        return 1.0
    
    def _score_additional_signals(self, person: Dict) -> float:
        """Score additional signals (0-15 points)."""
        score = 0
        degree = str(person.get('Degree(s)', '')).lower()
        
        education_keywords = {
            'SWE': ['computer science', 'cs', 'software', 'engineering', 'mathematics', 'statistics'],
            'Product': ['business', 'engineering', 'cs', 'design'],
            'Growth': ['marketing', 'business', 'economics', 'psychology'],
            'NGO': ['international development', 'social', 'policy', 'economics', 'political science'],
            'Consulting': ['business', 'economics', 'finance', 'management'],
            'Agriculture': ['agriculture', 'biology', 'environmental', 'agronomy', 'food science'],
        }
        
        if self.target_field in education_keywords:
            for keyword in education_keywords[self.target_field]:
                if keyword in degree:
                    score += 5
                    break
        
        past_jobs = str(person.get('Past Jobs (Position @ Company)', '')).lower()
        fellowships = str(person.get('Other Fellowships/Programs', '')).lower()
        
        achievement_keywords = ['founder', 'co-founder', 'senior', 'lead', 'director', 'principal', 'staff', 'head of', 'vp', 'chief']
        prestigious_programs = ['rhodes', 'fulbright', 'schwarzman', 'next 36', 'thiel', 'yc', 'y combinator', 'techstars']
        
        for keyword in achievement_keywords:
            if keyword in past_jobs or keyword in fellowships:
                score += 5
                break
        
        for program in prestigious_programs:
            if program in fellowships:
                score += 5
                break
        
        if '@' in past_jobs:
            job_count = past_jobs.count('@')
            if job_count >= 3:
                score += 3
            elif job_count >= 2:
                score += 2
        
        linkedin = str(person.get('LinkedIn Profile', '')).strip()
        if linkedin and linkedin != '':
            score += 2
        
        return min(score, 15)
    
    def get_available_fields(self) -> List[str]:
        """Get list of available career fields."""
        return list(DOMAIN_CONFIG.keys())
