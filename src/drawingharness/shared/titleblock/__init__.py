"""IRAM sheets A0 to A4 with the IRAM 4508 title block, as pure SVG builders fed by the standards data."""
from drawingharness.shared.titleblock.fields import fill_fields
from drawingharness.shared.titleblock.sheet import build_sheet
from drawingharness.shared.titleblock.spec import SheetSpec, load_spec

__all__ = ["SheetSpec", "build_sheet", "fill_fields", "load_spec"]
