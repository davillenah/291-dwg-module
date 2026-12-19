"""A check view of a DXF file as a CAD program shows it: geometry, texts and fills, on a light or a dark background (CHG-062).

    preview_svg(text, background)  -> SVG markup of the model space; background "light" or "dark"

Colour 7 follows the background (black on light, white on dark), as in a CAD program, so a white fill or a text of
colour 7 is seen where it would be seen. Texts (TEXT, MTEXT, ATTRIB) are drawn with their height, angle and alignment;
blocks are followed through their inserts. Layers turned off or frozen are left out. On the standard library: this is a
check view, not a plot.
"""
import math
import re
from html import escape

from drawingharness.shared.dxf.reader import _blocks, _first, _number, _sections

BACKGROUNDS = {"light": ("#ffffff", "#000000"), "dark": ("#1e1e1e", "#ffffff")}
BASIC = {1: "#ff0000", 2: "#ffff00", 3: "#00ff00", 4: "#00ffff", 5: "#0000ff", 6: "#ff00ff", 8: "#808080", 9: "#c0c0c0",
         250: "#333333", 251: "#505050", 252: "#696969", 253: "#828282", 254: "#bebebe", 255: "#ffffff"}
DEPTH = 6
ARC_STEPS = 48
CAP_HEIGHT = 0.72  # cap height over font size of a sans-serif font
IDENTITY = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)


def aci_rgb(index, background):
    """The screen colour of an AutoCAD colour index; 7 follows the background."""
    if index == 7:
        return BACKGROUNDS[background][1]
    if index in BASIC:
        return BASIC[index]
    if not 10 <= index <= 249:
        return BACKGROUNDS[background][1]
    hue, shade = (index - 10) // 10 * 15, index % 10
    value = (1.0, 1.0, 0.8, 0.8, 0.6, 0.6, 0.5, 0.5, 0.3, 0.3)[shade]
    saturation = 1.0 if shade % 2 == 0 else 0.5
    return _hsv(hue, saturation, value)


def _hsv(hue, s, v):
    c = v * s
    x = c * (1 - abs((hue / 60) % 2 - 1))
    r, g, b = [(c, x, 0), (x, c, 0), (0, c, x), (0, x, c), (x, 0, c), (c, 0, x)][int(hue // 60) % 6]
    m = v - c
    return "#" + "".join(f"{round((k + m) * 255):02x}" for k in (r, g, b))


def _compose(outer, inner):
    a, b, c, d, e, f = outer
    p, q, r, s, t, u = inner
    return (a * p + c * q, b * p + d * q, a * r + c * s, b * r + d * s, a * t + c * u + e, b * t + d * u + f)


def _apply(m, x, y):
    return m[0] * x + m[2] * y + m[4], m[1] * x + m[3] * y + m[5]


def _insert_matrix(fields, base):
    """Block frame to parent frame of an INSERT: move the base point to the origin, scale, turn, move to the point."""
    sx, sy, a = _number(fields, "41", 1.0), _number(fields, "42", 1.0), math.radians(_number(fields, "50"))
    c, s = math.cos(a), math.sin(a)
    x0, y0 = _number(fields, "10"), _number(fields, "20")
    turn = (c * sx, s * sx, -s * sy, c * sy, x0, y0)
    return _compose(turn, (1.0, 0.0, 0.0, 1.0, -base[0], -base[1]))


def decode(value):
    """The text a CAD program shows: unicode escapes, %% codes and the formatting codes of MTEXT resolved."""
    value = re.sub(r"\\U\+([0-9A-Fa-f]{4})", lambda m: chr(int(m.group(1), 16)), value)
    value = value.replace("%%c", "Ø").replace("%%C", "Ø").replace("%%d", "°").replace("%%D", "°").replace("%%p", "±").replace("%%P", "±")
    value = re.sub(r"\\[PpNn]", "\n", value)
    value = re.sub(r"\\[ACcFfHhQqTtWw][^;\\{}]*;", "", value)
    value = re.sub(r"\\[LlOoKk]", "", value)
    return value.replace("{", "").replace("}", "").replace("\\~", " ").replace("\\\\", "\\")


class _Scene:
    """Collects the primitives of the model space in world coordinates, with their screen colours."""

    def __init__(self, sections, background):
        self.background = background
        self.blocks = _blocks(sections.get("BLOCKS", []))
        self.layers = _layers(sections.get("TABLES", []))
        self.items = []  # (kind, points or data, colour)

    def colour(self, fields, inherited):
        own = int(_first(fields, "62", 256))
        layer = self.layers.get(_first(fields, "8", "0"), (7, True))
        index = inherited if own == 0 else (layer[0] if own == 256 else abs(own))
        return aci_rgb(index, self.background)

    def visible(self, fields):
        return self.layers.get(_first(fields, "8", "0"), (7, True))[1]

    def walk(self, entities, matrix, inherited=7, depth=0):
        """Every drawable entity of a list, R12 polylines gathered from their vertices."""
        pending = None
        for kind, fields in entities:
            if pending is not None:
                if kind == "VERTEX":
                    pending[1].append((_number(fields, "10"), _number(fields, "20")))
                    continue
                self.polyline(pending, matrix, inherited)
                pending = None
            if kind == "POLYLINE":
                pending = (fields, [])
            elif kind != "SEQEND" and self.visible(fields):
                self.entity(kind, fields, matrix, inherited, depth)
        if pending is not None:
            self.polyline(pending, matrix, inherited)

    def polyline(self, pending, matrix, inherited):
        fields, points = pending
        if self.visible(fields) and points:
            closed = bool(int(_first(fields, "70", "0")) & 1)
            self.items.append(("path", [_apply(matrix, *p) for p in points] + ([_apply(matrix, *points[0])] if closed else []),
                               self.colour(fields, inherited)))

    def entity(self, kind, fields, matrix, inherited, depth):
        colour = self.colour(fields, inherited)
        if kind == "INSERT" and depth < DEPTH:
            name = _first(fields, "2", "")
            if name in self.blocks:
                base, items = self.blocks[name]
                index = int(_first(fields, "62", 256))
                own = self.layers.get(_first(fields, "8", "0"), (7, True))[0] if index == 256 else index
                self.walk(items, _compose(matrix, _insert_matrix(fields, base)), own, depth + 1)
        elif kind in ("TEXT", "ATTRIB", "MTEXT"):
            self.text(kind, fields, matrix, colour)
        else:
            shape = _shape(kind, fields)
            if shape:
                self.items.append((shape[0], [_apply(matrix, *p) for p in shape[1]], colour))

    def text(self, kind, fields, matrix, colour):
        """A text placed as its alignment says; an invisible attribute is left out."""
        if kind == "ATTRIB" and int(_first(fields, "70", "0")) & 1:
            return
        content = "".join(v for c, v in fields if c in ("3", "1")) if kind == "MTEXT" else _first(fields, "1", "")
        aligned = kind != "MTEXT" and (int(_first(fields, "72", "0")) or int(_first(fields, "73", "0")))
        at = (_number(fields, "11"), _number(fields, "21")) if aligned else (_number(fields, "10"), _number(fields, "20"))
        x, y = _apply(matrix, *at)
        scale = math.hypot(matrix[2], matrix[3])
        angle = _number(fields, "50") + math.degrees(math.atan2(matrix[1], matrix[0]))
        if kind == "MTEXT":
            anchor = ("start", "middle", "end")[(int(_first(fields, "71", "1")) - 1) % 3]
        else:
            anchor = {1: "middle", 2: "end", 4: "middle"}.get(int(_first(fields, "72", "0")), "start")
        self.items.append(("text", (x, y, _number(fields, "40", 2.5) * scale, angle, decode(content), anchor), colour))


def _layers(tables):
    """{layer: (colour, shown)}: a negative colour is a layer turned off, flag 1 a frozen one."""
    found = {}
    for kind, fields in tables:
        if kind == "LAYER":
            colour = int(_first(fields, "62", "7"))
            found[_first(fields, "2", "")] = (abs(colour), colour >= 0 and not int(_first(fields, "70", "0")) & 1)
    return found


def _shape(kind, fields):
    """(svg kind, points in the entity frame) of a line, a polyline, a circle, an arc or a fill, else None."""
    if kind == "LINE":
        return "path", [(_number(fields, "10"), _number(fields, "20")), (_number(fields, "11"), _number(fields, "21"))]
    if kind == "LWPOLYLINE":
        points = list(zip([float(v) for c, v in fields if c == "10"], [float(v) for c, v in fields if c == "20"]))
        return "path", points + (points[:1] if int(_first(fields, "70", "0")) & 1 else [])
    if kind in ("CIRCLE", "ARC"):
        x, y, r = _number(fields, "10"), _number(fields, "20"), _number(fields, "40")
        a0, a1 = (_number(fields, "50"), _number(fields, "51")) if kind == "ARC" else (0.0, 360.0)
        sweep = (a1 - a0) % 360 or 360
        return "path", [(x + r * math.cos(math.radians(a0 + sweep * k / ARC_STEPS)), y + r * math.sin(math.radians(a0 + sweep * k / ARC_STEPS)))
                        for k in range(ARC_STEPS + 1)]
    if kind in ("SOLID", "TRACE"):
        p = [(_number(fields, f"1{k}"), _number(fields, f"2{k}")) for k in range(4)]
        return "fill", [p[0], p[1], p[3], p[2]]
    if kind == "HATCH":
        points = list(zip([float(v) for c, v in fields if c == "10"][1:], [float(v) for c, v in fields if c == "20"][1:]))
        return ("fill", points) if len(points) >= 3 else None
    return None


def _bounds(items):
    points = [p for kind, data, _ in items if kind != "text" for p in data] + [(d[0], d[1]) for kind, d, _ in items if kind == "text"]
    if not points:
        return 0.0, 0.0, 1.0, 1.0
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    return min(xs), min(ys), max(xs), max(ys)


def _svg_item(kind, data, colour, stroke):
    if kind == "text":
        x, y, height, angle, content, anchor = data
        lines = content.split("\n")
        spans = "".join(f'<tspan x="{x:.3f}" dy="{0 if i == 0 else height * 1.6:.3f}">{escape(line)}</tspan>' for i, line in enumerate(lines))
        return (f'<text x="{x:.3f}" y="{-y:.3f}" font-size="{height / CAP_HEIGHT:.3f}" font-family="Arial, sans-serif" fill="{colour}" '
                f'text-anchor="{anchor}" transform="rotate({-angle:.2f} {x:.3f} {-y:.3f})">{spans}</text>')
    points = " ".join(f"{x:.3f},{-y:.3f}" for x, y in data)
    if kind == "fill":
        return f'<polygon points="{points}" fill="{colour}" stroke="none"/>'
    return f'<polyline points="{points}" fill="none" stroke="{colour}" stroke-width="{stroke:.4f}"/>'


def preview_svg(text, background="light"):
    """The model space of a DXF as SVG on a light or a dark background."""
    if background not in BACKGROUNDS:
        raise ValueError(f"background: use one of {', '.join(BACKGROUNDS)}")
    sections = _sections(text)
    scene = _Scene(sections, background)
    scene.walk(sections.get("ENTITIES", []), IDENTITY)
    x0, y0, x1, y1 = _bounds(scene.items)
    margin = max(x1 - x0, y1 - y0) * 0.02 or 1.0
    width, height = x1 - x0 + 2 * margin, y1 - y0 + 2 * margin
    stroke = max(width, height) / 1500
    body = "\n".join(_svg_item(kind, data, colour, stroke) for kind, data, colour in scene.items)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x0 - margin:.3f} {-y1 - margin:.3f} {width:.3f} {height:.3f}">\n'
            f'<rect x="{x0 - margin:.3f}" y="{-y1 - margin:.3f}" width="{width:.3f}" height="{height:.3f}" fill="{BACKGROUNDS[background][0]}"/>\n'
            f"{body}\n</svg>\n")
