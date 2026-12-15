"""The plan on an IRAM sheet: the rooms, openings, symbols and tags turned into paper lines and texts at one scale.

Pure: the coordinates come from the placed rooms, the scale and the free zone of the sheet. Paper millimetres, origin
upper left, y down (the plan's y grows upwards, so it is turned over).
"""
import math
from dataclasses import dataclass

from drawingharness.shared.diagrams.scene import Line, Text

MM_PER_M = 1000.0
WALL_ROLE, OPENING_ROLE, LABEL_ROLE, TAG_ROLE = ("plan.architecture-walls", "plan.architecture-openings",
                                                 "plan.architecture-labels", "plan.plan-tag")
DEVICE_ROLES = {"luminaire": "plan.electrical-luminaire", "socket": "plan.electrical-socket-general",
                "socket_special": "plan.electrical-socket-special"}


@dataclass(frozen=True)
class Sheet:
    items: tuple
    fits: bool
    needed_mm: tuple  # (width, height) the plan takes on paper, margins included


def _extent(placed):
    drawn = [r for r in placed if r.length_m]
    if not drawn:
        return 0.0, 0.0, 0.0, 0.0
    return (min(r.x_m for r in drawn), min(r.y_m for r in drawn),
            max(r.x_m + r.length_m for r in drawn), max(r.y_m + r.width_m for r in drawn))


def _circle(cx, cy, radius, segments, role):
    points = [(cx + radius * math.cos(2 * math.pi * k / segments), cy + radius * math.sin(2 * math.pi * k / segments))
              for k in range(segments + 1)]
    return [Line(*a, *b, role=role) for a, b in zip(points, points[1:])]


def _symbol(primitives, cx, cy, size, segments, role):
    out = []
    for p in primitives:
        if p["t"] == "circle":
            out += _circle(cx, cy, p["r"] * size, segments, role)
        else:  # the plan's y grows upwards; on paper it grows downwards
            out.append(Line(cx + p["a"][0] * size, cy - p["a"][1] * size, cx + p["b"][0] * size, cy - p["b"][1] * size, role=role))
    return out


def lay_out(placed, symbols, zone, scale_denominator, symbol_size_m, text_height_m, margin_mm, segments):
    """Lines and texts of the plan inside the free zone, its lower left corner at the zone's lower left corner."""
    x0, y0, x1, y1 = _extent(placed)
    k = MM_PER_M / scale_denominator
    needed = ((x1 - x0) * k + 2 * margin_mm, (y1 - y0) * k + 2 * margin_mm)
    fits = needed[0] <= zone["width_mm"] and needed[1] <= zone["height_mm"]
    left, bottom = zone["x_mm"] + margin_mm, zone["y_mm"] + zone["height_mm"] - margin_mm

    def at(x, y):
        return left + (x - x0) * k, bottom - (y - y0) * k

    size, text = symbol_size_m * k, text_height_m * k
    items = []
    for room in placed:
        if not room.length_m:
            continue
        corners = [at(room.x_m, room.y_m), at(room.x_m + room.length_m, room.y_m),
                   at(room.x_m + room.length_m, room.y_m + room.width_m), at(room.x_m, room.y_m + room.width_m)]
        items += [Line(*a, *b, role=WALL_ROLE) for a, b in zip(corners, corners[1:] + corners[:1])]
        items += [Line(*at(x1_, y1_), *at(x2_, y2_), role=OPENING_ROLE) for x1_, y1_, x2_, y2_ in room.openings]
        name_x, name_y = at(room.x_m, room.y_m + room.width_m)
        items.append(Text(name_x + text, name_y + 2.5 * text, text * 1.5, room.name, anchor="start", role=LABEL_ROLE))
        for device in room.devices:
            cx, cy = at(device.x_m, device.y_m)
            items += _symbol(symbols[device.kind], cx, cy, size, segments, DEVICE_ROLES[device.kind])
            items.append(Text(cx + size * 0.6, cy - size * 0.6, text, device.tag, anchor="start", role=TAG_ROLE))
    return Sheet(tuple(items), fits, tuple(round(v, 1) for v in needed))
