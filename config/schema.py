"""
Canonical Candidate Schema
==========================
This file defines the unified schema for candidate profiles.
All processed candidates should conform to this structure.
"""


def get_candidate_schema():
    """
    Return the canonical schema for a candidate profile.
    
    Returns:
        dict: Template dictionary showing the canonical candidate schema
    """
    schema = {
        # Unique identifier for the candidate
        'candidate_id': None,
        # Type: str (UUID or generated ID)
        
        # Candidate's full name (normalized)
        'full_name': None,
        # Type: str
        # Example: "John Michael Smith"
        
        # List of email addresses (normalized, deduplicated)
        'emails': [],
        # Type: list of str
        # Example: ["john.smith@email.com", "j.smith@company.com"]
        
        # List of phone numbers (normalized to E.164 format)
        'phones': [],
        # Type: list of str
        # Example: ["+919876543210", "+1-555-0101"]
        
        # Professional headline or summary
        'headline': None,
        # Type: str
        # Example: "Senior Software Engineer at Tech Solutions | 8+ years"
        
        # List of skills (normalized)
        'skills': [],
        # Type: list of str
        # Example: ["Python", "Java", "AWS", "Docker"]
        
        # List of work experience entries
        'experience': [],
        # Type: list of dicts
        # Each dict has keys: title, company, duration, location (optional)
        # Example: [
        #     {
        #         'title': 'Senior Software Engineer',
        #         'company': 'Tech Solutions Inc',
        #         'duration': '2 years',
        #         'location': 'San Francisco, CA'
        #     }
        # ]
        
        # List of education entries
        'education': [],
        # Type: list of dicts
        # Each dict has keys: school, degree, field, graduation_year (optional)
        # Example: [
        #     {
        #         'school': 'Stanford University',
        #         'degree': 'B.S.',
        #         'field': 'Computer Science',
        #         'graduation_year': 2015
        #     }
        # ]
        
        # Data provenance - tracks which sources contributed to this profile
        'provenance': {
            'sources': [],
            # Type: list of str
            # Example: ['recruiter', 'linkedin', 'internal_database']
            
            'last_updated': None,
            # Type: str (ISO format timestamp)
            # Example: "2024-06-30T10:30:00Z"
        },
        
        # Overall confidence score for the candidate profile
        'overall_confidence': 0.0,
        # Type: float (0.0 to 1.0)
        # Represents how confident we are in the accuracy of this profile
        # Example: 0.95 means 95% confidence
    }
    
    return schema


def create_candidate(candidate_id=None, full_name=None, **kwargs):
    """
    Create a new candidate dictionary using the canonical schema.
    
    Args:
        candidate_id (str, optional): Unique identifier for the candidate
        full_name (str, optional): Candidate's full name
        **kwargs: Additional fields to populate
        
    Returns:
        dict: A candidate dictionary conforming to the canonical schema
    """
    candidate = get_candidate_schema()
    
    if candidate_id is not None:
        candidate['candidate_id'] = candidate_id
    
    if full_name is not None:
        candidate['full_name'] = full_name
    
    # Update with any additional provided fields
    for key, value in kwargs.items():
        if key in candidate:
            candidate[key] = value
    
    return candidate


if __name__ == "__main__":
    # For testing purposes
    print("=== Canonical Candidate Schema ===\n")
    
    schema = get_candidate_schema()
    print("Schema structure:")
    for field, value in schema.items():
        print(f"  {field}: {type(value).__name__}")
    
    print("\n" + "=" * 50 + "\n")
    
    # Example: Create a candidate using the schema
    print("Example: Creating a candidate\n")
    candidate = create_candidate(
        candidate_id="CAND-001",
        full_name="John Smith",
        emails=["john.smith@email.com"],
        phones=["+919876543210"],
        headline="Senior Software Engineer",
        skills=["Python", "Java", "AWS"],
        overall_confidence=0.95
    )
    
    print("Created candidate:")
    import json
    print(json.dumps(candidate, indent=2))