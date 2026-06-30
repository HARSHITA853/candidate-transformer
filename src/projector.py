"""
Projector Module
================
This module transforms and projects candidate data into output formats.
It maps normalized data to desired output schema or structures.

Responsibilities:
- Transform candidate data into output schema
- Project data to different formats (JSON, CSV, database models, etc.)
- Map fields according to target requirements
- Prepare data for export or API consumption
"""

import json
import logging
import os

logger = logging.getLogger(__name__)


# ============================================================================
# VALIDATION FUNCTIONS
# ============================================================================

class ValidationError(Exception):
    """Custom exception for schema/projection validation errors."""
    pass


def validate_schema(schema):
    """
    Validate the overall output schema structure.
    
    Args:
        schema (dict): Schema configuration to validate
        
    Returns:
        tuple: (is_valid, error_message)
        
    Raises:
        ValidationError: If validation fails
    """
    if not isinstance(schema, dict):
        raise ValidationError("Schema must be a dictionary")
    
    if 'fields' not in schema:
        raise ValidationError("Schema must contain 'fields' key")
    
    if not isinstance(schema['fields'], list):
        raise ValidationError("Schema 'fields' must be a list")
    
    if len(schema['fields']) == 0:
        raise ValidationError("Schema 'fields' list cannot be empty")
    
    return True, None


def validate_field_config(field_config, field_index):
    """
    Validate a single field configuration.
    
    Args:
        field_config (dict): Field configuration to validate
        field_index (int): Index of field in schema (for error reporting)
        
    Returns:
        tuple: (is_valid, error_message)
        
    Raises:
        ValidationError: If validation fails
    """
    if not isinstance(field_config, dict):
        raise ValidationError(f"Field {field_index}: Configuration must be a dictionary")
    
    if 'path' not in field_config:
        raise ValidationError(f"Field {field_index}: Missing required 'path' key")
    
    path = field_config['path']
    if not isinstance(path, str) or not path.strip():
        raise ValidationError(f"Field {field_index}: 'path' must be a non-empty string, got '{path}'")
    
    output_name = field_config.get('output_name', path)
    if not isinstance(output_name, str) or not output_name.strip():
        raise ValidationError(f"Field {field_index}: 'output_name' must be a non-empty string")
    
    missing_value = field_config.get('missing_value', 'null')
    if missing_value not in ['null', 'omit']:
        raise ValidationError(f"Field {field_index}: 'missing_value' must be 'null' or 'omit', got '{missing_value}'")
    
    return True, None


def validate_field_path(path, candidate):
    """
    Validate that a field path can be resolved in the candidate data.
    
    Args:
        path (str): Field path to validate (e.g., 'emails[0]', 'experience[0].title')
        candidate (dict): Candidate profile to check against
        
    Returns:
        tuple: (is_valid, error_message, value_type)
        
    Raises:
        ValidationError: If path is invalid
    """
    if not isinstance(candidate, dict):
        raise ValidationError(f"Candidate data must be a dictionary")
    
    # Try to resolve the path
    value, found = get_nested_value(candidate, path)
    
    if not found:
        # Provide helpful error message
        root_field = path.split('[')[0].split('.')[0]
        if root_field not in candidate:
            raise ValidationError(
                f"Invalid field path '{path}': "
                f"Root field '{root_field}' not found in candidate. "
                f"Available fields: {', '.join(candidate.keys())}"
            )
        else:
            raise ValidationError(
                f"Invalid field path '{path}': "
                f"Path cannot be resolved. Check array indices and nested keys."
            )
    
    # Determine type
    value_type = type(value).__name__
    return True, None, value_type


def validate_projection_config(schema, candidate_sample):
    """
    Validate entire projection configuration against a sample candidate.
    
    Args:
        schema (dict): Output schema configuration
        candidate_sample (dict): Sample candidate profile to validate against
        
    Returns:
        dict: Validation report with 'valid' flag and 'errors' list
        
    Examples:
        >>> report = validate_projection_config(schema, candidate)
        >>> if not report['valid']:
        ...     for error in report['errors']:
        ...         print(error)
    """
    report = {
        'valid': True,
        'errors': [],
        'warnings': [],
        'field_analysis': []
    }
    
    try:
        # Validate schema structure
        validate_schema(schema)
    except ValidationError as e:
        report['valid'] = False
        report['errors'].append(str(e))
        return report
    
    # Validate each field
    for idx, field_config in enumerate(schema['fields']):
        field_report = {
            'field_index': idx,
            'path': field_config.get('path', 'MISSING'),
            'output_name': field_config.get('output_name', 'MISSING'),
            'valid': True,
            'error': None,
            'value_type': None
        }
        
        try:
            # Validate field config structure
            validate_field_config(field_config, idx)
            
            # Validate field path resolves in candidate
            validate_field_path(field_config['path'], candidate_sample)
            
            # Get type information
            value, _ = get_nested_value(candidate_sample, field_config['path'])
            field_report['value_type'] = type(value).__name__
            
        except ValidationError as e:
            field_report['valid'] = False
            field_report['error'] = str(e)
            report['valid'] = False
            report['errors'].append(str(e))
        
        report['field_analysis'].append(field_report)
    
    return report


def print_validation_report(report):
    """
    Print validation report in human-readable format.
    
    Args:
        report (dict): Validation report from validate_projection_config()
    """
    status = "VALID" if report['valid'] else "INVALID"
    print(f"\n{status} - Projection Configuration Validation\n")
    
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
    
    print("FIELD ANALYSIS:")
    for field_info in report['field_analysis']:
        status_icon = "OK" if field_info['valid'] else "ERROR"
        print(f"  {status_icon} Field {field_info['field_index']}: {field_info['output_name']}")
        print(f"      Path: {field_info['path']}")
        print(f"      Type: {field_info['value_type']}")
        if field_info['error']:
            print(f"      Error: {field_info['error']}")


def load_output_schema(config_path="config/output_schema.json"):
    """
    Load and validate output schema configuration from a JSON file.
    
    Args:
        config_path (str): Path to the output schema configuration file
        
    Returns:
        dict: Configuration dictionary with 'fields' key containing field mappings
              Returns empty dict if file not found or invalid
    """
    if not os.path.exists(config_path):
        print(f"Error: Output schema file not found at '{config_path}'")
        return {'fields': []}
    
    try:
        with open(config_path, 'r') as f:
            config = json.load(f)
        
        # Validate schema structure
        try:
            validate_schema(config)
            logger.info("Applied projection config")
            return config
        except ValidationError as e:
            print(f"Error: Invalid schema structure: {e}")
            return {'fields': []}
            
    except json.JSONDecodeError as e:
        print(f"Error: Failed to parse schema file '{config_path}': {e}")
        return {'fields': []}
    except Exception as e:
        print(f"Error: Unexpected error reading schema file '{config_path}': {e}")
        return {'fields': []}


def get_nested_value(obj, path):
    """
    Get a value from a nested object using a path.
    
    Supports both dictionary keys and list indices.
    
    Examples:
        'full_name' -> obj['full_name']
        'emails[0]' -> obj['emails'][0]
        'experience[0].title' -> obj['experience'][0]['title']
    
    Args:
        obj (dict): The object to retrieve value from
        path (str): The path to the value (supports nested keys and array indices)
        
    Returns:
        tuple: (value, found) where value is the retrieved value and found indicates if it exists
    """
    if not isinstance(obj, dict):
        return None, False
    
    # Split path by dots and brackets
    current = obj
    parts = path.replace('[', '.').replace(']', '').split('.')
    
    for part in parts:
        if part == '':
            continue
        
        # Try to convert to integer for array index
        if part.isdigit():
            if isinstance(current, list):
                idx = int(part)
                if 0 <= idx < len(current):
                    current = current[idx]
                else:
                    return None, False
            else:
                return None, False
        else:
            # Dictionary key access
            if isinstance(current, dict) and part in current:
                current = current[part]
            else:
                return None, False
    
    return current, True


def project_candidate(candidate, schema):
    """
    Project a candidate profile to the desired output schema.
    
    Args:
        candidate (dict): Candidate profile data
        schema (dict): Output schema configuration with 'fields' key
        
    Returns:
        dict: Projected candidate profile in output format
        
    Raises:
        ValidationError: If schema is invalid or field paths cannot be resolved
    """
    if not isinstance(candidate, dict):
        raise ValidationError("Candidate must be a dictionary")
    
    if not isinstance(schema, dict) or 'fields' not in schema:
        raise ValidationError("Schema must contain 'fields' key")
    
    output = {}
    errors = []
    
    for field_config in schema['fields']:
        try:
            path = field_config.get('path')
            output_name = field_config.get('output_name', path)
            missing_value = field_config.get('missing_value', 'null')
            
            # Validate field configuration
            validate_field_config(field_config, schema['fields'].index(field_config))
            
            # Get the value from candidate using the path
            value, found = get_nested_value(candidate, path)
            
            if found:
                # Value exists, add it to output
                output[output_name] = value
            else:
                # Value is missing, apply missing_value behavior
                if missing_value == 'null':
                    output[output_name] = None
                elif missing_value == 'omit':
                    # Skip this field (don't add to output)
                    pass
                else:
                    # Default to null
                    output[output_name] = None
        
        except ValidationError as e:
            errors.append(str(e))
    
    if errors:
        raise ValidationError(f"Projection errors: {'; '.join(errors)}")

    logger.info("Projected candidate fields")
    return output


def project_batch(candidates, schema):
    """
    Project multiple candidate profiles to output format.
    
    Args:
        candidates (list): List of candidate profiles
        schema (dict): Output schema configuration
        
    Returns:
        tuple: (projected_list, errors_list) where projected_list contains successfully
               projected candidates and errors_list contains error messages
    """
    if not isinstance(candidates, list):
        return [], ["Candidates must be a list"]
    
    if len(candidates) == 0:
        return [], []
    
    projected_list = []
    errors = []
    
    for idx, candidate in enumerate(candidates):
        try:
            projected_candidate = project_candidate(candidate, schema)
            projected_list.append(projected_candidate)
        except ValidationError as e:
            errors.append(f"Candidate {idx}: {str(e)}")
            # Continue processing other candidates
            projected_list.append({})  # Add empty dict as placeholder
    
    return projected_list, errors


def project_to_csv_rows(candidates, schema):
    """
    Project candidates to CSV-compatible format.
    
    Args:
        candidates (list): List of candidate profiles
        schema (dict): Output schema configuration
        
    Returns:
        tuple: (fieldnames, rows, errors) where fieldnames is list of column headers,
               rows is list of dictionaries, and errors is list of error messages
    """
    projected, errors = project_batch(candidates, schema)
    
    if not projected:
        return [], [], errors
    
    # Filter out empty results
    valid_projected = [p for p in projected if p]
    
    if not valid_projected:
        return [], [], errors
    
    # Extract fieldnames from first valid row
    fieldnames = list(valid_projected[0].keys())
    
    return fieldnames, valid_projected, errors


if __name__ == "__main__":
    # For testing purposes
    print("=== Testing Projector Module with Validation ===")
    
    # Load and validate schema
    print("\n[Step 1] Loading and validating output schema...")
    schema = load_output_schema()
    
    if not schema.get('fields'):
        print("Error: Could not load schema")
    else:
        print(f"Loaded schema with {len(schema['fields'])} fields")
    
    print("\n" + "=" * 70)
    
    # Test with sample candidate
    print("\n[Step 2] Testing validation with sample candidate:\n")
    
    sample_candidate = {
        'full_name': 'John Smith',
        'headline': 'Senior Software Engineer',
        'emails': ['john.smith@email.com', 'john@company.com'],
        'phones': ['+919876543210'],
        'skills': ['Python', 'Java', 'AWS'],
        'experience': [
            {
                'title': 'Senior Software Engineer',
                'company': 'Tech Solutions Inc',
                'duration': '2 years'
            }
        ],
        'education': [],
        'overall_confidence': 0.95
    }
    
    # Validate schema against sample candidate
    report = validate_projection_config(schema, sample_candidate)
    print_validation_report(report)
    
    print("\n" + "=" * 70)
    print("\n[Step 3] Testing projection with valid schema:\n")
    
    try:
        projected = project_candidate(sample_candidate, schema)
        print("Projected candidate:")
        print(json.dumps(projected, indent=2))
    except ValidationError as e:
        print(f"Projection failed: {e}")
    
    print("\n" + "=" * 70)
    print("\n[Step 4] Testing error handling with invalid schema:\n")
    
    # Test with invalid schema (missing required field)
    invalid_schema = {
        'fields': [
            {
                'path': 'unknown_field_that_does_not_exist',
                'output_name': 'invalid_field',
                'missing_value': 'null'
            }
        ]
    }
    
    report = validate_projection_config(invalid_schema, sample_candidate)
    print_validation_report(report)
    
    print("\n" + "=" * 70)
    print("\n[Step 5] Testing batch projection:\n")
    
    candidates = [sample_candidate, sample_candidate]
    projected_batch, errors = project_batch(candidates, schema)
    
    print(f"Projected {len(projected_batch)} candidates")
    if errors:
        print("Errors encountered:")
        for error in errors:
            print(f"  - {error}")
    else:
        print("All candidates projected successfully")
    
    print("\n" + "=" * 70)
    print("\n[Step 6] Testing nested path access:\n")
    
    # Test get_nested_value
    test_paths = [
        'full_name',
        'emails[0]',
        'emails[1]',
        'phones[0]',
        'skills[2]',
        'experience[0].title',
        'education[0]'
    ]
    
    print("Path Access Tests:")
    for path in test_paths:
        value, found = get_nested_value(sample_candidate, path)
        status = "found" if found else "not found"
        print(f"  {path}: {value} ({status})")
    
    print("\n" + "=" * 70)
