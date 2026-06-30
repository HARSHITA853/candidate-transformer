"""
Canonical Profile Validation Demonstration
===========================================
This script demonstrates the validation features of the validator module.

Shows how the validator validates:
- Required fields are present
- Data types are correct
- List items have expected types
- Confidence scores are in valid range [0.0, 1.0]
- Returns clear, actionable error messages
"""

import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from validator import (
    validate_canonical_profile,
    validate_batch,
    print_validation_report,
    print_batch_report
)


def demo_valid_profile():
    """Demo 1: Validating a correct canonical profile."""
    print("\n" + "=" * 70)
    print("DEMO 1: Valid Canonical Profile")
    print("=" * 70)
    
    profile = {
        'candidate_id': 'cand_001',
        'full_name': 'John Smith',
        'emails': ['john@example.com', 'j.smith@company.com'],
        'phones': ['+1-555-0101', '+1-555-0102'],
        'headline': 'Senior Software Engineer at TechCorp',
        'skills': ['Python', 'Java', 'AWS', 'Docker'],
        'experience': [
            {'title': 'Senior Engineer', 'company': 'TechCorp', 'duration': '5 years'},
            {'title': 'Software Engineer', 'company': 'StartupXYZ', 'duration': '3 years'}
        ],
        'education': [
            {'school': 'Stanford University', 'degree': 'B.S.', 'field': 'Computer Science'}
        ],
        'provenance': {'sources': ['recruiter', 'linkedin']},
        'overall_confidence': 0.95
    }
    
    report = validate_canonical_profile(profile)
    print_validation_report(report)


def demo_missing_required_field():
    """Demo 2: Missing required field detection."""
    print("\n" + "=" * 70)
    print("DEMO 2: Missing Required Field")
    print("=" * 70)
    
    profile = {
        'candidate_id': 'cand_002',
        'full_name': 'Jane Doe',
        'emails': ['jane@example.com'],
        'phones': [],
        'skills': [],
        'provenance': {},
        # Missing 'overall_confidence'
    }
    
    report = validate_canonical_profile(profile)
    print_validation_report(report)


def demo_invalid_confidence_too_high():
    """Demo 3: Confidence score too high."""
    print("\n" + "=" * 70)
    print("DEMO 3: Invalid Confidence (Too High)")
    print("=" * 70)
    
    profile = {
        'candidate_id': 'cand_003',
        'full_name': 'Bob Johnson',
        'emails': ['bob@example.com'],
        'phones': ['+1-555-0103'],
        'skills': ['Java', 'Python'],
        'provenance': {},
        'overall_confidence': 1.5  # Invalid: > 1.0
    }
    
    report = validate_canonical_profile(profile)
    print_validation_report(report)


def demo_invalid_confidence_negative():
    """Demo 4: Negative confidence score."""
    print("\n" + "=" * 70)
    print("DEMO 4: Invalid Confidence (Negative)")
    print("=" * 70)
    
    profile = {
        'candidate_id': 'cand_004',
        'full_name': 'Alice Wonder',
        'emails': ['alice@example.com'],
        'phones': [],
        'skills': [],
        'provenance': {},
        'overall_confidence': -0.5  # Invalid: < 0.0
    }
    
    report = validate_canonical_profile(profile)
    print_validation_report(report)


def demo_invalid_email_type():
    """Demo 5: Email list contains non-string."""
    print("\n" + "=" * 70)
    print("DEMO 5: Invalid Email Type (Not String)")
    print("=" * 70)
    
    profile = {
        'candidate_id': 'cand_005',
        'full_name': 'Charlie Brown',
        'emails': ['charlie@example.com', 12345],  # 12345 should be str
        'phones': [],
        'skills': [],
        'provenance': {},
        'overall_confidence': 0.8
    }
    
    report = validate_canonical_profile(profile)
    print_validation_report(report)


def demo_invalid_skill_type():
    """Demo 6: Skill list contains non-string."""
    print("\n" + "=" * 70)
    print("DEMO 6: Invalid Skill Type (Not String)")
    print("=" * 70)
    
    profile = {
        'candidate_id': 'cand_006',
        'full_name': 'Diana Prince',
        'emails': ['diana@example.com'],
        'phones': [],
        'skills': ['Python', 'Java', {'name': 'Go'}],  # Object should be str
        'provenance': {},
        'overall_confidence': 0.85
    }
    
    report = validate_canonical_profile(profile)
    print_validation_report(report)


def demo_invalid_experience_type():
    """Demo 7: Experience item not a dictionary."""
    print("\n" + "=" * 70)
    print("DEMO 7: Invalid Experience Type (Not Dict)")
    print("=" * 70)
    
    profile = {
        'candidate_id': 'cand_007',
        'full_name': 'Eve Wilson',
        'emails': ['eve@example.com'],
        'phones': [],
        'skills': [],
        'experience': ['Senior Engineer', 'Lead Developer'],  # Should be dicts
        'provenance': {},
        'overall_confidence': 0.9
    }
    
    report = validate_canonical_profile(profile)
    print_validation_report(report)


def demo_confidence_boundary_values():
    """Demo 8: Valid boundary confidence values."""
    print("\n" + "=" * 70)
    print("DEMO 8: Valid Confidence Boundary Values")
    print("=" * 70)
    
    for confidence_value in [0.0, 0.5, 1.0]:
        profile = {
            'candidate_id': f'cand_00{int(confidence_value*10)}',
            'full_name': f'Person {confidence_value}',
            'emails': ['test@example.com'],
            'phones': [],
            'skills': [],
            'provenance': {},
            'overall_confidence': confidence_value
        }
        
        report = validate_canonical_profile(profile)
        status = "✓" if report['valid'] else "✗"
        print(f"{status} Confidence {confidence_value}: {'VALID' if report['valid'] else 'INVALID'}")


def demo_batch_validation():
    """Demo 9: Batch validation of multiple profiles."""
    print("\n" + "=" * 70)
    print("DEMO 9: Batch Validation of Multiple Profiles")
    print("=" * 70)
    
    profiles = [
        {
            'candidate_id': 'cand_batch_1',
            'full_name': 'Valid Profile',
            'emails': ['valid@example.com'],
            'phones': [],
            'skills': ['Python'],
            'provenance': {},
            'overall_confidence': 0.9
        },
        {
            'candidate_id': 'cand_batch_2',
            'full_name': 'Invalid Profile',
            'emails': ['invalid@example.com'],
            'phones': [],
            'skills': [],
            'provenance': {},
            'overall_confidence': 1.5  # Invalid
        },
        {
            'candidate_id': 'cand_batch_3',
            'full_name': 'Another Valid',
            'emails': ['another@example.com'],
            'phones': [],
            'skills': ['Java', 'Go'],
            'provenance': {},
            'overall_confidence': 0.75
        },
        {
            'candidate_id': 'cand_batch_4',
            'full_name': 'Another Invalid',
            # Missing 'emails' (required field)
            'phones': [],
            'skills': [],
            'provenance': {},
            'overall_confidence': 0.85
        }
    ]
    
    summary = validate_batch(profiles)
    print_batch_report(summary, show_invalid_only=False)


def demo_complete_valid_profile():
    """Demo 10: Complete valid profile with all optional fields."""
    print("\n" + "=" * 70)
    print("DEMO 10: Complete Valid Profile (All Fields)")
    print("=" * 70)
    
    profile = {
        'candidate_id': 'cand_complete_001',
        'full_name': 'Jane Smith',
        'emails': ['jane.smith@company.com', 'jane@personal.com'],
        'phones': ['+1-555-0201', '+1-555-0202'],
        'headline': 'Principal Engineer | AI/ML Specialist | Ex-FAANG',
        'skills': [
            'Machine Learning', 'Python', 'TensorFlow', 'PyTorch',
            'AWS', 'Kubernetes', 'Go', 'Rust', 'SQL'
        ],
        'experience': [
            {
                'title': 'Principal Engineer',
                'company': 'Innovation Labs',
                'duration': '2 years',
                'location': 'San Francisco, CA'
            },
            {
                'title': 'Senior ML Engineer',
                'company': 'TechGiant Corp',
                'duration': '4 years',
                'location': 'Mountain View, CA'
            },
            {
                'title': 'ML Engineer',
                'company': 'StartupXYZ',
                'duration': '3 years',
                'location': 'San Jose, CA'
            }
        ],
        'education': [
            {
                'school': 'Stanford University',
                'degree': 'Ph.D.',
                'field': 'Computer Science',
                'graduation_year': 2018
            },
            {
                'school': 'Stanford University',
                'degree': 'B.S.',
                'field': 'Mathematics',
                'graduation_year': 2014
            }
        ],
        'provenance': {
            'sources': ['recruiter', 'linkedin', 'internal_database']
        },
        'overall_confidence': 0.98
    }
    
    report = validate_canonical_profile(profile)
    print_validation_report(report)


def main():
    """Run all demos."""
    print("\n" + "=" * 70)
    print("  CANONICAL PROFILE VALIDATION DEMONSTRATION")
    print("=" * 70)
    
    demo_valid_profile()
    demo_missing_required_field()
    demo_invalid_confidence_too_high()
    demo_invalid_confidence_negative()
    demo_invalid_email_type()
    demo_invalid_skill_type()
    demo_invalid_experience_type()
    demo_confidence_boundary_values()
    demo_batch_validation()
    demo_complete_valid_profile()
    
    print("\n" + "=" * 70)
    print("  DEMONSTRATION COMPLETE")
    print("=" * 70 + "\n")


if __name__ == "__main__":
    main()
