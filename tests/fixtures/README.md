# Edge-case fixture expectations

The fixtures in this folder exercise the pipeline under common edge cases.

## Cases covered

1. Missing email
   - Expected: the candidate profile keeps an empty email list and does not fail.

2. Missing phone
   - Expected: the candidate profile keeps an empty phone list and does not fail.

3. Duplicate skills
   - Expected: duplicate skills are deduplicated while preserving the first occurrence.

4. Invalid phone format
   - Expected: malformed values are ignored and only valid normalized phone values remain.

5. Empty LinkedIn profile
   - Expected: the merge falls back to recruiter data and records recruiter as the source.

6. Conflicting headlines
   - Expected: the pipeline keeps the LinkedIn headline when present and does not crash.

## Fixture files

- edge_cases_recruiter.csv
- edge_cases_linkedin.json
