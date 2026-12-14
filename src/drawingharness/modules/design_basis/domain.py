"""Pure geometry of the drawing basis: the zone of a sheet that is free for the drawing."""
from dataclasses import dataclass

from drawingharness.shared.titleblock import frame

MM_PER_M = 1000.0


@dataclass(frozen=True)
class FreeZone:
    """Free area of a sheet: the useful zone without the title block band, in paper mm and at real size.

    ``x_mm`` and ``y_mm`` are its upper left corner on the sheet (origin upper left, y down).
    """
    x_mm: float
    y_mm: float
    width_mm: float
    height_mm: float
    real_width_m: float
    real_height_m: float


def free_zone(spec, format_name, modifications_list, scale_denominator):
    """The useful zone of the sheet less the band the title block (and the list of modifications) occupies across the zone.

    A conservative rectangle: the band is taken over the full width, although the block only covers its right part.
    """
    g = frame.geometry(spec, spec.format(format_name))
    u0, v0, u1, v1 = g.zone
    band = spec.block["height"] + (spec.block["modifications_height"] if modifications_list else 0)
    width, height = u1 - u0, v1 - v0 - band
    return FreeZone(u0, v0, width, height, width * scale_denominator / MM_PER_M, height * scale_denominator / MM_PER_M)
