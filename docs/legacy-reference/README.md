# Legacy reference: EPC-291 drawing engine

Read-only copy of code from the former `EPC-291` platform (repository `291-EPC`, branch `dev`, commit `180c862`,
2026-12-13), kept so that the remaining ports never depend on the old archive. It is **reference, not code of this
harness**: nothing in `src/` or `tests/` imports it, it is not run by the test suite, and it keeps the old structure,
names and imports. A port copies the idea once into `src/`, adapted to this structure, with its own tests and an ADR.

| Folder | Origin | Pending port |
|---|---|---|
| `epc-291/plan/` | `harness/src/engines/cad/draw/src/epc_draw/plan` | CHG-019: routing to the loads of the floor plan (every `tray_*` file and `wall_bracket.py` ported to `shared/trays` and `scene3d.py` to `shared/scene3d` on 2026-12-17; clash detection ported as `clash-detection`) |
| `epc-291/arch/` | `harness/src/engines/cad/draw/src/epc_draw/arch` | CHG-024: architecture recognition from DXF, SVG, vector PDF and raster sources (`sources/`), walls, corners, openings, door swings, rooms and room names (`recognizers/`) |
| `epc-291/pv/`, `epc-291/pv-stage/` | `.../epc_draw/pv`, `harness/src/disciplines/electrical_lv/stages/pv_drawings.py`, `harness/tools/build/tray_library_dxf.py` | CHG-022: photovoltaic drawings (diagrams, details, roof, abacus, 3D models for FreeCAD and SolidCraft) |
| `epc-291/tests/` | `harness/src/engines/cad/draw/tests` | The old tests of the three packages, with the small JSON fixtures they use |

Fixtures are fictitious examples. Values in the old code are not verified against a standard: a port takes them as
parameters, pending review, as every other value of this harness.
