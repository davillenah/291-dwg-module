# ADR 0004: JSON Schema subset, checked with the standard library
**Decision.** `schemas/` holds standard JSON Schema files using a small set of keywords; `core/schema.py` checks it.
Input schemas are structural (names and types, no values) and are generated from a project with
`python harness.py schemas`. Python parameter classes remain the authority on ranges and meaning.
**Consequence.** No new dependency, and consumers can use any JSON Schema library. Generated schemas must be
regenerated when inputs change; a test compares them with the reference project when it is present.
