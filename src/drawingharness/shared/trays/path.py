"""Operations on the axis of a tray: round its corners, move it sideways, walk along it. Pure geometry."""
import math

TOLERANCE = 1e-9


def dedupe(points):
    """The points without consecutive repeats."""
    return [p for i, p in enumerate(points) if i == 0 or math.dist(p, points[i - 1]) > TOLERANCE]


def fillet_path(points, radius, steps=8):
    """The path with every corner rounded by an arc of `radius` drawn as `steps` chords.

    A corner whose stretches are too short for the arc stays square.
    """
    points = dedupe(points)
    if len(points) < 3 or radius <= 0:
        return list(points)
    out = [points[0]]
    for i in range(1, len(points) - 1):
        out += _corner(points[i - 1], points[i], points[i + 1], radius, steps)
    return out + [points[-1]]


def _corner(a, b, c, radius, steps):
    d1, d2 = math.dist(a, b), math.dist(b, c)
    u1 = ((b[0] - a[0]) / d1, (b[1] - a[1]) / d1)
    u2 = ((c[0] - b[0]) / d2, (c[1] - b[1]) / d2)
    turn = math.atan2(u1[0] * u2[1] - u1[1] * u2[0], u1[0] * u2[0] + u1[1] * u2[1])
    reach = radius * math.tan(abs(turn) / 2)
    if abs(turn) < 1e-6 or reach > min(d1, d2) / 2 + TOLERANCE:  # straight on, or no room for the arc
        return [b]
    start = (b[0] - u1[0] * reach, b[1] - u1[1] * reach)
    side = 1.0 if turn > 0 else -1.0  # the centre of the arc is on the inside of the turn
    centre = (start[0] - u1[1] * radius * side, start[1] + u1[0] * radius * side)
    first = math.atan2(start[1] - centre[1], start[0] - centre[0])
    return [(centre[0] + radius * math.cos(first + turn * k / steps), centre[1] + radius * math.sin(first + turn * k / steps))
            for k in range(steps + 1)]


def offset_path(points, distance):
    """The path moved sideways by `distance`, to the left of the walking direction when positive.

    The corners are mitred, so the two edges of a bend meet.
    """
    points = dedupe(points)
    if len(points) < 2:
        return list(points)
    normals = []
    for a, b in zip(points, points[1:]):
        length = math.dist(a, b)
        normals.append((-(b[1] - a[1]) / length, (b[0] - a[0]) / length))
    out = [(points[0][0] + normals[0][0] * distance, points[0][1] + normals[0][1] * distance)]
    for i in range(1, len(points) - 1):
        (n1x, n1y), (n2x, n2y) = normals[i - 1], normals[i]
        k = max(1 + n1x * n2x + n1y * n2y, 1e-6)  # 1 + cosine of the turn: the corner moves along the bisector
        out.append((points[i][0] + (n1x + n2x) * distance / k, points[i][1] + (n1y + n2y) * distance / k))
    out.append((points[-1][0] + normals[-1][0] * distance, points[-1][1] + normals[-1][1] * distance))
    return out


def stations(points, step, first=0.0):
    """(point, unit direction) every `step` along the path, starting `first` from its start, never at either end."""
    points = dedupe(points)
    out = []
    walked, due = 0.0, first if first > 0 else step
    for a, b in zip(points, points[1:]):
        length = math.dist(a, b)
        u = ((b[0] - a[0]) / length, (b[1] - a[1]) / length)
        while due < walked + length - TOLERANCE:
            t = due - walked
            out.append(((a[0] + u[0] * t, a[1] + u[1] * t), u))
            due += step
        walked += length
    return out


def across(point, direction, d1, d2):
    """A line across the path at `point`, from `d1` to `d2` on the left of `direction`."""
    return ((point[0] - direction[1] * d1, point[1] + direction[0] * d1),
            (point[0] - direction[1] * d2, point[1] + direction[0] * d2))


def along(points, distance):
    """The edge of the path at `distance` to its left, as lines."""
    side = offset_path(points, distance)
    return list(zip(side, side[1:]))
