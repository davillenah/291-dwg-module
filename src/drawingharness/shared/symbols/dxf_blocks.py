"""The master DXF block of a symbol written into a drawing's DXF as it is (CHG-040, ADR 0008).

    master_path(record)                                    -> the master DXF of a library symbol, or None
    add_master_block(doc, name, text, block, roles, segs)  -> block `name` of `doc` drawn from block `block` of `text`

The drawing writes R12, so each entity of the master becomes its R12 twin on the layer of its role: LINE, CIRCLE and
TEXT as they are, LWPOLYLINE as POLYLINE, ARC as a polyline of `segs` segments per circle, SOLID as SOLID and a solid
HATCH as SOLID triangles. ATTDEF label slots are left out: the drawing writes the filled labels beside the insert.
The block origin is the master's base point, the upper port of the symbol. An entity it cannot write is an error.
"""
import math
from functools import lru_cache

from drawingharness.core.errors import SymbolError
from drawingharness.shared.symbols.dxf_source import (_hatch_boundaries, _text_position, _vertices, ANCHORS,
                                                       block_entities, decode_text)
from drawingharness.shared.trays.outline import _clean, triangulate


def master_path(record):
    """The master DXF next to the drawing of a library symbol, or None when there is none holding a block named like
    the file (plan symbols keep their SVG as the drawing)."""
    path = record.svg.with_suffix(".dxf")
    return path if path.is_file() and _base(path.read_text(encoding="cp1252"), path.stem) is not None else None


@lru_cache(maxsize=None)
def _base(text, block):
    """The base point of a block of a DXF text, or None when the text has no such block."""
    lines = [s.strip() for s in text.splitlines()]
    for i in range(0, len(lines) - 3, 2):
        if lines[i] == "0" and lines[i + 1] == "BLOCK":
            codes, k = {}, i + 2
            while k + 1 < len(lines) and lines[k] != "0":
                codes.setdefault(lines[k], lines[k + 1])
                k += 2
            if codes.get("2") == block:
                return float(codes.get("10", 0)), float(codes.get("20", 0))
    return None


def _arc(e, segments):
    cx, cy, r = e.number("10"), e.number("20"), e.number("40")
    a0, sweep = e.number("50"), (e.number("51") - e.number("50")) % 360 or 360
    n = max(2, math.ceil(segments * sweep / 360))
    return [(cx + r * math.cos(math.radians(a0 + sweep * k / n)), cy + r * math.sin(math.radians(a0 + sweep * k / n)))
            for k in range(n + 1)]


def _hatch(doc, role, e, name, block):
    for ring in _hatch_boundaries(e, block):
        points = _clean([tuple(p) for p in ring])
        for tri in triangulate(points):
            doc.solid(role, [points[k] for k in tri], name)


def _write(doc, e, name, block, roles, segments):
    geometry, text = roles["geometry"], roles["text"]
    kind = e.kind
    if kind == "LINE":
        doc.line(geometry, (e.number("10"), e.number("20")), (e.number("11"), e.number("21")), name)
    elif kind == "LWPOLYLINE":
        doc.polyline(geometry, _vertices(e.codes), bool(int(e.get("70", "0")) & 1), name)
    elif kind == "CIRCLE":
        doc.circle(geometry, (e.number("10"), e.number("20")), e.number("40"), name)
    elif kind == "ARC":
        doc.polyline(geometry, _arc(e, segments), False, name)
    elif kind == "SOLID":
        doc.solid(geometry, [(e.number(f"1{i}"), e.number(f"2{i}")) for i in range(4)], name)
    elif kind == "HATCH":
        _hatch(doc, geometry, e, name, block)
    elif kind == "TEXT":
        doc.text(text, _text_position(e), e.number("40"), decode_text(e.get("1", "")), e.number("50"), name,
                 anchor=ANCHORS.get(int(e.get("72", "0")), "start"))
    elif kind != "ATTDEF":
        raise SymbolError(f"{block}.dxf: {kind} cannot be written into a drawing")


def _moved(code, value, bx, by):
    """A coordinate pair of an entity moved so the base point is the origin."""
    if code in ("10", "11", "12", "13"):
        return code, str(float(value) - bx)
    if code in ("20", "21", "22", "23"):
        return code, str(float(value) - by)
    return code, value


def _is_label(e, label):
    """The fixed text naming the kind of device, which the drawing writes beside the insert instead (CHG-059)."""
    return (label is not None and e.kind == "TEXT" and decode_text(e.get("1", "")).strip() == label["content"]
            and abs(_text_position(e)[0] - label["x"]) < 0.05)


def add_master_block(doc, name, text, block, roles, segments, type_label=None):
    """Define block `name` in `doc` from block `block` of the master DXF `text`, its base point at the origin. The text
    `type_label` (``{content, x}``) is left out of the block: the drawing writes it only beside an insert with no tag."""
    bx, by = _base(text, block)
    doc.define_block(name)
    for e in block_entities(text, block):
        if bx or by:
            e.codes = [_moved(c, v, bx, by) for c, v in e.codes]
        if not _is_label(e, type_label):
            _write(doc, e, name, block, roles, segments)
