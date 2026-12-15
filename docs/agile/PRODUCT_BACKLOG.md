# Product backlog

Macro backlog: one line per epic. Each epic has its PRD with the stories; the stories enter the sprint backlog only when
the epic is started. `CHG` is a change left open by an earlier modification. Priority: 1 highest. Status: open,
in progress, blocked, done. No project data here.

Scope: 2d drawing engineering harness. One discipline is finished before the next starts.

## Epics
| ID | Epic | Goal | PRD | Priority | Status |
|---|---|---|---|---|---|
| EP-001 | Foundation | Engine ready and the shared facts of every drawing study in one design basis, fed by standards data. | `docs/specs/epics/EP-001-foundation.md` | 1 | in progress |
| EP-002 | Symbols, layers and title block | One drawing standard for every discipline. | `docs/specs/epics/EP-002-symbols-layers-and-title-block.md` | 1 | in progress |
| EP-003 | Diagrams | Draw single-line and multi-line diagrams from design data, never from hand input. | `docs/specs/epics/EP-003-diagrams.md` | 2 | open |
| EP-004 | Plans | Draw layouts and routes over the architectural base. | `docs/specs/epics/EP-004-plans.md` | 2 | open |
| EP-005 | Output and sheets | Issue DXF sheets with their list and transmittal. | `docs/specs/epics/EP-005-output-and-sheets.md` | 2 | open |
| EP-006 | Deliverables | Issue the documents of the discipline in Spanish and English, rebuilt from templates on every run. | `docs/specs/epics/EP-006-deliverables.md` | 3 | open |
| EP-007 | Contracts and integration | Exchange data with the other harnesses only through the versioned communication contract. | `docs/specs/epics/EP-007-contracts-and-integration.md` | 2 | open |

## Changes left open
| ID | Change | Impact | Affected paths | Priority | Status |
|---|---|---|---|---|---|
| CHG-001 | Title block generator (IRAM 4504 / 4508, A0 to A4): ported to `shared/titleblock`, values from `knowledge/standards/iram-sheet`. Not ported: the editable element configuration, the client reference title block and logo embedding (logos are project data). | Done for the standard IRAM sheet. | new package under `shared` | 1 | done |
| CHG-002 | Find the page of each IRAM value in the private library and approve or correct it (a person approves). | The values stay `pending review`. | `knowledge/standards/iram-sheet` | 2 | open |
| CHG-003 | Symbol DXF blocks: generated from the SVG library by `shared/dxf/svg_blocks.py` (all 227 symbols convert); the 227 `.dxf` files of EPC-291 are not copied. | Done. | `shared/symbols` | 2 | done |
| CHG-004 | Plan symbols (31 unit symbols with Spanish ids) and architecture symbols (25, Spanish file names): translate ids and file names, then port. | EP-004. | `shared/symbols` | 2 | open |
| CHG-005 | Symbol stand-in (provisional box) of `symbols/stand_in.py`: port with its size ratios as parameters, not constants. | Minor. | `shared/symbols` | 3 | open |
| CHG-006 | MV multi-line (`mld-mv`) and MV SSD libraries are empty or without catalogue in EPC-291: nothing to port until drawn. | Coverage of MV diagrams. | `shared/symbols/library/mld-mv-symbol` | 3 | open |
| CHG-007 | Multi-line diagram (`mld`), plan engine (`cad/draw/plan`, 5 000 lines, clash and footprint, EP-004), architecture reader (`cad/draw/arch`, 7 800 lines), DXF and sheet export (`core`, `drawing/export`, EP-005): not ported yet. Each needs an English adaptation, a module with manifest and templates, and an example. | The harness still draws nothing. | `src/drawingharness/modules` | 1 | open |
| CHG-008 | Reading the DXF of architectural plans (EP-004) needs a DXF reader. The writer needs none (ADR 0007). Decide: reader on the standard library or an ADR for `ezdxf`. | Blocks the architecture reader of EP-004. | `pyproject.toml`, `docs/adr` | 1 | open |
| CHG-009 | Logos in the title block (embed SVG/PNG given by the project, never stored here) and the organization-editable title block layout. | Needed when a real project brings its logos. | `shared/titleblock` | 3 | open |
| CHG-010 | DXF lineweights and plot flag: write a newer DXF version (AC1015 or later) and open it in a CAD program. | R12 loses the lineweight of each layer. | `shared/dxf` | 2 | open |
| CHG-011 | Open the generated DXF in a CAD program before the first delivery (only read back with `ezdxf` so far). | Quality gate. | `shared/dxf` | 2 | open |
| CHG-012 | Title block text overflow: long company names and drawing codes exceed their cell (text heights come from IRAM 4508 fig. 2). Add a fit rule (shrink to the cell width) as a parameter. | Appearance of every sheet. | `shared/titleblock/block.py` | 2 | open |
| CHG-013 | Single-line diagram: symbols are drawn at scale 1 and fill about a quarter of an A1 sheet. Decide with the drafter the pitch, sheet format and busbar annotations (feeder, bar rating, checks, notes of `board_figures` in EPC-291). | Readability of the delivered sheets. | `modules/single_line_diagram` | 2 | open |
| CHG-014 | Single-line diagram: parent/child circuits (a residual-current device feeding several breakers), several incomers and the table of circuits of the board are not drawn. | Completeness against EPC-291. | `modules/single_line_diagram` | 2 | open |
| CHG-015 | Multi-line diagram: busbar lines are drawn full width with no neutral/earth distinction, motor symbol is the only load symbol, no terminal marks or cable ties. Single-phase circuits need the `phase` row key (L1..L3) from the low-voltage contract. | Completeness. | `modules/multi_line_diagram` | 2 | open |
| CHG-016 | The luminaires of the lighting design and the outlets of the low-voltage design were not drawn on any plan. New module `room-plan` (DWG-PL-01): rooms placed on one floor, luminaires and outlets as blocks on their catalogued layers, door openings, tags, DXF at real size in millimetres and a preview; rooms not handed over or with different sizes are open matters | plans drawn by hand | `modules/room_plan`, example imports | 1 | done 2026-12-14 |
| CHG-017 | The floor plan is written at real size in the model space, without an IRAM sheet, a scale or a title block, and it is not in the sheet list. Place it on a sheet at a declared scale with the title block and publish it as a sheet | plan not issuable as a sheet | `modules/room_plan`, `shared/titleblock` | 2 | open |
| CHG-018 | Nobody routed the circuits of the low-voltage design over trays and conduits, nor sized them. New module `cable-routing` (DWG-MC-03): shortest way of each circuit through the declared stops, a conduit carries one circuit, a plenum adds its height; each tray and conduit takes the smallest commercial size within its fill limit; DXF of the network and a preview coloured by fill. Fill limits and sizes are project inputs, `pending review` | raceways sized by hand | `modules/cable_routing` | 1 | done 2026-12-14 |
| CHG-019 | Rest of the plan engine of EPC-291: tray library with fittings, brackets and hardware, compartments and levels, clash detection between disciplines (13 profiles), 3D scene, routing to the loads of the floor plan (luminaires and outlets as nodes) | plan engine partial | `modules/cable_routing`, new modules | 2 | open |
| CHG-020 | The photovoltaic design was not drawn: the string wiring plan of a real job (FV-DU-02) was made by hand. New module `pv-string-plan` (DWG-FV-02) fed by the `cad-bim` handoff of the photovoltaic harness: every module with its outline turned to the row bearing, every string as the path through its modules in wiring order with its + and - ends, the inverter mark; modules of a string with no place, or in two strings, block. New example `pv-plant` and the `pv.*` layer roles | string plan drawn by hand | `modules/pv_string_plan`, `shared/styles/data`, `examples/pv-plant` | 1 | done 2026-12-14 |
| CHG-021 | The single-line diagram of the photovoltaic generator (FV-DU-01 of a real job) was drawn by hand. New module `pv-single-line` (DWG-FV-01) fed by the photovoltaic handoff: one IRAM sheet per inverter, the strings on the bar of their MPPT input, a DC switch per input, the DC surge protection the project declares, the inverter and its AC cable and protection; SVG and DXF with the title block of the drawing basis. A diagram that does not fit the sheet blocks | single-line drawn by hand | `modules/pv_single_line` | 1 | done 2026-12-14 |
| CHG-022 | The other drawings of the photovoltaic delivery of the reference job are not drawn yet: AC single-line to the board with the meter and the export control (FV-DU-03), earthing of the generator (FV-DU-04), general plan with the site (C-PL-01), support plan and section (C-PL-02), access ladder (C-PL-03). Each needs data the photovoltaic handoff does not carry yet (board, earthing, structure members) | PV delivery partial | new modules, photovoltaic handoff | 2 | open |
