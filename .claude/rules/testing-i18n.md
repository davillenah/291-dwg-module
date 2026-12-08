---
paths:
  - "src/drawingharness/modules/**"
  - "tests/**"
---
# Testing and languages

- A change in a module is verified by running the complete pipeline in Spanish and English.
- Both templates of a module use the same markers and the same section structure.
- A translation replaces text only, never a value.
- Golden files are updated with `python -m tests.golden.update`, on purpose, and the diff is explained.
