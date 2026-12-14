# EP-002 Symbols, layers and title block
Harness: `291-dwg-module` · Priority: 1 · Status: open

## Goal
One drawing standard for every discipline.

## Scope
- Symbol library as data, one JSON per symbol.
- Layers, text styles and own nomenclature.
- IRAM title block A0 to A4 with company and client logos.

## Out of scope
What belongs to another harness: it is reached only through the communication contract (rule 9).

## Stories
- [x] Symbol schema and library (SLD/MLD, LV/MV: 227 symbols, `shared/symbols`; plan and architecture symbols: CHG-004).
- [x] Style and layer catalogue (108 roles, `shared/styles`).
- [x] Title block generator (`shared/titleblock`, standard IRAM sheet; logos and editable layout: CHG-009).

## Source in EPC-291
cad/symbols, cad/titleblock, cad/arch. Ported once, as in `docs/adr/0006-port-from-epc-291.md`.

## Acceptance
- Every story is done with tests; both languages are generated; no design value is hard-coded.
- Norm values are read from `knowledge/standards` and stay `pending review` until a person approves them.
- The example in `examples/` runs the whole pipeline for what this epic covers (rule 19).
