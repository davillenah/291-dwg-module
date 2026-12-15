"""Module outlines and string paths on the plan, from the placements and strings of the photovoltaic design. Pure.

A placement gives the centre of a module (east, north) and its size along and across the row; the row runs on the
bearing of the frame (degrees clockwise from north, 90 = east). A string is drawn as the path through the centres of
its modules in the order the design wired them, from its positive end to its negative end.
"""
import math
from dataclasses import dataclass


@dataclass(frozen=True)
class Module:
    tag: str
    centre: tuple
    outline: tuple  # four corners
    string: str  # "" when no string takes it


@dataclass(frozen=True)
class String:
    tag: str
    inverter: int
    mppt: int
    path: tuple  # centres in wiring order
    length_m: float  # circuit length handed over by the design


@dataclass(frozen=True)
class Plan:
    modules: tuple
    strings: tuple
    inverter: tuple  # (east, north) or None
    unplaced: tuple  # modules of a string that have no placement
    unwired: tuple  # placed modules no string takes
    repeated: tuple  # modules two strings take


def axes(bearing_deg):
    """Unit vectors along and across the rows in (east, north)."""
    b = math.radians(bearing_deg)
    along = (math.sin(b), math.cos(b))
    return along, (-along[1], along[0])


def outline(centre, size_along, size_across, bearing_deg):
    along, across = axes(bearing_deg)
    a, c = size_along / 2, size_across / 2
    return tuple((round(centre[0] + i * a * along[0] + j * c * across[0], 4), round(centre[1] + i * a * along[1] + j * c * across[1], 4))
                 for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1)))


def plan(placements, strings, bearing_deg=90.0, inverter_along_m=None):
    owner, repeated = {}, []
    for s in strings:
        for m in s["modules"]:
            if m in owner:
                repeated.append(m)
            owner.setdefault(m, s["string"])
    centre = {p["module"]: (p["east_m"], p["north_m"]) for p in placements}
    modules = tuple(Module(p["module"], centre[p["module"]], outline(centre[p["module"]], p["size_along_m"], p["size_across_m"], bearing_deg),
                           owner.get(p["module"], "")) for p in placements)
    wired = tuple(String(s["string"], int(s.get("inverter", 1)), int(s.get("mppt", 1)),
                         tuple(centre[m] for m in s["modules"] if m in centre), float(s.get("circuit_length_m", 0.0))) for s in strings)
    along, _ = axes(bearing_deg)
    inverter = None if inverter_along_m is None else (round(inverter_along_m * along[0], 4), round(inverter_along_m * along[1], 4))
    return Plan(modules, wired, inverter, tuple(sorted(set(owner) - set(centre))),
                tuple(m.tag for m in modules if not m.string), tuple(sorted(set(repeated))))
