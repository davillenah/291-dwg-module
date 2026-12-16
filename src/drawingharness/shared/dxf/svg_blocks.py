"""Symbols drawn in SVG (millimetres, y down) become DXF blocks (y up): lines, circles, rectangles, paths and texts.

Only what the symbol library uses is supported: absolute path commands M, L, C, Q and Z, and ``translate`` and
``rotate`` transforms. Anything else is an error, never a silent omission.
"""
import math
import re
from xml.etree import ElementTree

from drawingharness.core.errors import DxfError

SVG = "{http://www.w3.org/2000/svg}"
TOKENS = re.compile(r"[MLCQAZ]|-?\d*\.?\d+(?:e-?\d+)?")
TRANSFORM = re.compile(r"(translate|rotate)\(([^)]*)\)")
IDENTITY = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)


def _multiply(m, n):
    """Matrix of ``m`` applied after ``n`` (SVG affine matrices a b c d e f)."""
    a, b, c, d, e, f = m
    p, q, r, s, t, u = n
    return (a * p + c * q, b * p + d * q, a * r + c * s, b * r + d * s, a * t + c * u + e, b * t + d * u + f)


def transform_matrix(text):
    """The matrix of an SVG ``transform`` attribute made of translate and rotate."""
    rest, matrix = TRANSFORM.sub("", text or "").strip(), IDENTITY
    if rest:
        raise DxfError(f"unsupported SVG transform: {text}")
    for kind, args in TRANSFORM.findall(text or ""):
        v = [float(x) for x in args.replace(",", " ").split()]
        if kind == "translate":
            step = (1.0, 0.0, 0.0, 1.0, v[0], v[1] if len(v) > 1 else 0.0)
        else:
            c, s = math.cos(math.radians(v[0])), math.sin(math.radians(v[0]))
            step = (c, s, -s, c, 0.0, 0.0)
            if len(v) == 3:  # rotate(angle cx cy): about that point
                step = _multiply(_multiply((1.0, 0.0, 0.0, 1.0, v[1], v[2]), step), (1.0, 0.0, 0.0, 1.0, -v[1], -v[2]))
        matrix = _multiply(matrix, step)
    return matrix


def _apply(m, point):
    return (m[0] * point[0] + m[2] * point[1] + m[4], m[1] * point[0] + m[3] * point[1] + m[5])


def _bezier(points, segments):
    """Points of a quadratic or cubic Bézier, excluding the first control point."""
    n = len(points) - 1
    out = []
    for step in range(1, segments + 1):
        u = step / segments
        weights = [math.comb(n, k) * (1 - u) ** (n - k) * u ** k for k in range(n + 1)]
        out.append((sum(w * p[0] for w, p in zip(weights, points)), sum(w * p[1] for w, p in zip(weights, points))))
    return out


def _circular_arc(here, radius, large, sweep, end, segments):
    """Points of a circular SVG arc from ``here`` to ``end``, excluding the first point."""
    (x0, y0), (x1, y1) = here, end
    half = math.dist(here, end) / 2
    if half == 0:
        return []
    r = max(radius, half)
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    offset = math.sqrt(max(r * r - half * half, 0.0))
    ux, uy = (y0 - y1) / (2 * half), (x1 - x0) / (2 * half)  # unit normal of the chord
    side = 1 if large != sweep else -1
    cx, cy = mx + side * offset * ux, my + side * offset * uy
    a0, a1 = math.atan2(y0 - cy, x0 - cx), math.atan2(y1 - cy, x1 - cx)
    turn = a1 - a0
    if sweep and turn < 0:
        turn += 2 * math.pi
    if not sweep and turn > 0:
        turn -= 2 * math.pi
    return [(cx + r * math.cos(a0 + turn * k / segments), cy + r * math.sin(a0 + turn * k / segments))
            for k in range(1, segments + 1)]


def flatten_path(d, segments):
    """Polylines of a path as ``[(points, closed)]``."""
    tokens, i, shapes, current, start, here = TOKENS.findall(d), 0, [], [], None, (0.0, 0.0)
    while i < len(tokens):
        cmd = tokens[i]
        i += 1
        if cmd == "A":  # circular arcs only: rx ry rotation large-arc sweep x y
            rx, _, _, large, sweep, x, y = (float(t) for t in tokens[i:i + 7])
            i += 7
            current += _circular_arc(here, rx, int(large), int(sweep), (x, y), segments)
            here = (x, y)
            continue
        count = {"M": 1, "L": 1, "C": 3, "Q": 2, "Z": 0}[cmd]
        pts = [(float(tokens[i + 2 * k]), float(tokens[i + 2 * k + 1])) for k in range(count)]
        i += 2 * count
        if cmd == "M":
            if len(current) > 1:
                shapes.append((current, False))
            current, start, here = [pts[0]], pts[0], pts[0]
        elif cmd == "Z":
            shapes.append((current, True))
            current, here = [], start
        else:
            current += [pts[0]] if cmd == "L" else _bezier([here, *pts], segments)
            here = pts[-1]
    if len(current) > 1:
        shapes.append((current, False))
    return shapes


def _number(element, name):
    return float(element.get(name, 0))


def _flip(m, point):
    x, y = _apply(m, point)
    return (x, -y)


def _draw_shapes(doc, element, m, name, role, segments):
    tag = element.tag.removeprefix(SVG)
    if element.get("id") == "paper":
        return
    if tag == "line":
        doc.line(role, _flip(m, (_number(element, "x1"), _number(element, "y1"))), _flip(m, (_number(element, "x2"), _number(element, "y2"))), block=name)
    elif tag == "circle":
        doc.circle(role, _flip(m, (_number(element, "cx"), _number(element, "cy"))), _number(element, "r"), block=name)
    elif tag == "rect":
        x, y, w, h = (_number(element, k) for k in ("x", "y", "width", "height"))
        doc.polyline(role, [_flip(m, p) for p in ((x, y), (x + w, y), (x + w, y + h), (x, y + h))], closed=True, block=name)
    elif tag in ("polygon", "polyline"):
        pairs = [float(v) for v in element.get("points", "").replace(",", " ").split()]
        points = [_flip(m, (pairs[i], pairs[i + 1])) for i in range(0, len(pairs), 2)]
        doc.polyline(role, points, closed=tag == "polygon", block=name)
    elif tag == "path":
        for points, closed in flatten_path(element.get("d", ""), segments):
            doc.polyline(role, [_flip(m, p) for p in points], closed=closed, block=name)


def _draw_text(doc, element, m, name, role, ratio):
    content = "".join(element.itertext()).strip()
    if not content:
        return
    height = _number(element, "font-size") * ratio
    angle = -math.degrees(math.atan2(m[1], m[0]))  # y is flipped: a turn on the screen is the opposite turn in the drawing
    doc.text(role, _flip(m, (_number(element, "x"), _number(element, "y"))), height, content, rotation=angle, block=name,
             anchor=element.get("text-anchor", "start"))


def _walk(doc, element, m, name, roles, segments, ratio):
    m = _multiply(m, transform_matrix(element.get("transform")))
    tag = element.tag.removeprefix(SVG)
    if tag == "text":
        _draw_text(doc, element, m, name, roles["text"], ratio)
    elif tag in ("g", "svg"):
        for child in element:
            _walk(doc, child, m, name, roles, segments, ratio)
    else:
        _draw_shapes(doc, element, m, name, roles["geometry"], segments)


def add_symbol_block(doc, name, markup, roles, curve_segments, cap_height_ratio):
    """Define block ``name`` from symbol markup (``SymbolLibrary.markup`` with empty slots).

    ``roles`` names the layer roles: ``{"geometry": ..., "text": ...}``. The block origin is the upper port.
    """
    doc.define_block(name)
    root = ElementTree.fromstring(f'<g xmlns="{SVG[1:-1]}">{markup}</g>')
    _walk(doc, root, IDENTITY, name, roles, curve_segments, cap_height_ratio)
