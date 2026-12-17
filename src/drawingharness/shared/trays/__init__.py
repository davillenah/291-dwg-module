"""Cable trays drawn as plain lines: straight runs, fittings and runs at different heights.

Ported from EPC-291 (`epc_draw.plan.tray_draw`, `tray_fittings`, `tray_levels`, ADR 0006, CHG-019). Pure geometry: every
size arrives as an argument in drawing units, nothing is read from files, and the caller draws the lines.
"""
from drawingharness.shared.trays.fittings import FITTINGS, fitting_lines
from drawingharness.shared.trays.levels import break_under, crossings, profile, riser
from drawingharness.shared.trays.path import fillet_path, offset_path, stations
from drawingharness.shared.trays.plan import KINDS, TraySizes, support_shapes, tray_lines

__all__ = ["FITTINGS", "KINDS", "TraySizes", "break_under", "crossings", "fillet_path", "fitting_lines", "offset_path",
           "profile", "riser", "stations", "support_shapes", "tray_lines"]
