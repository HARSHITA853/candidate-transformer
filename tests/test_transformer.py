"""
Test Suite for Candidate Transformer
=====================================
Simple test cases for the candidate profile transformer pipeline.

Run tests with: pytest tests/ -v
"""

import pytest
import sys
import os
from pathlib import Path

# Add src directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'config'))

from normalizer import normalize_email, normalize_phone, normalize_skill, normalize_batch, normalize_candidate_data
from merger import merge_profiles
from projector import ValidationError as ProjectionValidationError, project_candidate
from loader import load_recruiter_csv, load_linkedin_json, load_unstructured_text, load_configuration
from main import merge_candidate_sources, merge_standalone_source, merge_standalone_sources, save_json_output
from validator import validate_canonical_profile

FIXTURE_DIR = Path(__file__).parent / "fixtures"


class TestEmailNormalization:
    """Test email normalization functionality."""
    
    def test_email_lowercase(self):
        """Email should be converted to lowercase."""
        email = "John.Smith@EMAIL.COM"
        normalized = normalize_email(email)
        assert normalized == "john.smith@email.com"
    
    def test_email_trim_spaces(self):
        """Email should have leading/trailing spaces trimmed."""
        email = "  john@example.com  "
        normalized = normalize_email(email)
        assert normalized == "john@example.com"
    
    def test_email_none(self):
        """Email should handle None values gracefully."""
        normalized = normalize_email(None)
        assert normalized == ""
    
    def test_email_combined(self):
        """Email should handle both lowercase and trimming."""
        email = "  JOHN@EXAMPLE.COM  "
        normalized = normalize_email(email)
        assert normalized == "john@example.com"


class TestPhoneNormalization:
    """Test phone number normalization functionality."""
    
    def test_phone_indian_10_digit(self):
        """Indian 10-digit phone should convert to E.164 format."""
        phone = "9876543210"
        normalized = normalize_phone(phone)
        assert normalized == "+919876543210"
    
    def test_phone_with_spaces(self):
        """Phone with spaces should be cleaned and converted."""
        phone = "98 76 54 32 10"
        normalized = normalize_phone(phone)
        assert normalized == "+919876543210"
    
    def test_phone_with_hyphens(self):
        """Phone with hyphens should be cleaned and converted."""
        phone = "9876-543-210"
        normalized = normalize_phone(phone)
        assert normalized == "+919876543210"
    
    def test_phone_already_formatted(self):
        """Phone already in E.164 format should remain unchanged."""
        phone = "+919876543210"
        normalized = normalize_phone(phone)
        assert normalized == "+919876543210"
    
    def test_phone_none(self):
        """Phone should handle None values gracefully."""
        normalized = normalize_phone(None)
        assert normalized == ""


class TestSkillNormalization:
    """Test skill name normalization functionality."""
    
    def test_skill_cpp_expansion(self):
        """Skill 'cpp' should normalize to 'C++'."""
        skill = "cpp"
        normalized = normalize_skill(skill)
        assert normalized == "C++"
    
    def test_skill_python_abbreviation(self):
        """Skill 'py' should normalize to 'Python'."""
        skill = "py"
        normalized = normalize_skill(skill)
        assert normalized == "Python"
    
    def test_skill_javascript(self):
        """Skill 'js' should normalize to 'JavaScript'."""
        skill = "js"
        normalized = normalize_skill(skill)
        assert normalized == "JavaScript"
    
    def test_skill_unknown(self):
        """Unknown skill should be title-cased."""
        skill = "rust programming"
        normalized = normalize_skill(skill)
        assert normalized == "Rust Programming"
    
    def test_skill_none(self):
        """Skill should handle None values gracefully."""
        normalized = normalize_skill(None)
        assert normalized == ""

    def test_comma_separated_skills_from_csv_are_split(self):
        """CSV-style skill strings should normalize into lists."""
        candidate = normalize_candidate_data({'name': 'Ava Brooks', 'skills': 'py, SQL, docker'})

        assert candidate['skills'] == ['Python', 'SQL', 'Docker']


class TestUnstructuredSourceSupport:
    """Test loading high-signal data from unstructured text."""

    def test_load_unstructured_text_extracts_candidate_fields(self, tmp_path):
        profile_path = tmp_path / "profile.txt"
        profile_path.write_text(
            "Riya Shah\n"
            "Machine Learning Engineer\n"
            "Contact: RIYA@example.com, +91 98765 43210\n"
            "Skills include Python, SQL and Docker.",
            encoding="utf-8"
        )

        loaded = load_unstructured_text(profile_path)
        normalized = normalize_candidate_data(loaded)

        assert normalized['name'] == 'Riya Shah'
        assert normalized['headline'] == 'Machine Learning Engineer'
        assert normalized['email'] == 'riya@example.com'
        assert normalized['phone'] == '+919876543210'
        assert normalized['skills'] == ['Machine Learning', 'Python', 'SQL', 'Docker']

    def test_load_configuration_reads_json_config(self, tmp_path):
        config_path = tmp_path / "output_schema.json"
        config_path.write_text('{"fields": [{"path": "full_name"}]}', encoding="utf-8")

        assert load_configuration(config_path) == {"fields": [{"path": "full_name"}]}

    def test_unstructured_profile_merges_with_unstructured_provenance(self):
        profile = {
            'name': 'Riya Shah',
            'headline': 'Machine Learning Engineer',
            'email': 'riya@example.com',
            'phone': '+919876543210',
            'skills': ['Python', 'SQL']
        }

        merged = merge_standalone_source(profile, 'unstructured')

        assert merged['full_name'] == 'Riya Shah'
        assert merged['emails'] == ['riya@example.com']
        assert merged['phones'] == ['+919876543210']
        assert merged['provenance']['sources'] == ['unstructured']
        assert merged['provenance']['field_provenance']['full_name']['source'] == 'unstructured'
        assert merged['provenance']['field_provenance']['full_name']['confidence'] == 0.7

    def test_unstructured_profile_matches_existing_candidate_by_email(self):
        candidates = [
            merge_profiles(
                {'name': 'Riya Shah', 'email': 'riya@example.com'},
                {'name': 'Riya Shah', 'skills': ['Python']}
            )
        ]
        unstructured_profiles = [
            {
                'name': 'Riya Shah',
                'email': 'riya@example.com',
                'phone': '+919876543210',
                'skills': ['Python', 'SQL']
            }
        ]

        merged = merge_standalone_sources(candidates, unstructured_profiles, 'unstructured')

        assert len(merged) == 1
        assert merged[0]['provenance']['sources'] == ['recruiter', 'linkedin', 'unstructured']
        assert merged[0]['provenance']['unstructured_match_rule'] == 'email'
        assert merged[0]['phones'] == ['+919876543210']
        assert merged[0]['skills'] == ['Python', 'SQL']

    def test_unstructured_profile_without_match_is_appended(self):
        candidates = [
            merge_profiles(
                {'name': 'Ava Brooks', 'email': 'ava@example.com'},
                {}
            )
        ]
        unstructured_profiles = [
            {
                'name': 'Riya Shah',
                'email': 'riya@example.com',
                'skills': ['SQL']
            }
        ]

        merged = merge_standalone_sources(candidates, unstructured_profiles, 'unstructured')

        assert len(merged) == 2
        assert {candidate['full_name'] for candidate in merged} == {'Ava Brooks', 'Riya Shah'}
        assert merged[1]['provenance']['sources'] == ['unstructured']


class TestDuplicateEmailRemoval:
    """Test duplicate email removal in merger."""
    
    def test_merge_duplicate_emails(self):
        """Merging should deduplicate email addresses."""
        recruiter_data = {
            'name': 'John Smith',
            'email': 'john@example.com'
        }
        
        linkedin_data = {
            'name': 'John Smith',
            'emails': ['john@example.com', 'j.smith@company.com']
        }
        
        merged = merge_profiles(recruiter_data, linkedin_data)
        
        # Should have only 2 unique emails (duplicate removed)
        assert len(merged['emails']) == 2
        assert 'john@example.com' in merged['emails']
        assert 'j.smith@company.com' in merged['emails']
    
    def test_merge_deduplicate_emails_case_insensitive(self):
        """Email deduplication should be case-insensitive."""
        recruiter_data = {
            'name': 'John Smith',
            'email': 'john@example.com'
        }
        
        linkedin_data = {
            'name': 'John Smith',
            'emails': ['JOHN@EXAMPLE.COM']
        }
        
        merged = merge_profiles(recruiter_data, linkedin_data)
        
        # Both should be considered duplicates
        assert len(merged['emails']) == 1


class TestMissingLinkedinProfile:
    """Test handling of missing LinkedIn profile."""
    
    def test_merge_missing_linkedin(self):
        """Merger should handle completely empty LinkedIn data."""
        recruiter_data = {
            'name': 'Sarah Johnson',
            'email': 'sarah@example.com',
            'phone': '9876543210',
            'title': 'Product Manager'
        }
        
        linkedin_data = {}
        
        merged = merge_profiles(recruiter_data, linkedin_data)
        
        # Should use recruiter data where available
        assert merged['full_name'] == 'Sarah Johnson'
        assert 'sarah@example.com' in merged['emails']
        assert len(merged['provenance']['sources']) == 1
        assert 'recruiter' in merged['provenance']['sources']
    
    def test_merge_linkedin_only_partial(self):
        """Merger should handle partial LinkedIn data."""
        recruiter_data = {
            'name': 'Michael Chen',
            'email': 'michael@example.com'
        }
        
        linkedin_data = {
            'name': 'Michael Chen',
            'headline': 'Data Scientist at Tech Corp',
            'skills': ['Python', 'SQL', 'ML']
        }
        
        merged = merge_profiles(recruiter_data, linkedin_data)
        
        # Should combine from both sources
        assert merged['full_name'] == 'Michael Chen'
        assert merged['headline'] == 'Data Scientist at Tech Corp'
        assert len(merged['skills']) == 3


class TestProjectionWithOmittedFields:
    """Test output projection with omitted fields."""
    
    def test_projection_omit_fields(self):
        """Projection should omit fields configured with missing_value='omit'."""
        candidate = {
            'full_name': 'John Smith',
            'headline': 'Engineer',
            'emails': [],
            'phones': [],
            'skills': ['Python'],
            'experience': [],
            'education': [],
            'overall_confidence': 0.95
        }
        
        schema = {
            'fields': [
                {'path': 'full_name', 'output_name': 'name'},
                {'path': 'headline', 'missing_value': 'null'},
                {'path': 'phones[0]', 'missing_value': 'omit'},
                {'path': 'education[0]', 'missing_value': 'omit'}
            ]
        }
        
        projected = project_candidate(candidate, schema)
        
        # Should have name and headline
        assert 'name' in projected
        assert 'headline' in projected
        
        # Should NOT have omitted fields (phones and education)
        assert 'phones[0]' not in projected
        assert 'education[0]' not in projected
    
    def test_projection_include_null_fields(self):
        """Projection should include null values for missing_value='null'."""
        candidate = {
            'full_name': 'Jane Doe',
            'phones': []
        }
        
        schema = {
            'fields': [
                {'path': 'full_name', 'output_name': 'name'},
                {'path': 'phones[0]', 'output_name': 'phone', 'missing_value': 'null'}
            ]
        }
        
        projected = project_candidate(candidate, schema)
        
        # Should include phone field with null value
        assert 'phone' in projected
        assert projected['phone'] is None

    def test_projection_rejects_invalid_missing_value_config(self):
        """Projection should reject unsupported missing value policies."""
        candidate = {
            'full_name': 'Jane Doe',
            'phones': []
        }
        schema = {
            'fields': [
                {
                    'path': 'phones[0]',
                    'output_name': 'phone',
                    'missing_value': 'empty_string'
                }
            ]
        }

        with pytest.raises(ProjectionValidationError):
            project_candidate(candidate, schema)


class TestOutputGeneration:
    """Test generated output persistence."""

    def test_save_json_output_creates_parent_directory(self, tmp_path):
        output_path = tmp_path / "output" / "canonical.json"

        save_json_output([{'full_name': 'John Smith'}], output_path)

        assert output_path.exists()
        assert '"full_name": "John Smith"' in output_path.read_text(encoding="utf-8")


class TestEnhancedProvenance:
    """Test enhanced provenance tracking with field values and confidence."""
    
    def test_provenance_stores_field_value(self):
        """Provenance should store the actual field value."""
        recruiter = {'name': 'John Smith'}
        linkedin = {'name': 'John M. Smith'}
        
        merged = merge_profiles(recruiter, linkedin)
        
        full_name_prov = merged['provenance']['field_provenance']['full_name']
        
        # Provenance should contain the actual value
        assert 'value' in full_name_prov
        assert full_name_prov['value'] == 'John M. Smith'
    
    def test_provenance_stores_source(self):
        """Provenance should store which source was used."""
        recruiter = {'name': 'John Smith'}
        linkedin = {'name': 'John M. Smith'}
        
        merged = merge_profiles(recruiter, linkedin)
        
        full_name_prov = merged['provenance']['field_provenance']['full_name']
        
        # Should prefer LinkedIn
        assert full_name_prov['source'] == 'linkedin'
        assert full_name_prov['method'] == 'prefer_linkedin'
    
    def test_provenance_stores_confidence(self):
        """Provenance should store confidence score for each field."""
        recruiter = {'name': 'John Smith', 'email': 'john@example.com'}
        linkedin = {'name': 'John M. Smith', 'headline': 'Engineer'}
        
        merged = merge_profiles(recruiter, linkedin)
        
        # Name from LinkedIn should have 0.9 confidence
        name_prov = merged['provenance']['field_provenance']['full_name']
        assert 'confidence' in name_prov
        assert name_prov['confidence'] == 0.9
        
        # Email from recruiter should have 0.8 confidence
        email_prov = merged['provenance']['field_provenance']['emails']
        assert 'confidence' in email_prov
        assert email_prov['confidence'] == 0.85  # Combined data
    
    def test_provenance_tracks_available_sources(self):
        """Provenance should track which sources had data available."""
        recruiter = {'name': 'John Smith', 'email': 'john@example.com'}
        linkedin = {'name': 'John M. Smith'}
        
        merged = merge_profiles(recruiter, linkedin)
        
        name_prov = merged['provenance']['field_provenance']['full_name']
        
        # Should show both sources were available
        assert 'sources_available' in name_prov
        assert 'recruiter' in name_prov['sources_available']
        assert 'linkedin' in name_prov['sources_available']
    
    def test_provenance_for_combined_fields(self):
        """Provenance should show deduplication details for combined fields."""
        recruiter = {'email': 'john@example.com'}
        linkedin = {'emails': ['john@company.com', 'j.smith@company.com']}
        
        merged = merge_profiles(recruiter, linkedin)
        
        emails_prov = merged['provenance']['field_provenance']['emails']
        
        # Should show merge strategy
        assert emails_prov['method'] == 'combine_and_deduplicate'
        
        # Should show counts
        assert 'recruiter_count' in emails_prov
        assert 'linkedin_count' in emails_prov
        assert 'final_count' in emails_prov
        
        assert emails_prov['recruiter_count'] == 1
        assert emails_prov['linkedin_count'] == 2
        assert emails_prov['final_count'] == 3
    
    def test_provenance_for_empty_field(self):
        """Provenance should handle empty/missing fields gracefully."""
        recruiter = {'name': 'John Smith'}
        linkedin = {}
        
        merged = merge_profiles(recruiter, linkedin)
        
        headline_prov = merged['provenance']['field_provenance']['headline']
        
        # Should show no data available
        assert headline_prov['value'] is None
        assert headline_prov['source'] is None
        assert headline_prov['confidence'] == 0.0


class TestCandidateMatching:
    """Test deterministic candidate matching rules before merging."""

    def test_matching_prefers_email_match(self):
        """Email match should be used before phone or name matching."""
        recruiter_data = {
            'name': 'John Smith',
            'email': 'john@example.com',
            'phone': '9876543210'
        }

        linkedin_data = {
            'name': 'John M. Smith',
            'emails': ['john@example.com'],
            'phone': '9999999999'
        }

        merged = merge_profiles(recruiter_data, linkedin_data)

        assert merged['provenance']['match_rule'] == 'email'
        assert merged['provenance']['match_reason'] == 'Email match'

    def test_matching_falls_back_to_phone(self):
        """Phone match should be used when email is absent."""
        recruiter_data = {
            'name': 'John Smith',
            'email': 'john@example.com',
            'phone': '9876543210'
        }

        linkedin_data = {
            'name': 'Jane Smith',
            'emails': ['other@example.com'],
            'phones': ['+919876543210']
        }

        merged = merge_profiles(recruiter_data, linkedin_data)

        assert merged['provenance']['match_rule'] == 'phone'
        assert merged['provenance']['match_reason'] == 'Phone match'

    def test_matching_falls_back_to_name(self):
        """Name similarity should be used when email and phone both fail."""
        recruiter_data = {
            'name': 'John Smith',
            'email': 'john@example.com',
            'phone': '9876543210'
        }

        linkedin_data = {
            'name': 'John M. Smith',
            'emails': ['other@example.com'],
            'phones': ['9999999999']
        }

        merged = merge_profiles(recruiter_data, linkedin_data)

        assert merged['provenance']['match_rule'] == 'name'
        assert merged['provenance']['match_reason'] == 'Name similarity'

    def test_unmatched_profiles_record_match_metadata(self):
        """Profiles with no matching signals should still record the deterministic match outcome."""
        recruiter_data = {
            'name': 'John Smith',
            'email': 'john@example.com',
            'phone': '9876543210'
        }

        linkedin_data = {
            'name': 'Jane Doe',
            'emails': ['jane@example.com'],
            'phones': ['9999999999']
        }

        merged = merge_profiles(recruiter_data, linkedin_data)

        assert merged['provenance']['match_rule'] == 'none'
        assert 'match_reason' in merged['provenance']

    def test_merge_profiles_logs_match_summary(self, caplog):
        """Merging should emit a concise log entry for the match decision."""
        recruiter_data = {'name': 'John Smith', 'email': 'john@example.com'}
        linkedin_data = {'name': 'John M. Smith', 'emails': ['john@example.com']}

        with caplog.at_level('INFO'):
            merge_profiles(recruiter_data, linkedin_data)

        assert 'Matched candidate' in caplog.text

    def test_merge_candidate_sources_keeps_unmatched_records_from_both_sources(self):
        """Unequal source counts should not drop recruiter-only or LinkedIn-only profiles."""
        recruiter_data = [
            {'name': 'John Smith', 'email': 'john@example.com'},
            {'name': 'Recruiter Only', 'email': 'recruiter@example.com'},
        ]
        linkedin_data = [
            {'name': 'John Smith', 'emails': ['john@example.com']},
            {'name': 'LinkedIn Only', 'emails': ['linkedin@example.com']},
        ]

        merged = merge_candidate_sources(recruiter_data, linkedin_data)
        names = {candidate['full_name'] for candidate in merged}

        assert len(merged) == 3
        assert names == {'John Smith', 'Recruiter Only', 'LinkedIn Only'}


class TestEdgeCaseFixtures:
    """Validate the pipeline against edge-case input fixtures."""

    def test_edge_case_fixture_pipeline_handles_missing_email(self):
        recruiter_candidates = load_recruiter_csv(FIXTURE_DIR / "edge_cases_recruiter.csv")
        linkedin_candidates = load_linkedin_json(FIXTURE_DIR / "edge_cases_linkedin.json")

        normalized_recruiter = normalize_batch(recruiter_candidates)
        normalized_linkedin = normalize_batch(linkedin_candidates)

        merged = merge_profiles(normalized_recruiter[0], normalized_linkedin[0])

        assert merged['emails'] == []
        assert merged['provenance']['match_rule'] in {'name', 'none'}

    def test_edge_case_fixture_pipeline_handles_missing_phone(self):
        recruiter_candidates = load_recruiter_csv(FIXTURE_DIR / "edge_cases_recruiter.csv")
        linkedin_candidates = load_linkedin_json(FIXTURE_DIR / "edge_cases_linkedin.json")

        normalized_recruiter = normalize_batch(recruiter_candidates)
        normalized_linkedin = normalize_batch(linkedin_candidates)

        merged = merge_profiles(normalized_recruiter[1], normalized_linkedin[1])

        assert merged['phones'] == []
        assert merged['headline'] == 'Lead Designer'

    def test_edge_case_fixture_pipeline_deduplicates_skills(self):
        recruiter_candidates = load_recruiter_csv(FIXTURE_DIR / "edge_cases_recruiter.csv")
        linkedin_candidates = load_linkedin_json(FIXTURE_DIR / "edge_cases_linkedin.json")

        normalized_recruiter = normalize_batch(recruiter_candidates)
        normalized_linkedin = normalize_batch(linkedin_candidates)

        merged = merge_profiles(normalized_recruiter[0], normalized_linkedin[0])

        assert merged['skills'] == ['Python', 'SQL']

    def test_edge_case_fixture_pipeline_handles_invalid_phone_format(self):
        recruiter_candidates = load_recruiter_csv(FIXTURE_DIR / "edge_cases_recruiter.csv")
        linkedin_candidates = load_linkedin_json(FIXTURE_DIR / "edge_cases_linkedin.json")

        normalized_recruiter = normalize_batch(recruiter_candidates)
        normalized_linkedin = normalize_batch(linkedin_candidates)

        merged = merge_profiles(normalized_recruiter[0], normalized_linkedin[0])

        assert merged['phones'] == ['+15550101']

    def test_edge_case_fixture_pipeline_handles_empty_linkedin_profile(self):
        recruiter_candidates = load_recruiter_csv(FIXTURE_DIR / "edge_cases_recruiter.csv")
        linkedin_candidates = load_linkedin_json(FIXTURE_DIR / "edge_cases_linkedin.json")

        normalized_recruiter = normalize_batch(recruiter_candidates)
        normalized_linkedin = normalize_batch(linkedin_candidates)

        merged = merge_profiles(normalized_recruiter[0], normalized_linkedin[2])

        assert merged['full_name'] == 'Ava Brooks'
        assert merged['provenance']['sources'] == ['recruiter']

    def test_edge_case_fixture_pipeline_handles_conflicting_headlines(self):
        recruiter_candidates = load_recruiter_csv(FIXTURE_DIR / "edge_cases_recruiter.csv")
        linkedin_candidates = load_linkedin_json(FIXTURE_DIR / "edge_cases_linkedin.json")

        normalized_recruiter = normalize_batch(recruiter_candidates)
        normalized_linkedin = normalize_batch(linkedin_candidates)

        merged = merge_profiles(normalized_recruiter[1], normalized_linkedin[1])

        assert merged['headline'] == 'Lead Designer'


class TestSchemaValidation:
    """Test invalid canonical candidate data is reported clearly."""

    def test_validation_rejects_missing_required_field(self):
        profile = {
            'full_name': 'Jane Doe',
            'emails': [],
            'phones': [],
            'skills': [],
            'provenance': {}
        }

        report = validate_canonical_profile(profile)

        assert report['valid'] is False
        assert "Missing required field: 'overall_confidence'" in report['errors']

    def test_validation_rejects_invalid_list_item_type(self):
        profile = {
            'full_name': 'Jane Doe',
            'emails': ['jane@example.com', 123],
            'phones': [],
            'skills': [],
            'provenance': {},
            'overall_confidence': 0.8
        }

        report = validate_canonical_profile(profile)

        assert report['valid'] is False
        assert any("emails[1]" in error for error in report['errors'])

    def test_validation_rejects_confidence_out_of_range(self):
        profile = {
            'full_name': 'Jane Doe',
            'emails': [],
            'phones': [],
            'skills': [],
            'provenance': {},
            'overall_confidence': 1.2
        }

        report = validate_canonical_profile(profile)

        assert report['valid'] is False
        assert any('between 0.0 and 1.0' in error for error in report['errors'])


class TestIntegration:
    """Integration tests for the full pipeline."""
    
    def test_normalization_and_merge(self):
        """Test that normalization works correctly with merger."""
        from normalizer import normalize_candidate_data
        
        recruiter_raw = {
            'name': '  JOHN SMITH  ',
            'email': '  JOHN@EXAMPLE.COM  ',
            'phone': '9876543210',
            'title': 'senior software engineer'
        }
        
        linkedin_raw = {
            'name': 'John M. Smith',
            'headline': 'Software Engineer',
            'skills': ['py', 'cpp', 'aws']
        }
        
        # Normalize
        recruiter_norm = normalize_candidate_data(recruiter_raw)
        linkedin_norm = normalize_candidate_data(linkedin_raw)
        
        # Merge
        merged = merge_profiles(recruiter_norm, linkedin_norm)
        
        # Assertions
        assert merged['full_name'] == 'John M. Smith'  # LinkedIn preferred
        assert merged['phones'][0] == '+919876543210'  # Normalized E.164
        assert 'Python' in merged['skills']  # 'py' normalized to 'Python'
        assert 'C++' in merged['skills']  # 'cpp' normalized to 'C++'
    
    def test_full_pipeline_with_confidence(self):
        """Test complete pipeline including confidence calculation."""
        from normalizer import normalize_candidate_data
        from confidence import add_confidence_to_candidate, calculate_profile_confidence
        
        recruiter = {
            'name': 'Sarah Johnson',
            'email': 'sarah@example.com',
            'phone': '9876543210'
        }
        
        linkedin = {
            'name': 'Sarah J. Johnson',
            'headline': 'Product Manager',
            'skills': ['Product Strategy', 'Analytics']
        }
        
        # Normalize
        recruiter_norm = normalize_candidate_data(recruiter)
        linkedin_norm = normalize_candidate_data(linkedin)
        
        # Merge
        merged = merge_profiles(recruiter_norm, linkedin_norm)
        
        # Add confidence
        with_confidence = add_confidence_to_candidate(merged)
        
        # Should have overall confidence score
        assert 'overall_confidence' in with_confidence
        assert 0.0 <= with_confidence['overall_confidence'] <= 1.0
        assert with_confidence['overall_confidence'] > 0  # Should have some populated fields


if __name__ == "__main__":
    # Run tests with pytest
    pytest.main([__file__, '-v'])
