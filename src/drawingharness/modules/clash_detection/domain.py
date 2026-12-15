"""Clashes between elements of different disciplines. Pure; lengths in metres.

Ported from EPC-291 (`epc_draw.plan.clash`, ADR 0006). An element is a run of segments in plan with a width and a band
of heights. Two elements of different disciplines clash when
  hard         their bodies occupy the same space (the 3D gap between them is zero or negative);
  maintenance  at the same heights, one of them sits in the free space the other asks for around itself;
  clearance    they do not touch but are closer than the separation the rules ask for that pair.
Elements of one discipline never clash here: coordinating inside a discipline is that discipline's own work.
"""
import math
from dataclasses import dataclass

RANK = {"hard": 3, "maintenance": 2, "clearance": 1}


@dataclass(frozen=True)
class Element:
    id: str
    discipline: str
    kind: str
    points: tuple  # ((x, y), ...) in plan
    width_m: float
    z0: float
    z1: float
    clear_m: float  # free space the element asks for around itself, 0 when none


@dataclass(frozen=True)
class Rule:
    a: str  # discipline, or "*"
    b: str
    clearance_m: float
    ignore: bool = False


@dataclass(frozen=True)
class Clash:
    kind: str
    a: str
    b: str
    gap_m: float
    asked_m: float
    at: tuple


def _cross(o, a, b):
    return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])


def _crossing(a0, a1, b0, b1):
    d1, d2, d3, d4 = _cross(a0, a1, b0), _cross(a0, a1, b1), _cross(b0, b1, a0), _cross(b0, b1, a1)
    if (d1 > 0) != (d2 > 0) and (d3 > 0) != (d4 > 0) and 0 not in (d1, d2, d3, d4):
        t = d3 / (d3 - d4)
        return a0[0] + t * (a1[0] - a0[0]), a0[1] + t * (a1[1] - a0[1])
    return None


def _project(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    span = dx * dx + dy * dy
    u = 0.0 if span == 0 else max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / span))
    q = (a[0] + u * dx, a[1] + u * dy)
    return q, math.dist(p, q)


def _closest(a0, a1, b0, b1):
    """Distance between two segments and the closest point of each."""
    p = _crossing(a0, a1, b0, b1)
    if p is not None:
        return 0.0, p, p
    found = []
    for p, (s0, s1), flip in ((a0, (b0, b1), False), (a1, (b0, b1), False), (b0, (a0, a1), True), (b1, (a0, a1), True)):
        q, d = _project(p, s0, s1)
        found.append((d, q, p) if flip else (d, p, q))
    return min(found, key=lambda m: m[0])


def _segments(e):
    pts = e.points
    return list(zip(pts, pts[1:])) if len(pts) > 1 else [(pts[0], pts[0])]


def plan_gap(a, b):
    """Gap in plan between the bodies (negative when they overlap) and the point halfway between the closest points."""
    d, pa, pb = min((_closest(*sa, *sb) for sa in _segments(a) for sb in _segments(b)), key=lambda m: m[0])
    return d - (a.width_m + b.width_m) / 2, ((pa[0] + pb[0]) / 2, (pa[1] + pb[1]) / 2)


def height_gap(a, b):
    return max(a.z0, b.z0) - min(a.z1, b.z1)


def gap_3d(a, b):
    h, at = plan_gap(a, b)
    v = height_gap(a, b)
    if h <= 0 and v <= 0:
        return max(h, v), h, v, at
    return math.hypot(max(h, 0.0), max(v, 0.0)), h, v, at


def rule_for(rules, a, b):
    """The rule that names the pair most specifically; among equals, the one asking the larger separation."""
    scored = []
    for r in rules:
        for x, y in ((a, b), (b, a)):
            if r.a in ("*", x.discipline) and r.b in ("*", y.discipline):
                scored.append(((r.a != "*") + (r.b != "*"), r.clearance_m, r))
    return max(scored, key=lambda m: (m[0], m[1]))[2] if scored else None


def classify(a, b, rule):
    if rule is not None and rule.ignore:
        return None
    gap, h, v, at = gap_3d(a, b)
    if gap <= 0:
        return Clash("hard", a.id, b.id, round(gap, 3), 0.0, _round(at))
    asked = rule.clearance_m if rule else 0.0
    free = max(a.clear_m, b.clear_m)
    if v <= 0 and free > 0 and h < free:
        return Clash("maintenance", a.id, b.id, round(h, 3), free, _round(at))
    if asked > 0 and gap < asked:
        return Clash("clearance", a.id, b.id, round(gap, 3), asked, _round(at))
    return None


def _round(p):
    return round(p[0], 3), round(p[1], 3)


def detect(elements, rules):
    """Every clash between elements of different disciplines, worst first."""
    found = []
    for i, a in enumerate(elements):
        for b in elements[i + 1:]:
            if a.discipline == b.discipline:
                continue
            clash = classify(a, b, rule_for(rules, a, b))
            if clash is not None:
                found.append(clash)
    return tuple(sorted(found, key=lambda c: (-RANK[c.kind], c.gap_m, c.a, c.b)))
