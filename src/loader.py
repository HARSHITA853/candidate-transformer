"""
Loader Module
=============
This module handles loading candidate profile data from input sources.
It reads data from files or other input formats and prepares it for processing.

Responsibilities:
- Read candidate data from input sources (files, APIs, databases, etc.)
- Parse and extract candidate information
- Return raw candidate data structures
"""

import os
import json
import logging
import re
import pandas as pd

logger = logging.getLogger(__name__)


SKILL_KEYWORDS = [
    "Python",
    "JavaScript",
    "TypeScript",
    "Java",
    "SQL",
    "AWS",
    "Docker",
    "Kubernetes",
    "Machine Learning",
    "Figma",
    "Design",
]


def load_recruiter_csv(file_path="input/recruiter.csv"):
    """
    Load candidate profiles from a CSV file (recruiter source).
    
    Args:
        file_path (str): Path to the CSV file. Default is 'input/recruiter.csv'
        
    Returns:
        list: List of candidate dictionaries with keys: name, email, phone, 
              current_company, title
              Returns empty list if file not found.
    """
    if not os.path.exists(file_path):
        print(f"Error: Recruiter CSV file not found at '{file_path}'")
        return []
    
    try:
        df = pd.read_csv(file_path)
        candidates = df.to_dict('records')
        logger.info("Loaded recruiter.csv")
        return candidates
    except pd.errors.ParserError as e:
        print(f"Error: Failed to parse CSV file '{file_path}': {e}")
        return []
    except Exception as e:
        print(f"Error: Unexpected error reading CSV file '{file_path}': {e}")
        return []


def load_linkedin_json(file_path="input/linkedin.json"):
    """
    Load candidate profiles from a JSON file (LinkedIn source).
    
    Args:
        file_path (str): Path to the JSON file. Default is 'input/linkedin.json'
        
    Returns:
        list: List of candidate dictionaries with keys: name, headline, 
              experience, education, skills, linkedin_url
              Returns empty list if file not found.
    """
    if not os.path.exists(file_path):
        print(f"Error: LinkedIn JSON file not found at '{file_path}'")
        return []
    
    try:
        with open(file_path, 'r') as f:
            candidates = json.load(f)
        
        if not isinstance(candidates, list):
            print(f"Error: Expected JSON list but got {type(candidates).__name__}")
            return []
        
        logger.info("Loaded linkedin.json")
        return candidates
    except json.JSONDecodeError as e:
        print(f"Error: Failed to parse JSON file '{file_path}': {e}")
        return []
    except Exception as e:
        print(f"Error: Unexpected error reading JSON file '{file_path}': {e}")
        return []


def load_unstructured_text(file_path):
    """
    Load a candidate profile from an unstructured text file.

    The parser intentionally extracts only high-signal fields that can be
    identified deterministically: name, email, phone, headline, and skills.
    """
    if not os.path.exists(file_path):
        print(f"Error: Unstructured text file not found at '{file_path}'")
        return {}

    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            text = f.read()
    except Exception as e:
        print(f"Error: Unexpected error reading text file '{file_path}': {e}")
        return {}

    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if not lines:
        return {}

    email_match = re.search(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}", text)
    phone_match = re.search(r"(\+?\d[\d\s().-]{7,}\d)", text)

    skill_pattern = re.compile(
        r"\b(" + "|".join(re.escape(skill) for skill in SKILL_KEYWORDS) + r")\b",
        re.IGNORECASE,
    )
    skills = []
    seen_skills = set()
    for match in skill_pattern.finditer(text):
        skill = match.group(1)
        key = skill.lower()
        if key not in seen_skills:
            seen_skills.add(key)
            skills.append(skill)

    profile = {
        'name': lines[0],
        'headline': lines[1] if len(lines) > 1 else "",
        'email': email_match.group(0) if email_match else "",
        'phone': phone_match.group(1) if phone_match else "",
        'skills': skills,
        'raw_text': text,
    }

    logger.info("Loaded unstructured text profile")
    return profile


def load_all_candidates():
    """
    Load candidate profiles from all available sources.
    
    Returns:
        dict: Dictionary with keys 'recruiter' and 'linkedin' containing 
              lists of candidates from each source.
    """
    data = {
        'recruiter': load_recruiter_csv(),
        'linkedin': load_linkedin_json()
    }
    return data


def load_configuration(config_path="config/output_schema.json"):
    """
    Load configuration settings from config files.
    
    Returns:
        dict: Configuration parameters
    """
    if not os.path.exists(config_path):
        print(f"Error: Configuration file not found at '{config_path}'")
        return {}

    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except json.JSONDecodeError as e:
        print(f"Error: Failed to parse configuration file '{config_path}': {e}")
        return {}
    except Exception as e:
        print(f"Error: Unexpected error reading configuration file '{config_path}': {e}")
        return {}


if __name__ == "__main__":
    # For testing purposes
    print("=== Testing Loader Module ===\n")
    
    print("Loading all candidate sources:")
    all_data = load_all_candidates()
    
    print(f"\nRecruiter data: {len(all_data['recruiter'])} candidates")
    print(f"LinkedIn data: {len(all_data['linkedin'])} candidates")
    
    if all_data['recruiter']:
        print("\nSample recruiter candidate:")
        print(all_data['recruiter'][0])
    
    if all_data['linkedin']:
        print("\nSample LinkedIn candidate:")
        print(all_data['linkedin'][0])
