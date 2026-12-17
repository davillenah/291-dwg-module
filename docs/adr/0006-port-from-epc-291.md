# ADR 0006: modules are ported from EPC-291 once, then evolve here
**Decision.** The engines and norm data of `EPC-291` for this discipline are the starting point of the modules. Each is
copied once, split into `domain`, `parameters`, `presenter` and `record`, fed by `knowledge/standards` instead of
embedded tables, and given a manifest, templates in both languages and an example.
**Why.** The methods exist and were tested there; the structure of this harness is different (plugins, contract,
i18n, simulations), so a straight copy would not fit.
**Consequence.** Every ported module records its origin below. Nothing imports from `EPC-291`. PDFs, golden files and
project data are never copied. Norm values keep the status `pending review` until a person approves them.

## Origins
| Module | Source in EPC-291 (`harness/src/engines/` unless stated) | Ported |
|---|---|---|
| symbols | `cad/draw/.../symbols` (SVG library and catalogues; the DXF blocks, the Excel catalogue, previews and PNGs are not copied); the architecture repertoire learnt by `epc_arch` (`samples/ARCH`) | 2026-12-08, `shared/symbols`; 2026-12-14, the 25 architecture plan symbols as `plan-arch-symbol` (domain `architecture`, view `plan`), renamed in English, ellipses and arcs redrawn as curves the DXF converter reads (CHG-026). The electrical libraries of the private archive are the same versions (2.3.0 and 2.4.0) under older names: nothing to add |
| layers, text style, disciplines | `config/dxf/layers.json`, `config/dxf/text.json`, `cad/draw/.../core/data/disciplines.json` | 2026-12-08, `shared/styles` |
| IRAM sheet values | `cad/draw/.../norm_register/iram_sheet.json` | 2026-12-08, `knowledge/standards/iram-sheet` |
| title block | `cad/draw/.../titleblock` (standard IRAM sheet, rewritten in English with short functions) | 2026-12-08, `shared/titleblock` |
| DXF writer | `cad/draw/.../core` and `plan/dxfout.py` (rewritten without `ezdxf`, ADR 0007) | 2026-12-08, `shared/dxf` |
| arch | cad/arch (moved to `cad/draw/.../epc_draw/arch`) | first slice 2026-12-14: DXF strokes reader (`sources/dxf.py`, rewritten on the standard library), wall recognition by thick strokes and parallel pairs with the thickness calibration and the stray filter (`recognizers/walls.py`), openings as gaps classified by arcs and panes (simplified from `recognizers/openings.py`), as `architecture-recognition` (CHG-023); second slice: joins of `recognizers/tidy.py` (without the axis snapping and sharing), rooms of `recognizers/rooms.py` on a numpy grid instead of PIL, names of `recognizers/room_names.py` (without the tag codes and room keys), and TEXT and MTEXT read from the DXF (`modules/architecture_recognition/rooms.py`, CHG-024); swings, PDF, SVG and raster sources, sheets and levels not yet (CHG-024) |
| diagrams | cad/sld (single-line: rewritten as a generic module fed by the contract, not by the board workbook of EPC-291), cad/mld | single-line 2026-12-08, `modules/single_line_diagram`; multi-line 2026-12-08, `modules/multi_line_diagram` (shared scene and rendering in `shared/diagrams`) |
| plans and DXF | cad/plan, cad/draw, cad/drawing, cad/dxf | first slice 2026-12-14: plan symbols of luminaire and socket outlets (`epc_draw/symbols/library/plan-symbol`) and the floor plan `room-plan` fed by the contract (CHG-016); second slice 2026-12-14: routing over the drawn network, cable diameter by section, raceway sizing and fill (`plan/routing.py`, `sizing.py`, `occupancy.py`) as `cable-routing` (CHG-018), with the typical values moved to project inputs; third slice 2026-12-14: clash detection (`plan/clash.py`) as `clash-detection`, without the discipline profiles and default rules, which are typical values (CHG-019); fourth slice 2026-12-17: the plan geometry of trays (`plan/tray_draw.py`, `tray_fittings.py`, `tray_levels.py`) as `shared/trays` (straight runs of five kinds, supports, fittings, crossings at different heights, side view, riser), with kinds in English, sizes as a `TraySizes` given by the caller, and the angle of an adjustable elbow, the narrow width of a reduction and the side height of a vertical bend required instead of assumed; a channel is drawn without the return lip its docstring already denied; the same day the rest of the tray system (`tray_catalogue.py`, `tray_code.py` with `tray_names.json`, `tray_solid.py`, `tray_junction.py`, `tray_hardware.py`, `tray_accessories.py`, `tray_library.py`, `wall_bracket.py`) in the same package: 3D meshes of the five kinds with every fitting, cover, support and fastener (107 parts per size, geometry identical to EPC-291 in three sizes), own codes and bilingual names, wall brackets on walls given as boxes; the catalogue extract and the drawing sizes kept in `shared/trays/data` as `pending review`, passed as arguments so a project can give its own; values the old library fixed (adjustable elbow 60 degrees, reducer to half the width, reach of the adjustable bracket, drop of the trapeze) moved to the drawing sizes; DXF R12 `3DFACE` added to `shared/dxf`; the 3D scene and the use in `cable-routing` not yet (CHG-019) |

## Adaptations made in the first port (2026-12-08)
- Symbol catalogues: English keys only (`title.en` / `title.es`); the fields `description`, `tags`, `notes` and `source` (Spanish
  prose and references to sheets of a real project) were dropped; SVG comments and `<desc>` elements were removed for the same reason.
  The first draft of this port reported project sheet codes in the SVG text: they were scrubbed and a test now forbids them.
- Layer roles: Spanish role ids became English (`plan.ELEC-CABLE` is `plan.electrical-cable`); the layer names (`291-E-POWR-CABL-N`) are unchanged.
  Roles `pv.*` and `pv3d.*` were not copied: photovoltaic drawings belong to another harness.
  Revised 2026-12-14 (CHG-020): the photovoltaic harness hands its design over with the profile `cad-bim`, written for
  this harness, so the plan roles `pv.site`, `pv.table`, `pv.module`, `pv.conduit`, `pv.inverter`, `pv.dc`, `pv.ac`,
  `pv.text` and `pv.diagram` were copied with their layer names, as `proposal`, under a new discipline `photovoltaic`.
  The detail, disk and abacus roles stay out: those figures are calculations of the photovoltaic harness.
- IRAM values: one table per record in `knowledge/standards/iram-sheet/tables`, every one `pending review`; EPC-291 kept no page for them.
