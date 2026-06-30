"""
Validation Demonstration
========================
This script demonstrates the validation features of the projector module.

Shows how the projector validates:
- Field paths exist in candidate data
- Schema structure is correct
- Field types are as expected
- Invalid mappings are detected
- Clear error messages are returned
"""

import sys
import json
import os

# Add parent directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from projector import (
    validate_projection_config,
    validate_field_path,
    print_validation_report,
    ValidationError
)


def demo_valid_schema():
    """Demo 1: Validating a correct schema."""
    print("\n" + "=" * 70)
    print("DEMO 1: Valid Schema Validation")
    print("=" * 70)
    
    schema = {
        'fields': [
            {'path': 'full_name', 'output_name': 'name'},
            {'path': 'emails[0]', 'output_name': 'primary_email'},
            {'path': 'skills', 'output_name': 'skills'}
        ]
    }
    
    candidate = {
        'full_name': 'John Smith',
        'emails': ['john@example.com'],
        'skills': ['Python', 'Java']
    }
    
    report = validate_projection_config(schema, candidate)
    print_validation_report(report)


def demo_invalid_field_path():
    """Demo 2: Invalid field path detection."""
    print("\n" + "=" * 70)
    print("DEMO 2: Invalid Field Path Detection")
    print("=" * 70)
    
    schema = {
        'fields': [
            {'path': 'unknown_field', 'output_name': 'output'}
        ]
    }
    
    candidate = {
        'full_name': 'John Smith',
        'email': 'john@example.com'
    }
    
    report = validate_projection_config(schema, candidate)
    print_validation_report(report)


def demo_invalid_array_index():
    """Demo 3: Array index out of bounds."""
    print("\n" + "=" * 70)
    print("DEMO 3: Array Index Out of Bounds")
    print("=" * 70)
    
    schema = {
        'fields': [
            {'path': 'emails[5]', 'output_name': 'alternate_email'}
        ]
    }
    
    candidate = {
        'emails': ['primary@example.com']
    }
    
    report = validate_projection_config(schema, candidate)
    print_validation_report(report)


def demo_invalid_nested_path():
    """Demo 4: Invalid nested path."""
    print("\n" + "=" * 70)
    print("DEMO 4: Invalid Nested Path")
    print("=" * 70)
    
    schema = {
        'fields': [
            {'path': 'experience[0].nonexistent_field', 'output_name': 'job_title'}
        ]
    }
    
    candidate = {
        'experience': [
            {'title': 'Engineer', 'company': 'TechCorp'}
        ]
    }
    
    report = validate_projection_config(schema, candidate)
    print_validation_report(report)


def demo_invalid_missing_value_option():
    """Demo 5: Invalid missing_value option."""
    print("\n" + "=" * 70)
    print("DEMO 5: Invalid missing_value Option")
    print("=" * 70)
    
    schema = {
        'fields': [
            {'path': 'full_name', 'output_name': 'name', 'missing_value': 'invalid_option'}
        ]
    }
    
    candidate = {'full_name': 'John Smith'}
    
    report = validate_projection_config(schema, candidate)
    print_validation_report(report)


def demo_multiple_errors():
    """Demo 6: Multiple errors detected."""
    print("\n" + "=" * 70)
    print("DEMO 6: Multiple Errors Detected")
    print("=" * 70)
    
    schema = {
        'fields': [
            {'path': 'unknown1', 'output_name': 'out1'},
            {'path': 'unknown2', 'output_name': 'out2'},
            {'path': 'emails[10]', 'output_name': 'email'}
        ]
    }
    
    candidate = {
        'full_name': 'John Smith',
        'emails': ['john@example.com']
    }
    
    report = validate_projection_config(schema, candidate)
    print_validation_report(report)


def demo_valid_complex_schema():
    """Demo 7: Valid complex schema with multiple data types."""
    print("\n" + "=" * 70)
    print("DEMO 7: Valid Complex Schema")
    print("=" * 70)
    
    schema = {
        'fields': [
            {'path': 'full_name', 'output_name': 'name'},
            {'path': 'headline', 'output_name': 'title'},
            {'path': 'emails[0]', 'output_name': 'primary_email'},
            {'path': 'phones[0]', 'output_name': 'phone'},
            {'path': 'skills', 'output_name': 'skills'},
            {'path': 'experience[0].title', 'output_name': 'current_role'},
            {'path': 'education[0].school', 'output_name': 'university'},
            {'path': 'overall_confidence', 'output_name': 'confidence_score'}
        ]
    }
    
    candidate = {
        'full_name': 'Jane Doe',
        'headline': 'Senior Engineer',
        'emails': ['jane@company.com', 'jane.doe@email.com'],
        'phones': ['+1-555-0123'],
        'skills': ['Python', 'Java', 'Go', 'Rust'],
        'experience': [
            {'title': 'Senior Software Engineer', 'company': 'TechCorp', 'years': 5},
            {'title': 'Software Engineer', 'company': 'StartupXYZ', 'years': 3}
        ],
        'education': [
            {'school': 'MIT', 'degree': 'BS', 'field': 'Computer Science'},
            {'school': 'Stanford', 'degree': 'MS', 'field': 'AI/ML'}
        ],
        'overall_confidence': 0.92
    }
    
    report = validate_projection_config(schema, candidate)
    print_validation_report(report)


def main():
    """Run all demos."""
    print("\n" + "=" * 70)
    print("  PROJECTOR VALIDATION DEMONSTRATION")
    print("=" * 70)
    
    demo_valid_schema()
    demo_invalid_field_path()
    demo_invalid_array_index()
    demo_invalid_nested_path()
    demo_invalid_missing_value_option()
    demo_multiple_errors()
    demo_valid_complex_schema()
    
    print("\n" + "=" * 70)
    print("  DEMONSTRATION COMPLETE")
    print("=" * 70 + "\n")


if __name__ == "__main__":
    main()
