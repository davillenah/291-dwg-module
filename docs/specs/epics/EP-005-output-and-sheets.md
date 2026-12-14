# EP-005 Output and sheets
Harness: `291-dwg-module` · Priority: 2 · Status: open

## Goal
Issue DXF sheets with their list and transmittal.

## Scope
- DXF writer (library done in `shared/dxf`, ADR 0007; the `dxf-output` module is still pending).
- Sheet assembly and drawing list.
- Transmittal.

## Out of scope
What belongs to another harness: it is reached only through the communication contract (rule 9).

## Stories
- [ ] `dxf-output` module.
- [ ] `sheet-list` module.
- [ ] `transmittal` module.

## Source in EPC-291
cad/dxf, cad/drawing. Ported once, as in `docs/adr/0006-port-from-epc-291.md`.

## Acceptance
- Every story is done with tests; both languages are generated; no design value is hard-coded.
- Norm values are read from `knowledge/standards` and stay `pending review` until a person approves them.
- The example in `examples/` runs the whole pipeline for what this epic covers (rule 19).
