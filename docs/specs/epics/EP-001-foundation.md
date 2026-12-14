# EP-001 Foundation
Harness: `291-dwg-module` · Priority: 1 · Status: in progress

## Goal
Engine ready and the shared facts of every drawing study in one design basis, fed by standards data.

## Scope
- Engine and agents in place.
- One `design-basis` module and one fictitious example that runs the whole pipeline.
- Norm values read from `knowledge/standards`, never hard-coded.
- Engine tests on a real module.

## Out of scope
What belongs to another harness: it is reached only through the communication contract (rule 9).

## Stories
- [x] Skeleton copied from `291-lv-module` and renamed (done).
- [x] `design-basis` module (drawing basis: sheet, scale, units, disciplines, title block) with the fictitious example `examples/office-building`.
- [ ] Standards data in `knowledge/standards`, with file and page, every value `pending review`.
- [x] Engine tests restored on the first module and its example (`tests/integration/test_examples.py`).

## Source in EPC-291
norm records under `config/normative` of EPC-291, where the discipline has them. Ported once, as in `docs/adr/0006-port-from-epc-291.md`.

## Acceptance
- Every story is done with tests; both languages are generated; no design value is hard-coded.
- Norm values are read from `knowledge/standards` and stay `pending review` until a person approves them.
- The example in `examples/` runs the whole pipeline for what this epic covers (rule 19).
