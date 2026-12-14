"""Assembly of a sheet: border, coordinates, marks, title block and optionally the list of modifications."""
import json
from pathlib import Path

from drawingharness.core.errors import SheetError
from drawingharness.shared.titleblock import block, frame
from drawingharness.shared.titleblock.canvas import Canvas

LABELS = Path(__file__).resolve().parent / "labels.json"
NAMESPACE = "http://www.w3.org/2000/svg"
STYLES = {"cut": 'stroke="#000"', "border": 'stroke="#000" stroke-linecap="square"', "coordinates": 'stroke="#000" fill="#000"',
          "comparison_scale": 'stroke="#000"', "orientation": 'stroke="#000"'}
BLOCK_STYLES = {"block": 'stroke="#000" stroke-linecap="square"', "block_text": 'fill="#000" font-weight="bold"', "block_var": 'fill="#000"',
                "mods": 'stroke="#000" stroke-linecap="square"', "mods_var": 'fill="#000"'}


def labels_for(language):
    """The printed legends of the title block in a language."""
    table = json.loads(LABELS.read_text(encoding="utf-8"))
    if language not in table:
        raise SheetError(f"no title block legends for language {language!r}")
    return table[language]


def _group(name, style, items):
    return [f'<g id="{name}" {style}>', *items, "</g>"]


def _block_markup(canvas, names, x, y):
    out = [f'<g transform="translate({x:g} {y:g})">']
    for name in names:
        out += _group(name, BLOCK_STYLES[name], canvas.groups.get(name, []))
    return out + ["</g>"]


def _header(fmt, g, title, bounds):
    return ['<?xml version="1.0" encoding="UTF-8"?>',
            f'<svg xmlns="{NAMESPACE}" width="{g.width:g}mm" height="{g.height:g}mm" viewBox="0 0 {g.width:g} {g.height:g}" '
            f'data-format="{fmt.name}" data-standard="IRAM 4504 / IRAM 4508" data-zone="{bounds["zone"]}" '
            f'data-title-block="{bounds["block"]}" data-modifications="{bounds["mods"]}">',
            f"<title>{title}</title>", f'<rect id="paper" x="0" y="0" width="{g.width:g}" height="{g.height:g}" fill="#fff"/>']


def _bounds(spec, g):
    u1, v1 = g.zone[2], g.zone[3]
    rx, ry = u1 - spec.block["width"], v1 - spec.block["height"]
    mods = ry - spec.block["modifications_height"]
    return {"block": (rx, ry), "mods": (rx, mods), "zone": g.zone, "right": u1}


def build_sheet(spec, format_name, language="es", modifications=False):
    """The sheet as ``{"svg", "geometry"}``. The title block keeps its fields as ``{placeholders}`` for ``fill_fields``."""
    fmt = spec.format(format_name)
    g, labels, canvas = frame.geometry(spec, fmt), labels_for(language), Canvas(spec.cap_height_ratio)
    frame.draw_border(canvas, spec, g)
    frame.draw_coordinates(canvas, spec, g)
    frame.draw_comparison_scale(canvas, spec, g)
    frame.draw_orientation_arrow(canvas, spec, g)
    block.draw_title_block(canvas, spec, labels)
    block.draw_modifications(canvas, spec)
    b = _bounds(spec, g)
    text = {"zone": " ".join(f"{v:g}" for v in g.zone), "block": f"{b['block'][0]:g} {b['block'][1]:g} {b['right']:g} {g.zone[3]:g}",
            "mods": f"{b['mods'][0]:g} {b['mods'][1]:g} {b['right']:g} {b['block'][1]:g}"}
    title = labels["sheet_title"].format(format=fmt.name, width=f"{g.width:g}", height=f"{g.height:g}")
    svg = _header(fmt, g, title, text)
    for name, style in STYLES.items():
        svg += _group(name, style, canvas.groups.get(name, []))
    svg += _block_markup(canvas, ("block", "block_text", "block_var"), *b["block"])
    if modifications:
        svg += _block_markup(canvas, ("mods", "mods_var"), *b["mods"])
    svg += ['<g id="drawing"></g>', "</svg>"]
    return {"svg": "\n".join(svg), "geometry": {"size": (g.width, g.height), **b}}
