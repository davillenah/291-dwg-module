"""Where the drawing of a placed tray part goes, so a project never measures a part itself (CHG-054).

    view_ports(code)            -> [(x, y, dx, dy)] mm: the open ends of a model in the frame of its views, outward
    frame(solid)                -> the insertion of a solid of `assembly`: (at metres, angle rad, origin_mm, cut_mm)
    placed_lines(solid, view)   -> the polylines of its view in plan, metres, where the solid stands (cut when cut)
    footprint(solid)            -> its plan outline in metres, where it stands: the real shape, not its box
    clashes(solids, eps)        -> [(id, id)] of the trays whose footprints share area

The measured outlines and the views share one frame (the lowest corner of the part at the origin, millimetres), so the
`plan` an `assembly` solid carries places both. The footprint keeps the empty corner between the arms of a tee or an
elbow empty: a box would take it.
"""
import math

from drawingharness.shared.trays import assembly as A
from drawingharness.shared.trays import models as M
from drawingharness.shared.trays import outline as O
from drawingharness.shared.trays import views as V

MM = 1000.0


def view_ports(code):
    """The open ends of the model `code` (mm, in the frame of its views), with the outward direction."""
    m = next(m for m in M.models() if M.code_of(m)["code"] == code)
    if m.get("part", "").startswith("reduction"):
        return A.reducer_ports(m)
    return A.ports(m)


def frame(solid):
    """(at, angle, origin_mm, cut_mm) of a solid placed by `assembly`."""
    plan = solid["plan"]
    return tuple(plan["at"]), plan["angle"], tuple(plan["origin_mm"]), plan.get("cut_mm")


def _place(points, solid):
    at, angle, origin, _ = frame(solid)
    c, s = math.cos(angle), math.sin(angle)
    out = []
    for x, y in points:
        u, v = (x - origin[0]) / MM, (y - origin[1]) / MM
        out.append((at[0] + u * c - v * s, at[1] + u * s + v * c))
    return out


def placed_lines(solid, view="plan"):
    """The polylines of the view of a placed solid, in metres where it stands; None when the library has no view."""
    found = V.lines(solid["code"], view)
    if not found:
        return None
    cut_mm = frame(solid)[3]
    if cut_mm:
        found = V.cut(found, cut_mm)
    return [[v for p in _place(O.pairs(poly), solid) for v in p] for poly in found]


def footprint(solid):
    """The plan outline of a placed solid in metres (its measured outline, cut short when the straight is cut)."""
    ring = O.pairs(M.outlines()[solid["code"]]["plan"])
    cut_mm = frame(solid)[3]
    if cut_mm:
        ring = O.clip_x(ring, cut_mm)
    return _place(ring, solid)


def clashes(solids, eps=0.002):
    """The pairs of tray solids whose footprints share area (touching ends, as a straight on its fitting, do not)."""
    trays = [(s["id"], footprint(s)) for s in solids if s.get("plan")]
    boxes = [(i, ring, (min(p[0] for p in ring), min(p[1] for p in ring), max(p[0] for p in ring), max(p[1] for p in ring)))
             for i, ring in trays]
    found = []
    for k, (i, a, ba) in enumerate(boxes):
        for j, b, bb in boxes[k + 1:]:
            apart = ba[2] <= bb[0] or bb[2] <= ba[0] or ba[3] <= bb[1] or bb[3] <= ba[1]
            if not apart and O.overlap(a, b, eps):
                found.append((i, j))
    return found
