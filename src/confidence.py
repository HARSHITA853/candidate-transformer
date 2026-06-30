"""
Confidence Module
=================
This module calculates and assigns confidence scores to candidate profile data.
It evaluates data quality and reliability for each field or profile.

Responsibilities:
- Calculate confidence scores for individual data fields
- Evaluate overall profile completeness and quality
- Track data source reliability
- Provide confidence metrics for decision-making
"""


# Source confidence scores (0.0 to 1.0)
SOURCE_CONFIDENCE = {
    'linkedin': 0.9,
    'recruiter': 0.8,
    'unstructured': 0.7,
    'internal_database': 0.85,
    'unknown': 0.5,
    None: 0.0
}


def get_source_confidence(source):
    """
    Get confidence score for a data source.
    
    Args:
        source (str): Name of the data source
        
    Returns:
        float: Confidence score for the source (0.0 to 1.0)
    """
    if source in SOURCE_CONFIDENCE:
        return SOURCE_CONFIDENCE[source]
    
    # Default to 'unknown' for unrecognized sources
    return SOURCE_CONFIDENCE['unknown']


def calculate_field_confidence(field_value, source=None):
    """
    Calculate confidence score for a specific data field.
    
    The confidence is based on:
    - The source's inherent reliability
    - Whether the field has a populated value
    
    Args:
        field_value: The data value to score (can be any type)
        source (str, optional): Source of the data
        
    Returns:
        float: Confidence score between 0.0 and 1.0
    """
    # Empty or None values have 0 confidence
    if field_value is None:
        return 0.0
    
    if isinstance(field_value, str) and field_value.strip() == "":
        return 0.0
    
    if isinstance(field_value, list) and len(field_value) == 0:
        return 0.0
    
    # Get source confidence
    source_conf = get_source_confidence(source)
    
    return source_conf


def calculate_field_confidences(merged_candidate):
    """
    Calculate confidence scores for all populated fields in a candidate profile.
    
    Uses the provenance information to determine the source of each field.
    Prefers confidence scores from provenance if available.
    
    Args:
        merged_candidate (dict): Merged candidate profile with provenance
        
    Returns:
        dict: Dictionary with field names as keys and confidence scores as values
    """
    field_confidences = {}
    
    # Get provenance information
    provenance = merged_candidate.get('provenance', {})
    field_provenance = provenance.get('field_provenance', {})
    
    # Important fields to evaluate
    fields_to_check = [
        'full_name',
        'headline',
        'emails',
        'phones',
        'skills',
        'experience',
        'education'
    ]
    
    for field in fields_to_check:
        field_value = merged_candidate.get(field)
        
        # Try to get confidence from provenance first
        if field in field_provenance:
            field_prov = field_provenance[field]
            
            # If provenance has a confidence score, use it
            if 'confidence' in field_prov:
                confidence = field_prov['confidence']
            else:
                # Otherwise calculate from source
                source = field_prov.get('source')
                confidence = calculate_field_confidence(field_value, source)
        else:
            # Calculate confidence if no provenance
            confidence = calculate_field_confidence(field_value, None)
        
        field_confidences[field] = confidence
    
    return field_confidences


def calculate_profile_confidence(merged_candidate):
    """
    Calculate overall confidence score for a candidate profile.
    
    The overall confidence is the average of all populated field confidences.
    Empty/unpopulated fields are not included in the average.
    
    Args:
        merged_candidate (dict): Merged candidate profile
        
    Returns:
        float: Overall confidence score between 0.0 and 1.0
    """
    field_confidences = calculate_field_confidences(merged_candidate)
    
    # Filter out fields with 0 confidence (unpopulated fields)
    populated_confidences = [
        conf for conf in field_confidences.values() if conf > 0.0
    ]
    
    # If no populated fields, overall confidence is 0
    if len(populated_confidences) == 0:
        return 0.0
    
    # Calculate average confidence
    overall_confidence = sum(populated_confidences) / len(populated_confidences)
    
    return overall_confidence


def add_confidence_to_candidate(merged_candidate):
    """
    Add confidence scores to a merged candidate profile.
    
    Updates provenance with confidence scores and calculates overall confidence.
    
    Args:
        merged_candidate (dict): Merged candidate profile
        
    Returns:
        dict: Candidate profile with added confidence information
    """
    candidate = merged_candidate.copy()
    
    # Ensure provenance structure exists
    if 'provenance' not in candidate:
        candidate['provenance'] = {'sources': [], 'field_provenance': {}}
    if 'field_provenance' not in candidate['provenance']:
        candidate['provenance']['field_provenance'] = {}
    
    # Calculate field confidences
    field_confidences = calculate_field_confidences(candidate)
    
    # Add field-level confidences to provenance if not already there
    for field, confidence in field_confidences.items():
        if field in candidate['provenance']['field_provenance']:
            # Add confidence to existing provenance entry
            if 'confidence' not in candidate['provenance']['field_provenance'][field]:
                candidate['provenance']['field_provenance'][field]['confidence'] = confidence
    
    # Calculate and add overall confidence
    candidate['overall_confidence'] = calculate_profile_confidence(candidate)
    
    return candidate


def get_confidence_summary(merged_candidate):
    """
    Get a human-readable summary of confidence scores for a candidate.
    
    Args:
        merged_candidate (dict): Merged candidate profile
        
    Returns:
        dict: Summary of field confidences and overall confidence
    """
    field_confidences = calculate_field_confidences(merged_candidate)
    overall_confidence = calculate_profile_confidence(merged_candidate)
    
    summary = {
        'overall_confidence': overall_confidence,
        'field_confidences': field_confidences,
        'confidence_percentage': f"{overall_confidence * 100:.1f}%",
        'data_completeness': len([c for c in field_confidences.values() if c > 0.0]) / len(field_confidences)
    }
    
    return summary


def print_provenance_summary(merged_candidate):
    """
    Print a human-readable summary of field provenance and confidence.
    
    Args:
        merged_candidate (dict): Merged candidate profile
    """
    provenance = merged_candidate.get('provenance', {})
    field_provenance = provenance.get('field_provenance', {})
    
    print("\n" + "=" * 70)
    print("PROVENANCE SUMMARY")
    print("=" * 70)
    
    for field_name, prov in field_provenance.items():
        value = prov.get('value')
        source = prov.get('source')
        method = prov.get('method')
        confidence = prov.get('confidence', 0.0)
        
        # Truncate long values for display
        if isinstance(value, str) and len(str(value)) > 50:
            value_str = str(value)[:47] + "..."
        elif isinstance(value, list):
            value_str = f"[{len(value)} items]"
        else:
            value_str = str(value)
        
        print(f"\n[{field_name}]")
        print(f"  Value:      {value_str}")
        print(f"  Source:     {source or 'N/A'}")
        print(f"  Method:     {method}")
        print(f"  Confidence: {confidence * 100:.0f}%")
        
        # Show available sources if there were multiple options
        if 'sources_available' in prov:
            print(f"  Available:  {', '.join(prov['sources_available'])}")
        
        # Show merge details for combined fields
        if method == 'combine_and_deduplicate':
            print(f"  Combined from: recruiter ({prov.get('recruiter_count', 0)}) + linkedin ({prov.get('linkedin_count', 0)})")
            print(f"  Final count:   {prov.get('final_count', 0)}")
    
    print("\n" + "=" * 70)


if __name__ == "__main__":
    # For testing purposes
    print("=== Testing Confidence Module ===\n")
    
    # Test source confidence
    print("Source Confidence Scores:")
    for source, confidence in SOURCE_CONFIDENCE.items():
        if source is not None:
            print(f"  {source}: {confidence}")
    
    print("\n" + "=" * 50 + "\n")
    
    # Test with sample merged candidate
    print("Testing with Sample Merged Candidate:\n")
    
    sample_candidate = {
        'full_name': 'John Smith',
        'headline': 'Senior Software Engineer',
        'emails': ['john@example.com'],
        'phones': [],
        'skills': ['Python', 'Java', 'AWS'],
        'experience': [{'title': 'Engineer', 'company': 'Tech Inc'}],
        'education': [],
        'overall_confidence': 0.0,
        'provenance': {
            'sources': ['recruiter', 'linkedin'],
            'field_provenance': {
                'full_name': {
                    'field': 'full_name',
                    'value': 'John Smith',
                    'source': 'linkedin',
                    'method': 'prefer_linkedin',
                    'confidence': 0.9,
                    'sources_available': ['recruiter', 'linkedin']
                },
                'headline': {
                    'field': 'headline',
                    'value': 'Senior Software Engineer',
                    'source': 'linkedin',
                    'method': 'prefer_linkedin',
                    'confidence': 0.9
                },
                'emails': {
                    'field': 'emails',
                    'value': ['john@example.com'],
                    'method': 'combine_and_deduplicate',
                    'confidence': 0.85,
                    'sources': ['recruiter'],
                    'recruiter_count': 1,
                    'linkedin_count': 0,
                    'final_count': 1
                },
                'phones': {
                    'field': 'phones',
                    'value': [],
                    'source': None,
                    'confidence': 0.0
                },
                'skills': {
                    'field': 'skills',
                    'value': ['Python', 'Java', 'AWS'],
                    'method': 'combine_and_deduplicate',
                    'confidence': 0.85,
                    'recruiter_count': 0,
                    'linkedin_count': 3,
                    'final_count': 3
                },
                'experience': {
                    'field': 'experience',
                    'value': [{'title': 'Engineer', 'company': 'Tech Inc'}],
                    'source': 'linkedin',
                    'method': 'prefer_linkedin',
                    'confidence': 0.9
                },
                'education': {
                    'field': 'education',
                    'value': [],
                    'source': None,
                    'confidence': 0.0
                }
            }
        }
    }
    
    # Add confidence
    candidate_with_confidence = add_confidence_to_candidate(sample_candidate)
    
    # Print provenance summary
    print_provenance_summary(candidate_with_confidence)
    
    # Print confidence summary
    summary = get_confidence_summary(candidate_with_confidence)
    
    print("\nField Confidences:")
    for field, conf in summary['field_confidences'].items():
        if conf > 0:
            print(f"  {field}: {conf:.0%}")
    
    print(f"\nOverall Confidence: {summary['overall_confidence']:.0%}")
    print(f"Data Completeness: {summary['data_completeness']:.0%}")
