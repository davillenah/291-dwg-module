"""Routing over the drawn network and sizing of every tray and conduit. Pure.

Ported from EPC-291 (`epc_draw.plan.routing`, `sizing`, `occupancy`, ADR 0006): the shortest way from the origin to the
destination through the declared stops; a conduit carries one circuit and is blocked for the others, a tray takes them
all; a plenum adds its height once to every circuit that goes through it. Each container takes the smallest size whose
free section holds its cables within the fill limit; a tray split into compartments takes the smallest size in which
every compartment holds its own cables within the limit, over its share of the width. Two trays that cross in plan
without meeting at a node must be far enough apart in height.
"""
import heapq
import math
from dataclasses import dataclass

from drawingharness.shared import trays


@dataclass(frozen=True)
class RouteResult:
    circuit: str
    found: bool
    stretches: tuple
    length_m: float
    rise_m: float


@dataclass(frozen=True)
class Container:
    stretch: str
    kind: str
    length_m: float
    circuits: tuple
    cables_mm: tuple
    size: tuple  # (width, useful height) of a tray, (diameter,) of a conduit
    used_pct: float
    limit_pct: float
    status: str  # ok, near, over (even the largest size does not hold them)
    compartments: tuple = ()  # ((id, circuits, used %), ...) of a tray split into compartments


@dataclass(frozen=True)
class Crossing:
    upper: str
    lower: str
    at_m: tuple
    gap_m: float
    ok: bool


@dataclass(frozen=True)
class Misplaced:
    circuit: str
    stretch: str
    compartment: str  # the compartment the circuit asked for, empty when none


def lengths(nodes, stretches):
    at = {n.id: (n.x_m, n.y_m) for n in nodes}
    return {s.id: math.dist(at[s.start], at[s.end]) for s in stretches}


def _shortest(adjacency, start, end, usable):
    best, came, queue = {start: 0.0}, {}, [(0.0, start)]
    while queue:
        distance, node = heapq.heappop(queue)
        if node == end:
            break
        if distance > best.get(node, math.inf):
            continue
        for nxt, stretch, length in sorted(adjacency.get(node, ())):
            if not usable(stretch):
                continue
            candidate = distance + length
            if candidate < best.get(nxt, math.inf) - 1e-12:
                best[nxt], came[nxt] = candidate, (node, stretch)
                heapq.heappush(queue, (candidate, nxt))
    if end not in best:
        return None
    path, node = [], end
    while node != start:
        node, stretch = came[node]
        path.append(stretch)
    return path[::-1]


def route(nodes, stretches, routes):
    """The way of every circuit, in the order given; a conduit already used by another circuit is not usable."""
    size = lengths(nodes, stretches)
    by_id = {s.id: s for s in stretches}
    adjacency = {}
    for s in stretches:
        adjacency.setdefault(s.start, []).append((s.end, s.id, size[s.id]))
        adjacency.setdefault(s.end, []).append((s.start, s.id, size[s.id]))
    rises = {n.id: n.rise_m for n in nodes if n.kind == "plenum"}
    taken, results = {s.id: set() for s in stretches}, []
    for r in routes:
        usable = lambda sid, tag=r.circuit: not (by_id[sid].kind == "conduit" and taken[sid] - {tag})  # noqa: E731
        stops, path = [r.start, *r.via, r.end], []
        for a, b in zip(stops, stops[1:]):
            leg = _shortest(adjacency, a, b, usable)
            if leg is None:
                path = None
                break
            path += [sid for sid in leg if sid not in path]
        if path is None:
            results.append(RouteResult(r.circuit, False, (), 0.0, 0.0))
            continue
        for sid in path:
            taken[sid].add(r.circuit)
        visited = {r.start} | {n for sid in path for n in (by_id[sid].start, by_id[sid].end)}
        rise = sum(rises.get(n, 0.0) for n in visited)
        results.append(RouteResult(r.circuit, True, tuple(path), round(sum(size[s] for s in path) + rise, 3), rise))
    return tuple(results)


def cable_mm(section_mm2, sizing):
    """Outside diameter of the cable of a section: the nearest section of the table at or above it."""
    if not section_mm2:
        return sizing.default_cable_mm
    return next((d for s, d in sizing.cable_mm_by_section if s >= section_mm2), sizing.cable_mm_by_section[-1][1])


def _area(d):
    return math.pi * d * d / 4


def size_container(kind, cables, sizing):
    """The smallest size that holds the cables within the limit: (size, used %, limit %, fits)."""
    if kind == "tray":
        options, limit = [(w, h) for w, h in sizing.tray_sizes], sizing.tray_fill_pct
        section = lambda size: size[0] * size[1]  # noqa: E731
    else:
        options = [(d,) for d in sizing.conduit_mm]
        limit = sizing.conduit_fill_pct["1" if len(cables) <= 1 else "2" if len(cables) == 2 else "many"]
        section = lambda size: _area(size[0])  # noqa: E731
    used_area = sum(_area(d) for d in cables)
    for size in options:
        used = used_area / section(size) * 100
        if used <= limit:
            return size, used, limit, True
    return options[-1], used_area / section(options[-1]) * 100, limit, False


def size_compartments(shares, cables, sizing):
    """The smallest tray in which every compartment holds its cables: (size, [used % each], limit %, fits).

    `shares` are the shares of the width, `cables` the diameters in each compartment, in the same order."""
    limit = sizing.tray_fill_pct

    def used(size):
        return [sum(_area(d) for d in group) / (size[0] * share * size[1]) * 100 for share, group in zip(shares, cables)]

    for size in sizing.tray_sizes:
        if max(used(size)) <= limit:
            return size, used(size), limit, True
    return sizing.tray_sizes[-1], used(sizing.tray_sizes[-1]), limit, False


def _sorted_into(stretch, circuits, compartment_of):
    """The cables of each compartment of a tray, and the circuits that name no compartment of it."""
    names = [c for c, _ in stretch.compartments]
    groups = {c: [] for c in names}
    misplaced = []
    for circuit in circuits:
        wanted = compartment_of.get(circuit, "")
        if wanted not in groups:
            misplaced.append(Misplaced(circuit, stretch.id, wanted))
            continue
        groups[wanted].append(circuit)
    return groups, misplaced


def _compartment_container(s, length, circuits, compartment_of, cables_of, sizing):
    groups, misplaced = _sorted_into(s, circuits, compartment_of)
    shares = [share for _, share in s.compartments]
    cables = [[d for c in groups[name] for d in cables_of[c]] for name, _ in s.compartments]
    chosen, used, limit, fits = size_compartments(shares, cables, sizing)
    worst = max(used)
    status = "over" if not fits else "near" if worst > limit * sizing.near_ratio else "ok"
    detail = tuple((name, tuple(groups[name]), round(u, 1)) for (name, _), u in zip(s.compartments, used))
    container = Container(s.id, s.kind, round(length, 3), circuits, tuple(d for group in cables for d in group), chosen,
                          round(worst, 1), limit, status, detail)
    return container, misplaced


def containers(stretches, nodes, results, cables_of, sizing, compartment_of=None):
    """Every stretch that carries circuits, with its cables and the size that holds them."""
    size = lengths(nodes, stretches)
    carried = {}
    for r in results:
        for sid in r.stretches:
            carried.setdefault(sid, []).append(r.circuit)
    found, misplaced = [], []
    for s in stretches:
        circuits = tuple(carried.get(s.id, ()))
        if not circuits:
            continue
        if s.compartments:
            container, wrong = _compartment_container(s, size[s.id], circuits, compartment_of or {}, cables_of, sizing)
            found.append(container)
            misplaced += wrong
            continue
        cables = tuple(d for c in circuits for d in cables_of[c])
        chosen, used, limit, fits = size_container(s.kind, cables, sizing)
        status = "over" if not fits else "near" if used > limit * sizing.near_ratio else "ok"
        found.append(Container(s.id, s.kind, round(size[s.id], 3), circuits, cables, chosen, round(used, 1), limit, status))
    return tuple(found), tuple(misplaced)


def crossings(nodes, stretches, z_of, min_gap_m):
    """Every pair of trays that cross in plan without sharing a node, with the gap between their heights."""
    at = {n.id: (n.x_m, n.y_m) for n in nodes}
    runs = [s for s in stretches if s.kind == "tray"]
    found = []
    for i, a in enumerate(runs):
        for b in runs[i + 1:]:
            if {a.start, a.end} & {b.start, b.end}:
                continue
            pa = [(*at[a.start], z_of(a)), (*at[a.end], z_of(a))]
            pb = [(*at[b.start], z_of(b)), (*at[b.end], z_of(b))]
            for c in trays.crossings(pa, pb, min_gap_m):
                upper, lower = (a, b) if c["upper"] == "a" else (b, a)
                found.append(Crossing(upper.id, lower.id, tuple(round(v, 3) for v in c["at"]), round(c["gap"], 3), c["ok"]))
    return tuple(found)
