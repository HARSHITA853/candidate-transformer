# Candidate Profile Transformer

## Project Overview

Candidate Profile Transformer is a Python pipeline that loads candidate data from multiple sources, normalizes it into a canonical schema, merges duplicate candidate records, assigns confidence scores, tracks provenance, and emits configurable JSON output.

The project is designed for deterministic transformation and auditability. Each merged field records where it came from, what merge rule was applied, and the confidence assigned to the selected value.

## Problem Statement

Recruiting data often arrives from different systems with inconsistent formats, duplicated candidates, missing fields, and conflicting values. This project transforms recruiter CSV data, LinkedIn-style JSON profiles, and optional unstructured text into a single canonical candidate representation that can be consumed by downstream systems.

The pipeline addresses:

- inconsistent email, phone, name, and skill formatting
- duplicate candidate records across sources
- source conflicts for profile fields
- field-level provenance and confidence tracking
- configurable output projections for downstream consumers

## Architecture Overview

The application uses a modular pipeline architecture:

```text
Input Data (CSV, JSON, TXT)
        |
        v
Loader Module
        |
        v
Normalizer Module
        |
        v
Merger Module
        |
        v
Confidence Module
        |
        v
Validator Module
        |
        v
Projector Module
        |
        v
Output Data (canonical.json, projected.json)
```

| Module | Responsibility |
| --- | --- |
| `src/loader.py` | Loads recruiter CSV, LinkedIn JSON, and optional unstructured text input. |
| `src/normalizer.py` | Standardizes names, emails, phone numbers, headlines, and skills. |
| `src/merger.py` | Matches candidates and merges profiles using explicit field-level rules. |
| `src/confidence.py` | Calculates field and profile confidence scores from source reliability. |
| `src/validator.py` | Validates canonical profiles before projection. |
| `src/projector.py` | Maps canonical profiles into a configurable output schema. |
| `src/main.py` | Orchestrates loading, normalization, merge, confidence, validation, projection, and file output. |

## Data Flow Pipeline

1. Load raw candidates from `input/recruiter.csv`, `input/linkedin.json`, and `input/unstructured.txt` when present.
2. Normalize common fields across all source records.
3. Match recruiter and LinkedIn profiles using deterministic identifiers.
4. Merge matched profiles and preserve unmatched records from either source.
5. Match unstructured candidates against existing canonical profiles and append unmatched unstructured records.
6. Compute field-level and overall confidence scores.
7. Validate canonical candidate objects.
8. Project canonical records through `config/output_schema.json`.
9. Save `output/canonical.json` and `output/projected.json`.

## Folder Structure

```text
candidate-transformer/
|-- config/
|   |-- output_schema.json          # Configurable projection schema
|   `-- schema.py                   # Canonical candidate schema template
|-- examples/
|   |-- schema_validation_demo.py
|   `-- validation_demo.py
|-- input/
|   |-- linkedin.json               # LinkedIn-style source data
|   |-- recruiter.csv               # Recruiter source data
|   `-- unstructured.txt            # Optional plain-text candidate input
|-- output/
|   |-- canonical.json              # Full canonical pipeline output
|   `-- projected.json              # Schema-projected output
|-- src/
|   |-- confidence.py
|   |-- loader.py
|   |-- main.py
|   |-- merger.py
|   |-- normalizer.py
|   |-- projector.py
|   `-- validator.py
|-- tests/
|   |-- fixtures/
|   `-- test_transformer.py
|-- DESIGN.md
|-- requirements.txt
`-- README.md
```

## Canonical Candidate Schema

Canonical profiles follow the structure defined in `config/schema.py`:

| Field | Type | Description |
| --- | --- | --- |
| `candidate_id` | string or null | Candidate identifier. Currently left as `null` unless supplied. |
| `full_name` | string or null | Normalized candidate name. |
| `emails` | array | Normalized and deduplicated email addresses. |
| `phones` | array | Normalized phone numbers. Indian 10-digit numbers are converted to `+91...`. |
| `headline` | string or null | Professional headline or summary. |
| `skills` | array | Normalized and deduplicated skill names. |
| `experience` | array | Work experience entries. |
| `education` | array | Education entries. |
| `provenance` | object | Source, match, merge rule, and field-level lineage metadata. |
| `overall_confidence` | number | Profile confidence score from `0.0` to `1.0`. |

## Data Sources

The pipeline supports three input source types:

| Source | File | Format | Notes |
| --- | --- | --- | --- |
| Recruiter | `input/recruiter.csv` | CSV | Expected columns include `name`, `email`, `phone`, `current_company`, and `title`. |
| LinkedIn | `input/linkedin.json` | JSON array | Expected fields include `name`, `headline`, `experience`, `education`, `skills`, and `linkedin_url`. |
| Unstructured text | `input/unstructured.txt` | TXT | Optional. Extracts deterministic fields only: name, headline, first email, first phone, and recognized skills. |

## Normalization Strategy

Normalization is intentionally simple and deterministic:

- Emails are lowercased and trimmed.
- Phone numbers have spaces, hyphens, and parentheses removed.
- Indian 10-digit phone numbers are converted to E.164-style `+91` format.
- Names and titles are trimmed, extra internal spaces are removed, and values are title-cased.
- Skills are mapped through a known synonym table, for example `py` to `Python`, `cpp` to `C++`, and `ml` to `Machine Learning`.
- CSV skill strings are split on commas before normalization.
- Empty strings, `None`, and NaN-like values are treated as missing.

## Candidate Matching Strategy

Candidate matching is deterministic and applied before merge:

1. Match by normalized email overlap.
2. If email does not match, match by normalized phone overlap.
3. If phone does not match, match by name similarity.
4. If no signal matches, preserve the records as standalone profiles.

The match decision is stored in provenance as `match_rule` and `match_reason`.

## Conflict Resolution Strategy

Merge rules are defined in `src/merger.py` and stored in each profile's provenance.

| Field | Strategy | Reason |
| --- | --- | --- |
| `full_name` | Prefer LinkedIn, fallback to recruiter | LinkedIn names are often more complete. |
| `headline` | Prefer LinkedIn, fallback to recruiter | LinkedIn usually contains professional headlines. |
| `emails` | Combine and deduplicate | Both sources may contain useful addresses. |
| `phones` | Combine and deduplicate | Both sources may contain useful numbers. |
| `skills` | Combine and deduplicate | Skills may be split across sources. |
| `experience` | Prefer LinkedIn, fallback to recruiter | LinkedIn provides structured work history. |
| `education` | Prefer LinkedIn, fallback to recruiter | LinkedIn provides structured education history. |

## Confidence Scoring Strategy

Field confidence is based on source reliability and whether a field is populated.

| Source | Score |
| --- | --- |
| LinkedIn | `0.90` |
| Recruiter | `0.80` |
| Unstructured text | `0.70` |
| Internal database | `0.85` |
| Combined unique fields | `0.85` |
| Unknown | `0.50` |
| Missing value | `0.00` |

Overall profile confidence is the average of populated field confidences. Empty fields are excluded from the average.

## Provenance Tracking

Each canonical profile includes provenance metadata for auditability:

```json
{
  "sources": ["recruiter", "linkedin"],
  "match_rule": "email",
  "match_reason": "Email match",
  "field_provenance": {
    "full_name": {
      "field": "full_name",
      "value": "John M. Smith",
      "source": "linkedin",
      "method": "prefer_linkedin",
      "confidence": 0.9,
      "sources_available": ["recruiter", "linkedin"]
    }
  }
}
```

For combined fields such as `emails`, `phones`, and `skills`, provenance also records source counts, final counts, and duplicates removed.

## Configurable Output Layer

The projection layer maps canonical records into a target shape using `config/output_schema.json`.

Example configuration:

```json
{
  "fields": [
    {
      "path": "full_name",
      "type": "string",
      "output_name": "name"
    },
    {
      "path": "emails[0]",
      "type": "string",
      "output_name": "primary_email",
      "missing_value": "null"
    },
    {
      "path": "phones[0]",
      "type": "string",
      "output_name": "primary_phone",
      "missing_value": "omit"
    }
  ]
}
```

Supported field configuration:

| Option | Description |
| --- | --- |
| `path` | Canonical field path. Supports nested paths such as `emails[0]` and `experience[0].title`. |
| `output_name` | Optional output field name. Defaults to `path`. |
| `type` | Descriptive output type. |
| `missing_value` | `null` includes missing fields as `null`; `omit` skips missing fields. |

## Edge Cases Handled

The test suite covers the following edge cases:

- missing email values
- missing phone values
- invalid or partial phone formats
- duplicate emails with different casing
- duplicate skills across sources
- comma-separated skills in CSV input
- empty LinkedIn profiles
- recruiter-only and LinkedIn-only candidates
- unstructured candidates matched to existing records
- conflicting headlines
- missing projection fields with `null` or `omit` behavior
- optional unstructured text source loading

## Assumptions

- Input files are read from the local `input/` directory.
- Recruiter input is CSV and LinkedIn input is a JSON array.
- All input files use UTF-8-compatible text encoding.
- Email is the strongest match signal, followed by phone, then name similarity.
- Source data can be incomplete; missing values should not block processing.
- Unstructured text extraction is intentionally conservative and only extracts high-confidence fields.
- Candidate IDs are not generated by default.

## Installation

Prerequisites:

- Python 3.8 or higher
- `pip`

Setup:

```bash
cd candidate-transformer
python -m venv venv
```

Activate the virtual environment:

```bash
# Windows
venv\Scripts\activate

# macOS/Linux
source venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

## Running the Project

Run the full pipeline from the project root:

```bash
python src/main.py
```

Generated files:

- `output/canonical.json`
- `output/projected.json`

The command also prints the pipeline steps, validation summary, canonical profile preview, projected profile preview, and average confidence.

## Running Tests

Run the full test suite:

```bash
pytest tests/ -v
```

Run a specific test file:

```bash
pytest tests/test_transformer.py -v
```

Run a specific test class:

```bash
pytest tests/test_transformer.py::TestCandidateMatching -v
```

## Sample Input

Recruiter CSV:

```csv
name,email,phone,current_company,title
John Smith,john.smith@email.com,9876543210,Tech Solutions Inc,Senior Software Engineer
Sarah Johnson,sarah.johnson@email.com,9876543211,Digital Innovations Ltd,Product Manager
```

LinkedIn JSON:

```json
[
  {
    "name": "John M. Smith",
    "headline": "Software Engineer at Tech Solutions | 8+ years experience",
    "experience": [
      {
        "title": "Senior Software Engineer",
        "company": "Tech Solutions Inc",
        "duration": "2 years"
      }
    ],
    "education": [
      {
        "school": "Stanford University",
        "degree": "B.S.",
        "field": "Computer Science"
      }
    ],
    "skills": ["Python", "Java", "AWS", "Docker"],
    "linkedin_url": "https://linkedin.com/in/johnsmith"
  }
]
```

Unstructured text:

```text
Riya Shah
Machine Learning Engineer
Contact: riya@example.com, +91 98765 43210
Skills include Python, SQL and Docker.
```

## Sample Output

Canonical output:

```json
{
  "candidate_id": null,
  "full_name": "John M. Smith",
  "emails": ["john.smith@email.com"],
  "phones": ["+919876543210"],
  "headline": "Software Engineer at Tech Solutions | 8+ years experience",
  "skills": ["Python", "Java", "AWS", "Docker"],
  "experience": [
    {
      "title": "Senior Software Engineer",
      "company": "Tech Solutions Inc",
      "duration": "2 years"
    }
  ],
  "education": [
    {
      "school": "Stanford University",
      "degree": "B.S.",
      "field": "Computer Science"
    }
  ],
  "provenance": {
    "sources": ["recruiter", "linkedin"],
    "match_rule": "email",
    "match_reason": "Email match"
  },
  "overall_confidence": 0.89
}
```

Projected output:

```json
{
  "name": "John M. Smith",
  "headline": "Software Engineer at Tech Solutions | 8+ years experience",
  "primary_email": "john.smith@email.com",
  "primary_phone": "+919876543210",
  "skills": ["Python", "Java", "AWS", "Docker"],
  "experience": [
    {
      "title": "Senior Software Engineer",
      "company": "Tech Solutions Inc",
      "duration": "2 years"
    }
  ],
  "overall_confidence": 0.89
}
```

## Future Improvements

- Generate stable candidate IDs for canonical profiles.
- Support additional source connectors such as ATS exports or internal databases.
- Add configurable match thresholds and source priority rules.
- Extend unstructured text parsing with named entity extraction.
- Add CSV export for projected records.
- Add stricter schema validation for nested `experience` and `education` entries.
- Add command-line arguments for input paths, output paths, and projection config.

## Dependencies

- `pandas` for CSV loading and data handling
- `pytest` for automated tests

See `requirements.txt` for the complete dependency list.
