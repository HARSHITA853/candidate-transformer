"""
Main Module
===========
This is the entry point for the candidate profile transformer.
It orchestrates the data processing pipeline.

Pipeline Flow:
1. loader.py - Load candidate data
2. normalizer.py - Normalize and clean data
3. merger.py - Merge duplicate profiles
4. confidence.py - Calculate confidence scores
5. projector.py - Project to output format
"""

import sys
import json
import os
import logging
import copy

# Add src directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from loader import load_recruiter_csv, load_linkedin_json, load_unstructured_text
from normalizer import normalize_batch
from merger import merge_profiles, match_candidate_profiles
from confidence import add_confidence_to_candidate, get_confidence_summary, get_source_confidence
from projector import load_output_schema, project_candidate, ValidationError
from validator import validate_batch, print_batch_report

logging.basicConfig(level=logging.INFO, format='[%(levelname)s] %(message)s')
logger = logging.getLogger(__name__)


def print_section(title):
    """Print a formatted section header."""
    print("\n" + "=" * 60)
    print(f"  {title}")
    print("=" * 60)


def print_step(step_number, description):
    """Print a formatted step message."""
    print(f"\n[Step {step_number}] {description}...")


def save_json_output(data, file_path):
    """Save JSON data to disk, creating the output directory when needed."""
    output_dir = os.path.dirname(file_path)
    if output_dir:
        os.makedirs(output_dir, exist_ok=True)

    with open(file_path, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2)


def merge_candidate_sources(normalized_recruiter, normalized_linkedin):
    """Merge normalized source records, preserving unmatched records from either source."""
    merged_candidates = []
    used_linkedin_indexes = set()

    for recruiter_index, recruiter_profile in enumerate(normalized_recruiter):
        matched_linkedin_index = None

        for linkedin_index, linkedin_profile in enumerate(normalized_linkedin):
            if linkedin_index in used_linkedin_indexes:
                continue

            match_result = match_candidate_profiles(recruiter_profile, linkedin_profile)
            if match_result['matched']:
                matched_linkedin_index = linkedin_index
                break

        if matched_linkedin_index is not None:
            used_linkedin_indexes.add(matched_linkedin_index)
            linked_profile = normalized_linkedin[matched_linkedin_index]
        else:
            linked_profile = {}

        print(f"  - Merging candidate {recruiter_index + 1}...")
        merged_candidates.append(merge_profiles(recruiter_profile, linked_profile))

    for linkedin_index, linkedin_profile in enumerate(normalized_linkedin):
        if linkedin_index in used_linkedin_indexes:
            continue

        print(f"  - Adding unmatched LinkedIn candidate {linkedin_index + 1}...")
        merged_candidates.append(merge_profiles({}, linkedin_profile))

    return merged_candidates


def _replace_source_name(value, old_source, new_source):
    """Replace source labels inside nested provenance structures."""
    if isinstance(value, dict):
        return {
            key: _replace_source_name(item, old_source, new_source)
            for key, item in value.items()
        }

    if isinstance(value, list):
        return [_replace_source_name(item, old_source, new_source) for item in value]

    if value == old_source:
        return new_source

    return value


def _refresh_field_provenance_confidence(value):
    """Refresh source-based confidence after provenance source relabeling."""
    if isinstance(value, dict):
        if 'source' in value and value.get('method') != 'combine_and_deduplicate':
            value['confidence'] = get_source_confidence(value.get('source'))

        for item in value.values():
            _refresh_field_provenance_confidence(item)

    elif isinstance(value, list):
        for item in value:
            _refresh_field_provenance_confidence(item)


def merge_standalone_source(profile, source_name):
    """Create a canonical profile from a single non-paired source."""
    if not isinstance(profile, dict) or not any(profile.values()):
        return None

    source_profile = profile.copy()
    if source_profile.get('email') and not source_profile.get('emails'):
        source_profile['emails'] = [source_profile['email']]
    if source_profile.get('phone') and not source_profile.get('phones'):
        source_profile['phones'] = [source_profile['phone']]

    merged = merge_profiles({}, source_profile)
    provenance = merged.get('provenance', {})
    provenance['sources'] = _replace_source_name(
        provenance.get('sources', []),
        'linkedin',
        source_name
    )
    provenance['field_provenance'] = _replace_source_name(
        provenance.get('field_provenance', {}),
        'linkedin',
        source_name
    )
    _refresh_field_provenance_confidence(provenance['field_provenance'])
    return merged


def _unique_values(values):
    """Deduplicate scalar values while preserving order."""
    unique = []
    seen = set()

    for value in values:
        if not value:
            continue
        key = str(value).lower()
        if key in seen:
            continue
        seen.add(key)
        unique.append(value)

    return unique


def _unstructured_values(profile, direct_field, list_field):
    """Return unstructured values from either direct or list-style fields."""
    values = []
    direct_value = profile.get(direct_field)
    if direct_value:
        values.append(direct_value)

    list_values = profile.get(list_field, [])
    if isinstance(list_values, list):
        values.extend(list_values)

    return values


def _update_combined_field(candidate, field_name, new_values, source_name):
    """Merge list fields from a standalone source into an existing candidate."""
    existing_values = candidate.get(field_name, [])
    if not isinstance(existing_values, list):
        existing_values = []

    combined = _unique_values(existing_values + new_values)
    duplicates_removed = len(existing_values) + len(new_values) - len(combined)
    candidate[field_name] = combined

    field_provenance = candidate['provenance'].setdefault('field_provenance', {})
    previous_provenance = field_provenance.get(field_name, {})
    sources_available = _unique_values(
        previous_provenance.get('sources_available', [])
        + previous_provenance.get('sources', [])
        + [source_name]
    )

    field_provenance[field_name] = {
        'field': field_name,
        'value': combined,
        'strategy': 'merge_unique',
        'method': 'combine_and_deduplicate',
        'sources': sources_available,
        'sources_available': sources_available,
        'confidence': 0.85 if combined else 0.0,
        'existing_count': len(existing_values),
        f'{source_name}_count': len(new_values),
        'final_count': len(combined),
        'duplicates_removed': duplicates_removed,
        'decision_reason': (
            f"Merged existing profile values ({len(existing_values)} items) "
            f"with {source_name} ({len(new_values)} items); "
            f"removed {duplicates_removed} duplicates; final: {len(combined)}"
        ),
        'existing_profile_has_data': len(existing_values) > 0,
        f'{source_name}_has_data': len(new_values) > 0
    }


def _fill_missing_preferred_field(candidate, field_name, value, source_name):
    """Use a standalone source only when the canonical field is still empty."""
    if candidate.get(field_name) or not value:
        return

    candidate[field_name] = value
    candidate['provenance'].setdefault('field_provenance', {})[field_name] = {
        'field': field_name,
        'value': value,
        'source': source_name,
        'strategy': 'fill_missing',
        'method': f'use_{source_name}_when_empty',
        'confidence': get_source_confidence(source_name),
        'sources_available': [source_name],
        'decision_reason': f"Existing profile empty; using {source_name}"
    }


def merge_standalone_source_into_candidate(candidate, profile, source_name, match_result):
    """Merge a standalone source into an already-canonical candidate."""
    merged = copy.deepcopy(candidate)
    provenance = merged.setdefault('provenance', {})
    sources = provenance.setdefault('sources', [])
    if source_name not in sources:
        sources.append(source_name)

    provenance[f'{source_name}_match_rule'] = match_result['rule']
    provenance[f'{source_name}_match_reason'] = match_result['reason']

    _fill_missing_preferred_field(merged, 'full_name', profile.get('name'), source_name)
    _fill_missing_preferred_field(merged, 'headline', profile.get('headline'), source_name)

    _update_combined_field(
        merged,
        'emails',
        _unstructured_values(profile, 'email', 'emails'),
        source_name
    )
    _update_combined_field(
        merged,
        'phones',
        _unstructured_values(profile, 'phone', 'phones'),
        source_name
    )
    _update_combined_field(
        merged,
        'skills',
        profile.get('skills', []) if isinstance(profile.get('skills'), list) else [],
        source_name
    )

    return merged


def merge_standalone_sources(merged_candidates, standalone_profiles, source_name):
    """Match standalone profiles against canonical candidates before appending them."""
    candidates = list(merged_candidates)

    for profile in standalone_profiles:
        if not isinstance(profile, dict) or not any(profile.values()):
            continue

        matched_index = None
        matched_result = None
        for candidate_index, candidate in enumerate(candidates):
            match_result = match_candidate_profiles(candidate, profile)
            if match_result['matched']:
                matched_index = candidate_index
                matched_result = match_result
                break

        if matched_index is None:
            merged = merge_standalone_source(profile, source_name)
            if merged:
                candidates.append(merged)
            continue

        candidates[matched_index] = merge_standalone_source_into_candidate(
            candidates[matched_index],
            profile,
            source_name,
            matched_result
        )

    return candidates


def main():
    """
    Main processing pipeline for candidate profile transformation.
    """
    print_section("Candidate Profile Transformer Pipeline")
    logger.info("Starting pipeline")
    
    # Step 1: Load data
    print_step(1, "Loading candidate data from sources")
    print("  - Loading recruiter.csv...")
    recruiter_candidates = load_recruiter_csv("input/recruiter.csv")
    print(f"    OK Loaded {len(recruiter_candidates)} recruiter profiles")
    logger.info("Loaded %d recruiter profiles", len(recruiter_candidates))
    
    print("  - Loading linkedin.json...")
    linkedin_candidates = load_linkedin_json("input/linkedin.json")
    print(f"    OK Loaded {len(linkedin_candidates)} LinkedIn profiles")
    logger.info("Loaded %d LinkedIn profiles", len(linkedin_candidates))

    unstructured_candidates = []
    unstructured_path = "input/unstructured.txt"
    if os.path.exists(unstructured_path):
        print("  - Loading unstructured.txt...")
        unstructured_profile = load_unstructured_text(unstructured_path)
        if unstructured_profile:
            unstructured_candidates.append(unstructured_profile)
        print(f"    OK Loaded {len(unstructured_candidates)} unstructured profiles")
    
    if len(recruiter_candidates) != len(linkedin_candidates):
        print(f"  Warning: Different number of profiles ({len(recruiter_candidates)} vs {len(linkedin_candidates)})")
    
    # Step 2: Normalize data
    print_step(2, "Normalizing candidate data")
    print(f"  - Normalizing {len(recruiter_candidates)} recruiter profiles...")
    normalized_recruiter = normalize_batch(recruiter_candidates)
    logger.info("Normalized recruiter candidates")
    print(f"    OK Normalized recruiter data")
    
    print(f"  - Normalizing {len(linkedin_candidates)} LinkedIn profiles...")
    normalized_linkedin = normalize_batch(linkedin_candidates)
    logger.info("Normalized LinkedIn candidates")
    print(f"    OK Normalized LinkedIn data")

    print(f"  - Normalizing {len(unstructured_candidates)} unstructured profiles...")
    normalized_unstructured = normalize_batch(unstructured_candidates)
    logger.info("Normalized unstructured candidates")
    print(f"    OK Normalized unstructured data")
    
    # Step 3: Merge profiles
    print_step(3, "Merging profiles from multiple sources")
    merged_candidates = merge_candidate_sources(normalized_recruiter, normalized_linkedin)

    if normalized_unstructured:
        print(f"  - Matching {len(normalized_unstructured)} unstructured candidate(s)...")
        merged_candidates = merge_standalone_sources(
            merged_candidates,
            normalized_unstructured,
            'unstructured'
        )
    
    print(f"  OK Merged {len(merged_candidates)} candidate profiles")
    logger.info("Merged %d profiles", len(merged_candidates))
    
    # Step 4: Calculate confidence
    print_step(4, "Calculating confidence scores")
    candidates_with_confidence = []
    
    for i, candidate in enumerate(merged_candidates):
        print(f"  - Calculating confidence for candidate {i + 1}...")
        candidate_conf = add_confidence_to_candidate(candidate)
        candidates_with_confidence.append(candidate_conf)
    
    print(f"  OK Calculated confidence scores")
    logger.info("Calculated confidence scores")
    
    # Step 4.5: Validate canonical profiles
    print_step(5, "Validating canonical profiles")
    validation_summary = validate_batch(candidates_with_confidence)
    print(f"  - Valid profiles: {validation_summary['valid_count']}/{validation_summary['total']}")
    
    if validation_summary['invalid_count'] > 0:
        print(f"  - Invalid profiles: {validation_summary['invalid_count']}")
        print(f"  WARN Continuing with invalid profiles (see report below)")
    else:
        print(f"  OK All profiles are valid")
    
    # Step 5: Load projection schema
    print_step(6, "Loading output projection schema")
    schema = load_output_schema("config/output_schema.json")
    print(f"  OK Loaded projection schema with {len(schema.get('fields', []))} fields")
    logger.info("Applied projection config")
    
    # Step 6: Apply projection
    print_step(7, "Applying output projection")
    projected_candidates = []
    
    for i, candidate in enumerate(candidates_with_confidence):
        print(f"  - Projecting candidate {i + 1}...")
        try:
            projected = project_candidate(candidate, schema)
            projected_candidates.append(projected)
        except ValidationError as e:
            print(f"    ERROR Projection failed: {e}")
            projected_candidates.append({})
    
    print(f"  OK Projected {len(projected_candidates)} candidate profiles")
    logger.info("Projected %d candidates", len(projected_candidates))

    # Step 7: Save outputs
    print_step(8, "Saving generated outputs")
    save_json_output(candidates_with_confidence, "output/canonical.json")
    save_json_output(projected_candidates, "output/projected.json")
    print("  Saved canonical profiles to output/canonical.json")
    print("  Saved projected profiles to output/projected.json")
    
    # Step 8: Display results
    print_section("Processing Results")
    
    for i in range(len(candidates_with_confidence)):
        print(f"\n{'-' * 60}")
        print(f"Candidate {i + 1}")
        print(f"{'-' * 60}")
        
        # Get confidence summary
        summary = get_confidence_summary(candidates_with_confidence[i])
        
        print(f"\nOverall Confidence: {summary['confidence_percentage']}")
        print(f"Data Completeness: {summary['data_completeness']:.0%}")
        
        # Display canonical profile
        print(f"\n[Canonical Profile]")
        canonical = candidates_with_confidence[i]
        canonical_display = {
            'full_name': canonical.get('full_name'),
            'headline': canonical.get('headline'),
            'emails': canonical.get('emails'),
            'phones': canonical.get('phones'),
            'skills': canonical.get('skills'),
            'overall_confidence': canonical.get('overall_confidence')
        }
        print(json.dumps(canonical_display, indent=2))
        
        # Display projected profile
        print(f"\n[Projected Profile]")
        print(json.dumps(projected_candidates[i], indent=2))
    
    # Summary statistics
    print_section("Pipeline Summary")
    total_confidence = sum(c.get('overall_confidence', 0) for c in candidates_with_confidence)
    total_profiles = len(candidates_with_confidence)
    avg_confidence = total_confidence / total_profiles if total_profiles > 0 else 0
    
    print(f"\nProcessed: {total_profiles} candidate(s)")
    print(f"Average Confidence: {avg_confidence:.0%}")
    print(f"Canonical profiles: output/canonical.json")
    print(f"Projected profiles: output/projected.json")
    
    # Validation summary
    if validation_summary['invalid_count'] > 0:
        print_batch_report(validation_summary, show_invalid_only=True)
    
    print_section("Pipeline Complete")
    
    return {
        'canonical_profiles': candidates_with_confidence,
        'projected_profiles': projected_candidates
    }


if __name__ == "__main__":
    try:
        results = main()
    except Exception as e:
        print(f"\nERROR during pipeline execution: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
