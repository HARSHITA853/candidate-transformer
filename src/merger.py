"""
Merger Module
=============
This module combines and merges candidate profile data from multiple sources.
It reconciles duplicate or overlapping information from different inputs.

Responsibilities:
- Identify duplicate or similar candidate profiles
- Merge profile information intelligently using explicit conflict resolution rules
- Handle conflicting data from multiple sources
- Create unified candidate profiles with detailed provenance tracking
"""

import logging
from difflib import SequenceMatcher

from normalizer import normalize_email, normalize_phone, normalize_name

logger = logging.getLogger(__name__)


# ============================================================================
# MERGE STRATEGY DEFINITIONS
# ============================================================================
# Defines how each field should be merged when conflicts occur

MERGE_RULES = {
    'full_name': {
        'strategy': 'prefer_source',
        'preference': 'linkedin',
        'reason': 'LinkedIn profiles typically have more complete and verified names'
    },
    'headline': {
        'strategy': 'prefer_source',
        'preference': 'linkedin',
        'reason': 'LinkedIn has professional headlines; recruiters rarely have this field'
    },
    'emails': {
        'strategy': 'merge_unique',
        'deduplication': 'case_insensitive',
        'reason': 'Both sources may have valid email addresses; combine and deduplicate'
    },
    'phones': {
        'strategy': 'merge_unique',
        'deduplication': 'normalized',
        'reason': 'Both sources may have different phone numbers; combine and deduplicate'
    },
    'skills': {
        'strategy': 'merge_unique',
        'deduplication': 'normalized',
        'reason': 'Combine skills from both sources; may have different skill lists'
    },
    'experience': {
        'strategy': 'prefer_source',
        'preference': 'linkedin',
        'reason': 'LinkedIn has structured, detailed work history'
    },
    'education': {
        'strategy': 'prefer_source',
        'preference': 'linkedin',
        'reason': 'LinkedIn has comprehensive education information'
    }
}

# Source confidence scores
SOURCE_CONFIDENCE = {
    'linkedin': 0.9,
    'recruiter': 0.8,
    'unstructured': 0.7,
    'internal_database': 0.85,
    'unknown': 0.5,
    None: 0.0
}


def get_source_confidence(source):
    """Get confidence score for a source."""
    return SOURCE_CONFIDENCE.get(source, SOURCE_CONFIDENCE['unknown'])


def get_merge_rule(field_name):
    """
    Get the merge rule for a specific field.
    
    Args:
        field_name (str): Name of the field
        
    Returns:
        dict: Merge rule for the field (or default rule if not defined)
    """
    if field_name in MERGE_RULES:
        return MERGE_RULES[field_name]
    
    # Default rule for unknown fields: prefer LinkedIn, then recruiter
    return {
        'strategy': 'prefer_source',
        'preference': 'linkedin',
        'reason': 'Default rule: prefer LinkedIn, fallback to recruiter'
    }


def similarity_ratio(str1, str2):
    """
    Calculate similarity ratio between two strings.
    
    Args:
        str1 (str): First string
        str2 (str): Second string
        
    Returns:
        float: Similarity ratio between 0.0 and 1.0
    """
    if not str1 or not str2:
        return 0.0
    
    return SequenceMatcher(None, str1.lower(), str2.lower()).ratio()


def are_similar_names(name1, name2, threshold=0.8):
    """
    Check if two names are similar (for duplicate detection).
    
    Args:
        name1 (str): First name
        name2 (str): Second name
        threshold (float): Similarity threshold (0.0 to 1.0)
        
    Returns:
        bool: True if names are similar
    """
    if not name1 or not name2:
        return False
    
    ratio = similarity_ratio(name1, name2)
    return ratio >= threshold


def merge_field_prefer_source(recruiter_val, linkedin_val, field_name, preference):
    """
    Merge field using 'prefer_source' strategy.
    
    Selects value from preferred source, falls back to other source if preferred is empty.
    
    Args:
        recruiter_val: Value from recruiter source
        linkedin_val: Value from LinkedIn source
        field_name (str): Name of field
        preference (str): 'linkedin' or 'recruiter'
        
    Returns:
        tuple: (merged_value, provenance_dict)
    """
    sources_available = []
    if recruiter_val:
        sources_available.append('recruiter')
    if linkedin_val:
        sources_available.append('linkedin')
    
    selected_value = None
    selected_source = None
    decision_reason = None
    
    if preference == 'linkedin':
        if linkedin_val:
            selected_value = linkedin_val
            selected_source = 'linkedin'
            decision_reason = f"Preferred source (LinkedIn) has value"
        elif recruiter_val:
            selected_value = recruiter_val
            selected_source = 'recruiter'
            decision_reason = f"Preferred source (LinkedIn) empty; using fallback (recruiter)"
        else:
            decision_reason = "Both sources empty"
    
    elif preference == 'recruiter':
        if recruiter_val:
            selected_value = recruiter_val
            selected_source = 'recruiter'
            decision_reason = f"Preferred source (recruiter) has value"
        elif linkedin_val:
            selected_value = linkedin_val
            selected_source = 'linkedin'
            decision_reason = f"Preferred source (recruiter) empty; using fallback (LinkedIn)"
        else:
            decision_reason = "Both sources empty"
    
    # Map preference to method for backward compatibility
    method_map = {
        'linkedin': 'prefer_linkedin',
        'recruiter': 'prefer_recruiter'
    }
    
    provenance = {
        'field': field_name,
        'value': selected_value,
        'source': selected_source,
        'strategy': 'prefer_source',
        'method': method_map.get(preference, 'prefer_linkedin'),  # For backward compatibility with tests
        'preference': preference,
        'confidence': get_source_confidence(selected_source),
        'sources_available': sources_available,
        'recruiter_value': recruiter_val,
        'linkedin_value': linkedin_val,
        'decision_reason': decision_reason,
        'recruiter_has_data': bool(recruiter_val),
        'linkedin_has_data': bool(linkedin_val)
    }
    
    return selected_value, provenance


def merge_field_merge_unique(recruiter_list, linkedin_list, field_name):
    """
    Merge field using 'merge_unique' strategy.
    
    Combines values from both sources and removes duplicates.
    
    Args:
        recruiter_list (list): Values from recruiter source
        linkedin_list (list): Values from LinkedIn source
        field_name (str): Name of field
        
    Returns:
        tuple: (merged_list, provenance_dict)
    """
    if not isinstance(recruiter_list, list):
        recruiter_list = []
    if not isinstance(linkedin_list, list):
        linkedin_list = []
    
    # Combine and deduplicate
    combined = recruiter_list + linkedin_list
    
    # Remove duplicates while preserving order
    seen = set()
    deduplicated = []
    duplicates_removed = 0
    
    for item in combined:
        if isinstance(item, dict):
            item_str = str(item)
        else:
            item_str = str(item).lower() if isinstance(item, str) else str(item)
        
        if item_str not in seen:
            seen.add(item_str)
            deduplicated.append(item)
        else:
            duplicates_removed += 1
    
    # Track sources
    sources = []
    if recruiter_list:
        sources.append('recruiter')
    if linkedin_list:
        sources.append('linkedin')
    
    decision_reason = (
        f"Merged unique values from recruiter ({len(recruiter_list)} items) "
        f"and LinkedIn ({len(linkedin_list)} items); "
        f"removed {duplicates_removed} duplicates; final: {len(deduplicated)}"
    )
    
    provenance = {
        'field': field_name,
        'value': deduplicated,
        'strategy': 'merge_unique',
        'method': 'combine_and_deduplicate',  # For backward compatibility with tests
        'sources': sources,
        'sources_available': sources,  # For consistency
        'confidence': 0.85,  # Combined data gets average confidence
        'recruiter_count': len(recruiter_list),
        'linkedin_count': len(linkedin_list),
        'final_count': len(deduplicated),
        'duplicates_removed': duplicates_removed,
        'decision_reason': decision_reason,
        'recruiter_has_data': len(recruiter_list) > 0,
        'linkedin_has_data': len(linkedin_list) > 0
    }
    
    return deduplicated, provenance


def apply_merge_rule(recruiter_val, linkedin_val, field_name):
    """
    Apply the merge rule for a field.
    
    This is the main decision point for conflict resolution.
    Looks up the merge rule for the field and applies it.
    
    Args:
        recruiter_val: Value from recruiter source
        linkedin_val: Value from LinkedIn source
        field_name (str): Name of the field
        
    Returns:
        tuple: (merged_value, provenance_dict)
    """
    rule = get_merge_rule(field_name)
    
    if rule['strategy'] == 'prefer_source':
        return merge_field_prefer_source(
            recruiter_val,
            linkedin_val,
            field_name,
            preference=rule.get('preference', 'linkedin')
        )
    
    elif rule['strategy'] == 'merge_unique':
        recruiter_list = recruiter_val if isinstance(recruiter_val, list) else (
            [recruiter_val] if recruiter_val else []
        )
        linkedin_list = linkedin_val if isinstance(linkedin_val, list) else (
            [linkedin_val] if linkedin_val else []
        )
        return merge_field_merge_unique(recruiter_list, linkedin_list, field_name)
    
    # Fallback: prefer LinkedIn
    return merge_field_prefer_source(
        recruiter_val,
        linkedin_val,
        field_name,
        preference='linkedin'
    )



def _get_profile_field_values(profile, field_name):
    """Extract normalized field values from a profile for matching."""
    if not isinstance(profile, dict):
        return []

    if field_name == 'email':
        direct_email = profile.get('email')
        if direct_email:
            return [normalize_email(direct_email)]

        emails = profile.get('emails', [])
        if isinstance(emails, list):
            return [normalize_email(value) for value in emails if normalize_email(value)]
        return []

    if field_name == 'phone':
        direct_phone = profile.get('phone')
        if direct_phone:
            return [normalize_phone(direct_phone)]

        phones = profile.get('phones', [])
        if isinstance(phones, list):
            return [normalize_phone(value) for value in phones if normalize_phone(value)]
        return []

    if field_name == 'name':
        name = profile.get('name') or profile.get('full_name')
        if name:
            return [normalize_name(name)]
        return []

    return []


def match_candidate_profiles(recruiter_data, linkedin_data):
    """Determine whether two profiles belong to the same candidate."""
    if not isinstance(recruiter_data, dict):
        recruiter_data = {}
    if not isinstance(linkedin_data, dict):
        linkedin_data = {}

    recruiter_emails = _get_profile_field_values(recruiter_data, 'email')
    linkedin_emails = _get_profile_field_values(linkedin_data, 'email')
    if recruiter_emails and linkedin_emails:
        shared_emails = set(recruiter_emails) & set(linkedin_emails)
        if shared_emails:
            return {
                'matched': True,
                'rule': 'email',
                'reason': 'Email match'
            }

    recruiter_phones = _get_profile_field_values(recruiter_data, 'phone')
    linkedin_phones = _get_profile_field_values(linkedin_data, 'phone')
    if recruiter_phones and linkedin_phones:
        shared_phones = set(recruiter_phones) & set(linkedin_phones)
        if shared_phones:
            return {
                'matched': True,
                'rule': 'phone',
                'reason': 'Phone match'
            }

    recruiter_names = _get_profile_field_values(recruiter_data, 'name')
    linkedin_names = _get_profile_field_values(linkedin_data, 'name')
    if recruiter_names and linkedin_names:
        for recruiter_name in recruiter_names:
            for linkedin_name in linkedin_names:
                if are_similar_names(recruiter_name, linkedin_name, threshold=0.7):
                    return {
                        'matched': True,
                        'rule': 'name',
                        'reason': 'Name similarity'
                    }

    return {
        'matched': False,
        'rule': 'none',
        'reason': 'No matching email, phone or name found'
    }


def merge_profiles(recruiter_data, linkedin_data):
    """
    Merge recruiter and LinkedIn candidate profiles into a unified profile.
    
    Conflict Resolution Rules (defined in MERGE_RULES):
    - full_name: Prefer LinkedIn (more complete)
    - headline: Prefer LinkedIn (recruiters rarely have this)
    - emails: Merge unique values (both sources may have different emails)
    - phones: Merge unique values (both sources may have different numbers)
    - skills: Merge unique values (combine skill lists)
    - experience: Prefer LinkedIn (more structured and detailed)
    - education: Prefer LinkedIn (more comprehensive)
    
    Args:
        recruiter_data (dict): Candidate profile from recruiter source
        linkedin_data (dict): Candidate profile from LinkedIn source
        
    Returns:
        dict: Merged candidate profile with detailed conflict resolution tracking
    """
    if not isinstance(recruiter_data, dict):
        recruiter_data = {}
    if not isinstance(linkedin_data, dict):
        linkedin_data = {}

    match_result = match_candidate_profiles(recruiter_data, linkedin_data)
    
    # Initialize merged candidate
    merged = {
        'candidate_id': None,
        'full_name': None,
        'emails': [],
        'phones': [],
        'headline': None,
        'skills': [],
        'experience': [],
        'education': [],
        'provenance': {
            'sources': [],
            'merge_rules': MERGE_RULES,
            'field_provenance': {},
            'match_rule': match_result['rule'],
            'match_reason': match_result['reason']
        },
        'overall_confidence': 0.0
    }
    
    # Track which sources have data
    if any(recruiter_data.values()):
        merged['provenance']['sources'].append('recruiter')
    if any(linkedin_data.values()):
        merged['provenance']['sources'].append('linkedin')
    
    # ====================================================================
    # Apply merge rules for each field
    # ====================================================================
    
    # full_name (prefer LinkedIn)
    name_val, name_prov = apply_merge_rule(
        recruiter_data.get('name'),
        linkedin_data.get('name'),
        'full_name'
    )
    name_prov['rule_reason'] = get_merge_rule('full_name')['reason']
    merged['full_name'] = name_val
    merged['provenance']['field_provenance']['full_name'] = name_prov
    
    # headline (prefer LinkedIn)
    headline_val, headline_prov = apply_merge_rule(
        recruiter_data.get('headline'),
        linkedin_data.get('headline'),
        'headline'
    )
    headline_prov['rule_reason'] = get_merge_rule('headline')['reason']
    merged['headline'] = headline_val
    merged['provenance']['field_provenance']['headline'] = headline_prov
    
    # emails (merge unique)
    recruiter_emails = [recruiter_data['email']] if recruiter_data.get('email') else []
    linkedin_emails = linkedin_data.get('emails', []) if isinstance(linkedin_data.get('emails'), list) else []
    
    merged_emails, emails_prov = apply_merge_rule(
        recruiter_emails,
        linkedin_emails,
        'emails'
    )
    emails_prov['rule_reason'] = get_merge_rule('emails')['reason']
    merged['emails'] = merged_emails
    merged['provenance']['field_provenance']['emails'] = emails_prov
    
    # phones (merge unique)
    recruiter_phones = [recruiter_data['phone']] if recruiter_data.get('phone') else []
    linkedin_phones = linkedin_data.get('phones', []) if isinstance(linkedin_data.get('phones'), list) else []
    
    merged_phones, phones_prov = apply_merge_rule(
        recruiter_phones,
        linkedin_phones,
        'phones'
    )
    phones_prov['rule_reason'] = get_merge_rule('phones')['reason']
    merged['phones'] = merged_phones
    merged['provenance']['field_provenance']['phones'] = phones_prov
    
    # skills (merge unique)
    recruiter_skills = recruiter_data.get('skills', []) if isinstance(recruiter_data.get('skills'), list) else []
    linkedin_skills = linkedin_data.get('skills', []) if isinstance(linkedin_data.get('skills'), list) else []
    
    merged_skills, skills_prov = apply_merge_rule(
        recruiter_skills,
        linkedin_skills,
        'skills'
    )
    skills_prov['rule_reason'] = get_merge_rule('skills')['reason']
    merged['skills'] = merged_skills
    merged['provenance']['field_provenance']['skills'] = skills_prov
    
    # experience (prefer LinkedIn)
    recruiter_exp = recruiter_data.get('experience', []) if isinstance(recruiter_data.get('experience'), list) else []
    linkedin_exp = linkedin_data.get('experience', []) if isinstance(linkedin_data.get('experience'), list) else []
    
    merged_exp, exp_prov = apply_merge_rule(
        recruiter_exp,
        linkedin_exp,
        'experience'
    )
    exp_prov['rule_reason'] = get_merge_rule('experience')['reason']
    merged['experience'] = merged_exp
    merged['provenance']['field_provenance']['experience'] = exp_prov
    
    # education (prefer LinkedIn)
    recruiter_edu = recruiter_data.get('education', []) if isinstance(recruiter_data.get('education'), list) else []
    linkedin_edu = linkedin_data.get('education', []) if isinstance(linkedin_data.get('education'), list) else []
    
    merged_edu, edu_prov = apply_merge_rule(
        recruiter_edu,
        linkedin_edu,
        'education'
    )
    edu_prov['rule_reason'] = get_merge_rule('education')['reason']
    merged['education'] = merged_edu
    merged['provenance']['field_provenance']['education'] = edu_prov

    logger.info("Matched candidate via %s", match_result['rule'])
    return merged


def detect_duplicates(candidates):
    """
    Detect potential duplicate or similar candidate profiles.
    
    Args:
        candidates (list): List of candidate profiles
        
    Returns:
        list: List of tuples containing potentially duplicate profile pairs with similarity score
    """
    if not isinstance(candidates, list) or len(candidates) < 2:
        return []
    
    duplicates = []
    
    for i in range(len(candidates)):
        for j in range(i + 1, len(candidates)):
            name1 = candidates[i].get('name', '')
            name2 = candidates[j].get('name', '')
            
            # Check if names are similar
            if are_similar_names(name1, name2):
                similarity = similarity_ratio(name1, name2)
                duplicates.append({
                    'candidate1_idx': i,
                    'candidate2_idx': j,
                    'name1': name1,
                    'name2': name2,
                    'similarity': similarity
                })
    
    return duplicates


def print_merge_rules():
    """Print all merge rules in a human-readable format."""
    print("\n" + "=" * 70)
    print("MERGE RULES - Conflict Resolution Strategy")
    print("=" * 70)
    
    for field, rule in MERGE_RULES.items():
        print(f"\n[{field}]")
        print(f"  Strategy: {rule['strategy']}")
        
        if rule['strategy'] == 'prefer_source':
            print(f"  Preference: {rule['preference']}")
        
        print(f"  Reason: {rule['reason']}")


if __name__ == "__main__":
    # For testing purposes
    print("=== Testing Merger Module with Explicit Conflict Resolution ===")
    
    # Print merge rules
    print_merge_rules()
    
    print("\n" + "=" * 70)
    print("EXAMPLE: Merging Candidate Profiles")
    print("=" * 70 + "\n")
    
    # Sample recruiter data
    recruiter = {
        'name': 'John Smith',
        'email': 'john.smith@email.com',
        'phone': '9876543210',
        'current_company': 'Tech Solutions Inc',
        'title': 'Senior Software Engineer'
    }
    
    # Sample LinkedIn data
    linkedin = {
        'name': 'John M. Smith',
        'headline': 'Software Engineer at Tech Solutions | 8+ years experience',
        'skills': ['Python', 'Java', 'AWS', 'Docker', 'Kubernetes'],
        'experience': [
            {
                'title': 'Senior Software Engineer',
                'company': 'Tech Solutions Inc',
                'duration': '2 years'
            }
        ],
        'education': [
            {
                'school': 'Stanford University',
                'degree': 'B.S.',
                'field': 'Computer Science'
            }
        ]
    }
    
    print("Merging profiles...\n")
    merged = merge_profiles(recruiter, linkedin)
    
    import json
    
    print("Merged Profile:")
    print(json.dumps(merged, indent=2))
    
    print("\n" + "=" * 70)
    print("CONFLICT RESOLUTION DECISIONS")
    print("=" * 70)
    
    for field, prov in merged['provenance']['field_provenance'].items():
        if prov.get('decision_reason'):
            print(f"\n[{field}]")
            print(f"  Rule Reason: {prov.get('rule_reason')}")
            print(f"  Decision: {prov.get('decision_reason')}")
            print(f"  Source Used: {prov.get('source')}")
            print(f"  Confidence: {prov.get('confidence'):.0%}")
