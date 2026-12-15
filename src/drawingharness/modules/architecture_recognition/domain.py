"""Recognition of walls and openings from the strokes of a plan. Pure; lengths in metres.

Ported from EPC-291 (`epc_draw.arch.recognizers.walls`, ADR 0006): a stroke as thick as a wall is a wall drawn as a
band; two parallel strokes as far apart as a wall is thick, overlapping along a good stretch, are its two faces. The
thickness most of the candidates agree on, weighing each by its length times its thickness, is the thickness of the
walls of the plan; the candidates of that thickness are merged along their lines into walls, and groups of walls much
smaller than the building (dimension lines, frames, lettering) are left out. A gap between two stretches of the same
line of wall, as wide as a door or a window, is an opening: a door when an arc of the plan swings in it, a window when
strokes run along it, else an opening.
"""
import math
from dataclasses import dataclass


@dataclass(frozen=True)
class Stroke:
    a: tuple
    b: tuple
    width: float
    layer: str


@dataclass(frozen=True)
class Arc:
    centre: tuple
    radius: float
    start: float
    end: float
    layer: str


@dataclass(frozen=True)
class Candidate:
    theta: float
    offset: float
    t0: float
    t1: float
    thickness: float
    weight: float
    reason: str


@dataclass(frozen=True)
class Wall:
    id: str
    a: tuple
    b: tuple
    thickness: float
    reason: str


@dataclass(frozen=True)
class Opening:
    id: str
    kind: str  # door, window, opening
    centre: tuple
    width: float
    theta: float


@dataclass(frozen=True)
class Settings:
    thickness_m: tuple  # (least, most) wall thickness
    angle_tolerance_deg: float
    min_overlap_factor: float  # two faces must overlap this many thicknesses
    thickness_tolerance: tuple  # share of the calibrated thickness a wall may have
    merge_gap_factor: float  # stretches closer than this many thicknesses join
    min_length_factor: float  # a wall is at least this many thicknesses long
    bins: int
    min_votes: int
    touch_factor: float
    stray_share: float  # a group of walls shorter than this share of the largest is left out
    opening_m: tuple  # (least, most) width of an opening


class Axis:
    def __init__(self, theta):
        r = math.radians(theta)
        self.d, self.n = (math.cos(r), math.sin(r)), (-math.sin(r), math.cos(r))

    def t(self, p):
        return p[0] * self.d[0] + p[1] * self.d[1]

    def o(self, p):
        return p[0] * self.n[0] + p[1] * self.n[1]

    def at(self, t, o):
        return (round(t * self.d[0] + o * self.n[0], 4), round(t * self.d[1] + o * self.n[1], 4))


def angle(a, b):
    return math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])) % 180.0


def gap(t1, t2):
    d = abs(t1 - t2) % 180.0
    return min(d, 180.0 - d)


def length(a, b):
    return math.dist(a, b)


def _strip(stroke, axis):
    mid = ((stroke.a[0] + stroke.b[0]) / 2, (stroke.a[1] + stroke.b[1]) / 2)
    t0, t1 = sorted((axis.t(stroke.a), axis.t(stroke.b)))
    return axis.o(mid), t0, t1


def thick_candidates(strokes, s):
    lo, hi = s.thickness_m
    found = []
    for stroke in strokes:
        if lo <= stroke.width <= hi and length(stroke.a, stroke.b) >= s.min_length_factor * stroke.width:
            theta = angle(stroke.a, stroke.b)
            o, t0, t1 = _strip(stroke, Axis(theta))
            found.append(Candidate(theta, o, t0, t1, stroke.width, t1 - t0, "thick"))
    return found


def _buckets(strokes, tolerance):
    marked = sorted(((angle(x.a, x.b), x) for x in strokes), key=lambda m: m[0])
    marked = sorted([(((t - 180.0) if t > 180.0 - tolerance else t), x) for t, x in marked], key=lambda m: m[0])
    groups = []
    for t, x in marked:
        if groups and t - groups[-1][0][0] <= tolerance:
            groups[-1].append((t, x))
        else:
            groups.append([(t, x)])
    return groups


def pair_candidates(strokes, s):
    lo, hi = s.thickness_m
    found = []
    usable = [x for x in strokes if length(x.a, x.b) >= s.min_overlap_factor * lo]
    for bucket in _buckets(usable, s.angle_tolerance_deg):
        theta = (sum(t for t, _ in bucket) / len(bucket)) % 180.0
        axis = Axis(theta)
        strips = sorted((_strip(x, axis) for _, x in bucket), key=lambda m: m[0])
        for i, (o1, a0, a1) in enumerate(strips):
            for o2, b0, b1 in strips[i + 1:]:
                d = o2 - o1
                if d > hi:
                    break
                lap = min(a1, b1) - max(a0, b0)
                if d >= lo and lap >= s.min_overlap_factor * d:
                    found.append(Candidate(theta, (o1 + o2) / 2, max(a0, b0), min(a1, b1), d, lap, "pair"))
    return found


def _bin(thickness, lo, k, bins):
    return min(bins - 1, max(0, int(math.log(max(thickness, lo) / lo) * k)))


def calibrate(candidates, s):
    """The thickness most candidates agree on, weighing length times thickness; None when nothing stands out."""
    lo, hi = s.thickness_m
    if not candidates or hi <= lo:
        return None
    k = s.bins / math.log(hi / lo)
    weight = [0.0] * s.bins
    for c in candidates:
        weight[_bin(c.thickness, lo, k, s.bins)] += c.weight
    smooth = [weight[i] + 0.5 * (weight[i - 1] if i else 0.0) + 0.5 * (weight[i + 1] if i + 1 < s.bins else 0.0) for i in range(s.bins)]
    peak = max(range(s.bins), key=lambda i: smooth[i] * math.exp((i + 0.5) / k))
    near = [c for c in candidates if abs(_bin(c.thickness, lo, k, s.bins) - peak) <= 1]
    if len(near) < s.min_votes:
        return None
    return sum(c.thickness * c.weight for c in near) / sum(c.weight for c in near)


def _cluster(candidates, tol_theta, tol_offset):
    groups = []
    for c in sorted(candidates, key=lambda c: (c.theta, c.offset)):
        for g in groups:
            if gap(g[0].theta, c.theta) <= tol_theta and abs(g[0].offset - c.offset) <= tol_offset:
                g.append(c)
                break
        else:
            groups.append([c])
    return groups


def _merge(group, join):
    """Stretches of one line of wall: [t0, t1, thickness] with the ones closer than ``join`` joined."""
    merged = []
    for c in sorted(group, key=lambda c: c.t0):
        if merged and c.t0 - merged[-1][1] <= join:
            last = merged[-1]
            last[2] = (last[2] * (last[1] - last[0]) + c.thickness * (c.t1 - c.t0)) / ((last[1] - last[0]) + (c.t1 - c.t0))
            last[1] = max(last[1], c.t1)
        else:
            merged.append([c.t0, c.t1, c.thickness])
    return merged


def lines_of_wall(candidates, thickness, s):
    """Every line of wall as (theta, offset, stretches), from the candidates of the calibrated thickness."""
    lo, hi = s.thickness_tolerance
    kept = [c for c in candidates if lo * thickness <= c.thickness <= hi * thickness]
    found = []
    for group in _cluster(kept, s.angle_tolerance_deg, 0.5 * thickness):
        theta = sum(c.theta for c in group) / len(group)
        offset = sum(c.offset for c in group) / len(group)
        stretches = [m for m in _merge(group, s.merge_gap_factor * thickness) if m[1] - m[0] >= s.min_length_factor * min(thickness, m[2])]
        if stretches:
            found.append((theta, offset, stretches))
    return found


def _touching(walls, reach):
    parent = list(range(len(walls)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for i in range(len(walls)):
        for j in range(i + 1, len(walls)):
            if _segment_distance(walls[i], walls[j]) <= reach:
                parent[find(i)] = find(j)
    groups = {}
    for i in range(len(walls)):
        groups.setdefault(find(i), []).append(i)
    return list(groups.values())


def _point_segment(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    span = dx * dx + dy * dy
    u = 0.0 if span == 0 else max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / span))
    return math.dist(p, (a[0] + u * dx, a[1] + u * dy))


def _segment_distance(w1, w2):
    return min(_point_segment(w1.a, w2.a, w2.b), _point_segment(w1.b, w2.a, w2.b), _point_segment(w2.a, w1.a, w1.b), _point_segment(w2.b, w1.a, w1.b))


def _openings_of(theta, offset, stretches, thickness, strokes, arcs, s):
    """Gaps between consecutive stretches of a line of wall, as wide as an opening."""
    axis, found = Axis(theta), []
    for (_, end, _), (start, _, _) in zip(stretches, stretches[1:]):
        width = start - end
        if not s.opening_m[0] <= width <= s.opening_m[1]:
            continue
        centre = axis.at((start + end) / 2, offset)

        def inside(p):
            return end - 1e-6 <= axis.t(p) <= start + 1e-6 and abs(axis.o(p) - offset) <= thickness

        swing = any(abs(a.radius - width) <= 0.25 * width and (math.dist(a.centre, axis.at(end, offset)) <= thickness
                    or math.dist(a.centre, axis.at(start, offset)) <= thickness) for a in arcs)
        panes = any(inside(x.a) and inside(x.b) and gap(angle(x.a, x.b), theta) <= s.angle_tolerance_deg for x in strokes)
        found.append(("door" if swing else "window" if panes else "opening", centre, round(width, 3), theta))
    return found


def recognize(strokes, arcs, s):
    """(walls, openings, thickness); thickness is None when no wall stands out."""
    candidates = thick_candidates(strokes, s)
    pairs = pair_candidates(strokes, s)
    thickness = calibrate(candidates + pairs, s)
    if thickness is None:
        return (), (), None
    lines = lines_of_wall(candidates + pairs, thickness, s)
    walls = []
    for theta, offset, stretches in lines:
        axis = Axis(theta)
        walls += [Wall("", axis.at(t0, offset), axis.at(t1, offset), round(t, 3), "wall") for t0, t1, t in stretches]
    if len(walls) >= 4:
        groups = _touching(walls, s.touch_factor * thickness + s.opening_m[1])
        size = [sum(length(walls[i].a, walls[i].b) for i in g) for g in groups]
        keep = {i for g, total in zip(groups, size) if total >= s.stray_share * max(size) for i in g}
        walls = [w for i, w in enumerate(walls) if i in keep]
    kept_lines = [(theta, offset, stretches) for theta, offset, stretches in lines
                  if any(gap(angle(w.a, w.b), theta) <= s.angle_tolerance_deg and abs(Axis(theta).o(w.a) - offset) <= 0.5 * thickness for w in walls)]
    openings = [o for theta, offset, stretches in kept_lines for o in _openings_of(theta, offset, stretches, thickness, strokes, arcs, s)]
    walls = sorted(walls, key=lambda w: (round(w.a[1], 2), w.a[0]))
    return (tuple(Wall(f"W{i}", w.a, w.b, w.thickness, w.reason) for i, w in enumerate(walls, start=1)),
            tuple(Opening(f"O{i}", kind, centre, width, theta) for i, (kind, centre, width, theta) in enumerate(openings, start=1)),
            round(thickness, 3))
