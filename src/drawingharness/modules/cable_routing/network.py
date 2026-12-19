"""A tray network with the fewest trays and fittings, from a source and the loads it feeds (CHG-053). Pure.

    rows(loads, axis, tolerance)               -> the loads grouped in rows along `axis`
    generate(source, loads, obstacles, rules)  -> Network: straight runs, the fittings they make, each load's tap
    build(nodes, networks, obstacles, rules)   -> (nodes, stretches) of `cable-routing`: the trays of every network
                                                  generated, split at the taps, and a conduit drop to each load

How an installer lays it out: the loads in line form a row, and each row gets ONE straight run under it; one spine
square to the rows joins them and the source. The spine may stand at the source, at an end of a row or past the far
ends of the rows, so the rows meet it with an elbow instead of a tee; a row closer to the source line than
`share_m` runs on that line, so the feed and the row share one straight instead of two parallel trays. A run never
lies on an existing raceway or an access ladder (`shared.trays.existing`): a row moves beside it; crossing one square
costs `crossing_cost_m`. Of every layout the one of least cost is kept: metres of tray, `fitting_cost_m` per fitting,
and the drops from the run to the loads. Runs are square to the axes of the plan.

`rules`: row_tolerance_m, width_m (the band kept clear), gap_m (beside an obstacle), share_m, fitting_cost_m,
crossing_cost_m, drop_cost (per metre of drop); optional merge_m (parallel lines of tray closer than this become one,
except a line through a source) and min_spacing_m (the least spacing of two nodes on a line: the real length of a
part). All are the project's: nothing here is a design value.
"""
import math
from dataclasses import dataclass

from drawingharness.core.errors import ParameterError
from drawingharness.modules.cable_routing.parameters import Node, Stretch
from drawingharness.shared.trays import existing

FITTINGS = {2: "elbow", 3: "tee", 4: "cross"}


@dataclass(frozen=True)
class Network:
    runs: tuple  # ((x0, y0), (x1, y1)) metres: the straight runs, split only where they meet
    fittings: tuple  # ((x, y), "elbow" | "tee" | "cross")
    taps: tuple  # (load id, (x, y) on its run, drop metres)
    length_m: float
    crossings: int  # square crossings of existing raceways
    cost: float


def rows(loads, axis, tolerance):
    """The loads (id, x, y) in rows along `axis` ("x": rows run along x): a load joins a row when its other coordinate
    lies within `tolerance` of the row's last one."""
    across = 1 if axis == "x" else 0
    found = []
    for load in sorted(loads, key=lambda q: q[1 + across]):
        if found and load[1 + across] - found[-1][-1][1 + across] <= tolerance:
            found[-1].append(load)
        else:
            found.append([load])
    return found


def _point(axis, along, across):
    return (along, across) if axis == "x" else (across, along)


def _blocked(a, b, obstacles, rules):
    """(refused, square crossings) of a straight band from a to b against the obstacles."""
    if math.dist(a, b) < 1e-9:
        return False, 0
    found = existing.check({"r": existing.band(a, b, rules["width_m"])}, obstacles, rules["gap_m"])
    return any(c.kind in ("on_top", "access") for c in found), sum(c.kind == "crossing" for c in found)


def _row_lines(row, axis, source, obstacles, rules):
    """Where the run of a row may lie across the axis: under the loads, on the source line when close, or beside an
    obstacle in the way."""
    across = 1 if axis == "x" else 0
    middle = sum(q[1 + across] for q in row) / len(row)
    shared = [source[across]] if abs(source[across] - middle) <= rules["share_m"] else []
    options = [middle]
    half = rules["width_m"] / 2 + rules["gap_m"] + 1e-3
    for ob in obstacles:
        values = [p[across] for p in ob.outline]
        options += [min(values) - half, max(values) + half]
    return shared + sorted(set(options) - set(shared), key=lambda v: abs(v - middle))


def _segments(axis, source, row_lines, spine_at):
    """The straight runs of one layout: each row from the spine to its farthest load, the spine, the feed."""
    along, across = (0, 1) if axis == "x" else (1, 0)
    runs = []
    for line, row in row_lines:
        values = [q[1 + along] for q in row] + [spine_at]
        runs.append((_point(axis, min(values), line), _point(axis, max(values), line)))
    levels = [line for line, _ in row_lines] + [source[across]]
    runs.append((_point(axis, spine_at, min(levels)), _point(axis, spine_at, max(levels))))
    if abs(source[along] - spine_at) > 1e-9:
        runs.append((_point(axis, source[along], source[across]), _point(axis, spine_at, source[across])))
    return _merge([r for r in runs if math.dist(*r) > 1e-9])


def _merge(runs):
    """Runs on one line that overlap or touch become one run (a feed on the line of a row is that row's straight)."""
    lines = {}
    for a, b in runs:
        flat = abs(a[1] - b[1]) < 1e-9
        key = ("h", round(a[1], 9)) if flat else ("v", round(a[0], 9))
        k = 0 if flat else 1
        lines.setdefault(key, []).append(sorted((a[k], b[k])))
    merged = []
    for (kind, at), spans in lines.items():
        spans.sort()
        current = list(spans[0])
        for lo, hi in spans[1:] + [[math.inf, math.inf]]:
            if lo <= current[1] + 1e-9:
                current[1] = max(current[1], hi)
                continue
            merged.append(((current[0], at), (current[1], at)) if kind == "h" else ((at, current[0]), (at, current[1])))
            current = [lo, hi]
    return merged


def _split(runs):
    """The runs cut where another run starts, ends or crosses them, and the points where runs meet."""
    points = {p for r in runs for p in r}
    for a in runs:
        for b in runs:
            hit = _meet(a, b)
            if hit:
                points.add(hit)
    pieces = []
    for a, b in runs:
        on = sorted((p for p in points if _on(p, a, b)), key=lambda p: math.dist(a, p))
        pieces += [(p, q) for p, q in zip(on, on[1:]) if math.dist(p, q) > 1e-9]
    return pieces


def _on(p, a, b):
    return abs(math.dist(a, p) + math.dist(p, b) - math.dist(a, b)) < 1e-7


def _meet(a, b):
    """Where an axis-parallel run crosses a square one, or None."""
    (a0, a1), (b0, b1) = a, b
    if abs(a0[1] - a1[1]) < 1e-9 and abs(b0[0] - b1[0]) < 1e-9:
        p = (b0[0], a0[1])
    elif abs(a0[0] - a1[0]) < 1e-9 and abs(b0[1] - b1[1]) < 1e-9:
        p = (a0[0], b0[1])
    else:
        return None
    return p if _on(p, a0, a1) and _on(p, b0, b1) else None


def _fittings(pieces):
    """The fittings where pieces meet: two at an angle an elbow, three a tee, four a cross; two in line run on."""
    ends = {}
    for a, b in pieces:
        ends.setdefault(_key(a), []).append(_unit(a, b))
        ends.setdefault(_key(b), []).append(_unit(b, a))
    found = []
    for p, dirs in ends.items():
        if len(dirs) == 2 and abs(dirs[0][0] + dirs[1][0]) < 1e-6 and abs(dirs[0][1] + dirs[1][1]) < 1e-6:
            continue
        if len(dirs) >= 2:
            found.append((p, FITTINGS[min(len(dirs), 4)]))
    return found


def _key(p):
    return (round(p[0], 6), round(p[1], 6))


def _unit(a, b):
    d = math.dist(a, b)
    return ((b[0] - a[0]) / d, (b[1] - a[1]) / d)


def _taps(row_lines, axis):
    along, across = (0, 1) if axis == "x" else (1, 0)
    return [(q[0], _point(axis, q[1 + along], line), abs(q[1 + across] - line)) for line, row in row_lines for q in row]


def _layout(axis, source, row_lines, spine_at, obstacles, rules):
    """The network of one choice of row lines and spine, with its cost (infinite when a run lies on an obstacle)."""
    pieces = _split(_segments(axis, source, row_lines, spine_at))
    crossings = 0
    for a, b in pieces:
        refused, crossed = _blocked(a, b, obstacles, rules)
        if refused:
            return None
        crossings += crossed
    fittings = _fittings(pieces)
    taps = _taps(row_lines, axis)
    length = sum(math.dist(a, b) for a, b in pieces)
    cost = (length + rules["fitting_cost_m"] * len(fittings) + rules["crossing_cost_m"] * crossings
            + rules["drop_cost"] * sum(t[2] for t in taps))
    return Network(tuple(pieces), tuple(fittings), tuple(taps), round(length, 3), crossings, cost)


def _choose_lines(grouped, axis, source, obstacles, rules):
    """The line of each row: the cheapest one on which the row's own run lies clear of the obstacles."""
    along, across = (0, 1) if axis == "x" else (1, 0)
    chosen = []
    for row in grouped:
        values = [q[1 + along] for q in row]
        for line in _row_lines(row, axis, source, obstacles, rules):
            a, b = _point(axis, min(values), line), _point(axis, max(values), line)
            if not _blocked(a, b, obstacles, rules)[0]:
                chosen.append((line, row))
                break
        else:
            return None
    return chosen


def _spines(grouped, axis, source, obstacles, reach):
    """Where the spine may stand along the axis: at the source, at the ends of the rows, past their far ends, or
    beside an obstacle in its way."""
    along = 0 if axis == "x" else 1
    values = [q[1 + along] for row in grouped for q in row]
    ends = [v for row in grouped for v in (min(q[1 + along] for q in row), max(q[1 + along] for q in row))]
    beside = [v for ob in obstacles for v in (min(p[along] for p in ob.outline) - reach, max(p[along] for p in ob.outline) + reach)]
    return sorted({source[along], *ends, min(values) - reach, max(values) + reach, *beside})


def generate(source, loads, obstacles, rules):
    """The cheapest network that feeds every load (id, x, y) from `source` (x, y), rows along x or along y."""
    best = None
    for axis in ("x", "y"):
        grouped = rows(loads, axis, rules["row_tolerance_m"])
        lines = _choose_lines(grouped, axis, source, obstacles, rules)
        if lines is None:
            continue
        for spine_at in _spines(grouped, axis, source, obstacles, rules["width_m"] / 2 + rules["gap_m"] + 1e-3):
            found = _layout(axis, source, lines, spine_at, obstacles, rules)
            if found and (best is None or found.cost < best.cost - 1e-9):
                best = found
    return best


def _cut_at(runs, points):
    """The runs cut at every point that lies inside one of them."""
    pieces = []
    for a, b in runs:
        on = sorted({a, b, *(p for p in points if _on(p, a, b))}, key=lambda p: math.dist(a, p))
        pieces += [(p, q) for p, q in zip(on, on[1:]) if math.dist(p, q) > 1e-9]
    return pieces


class _Points:
    """Node ids of plan points: a declared node where one stands, a new point node elsewhere."""
    def __init__(self, nodes):
        self.ids = {_key((n.x_m, n.y_m)): n.id for n in nodes}
        self.new = []

    def id(self, p, prefix):
        key = _key(p)
        if key not in self.ids:
            ident = f"{prefix}-P{len(self.new) + 1}"
            self.ids[key] = ident
            self.new.append(Node(ident, "point", p[0], p[1], 0.0))
        return self.ids[key]


def _clusters(values, reach, anchors):
    """{value: the value it moves to}: values closer than `reach` in a chain join, on an anchor when one is among them
    (a line through a source never moves), else on the value carrying the most tray."""
    moved, group = {}, []
    for v in sorted(values) + [math.inf]:
        if group and v - group[-1] > reach:
            fixed = [g for g in group if any(abs(g - a) < 1e-9 for a in anchors)]
            target = fixed[0] if fixed else max(group, key=lambda g: (values[g], -g))
            moved.update({g: target for g in group})
            group = []
        group.append(v)
    return moved


def _snap(runs, sources, merge_m):
    """Close parallel lines of tray become one line (CHG-061): (move point, runs moved and merged)."""
    across = {"h": {}, "v": {}}
    for a, b in runs:
        kind, at = ("h", round(a[1], 9)) if abs(a[1] - b[1]) < 1e-9 else ("v", round(a[0], 9))
        across[kind][at] = across[kind].get(at, 0.0) + math.dist(a, b)
    ys = _clusters(across["h"], merge_m, [s[1] for s in sources]) if merge_m else {}
    xs = _clusters(across["v"], merge_m, [s[0] for s in sources]) if merge_m else {}

    def move(p):
        return xs.get(round(p[0], 9), p[0]), ys.get(round(p[1], 9), p[1])
    return move, _merge([(move(a), move(b)) for a, b in runs if math.dist(move(a), move(b)) > 1e-9])


def _gather(taps, pieces, min_spacing_m):
    """Taps closer than `min_spacing_m` to a fitting or to an earlier tap on the same line go to that point, so no part
    is shorter than the least spacing of two nodes (CHG-061)."""
    fixed = [p for piece in pieces for p in piece]
    gathered = {}
    for load, tap in sorted(taps.items()):
        near = [q for q in fixed + list(gathered.values())
                if (abs(q[0] - tap[0]) < 1e-9 or abs(q[1] - tap[1]) < 1e-9) and 1e-9 < math.dist(q, tap) < min_spacing_m]
        gathered[load] = min(near, key=lambda q: math.dist(q, tap)) if near else tap
    return gathered


def _trim(pieces, keep):
    """Pieces that end nowhere (not at a tap, a source or another piece) are cut back: no tray goes and comes back."""
    pieces = list(pieces)
    while True:
        degree = {}
        for a, b in pieces:
            for p in (a, b):
                degree[_key(p)] = degree.get(_key(p), 0) + 1
        loose = [(a, b) for a, b in pieces if any(degree[_key(p)] == 1 and _key(p) not in keep for p in (a, b))]
        if not loose:
            return pieces
        pieces = [x for x in pieces if x not in loose]


def build(nodes, networks, obstacles, rules):
    """The nodes and stretches of every network (source id, [load ids]) generated, laid as ONE tray network: the runs of
    all of them merged where they share a line, close lines joined, taps gathered, dead ends cut; the trays split at
    the taps of the loads, and a conduit from each tap to its load (none where the load stands on the tray)."""
    at = {n.id: n for n in nodes}
    points, stretches, runs, taps, sources = _Points(nodes), [], [], {}, []
    for i, (source, loads) in enumerate(networks):
        found = generate((at[source].x_m, at[source].y_m), [(q, at[q].x_m, at[q].y_m) for q in loads], obstacles, rules)
        if found is None:
            raise ParameterError(f"cable-routing.generate: network N{i + 1} from {source} finds no layout clear of what is built")
        runs += found.runs
        taps.update({load: tap for load, tap, _ in found.taps})
        sources.append((at[source].x_m, at[source].y_m))
    move, merged = _snap(runs, sources, rules.get("merge_m", 0.0))
    taps = {load: move(tap) for load, tap in taps.items()}
    pieces = _split(merged)
    taps = _gather(taps, pieces, rules.get("min_spacing_m", 0.0)) if rules.get("min_spacing_m") else taps
    keep = {_key(p) for p in [*taps.values(), *sources]}
    for k, (a, b) in enumerate(_trim(_cut_at(pieces, taps.values()), keep)):
        stretches.append(Stretch(f"N1-T{k + 1}", points.id(a, "N1"), points.id(b, "N1"), "tray"))
    for k, (load, tap) in enumerate(sorted(taps.items())):
        here = points.id(tap, "N1")
        if here != load:
            stretches.append(Stretch(f"N1-D{k + 1}", here, load, "conduit"))
    return tuple(nodes) + tuple(points.new), tuple(stretches)
