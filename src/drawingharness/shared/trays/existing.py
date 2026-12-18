"""Raceways of other systems and access ladders already in the base plan, as obstacles for new trays (CHG-052). Pure.

    Obstacle(id, kind, outline)           kind "tray" (a raceway of another system) or "access" (a ladder, a stair)
    select(references, rules)             -> [Obstacle] from the block references of the base (`shared.dxf.reader`)
    band(a, b, width)                     -> the plan rectangle of a straight tray from a to b, `width` wide
    check(parts, obstacles, gap)          -> [Conflict]: the new parts lying on an obstacle, crossing one or too close

A new tray never lies on top of an existing one nor on an access ladder: it runs beside them. Crossing an existing tray
square, from side to side, is accepted: the two pass at different heights. Which blocks are raceways and which are
ladders is the project's word (layers and name patterns of its own base); nothing here knows any block name.
"""
import math
import re
from dataclasses import dataclass

from drawingharness.shared.trays import outline as O

SQUARE = math.sin(math.radians(5))  # an angle within 5 degrees of a right angle counts as square


@dataclass(frozen=True)
class Obstacle:
    id: str
    kind: str  # "tray" or "access"
    outline: tuple  # plan corners, metres


@dataclass(frozen=True)
class Conflict:
    part: str
    obstacle: str
    kind: str  # "on_top" (on an existing tray), "access" (on an access ladder), "crossing" (square, accepted), "near"
    gap_m: float = 0.0


def _matches(text, patterns):
    return any(re.search(p, text, re.IGNORECASE) for p in patterns)


def select(references, rules):
    """The obstacles among the block references: `rules` {"tray_layers", "tray_names", "access_names", "largest_m"}:
    a reference on a tray layer or with a tray name is a raceway, one with an access name a ladder; a reference larger
    than `largest_m` (a whole drawing inserted as a block) is left out."""
    found = []
    for i, r in enumerate(references):
        if not r.outline:
            continue
        xs, ys = [p[0] for p in r.outline], [p[1] for p in r.outline]
        if max(max(xs) - min(xs), max(ys) - min(ys)) > rules["largest_m"]:
            continue
        if _matches(r.name, rules.get("access_names", ())):
            kind = "access"
        elif r.layer in rules.get("tray_layers", ()) or _matches(r.name, rules.get("tray_names", ())):
            kind = "tray"
        else:
            continue
        found.append(Obstacle(f"{kind}-{i + 1}", kind, tuple(r.outline)))
    return found


def band(a, b, width):
    """The plan rectangle of a straight from `a` to `b` (metres), `width` wide, centred on its axis."""
    d = math.dist(a, b)
    nx, ny = -(b[1] - a[1]) / d * width / 2, (b[0] - a[0]) / d * width / 2
    return ((a[0] + nx, a[1] + ny), (b[0] + nx, b[1] + ny), (b[0] - nx, b[1] - ny), (a[0] - nx, a[1] - ny))


def _axes(ring):
    """(long unit direction, length along it, width across) of a four-cornered outline."""
    e1 = (ring[1][0] - ring[0][0], ring[1][1] - ring[0][1])
    e2 = (ring[2][0] - ring[1][0], ring[2][1] - ring[1][1])
    l1, l2 = math.hypot(*e1), math.hypot(*e2)
    long, length, across = (e1, l1, l2) if l1 >= l2 else (e2, l2, l1)
    n = math.hypot(*long) or 1.0
    return (long[0] / n, long[1] / n), length, across


def _span(ring, u):
    values = [p[0] * u[0] + p[1] * u[1] for p in ring]
    return min(values), max(values)


def _square_crossing(part, obstacle):
    """Whether a straight part crosses an elongated obstacle square to it, from one long side to the other."""
    if len(part) != 4 or len(obstacle) != 4:
        return False
    u, _, _ = _axes(part)
    v, length, across = _axes(obstacle)
    if length < across * 1.5 or abs(u[0] * v[0] + u[1] * v[1]) > SQUARE:
        return False
    normal = (-v[1], v[0])
    lo, hi = _span(obstacle, normal)
    p_lo, p_hi = _span(part, normal)
    return p_lo < lo and p_hi > hi


def _distance(a, b):
    """The least distance between two plan polygons that do not overlap."""
    def to_segment(p, s, e):
        dx, dy = e[0] - s[0], e[1] - s[1]
        span = dx * dx + dy * dy
        t = 0.0 if span == 0 else max(0.0, min(1.0, ((p[0] - s[0]) * dx + (p[1] - s[1]) * dy) / span))
        return math.hypot(p[0] - s[0] - t * dx, p[1] - s[1] - t * dy)
    edges = lambda ring: list(zip(ring, ring[1:] + ring[:1]))  # noqa: E731
    return min(min(to_segment(p, s, e) for p in a for s, e in edges(b)), min(to_segment(p, s, e) for p in b for s, e in edges(a)))


def check(parts, obstacles, gap_m):
    """Every conflict of the new parts {id: plan outline} with the obstacles: on top of a tray or an access ladder,
    a square crossing of a tray (accepted, reported) or closer than `gap_m` beside one."""
    found = []
    for pid, ring in parts.items():
        ring = list(ring)
        for ob in obstacles:
            other = list(ob.outline)
            if O.overlap(ring, other, 1e-4):
                if ob.kind == "access":
                    found.append(Conflict(pid, ob.id, "access"))
                else:
                    found.append(Conflict(pid, ob.id, "crossing" if _square_crossing(ring, other) else "on_top"))
                continue
            gap = _distance(ring, other)
            if gap < gap_m:
                found.append(Conflict(pid, ob.id, "near", round(gap, 3)))
    return found
