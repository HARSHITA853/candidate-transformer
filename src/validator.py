"""
Validator Module
================
This module validates candidate profiles against the canonical schema.

Responsibilities:
- Validate required fields exist
- Validate field data types
- Validate list field contents
- Validate confidence scores are in valid range (0.0 to 1.0)
- Return readable validation errors
- Allow processing to continue even with validation issues
"""


import logging

logger = logging.getLogger(__name__)


# ============================================================================
# SCHEMA DEFINITIONS
# ============================================================================

# Define the canonical profile schema with required fields and types
CANONICAL_SCHEMA = {
    'required_fields': [
        'full_name',
        'emails',
        'phones',
        'skills',
        'overall_confidence',
        'provenance'
    ],
    
    'field_types': {
        'candidate_id': (str, type(None)),
        'full_name': (str, type(None)),
        'emails': list,
        'phones': list,
        'headline': (str, type(None)),
        'skills': list,
        'experience': list,
        'education': list,
        'provenance': dict,
        'overall_confidence': float
    },
    
    'list_item_types': {
        'emails': str,
        'phones': str,
        'skills': str,
        'experience': dict,
        'education': dict
    },
    
    'valid_ranges': {
        'overall_confidence': (0.0, 1.0)
    }
}


class ValidationError(Exception):
    """Custom exception for profile validation errors."""
    pass


def validate_field_exists(profile, field_name):
    """
    Validate that a required field exists in the profile.
    
    Args:
        profile (dict): Candidate profile to validate
        field_name (str): Name of the field to check
        
    Returns:
        tuple: (is_valid, error_message)
    """
    if not isinstance(profile, dict):
        return False, "Profile must be a dictionary"
    
    if field_name not in profile:
        return False, f"Missing required field: '{field_name}'"
    
    return True, None


def validate_field_type(profile, field_name, expected_types):
    """
    Validate that a field has the correct data type.
    
    Args:
        profile (dict): Candidate profile to validate
        field_name (str): Name of the field to check
        expected_types (type or tuple): Expected type(s)
        
    Returns:
        tuple: (is_valid, error_message)
    """
    if field_name not in profile:
        return False, f"Field '{field_name}' not found"
    
    value = profile[field_name]
    
    if not isinstance(expected_types, tuple):
        expected_types = (expected_types,)
    
    if not isinstance(value, expected_types):
        type_names = ', '.join(t.__name__ for t in expected_types)
        actual_type = type(value).__name__
        return False, (
            f"Field '{field_name}' has invalid type. "
            f"Expected {type_names}, got {actual_type}"
        )
    
    return True, None


def validate_list_field(profile, field_name, expected_item_type):
    """
    Validate that a list field contains items of expected type.
    
    Args:
        profile (dict): Candidate profile to validate
        field_name (str): Name of the list field to check
        expected_item_type (type): Expected type of list items
        
    Returns:
        tuple: (is_valid, error_message)
    """
    if field_name not in profile:
        return False, f"Field '{field_name}' not found"
    
    value = profile[field_name]
    
    if not isinstance(value, list):
        return False, f"Field '{field_name}' must be a list, got {type(value).__name__}"
    
    # Check each item in the list
    for idx, item in enumerate(value):
        if not isinstance(item, expected_item_type):
            item_type = type(item).__name__
            expected_name = expected_item_type.__name__
            return False, (
                f"Field '{field_name}[{idx}]' has invalid type. "
                f"Expected {expected_name}, got {item_type}"
            )
    
    return True, None


def validate_confidence(profile):
    """
    Validate that overall_confidence is in valid range [0.0, 1.0].
    
    Args:
        profile (dict): Candidate profile to validate
        
    Returns:
        tuple: (is_valid, error_message)
    """
    if 'overall_confidence' not in profile:
        return False, "Missing required field: 'overall_confidence'"
    
    confidence = profile['overall_confidence']
    
    if not isinstance(confidence, (float, int)):
        return False, (
            f"Field 'overall_confidence' must be a number, "
            f"got {type(confidence).__name__}"
        )
    
    # Convert int to float for range check
    confidence_float = float(confidence)
    
    if not (0.0 <= confidence_float <= 1.0):
        return False, (
            f"Field 'overall_confidence' must be between 0.0 and 1.0, "
            f"got {confidence}"
        )
    
    return True, None


def validate_canonical_profile(profile):
    """
    Validate a complete canonical candidate profile.
    
    Args:
        profile (dict): Candidate profile to validate
        
    Returns:
        dict: Validation report with 'valid' flag and 'errors' list
        
    Example:
        >>> report = validate_canonical_profile(candidate)
        >>> if not report['valid']:
        ...     print_validation_report(report)
    """
    report = {
        'valid': True,
        'errors': [],
        'warnings': [],
        'field_analysis': []
    }
    
    if not isinstance(profile, dict):
        report['valid'] = False
        report['errors'].append("Profile must be a dictionary")
        return report
    
    # Check required fields
    for field_name in CANONICAL_SCHEMA['required_fields']:
        is_valid, error = validate_field_exists(profile, field_name)
        if not is_valid:
            report['valid'] = False
            report['errors'].append(error)
            continue
        
        # Check field type
        if field_name in CANONICAL_SCHEMA['field_types']:
            expected_type = CANONICAL_SCHEMA['field_types'][field_name]
            is_valid, error = validate_field_type(profile, field_name, expected_type)
            if not is_valid:
                report['valid'] = False
                report['errors'].append(error)
                continue
            
            # Check list contents if applicable
            if field_name in CANONICAL_SCHEMA['list_item_types']:
                expected_item_type = CANONICAL_SCHEMA['list_item_types'][field_name]
                is_valid, error = validate_list_field(profile, field_name, expected_item_type)
                if not is_valid:
                    report['valid'] = False
                    report['errors'].append(error)
                    continue
    
    # Validate confidence score is in range
    is_valid, error = validate_confidence(profile)
    if not is_valid:
        report['valid'] = False
        report['errors'].append(error)
    
    # Check optional fields that should have specific types
    for field_name in CANONICAL_SCHEMA['field_types']:
        if field_name not in CANONICAL_SCHEMA['required_fields']:
            if field_name in profile:
                expected_type = CANONICAL_SCHEMA['field_types'][field_name]
                is_valid, error = validate_field_type(profile, field_name, expected_type)
                if not is_valid:
                    report['warnings'].append(error)
    
    return report


def print_validation_report(report, show_all=False):
    """
    Print validation report in human-readable format.
    
    Args:
        report (dict): Validation report from validate_canonical_profile()
        show_all (bool): If True, show all details; if False, show only errors
    """
    status = "VALID" if report['valid'] else "INVALID"
    print(f"\n{status} - Canonical Profile Validation\n")
    
    if report['errors']:
        print("ERRORS:")
        for error in report['errors']:
            print(f"  ERROR {error}")
        print()
    
    if report['warnings']:
        print("WARNINGS:")
        for warning in report['warnings']:
            print(f"  WARN {warning}")
        print()
    
    if show_all and not report['valid']:
        print("PROFILE ANALYSIS:")
        print(f"  Errors: {len(report['errors'])}")
        print(f"  Warnings: {len(report['warnings'])}")


def validate_batch(profiles):
    """
    Validate multiple candidate profiles.
    
    Args:
        profiles (list): List of candidate profiles to validate
        
    Returns:
        dict: Validation summary with per-profile reports
    """
    summary = {
        'total': len(profiles),
        'valid_count': 0,
        'invalid_count': 0,
        'profiles': []
    }
    
    for idx, profile in enumerate(profiles):
        report = validate_canonical_profile(profile)
        report['index'] = idx
        
        if report['valid']:
            summary['valid_count'] += 1
        else:
            summary['invalid_count'] += 1
        
        summary['profiles'].append(report)
    
    return summary


def print_batch_report(summary, show_invalid_only=True):
    """
    Print validation summary for multiple profiles.
    
    Args:
        summary (dict): Validation summary from validate_batch()
        show_invalid_only (bool): If True, only show invalid profiles
    """
    print(f"\nBatch Validation Summary:")
    print(f"  Total profiles: {summary['total']}")
    print(f"  Valid: {summary['valid_count']}")
    print(f"  Invalid: {summary['invalid_count']}")
    
    if summary['invalid_count'] > 0:
        print("\nInvalid Profiles:")
        for profile_report in summary['profiles']:
            if not profile_report['valid']:
                idx = profile_report['index']
                print(f"\n  Profile {idx}:")
                for error in profile_report['errors']:
                    print(f"    ERROR {error}")
                for warning in profile_report['warnings']:
                    print(f"    WARN {warning}")


if __name__ == "__main__":
    # Test the validator
    print("=== Testing Canonical Profile Validator ===")
    
    # Test 1: Valid profile
    print("\n[Test 1] Valid Profile")
    valid_profile = {
        'candidate_id': 'cand_001',
        'full_name': 'John Smith',
        'emails': ['john@example.com', 'j.smith@company.com'],
        'phones': ['+1-555-0101'],
        'headline': 'Senior Engineer',
        'skills': ['Python', 'Java', 'AWS'],
        'experience': [
            {'title': 'Engineer', 'company': 'TechCorp'}
        ],
        'education': [
            {'school': 'MIT', 'degree': 'BS'}
        ],
        'provenance': {'sources': ['recruiter', 'linkedin']},
        'overall_confidence': 0.95
    }
    
    report = validate_canonical_profile(valid_profile)
    print_validation_report(report)
    
    # Test 2: Missing required field
    print("\n[Test 2] Missing Required Field")
    missing_field = {
        'candidate_id': 'cand_002',
        'full_name': 'Jane Doe',
        'emails': [],
        'phones': [],
        'skills': [],
        'provenance': {},
        # Missing 'overall_confidence'
    }
    
    report = validate_canonical_profile(missing_field)
    print_validation_report(report)
    
    # Test 3: Invalid confidence score
    print("\n[Test 3] Invalid Confidence Score")
    invalid_confidence = {
        'candidate_id': 'cand_003',
        'full_name': 'Bob Johnson',
        'emails': [],
        'phones': [],
        'skills': [],
        'provenance': {},
        'overall_confidence': 1.5  # Invalid: > 1.0
    }
    
    report = validate_canonical_profile(invalid_confidence)
    print_validation_report(report)
    
    # Test 4: Invalid list item type
    print("\n[Test 4] Invalid List Item Type")
    invalid_list = {
        'candidate_id': 'cand_004',
        'full_name': 'Alice Wonder',
        'emails': ['alice@example.com', 123],  # 123 should be str
        'phones': [],
        'skills': [],
        'provenance': {},
        'overall_confidence': 0.8
    }
    
    report = validate_canonical_profile(invalid_list)
    print_validation_report(report)
    
    # Test 5: Batch validation
    print("\n[Test 5] Batch Validation")
    batch = [valid_profile, missing_field, invalid_confidence]
    summary = validate_batch(batch)
    print_batch_report(summary)
    
    print("\n" + "=" * 70)
