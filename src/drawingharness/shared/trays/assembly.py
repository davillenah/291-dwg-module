"""A tray network built from our measured models, as an installer builds it (research R-001 to R-007 in knowledge/).

    ports(model)                         -> [(x, y, dx, dy)] mm: the open ends of a model in its own plan, outward
    reducer_ports(model)                 -> the two ends of a central reducer, the wide end first
    assemble(nodes, runs, rules, above)  -> [solid]: fittings at the nodes, straights between them, trapezes under
    plan_boxes(solids)                   -> the plan boxes of the trays of a tier, for the rods of the tier below
    rules()                              -> the rules kept with the harness (pending review)
    lengths(total_m, straight_m, shortest_m) -> the straights of a run, the cut one last

`nodes` {id: (x_m, y_m)}; `runs` [{"id", "from", "to", "line", "width_mm", "rail_mm", "z_m"}], `z_m` the underside of the
tray; `rules` {"straight_m", "shortest_cut_m", "support_span_m", "support_from_fitting_m", "rod_clear_m", "rail_m", "slab_m"}:
`rules()` gives those kept with the harness (pending review), a project gives its own. Every catalogue piece keeps its own code; a cut straight is the same model shorter, its code with
the cut length. A node where two runs meet at a right angle takes an elbow, three a tee, four a cross, two in line of
different widths a central reducer; a run of another line joins the arm of the fitting. A trapeze stands under the
tray (the top of its strut at the underside), its rods outside the rails, up to the slab: one near each end of every
fitting and at most one span apart. A change of width closer to a fitting than the fitting's arm and the reducer can
take moves away from it, so the reducer starts where the arm ends and never sits inside the fitting.
"""
import math

from drawingharness.core.errors import ParameterError
from drawingharness.shared.trays import hardware as H
from drawingharness.shared.trays import models as M
from drawingharness.shared.trays import outline as O
from drawingharness.shared.trays.catalogue import reference_sizes
from drawingharness.shared.trays.library import ROLES

MM = 1000.0
SIDE = 2.0  # mm: a point of the plan outline this close to a side of its box lies on that side
FITTING = {2: "elbow90", 3: "tee", 4: "cross"}


def _sides(ring):
    xs, ys = [p[0] for p in ring], [p[1] for p in ring]
    X, Y = max(xs), max(ys)
    return [((-1, 0), [p[1] for p in ring if p[0] < SIDE], 0.0), ((1, 0), [p[1] for p in ring if p[0] > X - SIDE], X),
            ((0, -1), [p[0] for p in ring if p[1] < SIDE], 0.0), ((0, 1), [p[0] for p in ring if p[1] > Y - SIDE], Y)]


def _covered(ring, d, at):
    """How much of a side the outline runs along (an open end shows only the ends of its rails or walls)."""
    k = 0 if d[0] else 1
    on = [(a, b) for a, b in zip(ring, ring[1:] + ring[:1]) if abs(a[k] - at) < SIDE and abs(b[k] - at) < SIDE]
    return sum(math.dist(a, b) for a, b in on)


def ports(m, count=None):
    """The open ends of a model in its plan (mm, outward unit direction), the sides whose span is its width and
    along which its outline runs least."""
    ring = O.pairs(M.outlines()[M.code_of(m)["code"]]["plan"])
    w = m["width_mm"]
    found = []
    for d, along, at in _sides(ring):
        if along and 0.85 * w <= max(along) - min(along) <= 1.25 * w + 15:
            middle = (max(along) + min(along)) / 2
            point = (at, middle) if d[0] else (middle, at)
            found.append((_covered(ring, d, at) / (max(along) - min(along)), (*point, *d)))
    found.sort()
    return [p for _, p in found[:count or len(found)]]


def rules():
    """How a network is built from the models, kept with the harness (pending review): a project may give its own."""
    return dict(reference_sizes()["assembly"])


def _model(line, part, width_mm, rail_mm=None, **sizes):
    """The model of a line and part at the width asked or the next one up (the same rail for a ladder)."""
    found = [m for m in M.models(line, part) if m.get("width_mm", 0) >= width_mm - 1
             and (line != "ladder" or m.get("rail_mm") == rail_mm) and all(m.get(k) == v for k, v in sizes.items())]
    if not found:
        raise ParameterError(f"no {line} {part} model {width_mm:g} mm wide")
    return min(found, key=lambda m: (m["width_mm"], m.get("gauge", "")))


def _turn(points, angle):
    c, s = math.cos(angle), math.sin(angle)
    return [(x * c - y * s, x * s + y * c) for x, y in points]


def _placed(mesh, angle, at, z):
    """A mesh turned about z by `angle` and moved to `at` (x, y) and up to `z` (metres)."""
    c, s = math.cos(angle), math.sin(angle)
    return {"vertices": [[at[0] + x * c - y * s, at[1] + x * s + y * c, z + h] for x, y, h in mesh["vertices"]],
            "faces": mesh["faces"]}


def _centre(found):
    """Where the axes of the ports meet (mm): the node point of a fitting."""
    (x1, y1, a1, b1), = found[:1]
    other = next(((x, y, a, b) for x, y, a, b in found[1:] if abs(a * b1 - b * a1) > 0.5), None)
    if other is None:
        return ((found[0][0] + found[1][0]) / 2, (found[0][1] + found[1][1]) / 2)
    x2, y2, a2, b2 = other
    t = ((x2 - x1) * b2 - (y2 - y1) * a2) / (a1 * b2 - b1 * a2)
    return (x1 + a1 * t, y1 + b1 * t)


def _fit_turn(found, directions):
    """The quarter turn that points the ports of a fitting along the runs leaving its node, or None."""
    want = sorted((round(dx), round(dy)) for dx, dy in directions)
    for k in range(4):
        got = sorted((round(dx), round(dy)) for dx, dy in _turn([(p[2], p[3]) for p in found], k * math.pi / 2))
        if got == want:
            return k * math.pi / 2
    return None


def _solid(ident, m, kind, mesh, plan):
    """A placed piece: its mesh in metres and `plan`, where its plan view goes (the view's point `origin_mm` at `at`,
    turned by `angle`, cut to `cut_mm` when a straight is cut)."""
    item = M.code_of(m)
    return {"id": ident, "tag": item["code"], "code": item["code"], "name": item["name"], "kind": kind,
            "discipline": "electrical", "level": "", "layer": ROLES["tray"], "mesh": mesh, "plan": plan}


def reducer_ports(m):
    """A central reducer: its two ends (y = 0 and the far side), outward, the wide end first."""
    ring = O.pairs(M.outlines()[M.code_of(m)["code"]]["plan"])
    Y = max(p[1] for p in ring)
    low = [p[0] for p in ring if p[1] < SIDE]
    high = [p[0] for p in ring if p[1] > Y - SIDE]
    ends = [(max(low) - min(low), ((max(low) + min(low)) / 2, 0.0, 0.0, -1.0)),
            (max(high) - min(high), ((max(high) + min(high)) / 2, Y, 0.0, 1.0))]
    return [p for _, p in sorted(ends, key=lambda e: -e[0])]


def _wide_turn(found, legs):
    """The quarter turn that points the wide end of a reducer (its first port) along the wider run."""
    wide = max(legs, key=lambda leg: leg[0]["width_mm"])[1]
    for k in range(4):
        (dx, dy), = _turn([found[0][2:]], k * math.pi / 2)
        if abs(dx - wide[0]) < 1e-6 and abs(dy - wide[1]) < 1e-6:
            return k * math.pi / 2
    return None


def _choice(legs):
    """(part, the run that sets the fitting, sizes) for the runs meeting at a node; None where they just run on."""
    if len(legs) == 2:
        (a, u), (b, v) = legs
        inline = abs(u[0] + v[0]) < 1e-6 and abs(u[1] + v[1]) < 1e-6
        if inline and a["width_mm"] == b["width_mm"] and a["line"] == b["line"]:
            return None
        if inline:
            big, small = sorted((a, b), key=lambda r: -r["width_mm"])
            return "reduction_central", big, {"small_width_mm": small["width_mm"]}
    main = max((r for r, _ in legs), key=lambda r: (r["line"] == "ladder", r["width_mm"]))
    return FITTING[len(legs)], main, {}


def _fitting(node, at, legs):
    """The fitting of a node, placed: (solid, {run id: where the run starts, metres})."""
    part, main, sizes = _choice(legs)
    m = _model(main["line"], part, main["width_mm"], main.get("rail_mm"), **sizes)
    found = reducer_ports(m) if part.startswith("reduction") else ports(m, len(legs))
    centre = _centre(found)
    angle = _wide_turn(found, legs) if part.startswith("reduction") else _fit_turn(found, [u for _, u in legs])
    if angle is None:
        raise ParameterError(f"node {node}: no {part} fits the directions of its runs")
    piece = M.piece(m)
    local = {"vertices": [[x - centre[0] / MM, y - centre[1] / MM, z] for x, y, z in piece["mesh"]["vertices"]],
             "faces": piece["mesh"]["faces"]}
    starts = {}
    for x, y, dx, dy in found:
        (px, py), = _turn([((x - centre[0]) / MM, (y - centre[1]) / MM)], angle)
        (ux, uy), = _turn([(dx, dy)], angle)
        run = next(r for r, u in legs if abs(u[0] - ux) < 1e-6 and abs(u[1] - uy) < 1e-6)
        starts[run["id"]] = (at[0] + px, at[1] + py)
    plan = {"at": list(at), "angle": angle, "origin_mm": list(centre), "cut_mm": None}
    return _solid(f"{node}:{part}", m, "tray_fitting", _placed(local, angle, at, main["z_m"]), plan), starts


def lengths(total_m, straight_m, shortest_m):
    """Full straights from the start, the cut piece last (next to the fitting); a cut piece shorter than `shortest_m`
    shares the last length with the full one before it."""
    full, rest = int(total_m // straight_m), total_m % straight_m
    if rest < 1e-3:
        return [straight_m] * full
    if rest < shortest_m and full:
        return [straight_m] * (full - 1) + [(straight_m + rest) / 2] * 2
    return [straight_m] * full + [rest]


def straight_mesh(m, length_m):
    """A straight of a model cut to `length_m`: its section as long, and only the rungs that fall inside."""
    found = M.solids()["models"].get(M.code_of(m)["code"])
    if not found:
        mesh = M.piece(m)["mesh"]
        full = max(v[0] for v in mesh["vertices"])
        return {"vertices": [[x * length_m / full, y, z] for x, y, z in mesh["vertices"]], "faces": mesh["faces"]}
    pieces = M.D.cut(found["pieces"], length_m * MM)
    return M.D.pieces_mesh(pieces, M.solids()["profiles"], 0.0, found.get("profile", ""))


def _trapeze(run, at, angle, rules, n):
    """A trapeze under the tray at `at`: the top of its strut at the underside, its rods outside the rails."""
    q = reference_sizes()["library"]
    outer = run["width_mm"] / MM + 2 * rules["rail_m"]
    mesh = H.trapeze(q, outer + 2 * rules["rod_clear_m"], rules["slab_m"] - run["z_m"])
    placed = _placed(mesh, angle, at, run["z_m"] - q["strut_m"] / 2)
    return {"id": f"S-{run['id']}-{n:02d}", "tag": "", "code": "", "name": "", "kind": "support", "discipline": "electrical",
            "level": "", "layer": ROLES["support"], "mesh": placed, "plan": None}


def _rods_free(run, at, u, rules, above):
    """Whether the rods of a trapeze at `at` clear every plan box (x0, y0, x1, y1) of a tray above."""
    reach = run["width_mm"] / MM / 2 + rules["rail_m"] + rules["rod_clear_m"]
    rods = [(at[0] - u[1] * k * reach, at[1] + u[0] * k * reach) for k in (-1, 1)]
    gap = rules["rod_clear_m"]
    return not any(x0 - gap < x < x1 + gap and y0 - gap < y < y1 + gap for x, y in rods for x0, y0, x1, y1 in above)


def _free_place(run, a, u, s, total, rules, above):
    """The place nearest `s` along the run whose rods clear the trays above, within half a span."""
    step = 0.05
    for k in range(int(rules["support_span_m"] / 2 / step) + 1):
        for t in ((s + k * step, s - k * step) if k else (s,)):
            if 0.0 <= t <= total and _rods_free(run, (a[0] + u[0] * t, a[1] + u[1] * t), u, rules, above):
                return t
    return s


def _supports(run, a, b, rules, above=()):
    total = math.dist(a, b)
    u = ((b[0] - a[0]) / total, (b[1] - a[1]) / total)
    first = min(rules["support_from_fitting_m"], total / 2)
    inner = max(total - 2 * first, 0.0)
    count = max(1, math.ceil(inner / rules["support_span_m"])) + 1 if inner > 0 else 1
    places = [first + inner * i / (count - 1) for i in range(count)] if count > 1 else [total / 2]
    places = [_free_place(run, a, u, s, total, rules, above) for s in places]
    angle = math.atan2(u[1], u[0])
    return [_trapeze(run, (a[0] + u[0] * s, a[1] + u[1] * s), angle, rules, i + 1) for i, s in enumerate(places)]


def _straights(run, a, b, rules):
    total = math.dist(a, b)
    u = ((b[0] - a[0]) / total, (b[1] - a[1]) / total)
    angle, line = math.atan2(u[1], u[0]), run["line"]
    m = _model(line, "straight", run["width_mm"], run.get("rail_mm"))
    found, s = [], 0.0
    for i, piece in enumerate(lengths(total, rules["straight_m"], rules["shortest_cut_m"])):
        mesh = straight_mesh(m, piece)
        half = max(v[1] for v in mesh["vertices"]) / 2
        mesh = {"vertices": [[x, y - half, z] for x, y, z in mesh["vertices"]], "faces": mesh["faces"]}
        start = (a[0] + u[0] * s, a[1] + u[1] * s)
        cut = abs(piece - rules["straight_m"]) > 1e-6
        plan = {"at": list(start), "angle": angle, "origin_mm": [0.0, half * MM], "cut_mm": piece * MM if cut else None}
        solid = _solid(f"{run['id']}-{i + 1:02d}", m, "tray_straight", _placed(mesh, angle, start, run["z_m"]), plan)
        if cut:
            solid["tag"] = f"{solid['code']} L={round(piece * MM)}"
        found.append(solid)
        s += piece
    return found


def plan_boxes(solids):
    """The plan boxes (x0, y0, x1, y1) of the trays among `solids`: what the rods of a tier below must clear."""
    boxes = []
    for s in solids:
        if s["kind"].startswith("tray"):
            v = s["mesh"]["vertices"]
            boxes.append((min(p[0] for p in v), min(p[1] for p in v), max(p[0] for p in v), max(p[1] for p in v)))
    return boxes


def _legs(nodes, runs):
    """{node: [(run, outward unit direction)]}."""
    legs = {}
    for r in runs:
        (x0, y0), (x1, y1) = nodes[r["from"]], nodes[r["to"]]
        d = math.hypot(x1 - x0, y1 - y0)
        legs.setdefault(r["from"], []).append((r, ((x1 - x0) / d, (y1 - y0) / d)))
        legs.setdefault(r["to"], []).append((r, ((x0 - x1) / d, (y0 - y1) / d)))
    return legs


def _reach(node, at, items, run_id):
    """How far from its node a fitting's port for `run_id` lies (metres); 0 where the runs just run on."""
    if len(items) == 1 or _choice(items) is None:
        return 0.0
    return math.dist(at, _fitting(node, at, items)[1][run_id])


def _clear_reducers(nodes, runs):
    """The nodes with every in-line change of width moved off the fitting next to it, so the reducer starts where the
    fitting's arm ends (a change of width inside the arm of a fitting would put the reducer inside it)."""
    nodes = dict(nodes)
    for _ in range(len(runs)):
        legs, moved = _legs(nodes, runs), False
        for r in runs:
            for near, far in ((r["from"], r["to"]), (r["to"], r["from"])):
                items = legs[far]
                if len(items) != 2 or _choice(items) is None or _choice(items)[0] != "reduction_central":
                    continue
                if len(legs[near]) == 1 or _choice(legs[near]) is None:
                    continue
                need = _reach(near, nodes[near], legs[near], r["id"]) + _reach(far, nodes[far], items, r["id"])
                gap = math.dist(nodes[near], nodes[far])
                if gap < need - 1e-6:
                    u = ((nodes[far][0] - nodes[near][0]) / gap, (nodes[far][1] - nodes[near][1]) / gap)
                    nodes[far] = (nodes[near][0] + u[0] * need, nodes[near][1] + u[1] * need)
                    moved = True
        if not moved:
            return nodes
    return nodes


def assemble(nodes, runs, rules, above=()):
    """Fittings at the nodes, the straights between them and the trapezes under them, as solids in metres; the rods
    clear the plan boxes `above` of the trays of a tier above (`plan_boxes`). A change of width that falls within the
    arm of a fitting moves to the end of the arm."""
    nodes = _clear_reducers(nodes, runs)
    legs = _legs(nodes, runs)
    solids, ends = [], {}
    for node, items in legs.items():
        if len(items) == 1 or _choice(items) is None:
            ends.update({(r["id"], node): nodes[node] for r, _ in items})
            continue
        solid, starts = _fitting(node, nodes[node], items)
        solids.append(solid)
        ends.update({(rid, node): at for rid, at in starts.items()})
    for r in runs:
        a, b = ends[(r["id"], r["from"])], ends[(r["id"], r["to"])]
        if math.dist(a, b) > 1e-6:
            solids += _straights(r, a, b, rules) + _supports(r, a, b, rules, above)
    return solids
