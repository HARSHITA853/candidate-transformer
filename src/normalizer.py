"""
Normalizer Module
=================
This module standardizes and cleans candidate profile data.
It ensures all data is in a consistent format and structure.

Responsibilities:
- Standardize data formats (dates, phone numbers, addresses, etc.)
- Clean and validate data entries
- Handle missing or inconsistent data
- Normalize text (capitalization, spacing, etc.)
"""

import logging
import math

logger = logging.getLogger(__name__)


# Mapping of skill variations to standard names
SKILL_MAPPING = {
    'cpp': 'C++',
    'c++': 'C++',
    'c plus plus': 'C++',
    'py': 'Python',
    'python': 'Python',
    'js': 'JavaScript',
    'javascript': 'JavaScript',
    'ts': 'TypeScript',
    'typescript': 'TypeScript',
    'java': 'Java',
    'sql': 'SQL',
    'aws': 'AWS',
    'gcp': 'Google Cloud',
    'azure': 'Azure',
    'docker': 'Docker',
    'kubernetes': 'Kubernetes',
    'ml': 'Machine Learning',
    'ai': 'Artificial Intelligence',
}


def _is_missing_value(value):
    """Return True for empty strings, None, and NaN-style values."""
    if value is None:
        return True

    if isinstance(value, str):
        return value.strip() == "" or value.strip().lower() == "nan"

    if isinstance(value, float):
        return math.isnan(value)

    return False


def normalize_email(email):
    """
    Normalize email address.
    
    Rules:
    - Convert to lowercase
    - Strip leading/trailing whitespace
    
    Args:
        email (str): Raw email address
        
    Returns:
        str: Normalized email address, or empty string if None
    """
    if _is_missing_value(email):
        return ""
    
    return str(email).strip().lower()


def normalize_phone(phone):
    """
    Normalize phone number.
    
    Rules:
    - Convert Indian mobile numbers (10 digits) to E.164 format (+91...)
    - Remove spaces, hyphens, and parentheses
    
    Args:
        phone (str): Raw phone number
        
    Returns:
        str: Normalized phone number in E.164 format, or empty string if None
    """
    if _is_missing_value(phone):
        return ""
    
    phone_str = str(phone).strip()
    if phone_str.lower() == "nan":
        return ""

    # Convert to string and remove common separators
    phone_str = phone_str.replace(" ", "").replace("-", "").replace("(", "").replace(")", "")

    # Keep only digits and an initial + sign for valid phone formats
    if phone_str.startswith("+"):
        digits = "".join(ch for ch in phone_str if ch.isdigit())
        if digits:
            return f"+{digits}"
        return ""

    digits_only = "".join(ch for ch in phone_str if ch.isdigit())

    # If it's a 10-digit Indian number, convert to E.164 format
    if digits_only.isdigit() and len(digits_only) == 10:
        return f"+91{digits_only}"

    # Reject malformed numbers that contain non-digits after cleaning
    if phone_str and not digits_only:
        return ""

    return digits_only


def normalize_skill(skill):
    """
    Normalize skill name.
    
    Rules:
    - Convert to lowercase for lookup
    - Map common variations to standard names
    - Title case the result
    
    Args:
        skill (str): Raw skill name
        
    Returns:
        str: Normalized skill name, or empty string if None
    """
    if skill is None:
        return ""
    
    # Convert to lowercase for comparison
    skill_lower = str(skill).strip().lower()
    
    # Check if skill is in the mapping dictionary
    if skill_lower in SKILL_MAPPING:
        return SKILL_MAPPING[skill_lower]
    
    # If not in mapping, return title-cased version
    return skill_lower.title()


def normalize_name(name):
    """
    Normalize candidate name.
    
    Rules:
    - Strip leading/trailing whitespace
    - Convert to title case
    - Remove extra internal spaces
    
    Args:
        name (str): Raw name
        
    Returns:
        str: Normalized name, or empty string if None
    """
    if _is_missing_value(name):
        return ""
    
    # Strip spaces and convert to string
    name_str = str(name).strip()
    
    # Remove extra spaces between words
    name_str = " ".join(name_str.split())
    
    # Convert to title case
    return name_str.title()


def normalize_candidate_data(candidate):
    """
    Normalize a single candidate's profile data.
    
    Args:
        candidate (dict): Raw candidate profile data
        
    Returns:
        dict: Normalized candidate profile data
    """
    if not isinstance(candidate, dict):
        return {}
    
    normalized = candidate.copy()
    
    # Normalize common fields if they exist
    if 'name' in normalized:
        normalized['name'] = normalize_name(normalized['name'])
    
    if 'email' in normalized:
        normalized['email'] = normalize_email(normalized['email'])
    
    if 'phone' in normalized:
        normalized['phone'] = normalize_phone(normalized['phone'])
    
    # Normalize list-based fields if present
    if 'emails' in normalized and isinstance(normalized['emails'], list):
        normalized['emails'] = [normalize_email(email) for email in normalized['emails']]
        normalized['emails'] = [email for email in normalized['emails'] if email]

    if 'phones' in normalized and isinstance(normalized['phones'], list):
        normalized['phones'] = [normalize_phone(phone) for phone in normalized['phones']]
        normalized['phones'] = [phone for phone in normalized['phones'] if phone]

    # Normalize skills if present. CSV exports sometimes store skills as a
    # comma-separated string, while JSON sources usually provide a list.
    if 'skills' in normalized and isinstance(normalized['skills'], str):
        normalized['skills'] = [
            skill.strip() for skill in normalized['skills'].split(',') if skill.strip()
        ]

    if 'skills' in normalized and isinstance(normalized['skills'], list):
        normalized['skills'] = [normalize_skill(skill) for skill in normalized['skills']]
        normalized['skills'] = [skill for skill in normalized['skills'] if skill]
    
    # Normalize title if present
    if 'title' in normalized:
        normalized['title'] = normalize_name(normalized['title'])
    
    # Normalize headline if present
    if 'headline' in normalized:
        normalized['headline'] = str(normalized['headline']).strip()
    
    return normalized


def normalize_batch(candidates):
    """
    Normalize multiple candidate profiles.
    
    Args:
        candidates (list): List of raw candidate profiles
        
    Returns:
        list: List of normalized candidate profiles
    """
    if not isinstance(candidates, list):
        return []
    
    normalized_list = []
    for candidate in candidates:
        normalized_candidate = normalize_candidate_data(candidate)
        normalized_list.append(normalized_candidate)

    logger.info("Normalized %d candidates", len(normalized_list))
    return normalized_list


if __name__ == "__main__":
    # For testing purposes
    print("=== Testing Normalizer Module ===\n")
    
    # Test email normalization
    print("Email Normalization:")
    print(f"  'John.Smith@EMAIL.COM  ' -> '{normalize_email('John.Smith@EMAIL.COM  ')}'")
    print(f"  None -> '{normalize_email(None)}'")
    
    # Test phone normalization
    print("\nPhone Normalization:")
    print(f"  '9876543210' -> '{normalize_phone('9876543210')}'")
    print(f"  '+91-98765-43210' -> '{normalize_phone('+91-98765-43210')}'")
    print(f"  None -> '{normalize_phone(None)}'")
    
    # Test skill normalization
    print("\nSkill Normalization:")
    print(f"  'cpp' -> '{normalize_skill('cpp')}'")
    print(f"  'c plus plus' -> '{normalize_skill('c plus plus')}'")
    print(f"  'py' -> '{normalize_skill('py')}'")
    print(f"  'javascript' -> '{normalize_skill('javascript')}'")
    print(f"  'machine learning' -> '{normalize_skill('machine learning')}'")
    
    # Test name normalization
    print("\nName Normalization:")
    print(f"  '  john smith  ' -> '{normalize_name('  john smith  ')}'")
    print(f"  'SARAH JOHNSON' -> '{normalize_name('SARAH JOHNSON')}'")
    print(f"  'michael  chen' -> '{normalize_name('michael  chen')}'")
    
    # Test full candidate normalization
    print("\nFull Candidate Normalization:")
    test_candidate = {
        'name': '  john smith  ',
        'email': 'JOHN@EMAIL.COM  ',
        'phone': '9876543210',
        'title': 'senior software engineer',
        'skills': ['py', 'cpp', 'aws', 'docker']
    }
    
    normalized = normalize_candidate_data(test_candidate)
    print(f"  Original: {test_candidate}")
    print(f"  Normalized: {normalized}")
