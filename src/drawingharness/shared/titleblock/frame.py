"""The frame of an IRAM 4504 sheet: border, useful zone, coordinates, comparison scale and orientation arrow."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Geometry:
    """Where things are on one sheet, in mm from the upper left corner."""
    width: float
    height: float
    border: tuple      # x0, y0, x1, y1
    zone: tuple        # u0, v0, u1, v1
    columns: int
    rows: int
    strip: float


def geometry(spec, fmt):
    strip = spec.strip_mm if fmt.columns else 0
    x0, y0, x1, y1 = fmt.margin_left_mm, fmt.margin_mm, fmt.width_mm - fmt.margin_mm, fmt.height_mm - fmt.margin_mm
    return Geometry(fmt.width_mm, fmt.height_mm, (x0, y0, x1, y1), (x0 + strip, y0 + strip, x1 - strip, y1 - strip),
                    fmt.columns, fmt.rows, strip)


def draw_border(canvas, spec, g):
    canvas.rect("cut", 0, 0, g.width, g.height, spec.pens["cut"])
    x0, y0, x1, y1 = g.border
    canvas.rect("border", x0, y0, x1 - x0, y1 - y0, spec.pens["frame"])
    if g.columns:
        u0, v0, u1, v1 = g.zone
        canvas.rect("border", u0, v0, u1 - u0, v1 - v0, spec.pens["zone"])


def _dividers(canvas, spec, g):
    x0, y0, x1, y1 = g.border
    u0, v0, u1, v1 = g.zone
    pen, mx, my = spec.pens["zone"], g.width / g.columns, g.height / g.rows
    for i in range(1, g.columns):
        canvas.line("coordinates", i * mx, y0, i * mx, v0, pen)
        canvas.line("coordinates", i * mx, v1, i * mx, y1, pen)
    for j in range(1, g.rows):
        canvas.line("coordinates", x0, j * my, u0, j * my, pen)
        canvas.line("coordinates", u1, j * my, x1, j * my, pen)


def _labels(canvas, spec, g):
    x0, y0, x1, y1 = g.border
    u0, v0, u1, v1 = g.zone
    height, mx, my = spec.text_mm["coordinates"], g.width / g.columns, g.height / g.rows
    letters = spec.marks["coordinate_letters"][len(spec.marks["coordinate_letters"]) - g.columns:]
    for i in range(g.columns):
        cx = (max(i * mx, u0) + min((i + 1) * mx, u1)) / 2
        canvas.text("coordinates", cx, y0 + g.strip / 2 + height / 2, letters[i], height, "middle")
        canvas.text("coordinates", cx + height / 2, v1 + g.strip / 2, letters[i], height, "middle", rotation=-90)
    for j in range(g.rows):
        cy = (max(j * my, v0) + min((j + 1) * my, v1)) / 2
        number = str(g.rows - j)
        canvas.text("coordinates", x0 + g.strip / 2, cy + height / 2, number, height, "middle")
        canvas.text("coordinates", u1 + g.strip / 2 + height / 2, cy, number, height, "middle", rotation=-90)


def draw_coordinates(canvas, spec, g):
    """Divisions and letters (top, bottom) and numbers (left, right); bottom and right are rotated."""
    if g.columns:
        _dividers(canvas, spec, g)
        _labels(canvas, spec, g)


def draw_comparison_scale(canvas, spec, g):
    scale = spec.marks["comparison_scale"]
    if not g.columns:
        return
    y0, left, edge = g.border[1], scale["offset_from_edge"], scale["offset_from_edge"] + scale["tick_length"]
    for k in range(0, scale["length"] + 1, scale["tick_pitch"]):
        canvas.line("comparison_scale", left, y0 + k, edge, y0 + k, spec.pens["fine"])
    canvas.line("comparison_scale", edge, y0, edge, y0 + scale["length"], spec.pens["fine"])


def draw_orientation_arrow(canvas, spec, g):
    if not g.columns:
        return
    a, v1, y1, cx = spec.marks["orientation_arrow"], g.zone[3], g.border[3], g.width / 2
    top, hw = v1 - a["lift"], a["half_width"]
    canvas.polygon("orientation", [(cx - hw, top), (cx + hw, top), (cx, y1)], spec.pens["fine"])
    head = a["head_half_width"]
    canvas.polygon("orientation", [(cx - hw, top), (cx + hw, top), (cx + head, v1 + a["head_depth"]), (cx - head, v1 + a["head_depth"])], filled=True)
    stem = v1 - a["stem"]
    for x1, y1_, x2, y2 in ((cx, top, cx, stem), (cx, stem, cx + hw, stem), (cx + hw, stem, cx + hw, top)):
        canvas.line("orientation", x1, y1_, x2, y2, spec.pens["cell"])
