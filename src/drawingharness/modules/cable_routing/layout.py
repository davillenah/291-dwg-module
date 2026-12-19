"""The trays of the network drawn as what they are, in plan: pure geometry in millimetres, the caller draws the lines.

Trays that meet at a node are joined: two in line with the same width and kind run through; two at an angle make one
run with a bend of the inside radius; two in line with different widths meet at a central reducer; three (two in line
and one square to them) at a tee; four square to each other at a cross; a branch narrower than the run keeps its width. The two in line of a tee or a cross are of one
kind, the fitting's; a branch may be of another kind (a perforated branch off a ladder trunk joins the arm of the
ladder tee). A tray at another height than most of those at the node passes by and takes no part in the fitting. Any
other meeting is left as the stretches drawn up to the node. The dividers of a tray split into compartments run along it, and where two trays cross in plan
the lower one is broken under the upper one.
"""
import math
from dataclasses import dataclass

from drawingharness.shared import trays

ANGLE_TOLERANCE = 1e-3


@dataclass(frozen=True)
class Tray:
    """One tray stretch as drawn: plan points of its ends (mm), clear width (mm), kind and height (m)."""
    id: str
    start: str
    end: str
    a: tuple
    b: tuple
    width: float
    kind: str
    z_m: float
    compartments: tuple = ()


def _unit(a, b):
    d = math.dist(a, b)
    return ((b[0] - a[0]) / d, (b[1] - a[1]) / d)


def _away(tray, node):
    """The unit direction of a tray leaving `node`, and the point at its far end."""
    near, far = (tray.a, tray.b) if tray.start == node else (tray.b, tray.a)
    return _unit(near, far), far


def _opposite(u, v):
    return abs(u[0] + v[0]) < ANGLE_TOLERANCE and abs(u[1] + v[1]) < ANGLE_TOLERANCE


def _square(u, v):
    return abs(u[0] * v[0] + u[1] * v[1]) < ANGLE_TOLERANCE


def _two(node, pair):
    (t1, u1), (t2, u2) = pair
    if t1.kind != t2.kind:
        return None
    if t1.width == t2.width:
        return {"type": "join"}
    if _opposite(u1, u2):
        wide, narrow = (t1, t2) if t1.width > t2.width else (t2, t1)
        return {"type": "reducer", "wide": wide.id, "narrow": narrow.id, "kind": t1.kind,
                "big": wide.width, "small": narrow.width, "u": _away(narrow, node)[0]}
    return None


def _many(pairs):
    """A tee or a cross: (main direction u, the kind of the two in line, the two in line) or None."""
    dirs = [u for _, u in pairs]
    for i, u in enumerate(dirs):
        mains = [j for j, v in enumerate(dirs) if j != i and _opposite(u, v)]
        rest = [v for j, v in enumerate(dirs) if j != i and j not in mains]
        if mains and all(_square(u, v) for v in rest) and pairs[i][0].kind == pairs[mains[0]][0].kind:
            branch = (u[1], -u[0])  # the branch of a tee goes to the right of u (-y of the fitting)
            if len(pairs) == 3 and _opposite(rest[0], branch):
                u = (-u[0], -u[1])
            return u, pairs[i][0].kind, (pairs[i][0], pairs[mains[0]][0])
    return None


def _crossing(items, main):
    """The tee or cross of `items`; its branches narrower than the main run keep their own width (CHG-069)."""
    u, kind, mains = main
    width = max(t.width for t in mains)
    branches = [t for t in items if t not in mains]
    found = {"type": "tee" if len(items) == 3 else "cross", "u": u, "kind": kind, "width": max(t.width for t in items)}
    narrow = max(t.width for t in branches)
    if narrow < width:
        found.update(width=width, branch_width=narrow, branches=tuple(t.id for t in branches))
    return found


def _at_one_height(items):
    """The trays at the height most of them have (the first such height in their order)."""
    heights = [t.z_m for t in items]
    z = max(heights, key=heights.count)
    return [t for t in items if t.z_m == z]


def junctions(node_at, trays_):
    """What every node where trays meet becomes: {node: {"type": join|reducer|tee|cross|open, ...}}."""
    meeting = {}
    for t in trays_:
        for n in (t.start, t.end):
            meeting.setdefault(n, []).append(t)
    found = {}
    for node, every in meeting.items():
        items = _at_one_height(every)
        pairs = [(t, _away(t, node)[0]) for t in items]
        kind = None
        if len(items) == 2:
            kind = _two(node, pairs)
        elif len(items) in (3, 4):
            main = _many(pairs)
            if main:
                kind = _crossing(items, main)
        found[node] = dict(kind or {"type": "open"}, at=node_at[node])
    return found


def trim(junction, sizes, tray=None):
    """How far from the node the stretches stop for the fitting of a junction (mm); with a narrower branch, the main
    run stops at half the branch plus the radius and the branch (or `tray=None`) at half the main run (CHG-069)."""
    if junction["type"] in ("tee", "cross"):
        branch = junction.get("branch_width")
        across = branch if branch and tray is not None and tray not in junction["branches"] else junction["width"]
        return across / 2 + sizes.radius + sizes.joint_pitch / 4
    if junction["type"] == "reducer":
        return 1.5 * junction["big"]
    return 0.0


def chains(trays_, joins):
    """The trays joined through `join` nodes, as runs of points: [(ids, points, end node at each side)]."""
    left = {t.id: t for t in trays_}
    out = []
    while left:
        first = left.pop(next(iter(left)))
        ids, points, ends = [first.id], [first.a, first.b], [first.start, first.end]
        for side in (1, 0):
            while ends[side] in joins:
                nxt = next((t for t in left.values() if ends[side] in (t.start, t.end)), None)
                if nxt is None:
                    break
                left.pop(nxt.id)
                far, far_node = (nxt.b, nxt.end) if nxt.start == ends[side] else (nxt.a, nxt.start)
                if side:
                    ids, points, ends[1] = ids + [nxt.id], points + [far], far_node
                else:
                    ids, points, ends[0] = [nxt.id] + ids, [far] + points, far_node
        out.append((ids, points, tuple(ends)))
    return out


def _cut(points, start, end):
    """The run shortened by `start` at its first point and `end` at its last."""
    pts = list(points)
    if start:
        pts[0] = _along(pts[0], pts[1], start)
    if end:
        pts[-1] = _along(pts[-1], pts[-2], end)
    return pts


def _along(a, b, d):
    u = _unit(a, b)
    return (a[0] + u[0] * d, a[1] + u[1] * d)


def _placed(lines, at, u, shift=0.0):
    """Lines of a fitting in its local frame moved to `at` with +x along `u` (and moved back `shift` along x first)."""
    def world(p):
        x, y = p[0] - shift, p[1]
        return (at[0] + x * u[0] - y * u[1], at[1] + x * u[1] + y * u[0])
    return [(world(a), world(b)) for a, b in lines]


def _fitting(junction, sizes):
    j = junction
    if j["type"] in ("tee", "cross"):
        reach = (j.get("branch_width") or j["width"]) / 2 + sizes.radius
        lines = trays.fitting_lines(j["type"], j["width"], sizes, arm=reach, kind=j["kind"], branch=j.get("branch_width"))
        return _placed(lines, j["at"], j["u"])
    if j["type"] == "reducer":
        length = j["big"]
        lines = trays.fitting_lines("reduction_central", j["big"], sizes, small=j["small"], length=length, kind=j["kind"])
        return _placed(lines, j["at"], j["u"], shift=length / 2)
    return []


def _divider_cut(tray, node, found, sizes, by_id):
    """How far from `node` the dividers of a tray stop: clear of a fitting, or of the bend where two trays turn."""
    j = found[node]
    if j["type"] != "join":
        return trim(j, sizes, tray.id)
    other = next((t for t in by_id.values() if t.id != tray.id and node in (t.start, t.end)), None)
    if other is None or _opposite(_away(tray, node)[0], _away(other, node)[0]):
        return 0.0
    return sizes.radius + tray.width / 2


def _dividers(tray, found, sizes, by_id):
    """The dividers of a tray split into compartments, along its stretch, left to right walking from its start."""
    if not tray.compartments:
        return []
    ends = _cut([tray.a, tray.b], _divider_cut(tray, tray.start, found, sizes, by_id),
                _divider_cut(tray, tray.end, found, sizes, by_id))
    if math.dist(ends[0], tray.a) + math.dist(ends[1], tray.b) >= math.dist(tray.a, tray.b):
        return []
    lines, edge = [], -tray.width / 2
    for _, share in tray.compartments[:-1]:
        edge += share * tray.width
        side = trays.offset_path(ends, -edge)
        lines.append((side[0], side[1]))
    return lines


def _settle(found, runs, sizes):
    """Leave open every fitting that does not fit the runs it joins (a run shorter than its two cuts)."""
    changed = True
    while changed:
        changed = False
        for ids, points, (first, last) in runs:
            length = sum(math.dist(p, q) for p, q in zip(points, points[1:]))
            if trim(found[first], sizes, ids[0]) + trim(found[last], sizes, ids[-1]) >= length - 1e-6:
                for node in (first, last):
                    if found[node]["type"] in ("tee", "cross", "reducer"):
                        found[node] = dict(found[node], type="open")
                        changed = True


def plan(node_at, trays_, sizes):
    """{"lines": {run key: [lines]}, "owner": {tray id: run key}, "fittings": [lines], "junctions": {...},
    "runs": [(tray ids, points of the run between its fittings)]}."""
    found = junctions(node_at, trays_)
    by_id = {t.id: t for t in trays_}
    runs = chains(trays_, {n for n, j in found.items() if j["type"] == "join"})
    _settle(found, runs, sizes)
    lines, owner = {}, {}
    for ids, points, (first, last) in runs:
        tray = by_id[ids[0]]
        cut = _cut(points, trim(found[first], sizes, ids[0]), trim(found[last], sizes, ids[-1]))
        lines[ids[0]] = trays.tray_lines(cut, tray.kind, tray.width, sizes) + [d for i in ids for d in _dividers(by_id[i], found, sizes, by_id)]
        owner.update({i: ids[0] for i in ids})
    fittings = [ln for j in found.values() for ln in _fitting(j, sizes)]
    runs = [(ids, _cut(points, trim(found[a], sizes, ids[0]), trim(found[b], sizes, ids[-1]))) for ids, points, (a, b) in runs]
    return {"lines": lines, "owner": owner, "fittings": fittings, "junctions": found, "runs": runs}


def broken(drawn, trays_, crossings, clearance):
    """The lines of every lower tray with the part under its upper tray taken out."""
    by_id = {t.id: t for t in trays_}
    lines = dict(drawn["lines"])
    for c in crossings:
        upper, key = by_id[c.upper], drawn["owner"][c.lower]
        lines[key] = trays.break_under(lines[key], [upper.a, upper.b], upper.width, clearance)
    return lines


def _bends(points):
    """How many times a run turns between its ends (each turn is one bend of the run)."""
    turns = 0
    for p, q, r in zip(points, points[1:], points[2:]):
        if not _opposite(_unit(q, p), _unit(q, r)):
            turns += 1
    return turns


def bill(drawn, trays_, straight_mm):
    """The parts of the drawn trays (CHG-060): per kind and width the metres of straight tray and the sections of
    `straight_mm` they take (each run cut from whole sections, its offcut not reused), the bends of the runs, and each tee, cross and reducer, as rows
    ``{part, kind, width_mm, other_mm, count, length_m}`` sorted by part, kind and width."""
    by_id, rows = {t.id: t for t in trays_}, {}

    def add(part, kind, width, other=0.0, count=1, length=0.0):
        row = rows.setdefault((part, kind, width, other), dict(part=part, kind=kind, width_mm=width, other_mm=other, count=0, length_m=0.0))
        row["count"] += count
        row["length_m"] += length
    for ids, points in drawn["runs"]:
        tray = by_id[ids[0]]
        length = sum(math.dist(p, q) for p, q in zip(points, points[1:])) / 1000.0
        add("straight", tray.kind, tray.width, length=length, count=math.ceil(length * 1000.0 / straight_mm - 1e-9))
        if _bends(points):
            add("bend", tray.kind, tray.width, count=_bends(points))
    for j in drawn["junctions"].values():
        if j["type"] in ("tee", "cross"):
            add(j["type"], j["kind"], j["width"], j.get("branch_width", 0.0))  # a narrower branch has its own piece
        elif j["type"] == "reducer":
            add("reducer", j["kind"], j["big"], j["small"])
    for row in rows.values():
        row["length_m"] = round(row["length_m"], 3)
    order = ("straight", "bend", "tee", "cross", "reducer")
    return sorted(rows.values(), key=lambda r: (order.index(r["part"]), r["kind"], r["width_mm"], r["other_mm"]))
