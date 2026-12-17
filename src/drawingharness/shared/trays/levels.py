"""Trays at different heights: where two runs cross, which one goes over, the lower one broken under the upper one,
the side view of a run that climbs and descends, and the plan symbol of a vertical riser.

A run is a list of 3D points (x, y, z). The crossing of two runs is found in plan; the height of each at the crossing
is read along its own stretch. The higher one is drawn whole; the lower one is broken under it, as plans show a
crossing. A crossing with less than `min_gap` between them is reported as a conflict instead of being drawn as solved.
"""
import math

from drawingharness.shared.trays.path import fillet_path, offset_path

TOLERANCE = 1e-9


def _intersection(a0, a1, b0, b1):
    """(t, u) along each segment where they cross, or None when they are parallel or do not meet."""
    dx, dy = a1[0] - a0[0], a1[1] - a0[1]
    ex, ey = b1[0] - b0[0], b1[1] - b0[1]
    det = dx * ey - dy * ex
    if abs(det) < 1e-12:
        return None
    t = ((b0[0] - a0[0]) * ey - (b0[1] - a0[1]) * ex) / det
    u = ((b0[0] - a0[0]) * dy - (b0[1] - a0[1]) * dx) / det
    return (t, u) if 0 <= t <= 1 and 0 <= u <= 1 else None


def _crossing(a, b, i, j, t, u, min_gap):
    za = a[i][2] + (a[i + 1][2] - a[i][2]) * t
    zb = b[j][2] + (b[j + 1][2] - b[j][2]) * u
    at = (a[i][0] + (a[i + 1][0] - a[i][0]) * t, a[i][1] + (a[i + 1][1] - a[i][1]) * t)
    gap = abs(za - zb)
    return {"at": at, "za": za, "zb": zb, "upper": "a" if za >= zb else "b", "gap": gap, "ok": gap >= min_gap,
            "seg_a": i, "seg_b": j}


def crossings(a, b, min_gap):
    """Every place where the plan of run `a` crosses the plan of run `b`.

    Each is a dict: `at` (x, y), `za` and `zb` (heights there), `upper` ("a" or "b"), `gap`, `ok` (False when the gap is
    under `min_gap`: a conflict the engineer has to solve), and `seg_a`, `seg_b` (the stretch of each run).
    """
    found = []
    for i in range(len(a) - 1):
        for j in range(len(b) - 1):
            hit = _intersection(a[i][:2], a[i + 1][:2], b[j][:2], b[j + 1][:2])
            if hit is not None:
                found.append(_crossing(a, b, i, j, *hit, min_gap))
    return found


def _footprint(points, width, clearance):
    """One rectangle per stretch: the width plus `clearance` on each side, and `clearance` past each end."""
    rects = []
    for p, q in zip(points, points[1:]):
        length = math.dist(p, q)
        if length < TOLERANCE:
            continue
        u = ((q[0] - p[0]) / length, (q[1] - p[1]) / length)
        n = (-u[1], u[0])
        h = width / 2 + clearance
        s = p[0] - u[0] * clearance, p[1] - u[1] * clearance
        e = q[0] + u[0] * clearance, q[1] + u[1] * clearance
        rects.append([(s[0] + n[0] * h, s[1] + n[1] * h), (e[0] + n[0] * h, e[1] + n[1] * h),
                      (e[0] - n[0] * h, e[1] - n[1] * h), (s[0] - n[0] * h, s[1] - n[1] * h)])
    return rects


def _inside(line, rect):
    """The part of a segment (a range of t from 0 to 1) inside a convex rectangle (Cyrus-Beck), or None."""
    (x0, y0), (x1, y1) = line
    centre = (sum(c[0] for c in rect) / 4, sum(c[1] for c in rect) / 4)
    t0, t1 = 0.0, 1.0
    for i in range(4):
        p, q = rect[i], rect[(i + 1) % 4]
        nx, ny = q[1] - p[1], -(q[0] - p[0])
        if nx * (centre[0] - p[0]) + ny * (centre[1] - p[1]) > 0:  # make the normal point outward
            nx, ny = -nx, -ny
        num = nx * (p[0] - x0) + ny * (p[1] - y0)
        den = nx * (x1 - x0) + ny * (y1 - y0)
        if abs(den) < 1e-12:
            if num < 0:
                return None  # parallel and outside this side
            continue
        t = num / den
        t0, t1 = (t0, min(t1, t)) if den > 0 else (max(t0, t), t1)
    return (t0, t1) if t0 < t1 else None


def _outside(line, rect):
    """The parts of a segment outside a convex rectangle: the whole line, or up to two pieces."""
    span = _inside(line, rect)
    if span is None:
        return [line]
    (x0, y0), (x1, y1) = line

    def at(k):
        return (x0 + (x1 - x0) * k, y0 + (y1 - y0) * k)

    pieces = []
    if span[0] > TOLERANCE:
        pieces.append((at(0.0), at(span[0])))
    if span[1] < 1 - TOLERANCE:
        pieces.append((at(span[1]), at(1.0)))
    return pieces


def break_under(lines, upper_points, upper_width, clearance):
    """The lines of the lower tray without the part under the upper tray (its width plus `clearance` each side)."""
    out = list(lines)
    for rect in _footprint(upper_points, upper_width, clearance):
        out = [piece for ln in out for piece in _outside(ln, rect)]
    return out


def profile(run, depth, radius):
    """The side view of a run: x is the distance walked in plan, y the height.

    Returns {"axis": [...], "lines": [(a, b)]}: the top and bottom edges of the tray (`depth` is its side height), with
    the vertical bends rounded by `radius`.
    """
    walked, points = 0.0, []
    for i, p in enumerate(run):
        if i:
            walked += math.dist(run[i - 1][:2], p[:2])
        points.append((walked, p[2]))
    axis = fillet_path(points, radius)
    top, bottom = offset_path(axis, depth / 2), offset_path(axis, -depth / 2)
    return {"axis": axis, "lines": list(zip(top, top[1:])) + list(zip(bottom, bottom[1:]))}


def riser(at, width, length):
    """The plan symbol of a vertical tray: the rectangle of its section crossed by its two diagonals."""
    hx, hy = length / 2, width / 2
    c = [(at[0] - hx, at[1] - hy), (at[0] + hx, at[1] - hy), (at[0] + hx, at[1] + hy), (at[0] - hx, at[1] + hy)]
    return {"lines": [(c[i], c[(i + 1) % 4]) for i in range(4)] + [(c[0], c[2]), (c[1], c[3])]}
