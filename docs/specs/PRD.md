# Product requirements

## Purpose
2D drawing engineering harness: produce drawing engineering calculation reports and data from validated project inputs, with traceable results.

## Users
A designer who owns the project data, and the licensed professional who reviews and signs.

## In scope
- Symbols, layers, styles and own nomenclature.
- Single-line and multi-line diagrams from the contract.
- Plans and layout drawings.
- DXF output, sheets with the IRAM title block and the transmittal.
- Reports in Spanish or English, rebuilt from templates on every run, and numbered simulations with fictitious data.

## Out of scope
- Engineering calculations (each discipline harness).
- 3D models (`modeler3d-harness`).
- Approval of engineering.

## Requirements
1. A change in an earlier module propagates through the whole pipeline.
2. Templates hold no project data and are never written by code.
3. Offline runs are reproducible.
4. Nothing private is published to the repository.
5. No norm value is hard-coded: it is read from `knowledge/standards` and stays `pending review` until a person approves it.

## Epics
| ID | Epic | PRD |
|---|---|---|
| EP-001 | Foundation | `docs/specs/epics/EP-001-foundation.md` |
| EP-002 | Symbols, layers and title block | `docs/specs/epics/EP-002-symbols-layers-and-title-block.md` |
| EP-003 | Diagrams | `docs/specs/epics/EP-003-diagrams.md` |
| EP-004 | Plans | `docs/specs/epics/EP-004-plans.md` |
| EP-005 | Output and sheets | `docs/specs/epics/EP-005-output-and-sheets.md` |
| EP-006 | Deliverables | `docs/specs/epics/EP-006-deliverables.md` |
| EP-007 | Contracts and integration | `docs/specs/epics/EP-007-contracts-and-integration.md` |
