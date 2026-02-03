"""
Domain-specific company and role keyword databases.
"""

# Tech/SWE Companies
TECH_COMPANIES = {
    'faang': [
        'Google', 'Meta', 'Facebook', 'Amazon', 'Apple', 'Netflix', 'Microsoft',
        'Alphabet', 'AWS', 'Azure', 'Google Cloud', 'GCP'
    ],
    'unicorn': [
        'Stripe', 'Airbnb', 'Uber', 'Shopify', 'Snowflake', 'Databricks',
        'Canva', 'Figma', 'Notion', 'Airtable', 'Instacart', 'DoorDash',
        'OpenAI', 'Anthropic', 'Scale AI', 'Hugging Face'
    ],
    'established': [
        'Salesforce', 'Oracle', 'SAP', 'Adobe', 'Nvidia', 'Intel', 'IBM',
        'Cisco', 'Dell', 'VMware', 'ServiceNow', 'Workday', 'Atlassian',
        'Twilio', 'Square', 'PayPal', 'eBay', 'Snap', 'Twitter', 'X Corp'
    ],
}

TECH_ROLES = {
    'swe': [
        'Software Engineer', 'SWE', 'Developer', 'Backend', 'Frontend',
        'Full Stack', 'Mobile Developer', 'iOS', 'Android', 'Web Developer'
    ],
    'ml_data': [
        'Machine Learning', 'ML Engineer', 'Data Scientist', 'AI Engineer',
        'Research Scientist', 'Data Engineer', 'AI Researcher'
    ],
    'product_tech': [
        'Product Manager', 'Technical PM', 'APM', 'Product Lead',
        'Technical Product Manager', 'Product Owner'
    ],
}

# Domain Configuration
DOMAIN_CONFIG = {
    'SWE': {
        'internship_companies': TECH_COMPANIES,
        'internship_roles': TECH_ROLES,
        'current_companies': TECH_COMPANIES,
        'current_roles': TECH_ROLES,
        'name': 'Software Engineering'
    },
}
