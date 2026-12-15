"""Routing over the drawn network and sizing of every tray and conduit. Pure.

Ported from EPC-291 (`epc_draw.plan.routing`, `sizing`, `occupancy`, ADR 0006): the shortest way from the origin to the
destination through the declared stops; a conduit carries one circuit and is blocked for the others, a tray takes them
all; a plenum adds its height once to every circuit that goes through it. Each container takes the smallest size whose
free section holds its cables within the fill limit.
"""
import heapq
import math
from dataclasses import dataclass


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


def containers(stretches, nodes, results, cables_of, sizing):
    """Every stretch that carries circuits, with its cables and the size that holds them."""
    size = lengths(nodes, stretches)
    carried = {}
    for r in results:
        for sid in r.stretches:
            carried.setdefault(sid, []).append(r.circuit)
    found = []
    for s in stretches:
        circuits = tuple(carried.get(s.id, ()))
        if not circuits:
            continue
        cables = tuple(d for c in circuits for d in cables_of[c])
        chosen, used, limit, fits = size_container(s.kind, cables, sizing)
        status = "over" if not fits else "near" if used > limit * sizing.near_ratio else "ok"
        found.append(Container(s.id, s.kind, round(size[s.id], 3), circuits, cables, chosen, round(used, 1), limit, status))
    return tuple(found)
