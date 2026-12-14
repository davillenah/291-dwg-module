# EP-003 Diagrams
Harness: `291-dwg-module` · Priority: 2 · Status: open

## Goal
Draw single-line and multi-line diagrams from design data, never from hand input.

## Scope
- Single-line diagram from the board data.
- Multi-line diagram.
- Design rules checked on the netlist.

## Out of scope
What belongs to another harness: it is reached only through the communication contract (rule 9).

## Stories
- [x] `single-line-diagram` module (SVG and DXF per page, consumes the low-voltage contract; see `docs/communication-contract.md`).
- [x] `multi-line-diagram` module (conductor-level sheets, SVG and DXF; busbar lines, pole counts, symbol port pitch check).
- [ ] `diagram-rules` module.

## Source in EPC-291
cad/sld, cad/mld. Ported once, as in `docs/adr/0006-port-from-epc-291.md`.

## Acceptance
- Every story is done with tests; both languages are generated; no design value is hard-coded.
- Norm values are read from `knowledge/standards` and stay `pending review` until a person approves them.
- The example in `examples/` runs the whole pipeline for what this epic covers (rule 19).
