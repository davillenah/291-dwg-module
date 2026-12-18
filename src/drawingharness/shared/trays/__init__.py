"""Cable trays: every kind (ladder, perforated, solid, wire-mesh, channel) with its fittings, covers, supports and
fasteners, in plan (lines) and in 3D (meshes), with our own codes and bilingual names.

Ported from EPC-291 (`epc_draw.plan.tray_*` and `wall_bracket`, ADR 0006, CHG-019). Pure geometry: sizes arrive as
arguments; the catalogue and the drawing sizes kept in `data/` are a reference pending review, and a project may give
its own.

    path, plan, fittings, levels   plan view: runs, supports, fittings, crossings, side view, riser
    catalogue, codes               catalogue rules, own codes and names
    solid, junction                3D trays of every kind, reducers, covers, tee and cross
    hardware, accessories          3D supports and fasteners
    library                        every part of the system for one size, one solid each
    models                         our own models measured from a CAD library: 507 parts of six lines, one solid each, fitted to the measured views
    outline                        solids from a measured outline: prism, tub (floor and walls), a front view standing
    assembly                       a network of the measured models: fittings, cut straights, trapezes
    placement                      ports, insertion frame, placed views and real footprints of placed parts; clashes
    brackets                       wall brackets found on the nearest wall within reach
    drawing                        meshes written as DXF 3D faces, in millimetres
"""
from drawingharness.shared.trays.fittings import FITTINGS, fitting_lines
from drawingharness.shared.trays.levels import break_under, crossings, profile, riser
from drawingharness.shared.trays.path import fillet_path, offset_path, stations
from drawingharness.shared.trays.plan import KINDS, TraySizes, support_shapes, tray_lines

__all__ = ["FITTINGS", "KINDS", "TraySizes", "break_under", "crossings", "fillet_path", "fitting_lines", "offset_path",
           "profile", "riser", "stations", "support_shapes", "tray_lines"]
