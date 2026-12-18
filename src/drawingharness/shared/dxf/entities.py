"""DXF R12 entities as lists of (group code, value) pairs. Pure functions: they know no file and no layer catalogue."""


def line(layer, start, end):
    return [(0, "LINE"), (8, layer), (10, start[0]), (20, start[1]), (30, 0.0), (11, end[0]), (21, end[1]), (31, 0.0)]


def circle(layer, center, radius):
    return [(0, "CIRCLE"), (8, layer), (10, center[0]), (20, center[1]), (30, 0.0), (40, radius)]


def polyline(layer, points, closed):
    """A 2D polyline: header, one VERTEX per point and SEQEND."""
    pairs = [(0, "POLYLINE"), (8, layer), (66, 1), (70, 1 if closed else 0)]
    for x, y in points:
        pairs += [(0, "VERTEX"), (8, layer), (10, x), (20, y), (30, 0.0)]
    return pairs + [(0, "SEQEND"), (8, layer)]


def solid(layer, corners):
    """A filled 2D solid of three or four corners, in the order DXF draws them (the third and fourth crossed)."""
    points = list(corners) + [corners[-1]] * (4 - len(corners))
    pairs = [(0, "SOLID"), (8, layer)]
    for i, (x, y) in enumerate(points):
        pairs += [(10 + i, x), (20 + i, y), (30 + i, 0.0)]
    return pairs


def face(layer, corners):
    """A 3D face of three or four corners (x, y, z); a triangle repeats its last corner, as R12 requires."""
    points = list(corners) + [corners[-1]] * (4 - len(corners))
    pairs = [(0, "3DFACE"), (8, layer)]
    for i, (x, y, z) in enumerate(points):
        pairs += [(10 + i, x), (20 + i, y), (30 + i, z)]
    return pairs


HALIGN = {"start": 0, "middle": 1, "end": 2}


def text(layer, at, height, content, rotation=0.0, style="STANDARD", anchor="start"):
    """Text with its baseline at ``at``; ``anchor`` is the horizontal alignment (start, middle or end)."""
    pairs = [(0, "TEXT"), (8, layer), (10, at[0]), (20, at[1]), (30, 0.0), (40, height), (1, content)]
    if rotation:
        pairs.append((50, rotation))
    pairs.append((7, style))
    if anchor != "start":
        pairs += [(72, HALIGN[anchor]), (11, at[0]), (21, at[1]), (31, 0.0)]
    return pairs


def insert(layer, block, at, scale=1.0, rotation=0.0):
    pairs = [(0, "INSERT"), (8, layer), (2, block), (10, at[0]), (20, at[1]), (30, 0.0)]
    if scale != 1.0:
        pairs += [(41, scale), (42, scale), (43, scale)]
    if rotation:
        pairs.append((50, rotation))
    return pairs
