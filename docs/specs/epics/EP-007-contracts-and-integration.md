# EP-007 Contracts and integration
Harness: `291-dwg-module` · Priority: 2 · Status: open

## Goal
Exchange data with the other harnesses only through the versioned communication contract.

## Scope
- Publishes: issued drawings as DXF and sheet lists, with their codes.
- Consumes: envelopes of every discipline harness (boards, feeders, routes, equipment positions).
- Handoff profile for the drawing and 3D harnesses.

## Out of scope
What belongs to another harness: it is reached only through the communication contract (rule 9).

## Stories
- [ ] Handoff profile for `291-dwg-module` and `modeler3d-harness`.
- [ ] Import of the envelopes this harness consumes.
- [ ] Owner: rename folder and remote to the harness name and register it in `coordinator-harness`.

## Source in EPC-291
none: written for this harness. Ported once, as in `docs/adr/0006-port-from-epc-291.md`.

## Acceptance
- Every story is done with tests; both languages are generated; no design value is hard-coded.
- Norm values are read from `knowledge/standards` and stay `pending review` until a person approves them.
- The example in `examples/` runs the whole pipeline for what this epic covers (rule 19).
