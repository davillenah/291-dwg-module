"""Reading of the strokes of an ASCII DXF: lines, polylines (R12 and lightweight) and arcs, with their layer.

Blocks are not exploded: the inserts are counted so the report can say that part of the plan was not read.
"""
import math
import re

from drawingharness.core.errors import ParameterError
from drawingharness.modules.architecture_recognition.domain import Arc, Stroke
from drawingharness.modules.architecture_recognition.rooms import Text


def _pairs(text):
    lines = text.splitlines()
    for i in range(0, len(lines) - 1, 2):
        yield lines[i].strip(), lines[i + 1].strip()


def _entities(text):
    """Every entity of the ENTITIES section as (type, [(code, value), ...])."""
    inside, current = False, None
    for code, value in _pairs(text):
        if code == "2" and value == "ENTITIES":
            inside = True
            continue
        if not inside:
            continue
        if code == "0":
            if current:
                yield current
            if value == "ENDSEC":
                return
            current = (value, [])
        elif current:
            current[1].append((code, value))
    if current:
        yield current


def _first(fields, code, default=None):
    return next((v for c, v in fields if c == code), default)


def _points(fields):
    xs = [float(v) for c, v in fields if c == "10"]
    ys = [float(v) for c, v in fields if c == "20"]
    return list(zip(xs, ys))


def read(text, scale):
    """(strokes, arcs, inserts) of a DXF, with coordinates divided by ``scale`` (drawing units per metre)."""
    strokes, arcs, inserts, polyline = [], [], 0, None
    for kind, fields in _entities(text):
        layer = _first(fields, "8", "")
        if kind == "LINE":
            a = (float(_first(fields, "10")) / scale, float(_first(fields, "20")) / scale)
            b = (float(_first(fields, "11")) / scale, float(_first(fields, "21")) / scale)
            strokes.append(Stroke(a, b, 0.0, layer))
        elif kind == "LWPOLYLINE":
            points = [(x / scale, y / scale) for x, y in _points(fields)]
            closed = int(_first(fields, "70", "0")) & 1
            width = float(_first(fields, "43", "0")) / scale
            strokes += _chain(points, closed, width, layer)
        elif kind == "POLYLINE":
            polyline = {"layer": layer, "closed": int(_first(fields, "70", "0")) & 1, "width": float(_first(fields, "40", "0")) / scale, "points": []}
        elif kind == "VERTEX" and polyline is not None:
            polyline["points"].append((float(_first(fields, "10")) / scale, float(_first(fields, "20")) / scale))
        elif kind == "SEQEND" and polyline is not None:
            strokes += _chain(polyline["points"], polyline["closed"], polyline["width"], polyline["layer"])
            polyline = None
        elif kind == "ARC":
            centre = (float(_first(fields, "10")) / scale, float(_first(fields, "20")) / scale)
            arcs.append(Arc(centre, float(_first(fields, "40")) / scale, math.radians(float(_first(fields, "50"))),
                            math.radians(float(_first(fields, "51"))), layer))
        elif kind == "INSERT":
            inserts += 1
    return strokes, arcs, inserts


def texts(text, scale):
    """The TEXT and MTEXT of a DXF as rooms.Text, at their insertion point, coordinates divided by ``scale``."""
    found = []
    for kind, fields in _entities(text):
        if kind in ("TEXT", "MTEXT"):
            value = "".join(v for c, v in fields if c in ("3", "1"))
            value = re.sub(r"\\[A-Za-z][^;\\]*;|\\P|[{}]", " ", value).strip() if kind == "MTEXT" else value.strip()
            if value:
                found.append(Text((float(_first(fields, "10")) / scale, float(_first(fields, "20")) / scale), " ".join(value.split())))
    return found


def _chain(points, closed, width, layer):
    ring = points + ([points[0]] if closed and points else [])
    return [Stroke(a, b, width, layer) for a, b in zip(ring, ring[1:]) if a != b]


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


def load(path, declared):
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError as error:
        raise ParameterError(f"architecture-recognition.source: {path} cannot be read ({error.strerror})") from None
    scale = declared or units_per_metre(text)
    if not scale:
        raise ParameterError("architecture-recognition.source: the DXF does not say its units: declare units_per_metre")
    return read(text, scale) + (texts(text, scale),)
