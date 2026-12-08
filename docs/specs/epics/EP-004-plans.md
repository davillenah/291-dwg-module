# EP-004 Plans
Harness: `291-dwg-module` · Priority: 2 · Status: open

## Goal
Draw layouts and routes over the architectural base.

## Scope
- Equipment and route plans.
- Cable tray and conduit plans.

## Out of scope
What belongs to another harness: it is reached only through the communication contract (rule 9).

## Stories
- [ ] `plan-layout` module.
- [ ] `route-plan` module.

## Source in EPC-291
cad/plan, cad/draw. Ported once, as in `docs/adr/0006-port-from-epc-291.md`.

## Acceptance
- Every story is done with tests; both languages are generated; no design value is hard-coded.
- Norm values are read from `knowledge/standards` and stay `pending review` until a person approves them.
- The example in `examples/` runs the whole pipeline for what this epic covers (rule 19).
