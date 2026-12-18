"""Reading the block references of an ASCII DXF on the standard library: where each block stands and its plan outline.

    references(text, scale)     -> [Reference]: every INSERT of the model space, its block's effective name (the name of
                                   the dynamic block behind an anonymous `*U` block), layer and plan outline in metres
    units_per_metre(text)       -> drawing units per metre from $INSUNITS, or None

The outline of a reference is the box of its block's geometry (lines, polylines, circles, arcs, solids and nested
blocks), turned, scaled and moved as the reference: four corners, so a turned block keeps its shape. Texts and hatches
do not count. Coordinates are divided by `scale` (drawing units per metre).
"""
import math
from dataclasses import dataclass

DEPTH = 4  # nested blocks followed this deep


@dataclass(frozen=True)
class Reference:
    name: str  # the effective name: the dynamic block's own name for an anonymous block
    block: str  # the name the INSERT gives
    layer: str
    at: tuple  # insertion point, metres
    angle_deg: float
    scale: tuple  # (x, y)
    outline: tuple  # four plan corners, metres; empty when the block has no geometry


def _pairs(text):
    lines = text.splitlines()
    for i in range(0, len(lines) - 1, 2):
        yield lines[i].strip(), lines[i + 1].strip()


def _sections(text):
    """{section name: [(type, [(code, value)])]} for TABLES, BLOCKS and ENTITIES."""
    found, section, current, expect = {}, None, None, False
    for code, value in _pairs(text):
        if code == "0" and value == "SECTION":
            expect = True
            continue
        if expect and code == "2":
            section, expect, current = value, False, None
            found[section] = []
            continue
        if section is None:
            continue
        if code == "0":
            if value == "ENDSEC":
                section, current = None, None
                continue
            current = (value, [])
            found[section].append(current)
        elif current is not None:
            current[1].append((code, value))
    return found


def _first(fields, code, default=None):
    return next((v for c, v in fields if c == code), default)


def _number(fields, code, default=0.0):
    value = _first(fields, code)
    return float(value) if value is not None else default


def _effective_names(tables):
    """{block name: effective name}: an anonymous block record tagged with the handle of its dynamic block."""
    by_handle, tag = {}, {}
    for kind, fields in tables:
        if kind != "BLOCK_RECORD":
            continue
        name, handle = _first(fields, "2", ""), _first(fields, "5", "")
        by_handle[handle] = name
        if ("1001", "AcDbBlockRepBTag") in fields:
            start = fields.index(("1001", "AcDbBlockRepBTag"))
            tag[name] = next((v for c, v in fields[start + 1:] if c == "1005"), None)
    return {name: by_handle.get(h, name) for name, h in tag.items() if h}


def _points(kind, fields):
    """The plan points that bound one entity of a block (its own frame)."""
    if kind in ("LINE", "SOLID", "3DFACE", "TRACE"):
        return [(_number(fields, f"1{k}"), _number(fields, f"2{k}")) for k in range(4) if _first(fields, f"1{k}") is not None]
    if kind in ("LWPOLYLINE", "VERTEX", "POINT"):
        xs = [float(v) for c, v in fields if c == "10"]
        ys = [float(v) for c, v in fields if c == "20"]
        return list(zip(xs, ys))
    if kind in ("CIRCLE", "ARC"):
        x, y, r = _number(fields, "10"), _number(fields, "20"), _number(fields, "40")
        return [(x - r, y - r), (x + r, y + r)]
    return []


def _blocks(section):
    """{name: (base point, [(type, fields)])}."""
    found, name, base, items = {}, None, (0.0, 0.0), None
    for kind, fields in section:
        if kind == "BLOCK":
            name, base, items = _first(fields, "2", ""), (_number(fields, "10"), _number(fields, "20")), []
        elif kind == "ENDBLK":
            if name is not None:
                found[name] = (base, items)
            name = None
        elif name is not None:
            items.append((kind, fields))
    return found


def _place(points, fields, base=(0.0, 0.0)):
    """Points of a block's frame placed as the INSERT `fields` places them."""
    sx, sy = _number(fields, "41", 1.0), _number(fields, "42", 1.0)
    a = math.radians(_number(fields, "50"))
    c, s = math.cos(a), math.sin(a)
    x0, y0 = _number(fields, "10"), _number(fields, "20")
    out = []
    for x, y in points:
        u, v = (x - base[0]) * sx, (y - base[1]) * sy
        out.append((x0 + u * c - v * s, y0 + u * s + v * c))
    return out


def _box(name, blocks, cache, depth=0):
    """(x0, y0, x1, y1) of a block's geometry in its own frame (base point at the origin), or None."""
    if name in cache:
        return cache[name]
    if name not in blocks or depth > DEPTH:
        return None
    base, items = blocks[name]
    points = []
    for kind, fields in items:
        if kind == "INSERT":
            inner = _box(_first(fields, "2", ""), blocks, cache, depth + 1)
            if inner:
                x0, y0, x1, y1 = inner
                points += _place([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], fields)
        else:
            points += _points(kind, fields)
    points = [(x - base[0], y - base[1]) for x, y in points]
    cache[name] = (min(p[0] for p in points), min(p[1] for p in points),
                   max(p[0] for p in points), max(p[1] for p in points)) if points else None
    return cache[name]


def references(text, scale):
    """Every block reference of the model space with its effective name, layer and plan outline (metres)."""
    sections = _sections(text)
    names = _effective_names(sections.get("TABLES", []))
    blocks, cache, found = _blocks(sections.get("BLOCKS", [])), {}, []
    for kind, fields in sections.get("ENTITIES", []):
        if kind != "INSERT":
            continue
        block = _first(fields, "2", "")
        box = _box(block, blocks, cache)
        outline = ()
        if box:
            x0, y0, x1, y1 = box
            outline = tuple((x / scale, y / scale) for x, y in _place([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], fields))
        found.append(Reference(names.get(block, block), block, _first(fields, "8", ""),
                               (_number(fields, "10") / scale, _number(fields, "20") / scale), _number(fields, "50"),
                               (_number(fields, "41", 1.0), _number(fields, "42", 1.0)), outline))
    return found


def units_per_metre(text):
    """Drawing units per metre from $INSUNITS (4 mm, 5 cm, 6 m), or None when the file does not say."""
    found = False
    for code, value in _pairs(text):
        if code == "9" and value == "$INSUNITS":
            found = True
        elif found and code == "70":
            return {4: 1000.0, 5: 100.0, 6: 1.0}.get(int(value))
        elif found:
            break
    return None
