"""Corners and rooms of the recognised walls. Pure; lengths in metres.

Ported from EPC-291 (`epc_draw.arch.recognizers.tidy`, `rooms` and `room_names`, ADR 0006). An end of a wall that stops
short of another wall across it, or runs a little past it, is brought to that wall's axis, so the corner or the T closes.
The rooms are the spaces the walls close: the walls and their openings, shut across, are drawn on a grid, the outside is
flooded from the edge, and what stays dry is a room, with its area, a point inside it to write it and the name written
inside it on the plan.
"""
import math
import re
from dataclasses import dataclass

import numpy as np

from drawingharness.modules.architecture_recognition.domain import Axis, Wall, angle, gap

NOT_A_NAME = re.compile(r"^[\d\s.,:;/xX±+\-–m²³%'\"°()]*$")  # figures, areas and dimensions are not names


@dataclass(frozen=True)
class Text:
    at: tuple
    value: str


@dataclass(frozen=True)
class RoomSettings:
    join_reach_factor: float  # an end this many thicknesses from another wall joins it
    cells_per_wall: int  # grid cells across the thickness of a wall
    max_cells: int  # cells along the longer side of the grid, at most
    min_area_m2: float  # a closed space smaller than this is not a room


@dataclass(frozen=True)
class Room:
    id: str
    name: str
    area_m2: float
    label: tuple  # a point well inside the room


def _point(axis, t, o):
    return t * axis.d[0] + o * axis.n[0], t * axis.d[1] + o * axis.n[1]


def close_joins(walls, thickness, reach_factor):
    """The walls with each end that falls short of, or runs past, a wall across it moved onto that wall's axis."""
    reach = reach_factor * thickness
    items = []
    for w in walls:
        theta = angle(w.a, w.b)
        axis = Axis(theta)
        t0, t1 = sorted((axis.t(w.a), axis.t(w.b)))
        items.append([theta, axis.o(w.a), t0, t1, w])
    for item in items:
        axis = Axis(item[0])
        for end in (2, 3):
            best = None
            for other in items:
                if other is item or gap(other[0], item[0]) < 60.0:
                    continue
                cross = Axis(other[0])
                p = _point(axis, item[end], item[1])
                rate = axis.d[0] * cross.n[0] + axis.d[1] * cross.n[1]
                if abs(rate) < 1e-9:
                    continue
                t_hit = item[end] + (other[1] - cross.o(p)) / rate
                along = cross.t(_point(axis, t_hit, item[1]))
                if other[2] - reach <= along <= other[3] + reach and abs(t_hit - item[end]) <= reach and (best is None or abs(t_hit - item[end]) < best[0]):
                    best = (abs(t_hit - item[end]), t_hit)
            if best is not None:
                item[end] = best[1]
    out = []
    for theta, offset, t0, t1, w in items:
        axis = Axis(theta)
        out.append(Wall(w.id, axis.at(t0, offset), axis.at(t1, offset), w.thickness, w.reason))
    return tuple(out)


def _band(xs, ys, a, b, half, extend):
    """Cells within ``half`` of the segment a-b, the segment lengthened ``extend`` at both ends."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    span = math.hypot(dx, dy) or 1.0
    ux, uy = dx / span, dy / span
    t = (xs - a[0]) * ux + (ys - a[1]) * uy
    o = -(xs - a[0]) * uy + (ys - a[1]) * ux
    return (t >= -extend) & (t <= span + extend) & (np.abs(o) <= half)


def _flood(free, seed):
    """Cells of ``free`` connected to the cells of ``seed`` (4-neighbours)."""
    reached = seed & free
    while True:
        grown = reached.copy()
        grown[1:, :] |= reached[:-1, :]
        grown[:-1, :] |= reached[1:, :]
        grown[:, 1:] |= reached[:, :-1]
        grown[:, :-1] |= reached[:, 1:]
        grown &= free
        if (grown == reached).all():
            return reached
        reached = grown


def find_rooms(walls, openings, thickness, texts, s):
    """The rooms the walls close, with the openings shut across, each named by the texts written inside it."""
    if len(walls) < 3:
        return ()
    xs_all = [c for w in walls for c in (w.a[0], w.b[0])]
    ys_all = [c for w in walls for c in (w.a[1], w.b[1])]
    pad = 3 * thickness
    x0, y0, x1, y1 = min(xs_all) - pad, min(ys_all) - pad, max(xs_all) + pad, max(ys_all) + pad
    cell = max(thickness / s.cells_per_wall, max(x1 - x0, y1 - y0) / s.max_cells)
    cols, rows = int((x1 - x0) / cell) + 1, int((y1 - y0) / cell) + 1
    xs, ys = np.meshgrid(x0 + (np.arange(cols) + 0.5) * cell, y0 + (np.arange(rows) + 0.5) * cell)
    solid = np.zeros((rows, cols), dtype=bool)
    half = max(thickness / 2, cell)
    for w in walls:
        solid |= _band(xs, ys, w.a, w.b, max(w.thickness / 2, cell), 0.5 * thickness)
    for o in openings:  # a door or a window closes its room
        axis = Axis(o.theta)
        a = (o.centre[0] - axis.d[0] * o.width / 2, o.centre[1] - axis.d[1] * o.width / 2)
        b = (o.centre[0] + axis.d[0] * o.width / 2, o.centre[1] + axis.d[1] * o.width / 2)
        solid |= _band(xs, ys, a, b, half, 0.5 * thickness)
    free = ~solid
    edge = np.zeros_like(free)
    edge[0, :] = edge[-1, :] = edge[:, 0] = edge[:, -1] = True
    free &= ~_flood(free, edge)
    found = []
    while free.any():
        seed = np.zeros_like(free)
        seed[tuple(np.argwhere(free)[0])] = True
        room = _flood(free, seed)
        free &= ~room
        area = float(room.sum()) * cell * cell
        if area < s.min_area_m2:
            continue
        found.append((room, area))
    found.sort(key=lambda m: (-float(ys[m[0]].mean()), float(xs[m[0]].mean())))  # from the top, then from the left
    return tuple(_room(i, room, area, xs, ys, (x0, y0, cell), texts) for i, (room, area) in enumerate(found, start=1))


def _room(number, room, area, xs, ys, grid, texts):
    """A closed space as a Room: a cell near its middle to write it and the texts inside it, in reading order."""
    x0, y0, cell = grid
    r, c = np.argwhere(room).T
    mid_r, mid_c = int(np.median(r)), int(np.median(c))
    if not room[mid_r, mid_c]:
        i = int(np.argmin((r - mid_r) ** 2 + (c - mid_c) ** 2))
        mid_r, mid_c = int(r[i]), int(c[i])
    held = [t for t in texts if not NOT_A_NAME.match(t.value) and _cell_of(t.at, x0, y0, cell, room)]
    held.sort(key=lambda t: (-round(t.at[1] / cell), t.at[0]))  # lines from the top, words from the left
    label = (round(float(xs[mid_r, mid_c]), 3), round(float(ys[mid_r, mid_c]), 3))
    return Room(f"R{number}", " ".join(t.value.strip() for t in held), round(area, 2), label)


def _cell_of(p, x0, y0, cell, room):
    c, r = int((p[0] - x0) / cell), int((p[1] - y0) / cell)
    return 0 <= r < room.shape[0] and 0 <= c < room.shape[1] and bool(room[r, c])
