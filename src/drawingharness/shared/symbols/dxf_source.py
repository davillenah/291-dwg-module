"""The DXF block is the master drawing of every electrical symbol; its SVG is generated from it.

Whoever changes a symbol edits the DXF and runs ``python harness.py symbols sync``: the drawing, fixed texts and
label slots of the SVG are written again from the block, and the catalogue keeps only what a DXF block cannot hold
(ports, titles, equivalences). Editing the SVG by hand is pointless: the next sync overwrites it, and a test fails
while any SVG differs from what its DXF produces.

Only what the library uses is read: LINE, LWPOLYLINE, CIRCLE, ARC, TEXT, ATTDEF, SOLID and solid HATCH with straight
polyline boundaries. Any other entity is an error that names it, so that no part of a drawing is dropped in silence.
DXF axes have y up; SVG axes have y down, so every y changes sign.
"""
import math
import re
from dataclasses import dataclass, field
from xml.sax.saxutils import escape, quoteattr

from drawingharness.core.errors import SymbolError

DXF_ENCODING = "cp1252"  # AutoCAD R2000 files carry the code page of the drawing, not UTF-8
ACI = {1: "#ff0000", 2: "#ffff00", 3: "#00ff00", 4: "#00ffff", 5: "#0000ff", 6: "#ff00ff", 7: "#000000",
       8: "#808080", 9: "#c0c0c0"}
DEFAULT_COLOUR = "#000000"
DEFAULT_WIDTH = 0.25
PORT_RADIUS = 0.6
ANCHORS = {0: "start", 1: "middle", 2: "end", 4: "middle"}
BOLD_STYLES = ("ARIAL_BLACK",)
SPECIAL = {"%%c": "\u2300", "%%d": "\u00b0", "%%p": "\u00b1"}
DRAWN = {"LINE", "LWPOLYLINE", "CIRCLE", "ARC", "TEXT", "ATTDEF", "SOLID", "HATCH"}
DIGITS = 4


@dataclass
class Entity:
    kind: str
    codes: list = field(default_factory=list)  # (group code, value) pairs in file order

    def get(self, code, default=None):
        return next((v for c, v in self.codes if c == code), default)

    def number(self, code, default=0.0):
        value = self.get(code)
        return default if value is None else float(value)


def read_dxf(path):
    return path.read_text(encoding=DXF_ENCODING)


def _pairs(text):
    lines = text.splitlines()
    return [(lines[i].strip(), lines[i + 1].strip()) for i in range(0, len(lines) - 1, 2)]


def block_entities(text, name):
    """The entities of the block called ``name``, in file order."""
    found, current, inside = [], None, False
    for code, value in _pairs(text):
        if code == "0":
            if inside and current is not None and current.kind != "BLOCK":
                found.append(current)
            if value == "ENDBLK" and inside:
                return found
            current = Entity(value)
            continue
        if current is None:
            continue
        if current.kind == "BLOCK" and code == "2":
            inside = value == name
        current.codes.append((code, value))
    raise SymbolError(f"{name}.dxf has no block named {name}")


def _n(value):
    text = f"{round(value, DIGITS):.{DIGITS}f}".rstrip("0").rstrip(".")
    return "0" if text in ("-0", "") else text


def _colour(entity):
    true = entity.get("420")
    if true is not None:
        return f"#{int(true):06x}"
    return ACI.get(int(entity.get("62", "7")), DEFAULT_COLOUR)


def _width(entity):
    weight = int(entity.get("370", "-1"))
    return weight / 100 if weight > 0 else DEFAULT_WIDTH


def _dashes(entity):
    """Dash pattern of the library line types: SVG_3_1 is a 3 mm dash and a 1 mm gap; p is the decimal point."""
    name = entity.get("6", "")
    return " ".join(p.replace("p", ".") for p in name[4:].split("_")) if name.startswith("SVG_") else None


def _stroke(entity):
    dash = _dashes(entity)
    extra = f' stroke-dasharray="{dash}"' if dash else ""
    return f'stroke="{_colour(entity)}" stroke-width="{_n(_width(entity))}"{extra}'


def _vertices(codes):
    xs = [float(v) for c, v in codes if c == "10"]
    ys = [float(v) for c, v in codes if c == "20"]
    return list(zip(xs, ys))


def _points(vertices):
    return " ".join(f"{_n(x)},{_n(-y)}" for x, y in vertices)


def _hatch_boundaries(entity, name):
    if entity.get("2") != "SOLID":
        raise SymbolError(f"{name}.dxf: only solid hatches are supported")
    codes, boundaries, i = entity.codes, [], 0
    while i < len(codes):
        if codes[i][0] == "92":
            if int(codes[i][1]) & 2 == 0:
                raise SymbolError(f"{name}.dxf: a hatch boundary is not a polyline")
            start = next(j for j in range(i, len(codes)) if codes[j][0] == "93")
            count = int(codes[start][1])
            path = [(c, v) for c, v in codes[start + 1:] if c in ("10", "20")][:2 * count]
            boundaries.append(_vertices(path))
            i = start
        i += 1
    if not boundaries:
        raise SymbolError(f"{name}.dxf: a hatch has no boundary")
    return boundaries


def decode_text(value):
    value = re.sub(r"\\U\+([0-9A-Fa-f]{4})", lambda m: chr(int(m.group(1), 16)), value)
    for code, char in SPECIAL.items():
        value = value.replace(code, char).replace(code.upper(), char)
    return value


def _text_position(entity):
    aligned = int(entity.get("72", "0")) != 0 or int(entity.get("73", "0")) != 0
    if aligned and entity.get("11") is not None:
        return entity.number("11"), entity.number("21")
    return entity.number("10"), entity.number("20")


def _text(entity, content, extra=""):
    x, y = _text_position(entity)
    anchor = ANCHORS.get(int(entity.get("72", "0")), "start")
    weight = ' font-weight="bold"' if entity.get("7", "") in BOLD_STYLES else ""
    angle = entity.number("50")
    turn = f' transform="rotate({_n(-angle)} {_n(x)} {_n(-y)})"' if angle else ""
    return (f'<text{extra} x="{_n(x)}" y="{_n(-y)}" font-size="{_n(entity.number("40"))}" text-anchor="{anchor}"'
            f'{weight} fill="{_colour(entity)}"{turn}>{escape(content)}</text>')


def _drawing(entity, name):
    kind = entity.kind
    if kind == "LINE":
        return (f'<line x1="{_n(entity.number("10"))}" y1="{_n(-entity.number("20"))}" '
                f'x2="{_n(entity.number("11"))}" y2="{_n(-entity.number("21"))}" {_stroke(entity)} />')
    if kind == "LWPOLYLINE":
        if any(c == "42" and float(v) for c, v in entity.codes):
            raise SymbolError(f"{name}.dxf: polylines with arcs (bulges) are not supported")
        tag = "polygon" if int(entity.get("70", "0")) & 1 else "polyline"
        return f'<{tag} points="{_points(_vertices(entity.codes))}" fill="none" {_stroke(entity)} />'
    if kind == "CIRCLE":
        return (f'<circle cx="{_n(entity.number("10"))}" cy="{_n(-entity.number("20"))}" r="{_n(entity.number("40"))}" '
                f'fill="none" {_stroke(entity)} />')
    if kind == "ARC":
        (x0, y0), (x1, y1) = _arc_ends(entity)
        sweep = (entity.number("51") - entity.number("50")) % 360
        large = 1 if sweep > 180 else 0
        r = _n(entity.number("40"))
        # DXF arcs run anticlockwise with y up; with y down in SVG that is the negative sweep direction (flag 0)
        return (f'<path d="M{_n(x0)} {_n(-y0)} A{r} {r} 0 {large} 0 {_n(x1)} {_n(-y1)}" fill="none" '
                f'{_stroke(entity)} />')
    if kind == "SOLID":
        corners = [(entity.number(f"1{i}"), entity.number(f"2{i}")) for i in range(4)]
        ordered = [corners[0], corners[1], corners[3], corners[2]]
        return f'<polygon points="{_points(ordered)}" fill="{_colour(entity)}" stroke="none" />'
    if kind == "HATCH":
        path = " ".join("M" + " L".join(f"{_n(x)} {_n(-y)}" for x, y in b) + " Z"
                        for b in _hatch_boundaries(entity, name))
        return f'<path d="{path}" fill="{_colour(entity)}" stroke="none" />'
    return _text(entity, decode_text(entity.get("1", "")))


def _arc_ends(entity):
    cx, cy, r = entity.number("10"), entity.number("20"), entity.number("40")
    return tuple((cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a)))
                 for a in (entity.number("50"), entity.number("51")))


def _round_points(entity):
    """Points that bound a circle or an arc: its ends and the quadrant points it passes through."""
    cx, cy, r = entity.number("10"), entity.number("20"), entity.number("40")
    if entity.kind == "CIRCLE":
        return [(cx - r, cy), (cx + r, cy), (cx, cy - r), (cx, cy + r)]
    start, sweep = entity.number("50"), (entity.number("51") - entity.number("50")) % 360
    quadrants = [(cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a)))
                 for a in (0, 90, 180, 270) if (a - start) % 360 <= sweep]
    return list(_arc_ends(entity)) + quadrants


def _examples(record):
    return {s["key"]: s.get("example", "") for s in record.get("label_slots", ())}


def _slot(entity, examples):
    key = entity.get("2", "").lower()
    extra = f' id="slot_{key}" data-key="{key}" data-example={quoteattr(examples.get(key) or entity.get("1", ""))}'
    return _text(entity, "{" + key + "}", extra)


def _extent(entities, ports):
    xs, ys = [p["x"] for p in ports], [p["y"] for p in ports]
    for e in entities:
        if e.kind == "HATCH":
            points = [p for b in _hatch_boundaries(e, "") for p in b]
        elif e.kind == "SOLID":
            points = [(e.number(f"1{i}"), e.number(f"2{i}")) for i in range(4)]
        elif e.kind in ("CIRCLE", "ARC"):
            points = _round_points(e)
        elif e.kind in ("TEXT", "ATTDEF"):
            points = [_text_position(e)]
        else:
            points = _vertices(e.codes)
        xs += [x for x, _ in points]
        ys += [-y for _, y in points]
    return min(xs), min(ys), max(xs), max(ys)


def view_box(entities, record):
    """The view box of the catalogue, grown when the DXF drawing goes beyond it."""
    box = record.get("viewBox") or {"x": 0.0, "y": 0.0, "w": 0.0, "h": 0.0}
    left, top, right, bottom = _extent(entities, record["ports"])
    x0, y0 = min(box["x"], left), min(box["y"], top)
    x1, y1 = max(box["x"] + box["w"], right), max(box["y"] + box["h"], bottom)
    return {"x": round(x0, 3), "y": round(y0, 3), "w": round(x1 - x0, 3), "h": round(y1 - y0, 3)}


def symbol_from_dxf(dxf_text, name, record):
    """The SVG text of a symbol and its updated catalogue record, both written from its DXF block.

    The record keeps what a block cannot hold (ports, titles, equivalences); its view box, size, fixed texts and
    label slots come from the block.
    """
    entities = block_entities(dxf_text, name)
    unknown = sorted({e.kind for e in entities} - DRAWN)
    if unknown:
        raise SymbolError(f"{name}.dxf: entities {unknown} are not supported in a symbol block")
    box, examples = view_box(entities, record), _examples(record)
    title = record["title"].get("es") or record["title"]["en"]
    attdefs = [e for e in entities if e.kind == "ATTDEF"]
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<!-- Generated from {name}.dxf by "harness.py symbols sync": edit the DXF, never this file. -->',
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{_n(box["x"])} {_n(box["y"])} {_n(box["w"])} '
        f'{_n(box["h"])}" width="{_n(box["w"])}mm" height="{_n(box["h"])}mm" role="img" '
        f'aria-label={quoteattr(title)}>',
        f"  <title>{escape(title)}</title>",
        f'  <g id="{record["id"]}" fill="none" stroke-linecap="butt" stroke-linejoin="round" '
        'font-family="Arial, sans-serif">',
        *(f"    {_drawing(e, name)}" for e in entities if e.kind != "ATTDEF"),
        "  </g>",
        '  <g id="ports" display="none" fill="#ff00ff" stroke="none">',
        *(f'    <circle id="port_{p["id"]}" cx="{_n(p["x"])}" cy="{_n(p["y"])}" r="{PORT_RADIUS}" '
          f'data-dir="{p["dir"]}" />' for p in record["ports"]),
        "  </g>",
        '  <g id="label_slots" font-family="Arial, sans-serif">',
        *(f"    {_slot(e, examples)}" for e in attdefs),
        "  </g>",
        "</svg>",
        "",
    ]
    updated = dict(record)
    updated["viewBox"] = box
    updated["size"] = {"w": box["w"], "h": box["h"]}
    updated["fixed_texts"] = [decode_text(e.get("1", "")) for e in entities if e.kind == "TEXT"]
    updated["label_slots"] = [_slot_record(e, examples) for e in attdefs]
    return "\n".join(lines), updated


def _slot_record(entity, examples):
    key = entity.get("2", "").lower()
    x, y = _text_position(entity)
    record = {"key": key, "placeholder": "{" + key + "}", "example": examples.get(key) or entity.get("1", ""),
              "x": round(x, 4), "y": round(-y, 4), "anchor": ANCHORS.get(int(entity.get("72", "0")), "start"),
              "size": round(entity.number("40"), 4)}
    angle = entity.number("50")
    return dict(record, rotation=round(angle, 4)) if angle else record  # a slot turned in the master keeps its turn (CHG-070)
