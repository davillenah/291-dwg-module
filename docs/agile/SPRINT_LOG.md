# Sprint log

Entries up to 2026-12-17. Every later entry is its own file in `sprint-log/`; `python tools/sprint_log.py` prints the whole log.

## 2026-12-07
- Harness created from the skeleton of `291-lv-module` (EP-001).
- Epics and their PRDs written from the structure of EPC-291.

## 2026-12-08
- First port from EPC-291 (ADR 0006): symbol library, layer catalogue and IRAM sheet values (EP-002, two of three stories).
- Title block of the standard IRAM sheet rewritten in `shared/titleblock` (CHG-001 done).
- DXF R12 writer on the standard library in `shared/dxf` (ADR 0007), read back with ezdxf in tests.
- Open items CHG-001 to CHG-008 recorded; FND-001 and FND-002.
- Modules `design-basis` and `single-line-diagram` with example `examples/office-building`; DXF blocks from SVG symbols (CHG-003 done); EP-001 stories done.
- Modules `multi-line-diagram`, `sheet-list`, `transmittal`; shared `diagrams` package (scene, labels, render); CHG-015 opened.

## 2026-12-14: floor plan of luminaires and socket outlets (CHG-016)
New module `room-plan`: the luminaire positions of the lighting harness and the outlet positions of the low-voltage harness, read through the contract, drawn on one DXF plan with the plan symbols ported from EPC-291. The office example imports both handoffs. Open: CHG-017, the plan on an IRAM sheet.

## 2026-12-14: cable routing and raceway sizing (CHG-018)
Port of the routing, sizing and occupancy of the EPC-291 plan engine as the module `cable-routing`. The office example routes five circuits over four trays, five conduits and a plenum; a conduit already used sends the next circuit another way. Open: CHG-019, the rest of the plan engine.

## 2026-12-14: photovoltaic drawings from the contract (CHG-020, CHG-021)
The photovoltaic harness hands its design over and this harness now draws it: the string wiring plan and the single-line diagram of the generator, with the PV layer roles of EPC-291. New example `pv-plant` from the ground-mounted example of the photovoltaic harness. Open: CHG-022, the other five drawings of the reference delivery.

## 2026-12-14: architecture recognition (CHG-023)
Port of the DXF reader and the wall recognizer of EPC-291 as `architecture-recognition`. In the office example it finds eight stretches of 0.20 m wall, a door, a window and an opening, and leaves the dimension line out. Open: CHG-024.

## 2026-12-14: plan sheet, rooms and clashes (CHG-017, CHG-024, CHG-019)
The floor plan is also laid on the IRAM sheet of the design basis at its scale, with the title block, and enters the
sheet list and the transmittal (CHG-017 done). The recognition closes corners and T joins and finds the rooms the walls
close, with their area and the name written inside them (CHG-024, second slice). Clash detection between disciplines
ported as `clash-detection` with project-declared separations (CHG-019, third slice). A commit was pushed with a test
failing (the example gained a `rooms` section the test inherited) and fixed in the next one. Tests: 200 OK.

## 2026-12-15: PV earthing diagram (CHG-022)
New module `pv-earthing` (FV-DU-04): one column per inverter with the frames of its part of the generator and the
inverter, the board, the equipotential bonding conductor and the electrode hanging from the board, labelled with the
arrangement, the residual-current device, the bonding section and the largest earth resistance of the photovoltaic
design. The example import was exported again from the photovoltaic example (only the five earthing values changed).
Checked on the rendered sheet. Tests: `test_pv_earthing` (5).

## 2026-12-15: legacy reference of EPC-291
The old plan, architecture recognition and photovoltaic drawing code is kept in `docs/legacy-reference/` so that
CHG-019, CHG-022 and CHG-024 no longer need the private archive. It is reference only: not imported, not tested.

## 2026-12-15: civil drawings of a PV generator on a structure
New module `pv-structure` (CHG-022 closed): general plan with joints, posts and inverters and the elevation with its
levels, plan and section of the supports, access ladder with its cage. Three new layers (structure, access, dimensions).
Counts and spacings are derived, every dimension of the survey is declared. Checked against the reference job.

## 2026-12-15: every symbol copy unified here

- The library held only SVG drawings. Added the DXF block of every electrical symbol (multi-line LV 102, single-line LV 88, single-line MV 37), from the installed symbol generator plugin and, for the six PV and IMD symbols, from deleted copies; none carries project identity. The identity test reads DXF files with their code page; a new test requires the DXF of every electrical symbol.
- 16 LSIG multi-line drafts and two plan symbols kept as reference in `docs/legacy-reference/symbol-drafts/` (CHG-028).
- The DXF is now the master drawing of each electrical symbol (CHG-029, ADR 0008): `harness.py symbols sync` writes
  the SVG and catalogue from it, and a test fails while any SVG is out of date. The DXFs, ignored by git until now
  (FND-005), are versioned.
- Fire alarm plan symbols of NFPA 170 (CHG-030): the standard prints its symbols as pictures, so 181 of them (tables
  8.2 to 8.5) were redrawn as DXF blocks from basic shapes and letters, and `symbols sync` wrote their SVGs. Circles and
  arcs are now read from a DXF and followed by the SVG-to-DXF converter. The remaining NFPA 170 tables are CHG-031.
- NFPA 170 sprinklers, piping and valves, extinguishers and firefighting equipment (CHG-031): 103 more DXF blocks,
  284 fire symbols in all; pipes use a heavier lineweight and the existing piping a long dash.
- NFPA 170 water supply, extinguishing systems, fire pumps and smoke control (CHG-031): 103 more DXF blocks, 387 fire
  symbols in all. The generator's own extent now samples arcs, and `--refresh` rewrites the blocks it authored.
- NFPA 170 walls, openings, egress, fire doors, floors and building features (6.3.x, CHG-031): 68 more DXF blocks, 455 fire symbols.
- NFPA 170 emergency lighting, alarms, special extinguishing equipment, radio and pre-incident planning (7.4, 7.5, 7.9, 8.7, 9.2 to 9.5, CHG-031): 89 more DXF blocks, 544 fire symbols.
- NFPA 170 safety signs 4.2 and 5.2 (CHG-031, done): 48 own simplified pictograms in green, red, blue and yellow; all 592 pictured symbols of the standard are in the library.
- `show` command for the coordinator (CHG-032).
- Drawings published in the job folder, with PDF and DWG (CHG-033).

## 2026-12-08: ownership, steps 1 and 2
Three commands let whoever coordinates avoid touching this harness's files: `import` (lists an envelope under this project's
own imports), `questionnaire apply --answers` (saves the given answers as this project's own, then applies them) and `show`
(project, questions, answers, requests, read-only JSON). Existing commands and outputs are unchanged.

## 2026-12-08: H-04, one place for the project paths
`Project` now builds every path used to read `project.json`, the inputs, their translations and the provenance and assets of a
project: new `document_file`, `read_document`, `inputs_file`, `translation_files` and `copy_inputs`. The sites that built those
paths by themselves now call them. Nothing else changed: same layout, same files, same output. `tests/unit/test_project_facade.py`
lists every line outside `core/project.py` that still builds such a path, with the reason it is not a read of project data.

## 2026-12-08: the data of a project is written only through Project
The design loop, the questionnaire and scaffold no longer write project data themselves: `Project` has `write_document`, `write_inputs`, `write_translation`, `write_pending`, `record_decision`, `write_questionnaire` and `write_questionnaire_text`. The layout stays the one of this harness (project file and inputs in view); `Project` also answers `translation_file`, `pending_file` and `questionnaire_directory`. Same layout, files and output. `tests/unit/test_project_writes_audit.py` lists every file that still writes, with the matrix row it belongs to; `test_project_writers.py` fixes the writers.

## 2026-12-08: permanent tests for the writes and the simulation snapshot
Two test files: `test_data_flows.py` runs the design loop (`pending`, `apply`, the history of decisions) and the creation of a project (`create`, `from_project`) on real projects, and `test_simulation_snapshot.py` runs a whole `simulate` on a project with no modules and checks the copy of the inputs and of the project file. Before them, line coverage showed that no executed test reached those lines in most harnesses. Tests only; no source changed.

## 2026-12-17: the tray system of EPC-291 (CHG-019, fourth slice)
Every tray file of EPC-291 is now `shared/trays`: the plan view (straight runs of five kinds with supports, twelve
fittings, crossings at different heights, side view, riser), the catalogue rules, our own codes and bilingual names,
the 3D meshes of ladder, perforated, solid, wire-mesh and channel trays with elbows, vertical bend, tee, cross,
central and side reducers, end cap, splice, divider and covers, the supports and fasteners, the library of 107 parts
per size and the wall brackets. Compared with EPC-291 the library gives the same parts with the same geometry.
Design values the old code assumed are required or moved to the drawing sizes (pending review). DXF R12 3D faces
added. Open: compartments, 3D scene, and drawing the `cable-routing` trays with it.

## 2026-12-17: trays drawn as they are in `cable-routing`, 3D scene and compartments (CHG-019, fifth slice)
`shared/scene3d` ports the 3D scene of EPC-291: merging of scenes, groups by discipline, OBJ, 3D DXF, and sections cut
on a plane with the cut solids tagged by size and level and what lies beyond. `cable-routing` takes an optional
`trays` block (kind, height, rail height, plan drawing sizes, crossing clearance and minimum gap): each tray stretch is
then drawn at its real width with rungs or slots, joined runs bend with elbows, nodes get a tee, cross or reducer, and
the lower of two crossing trays is broken under the upper one. A tray may be split into compartments; each is sized
and reported, its dividers drawn, and a circuit that names none is an open matter, as is a crossing with less gap
than asked. With trays the module also writes the 3D model (DXF and OBJ) and the sections the project asks for.
Projects without `trays` keep the single-line drawing. The example office building now uses it.
