"""The network the person draws (nodes and stretches), the way each circuit must go, and the sizes the project buys."""
from dataclasses import dataclass

from drawingharness.core.errors import ParameterError
from drawingharness.core.parameters import ParameterReader

NODE_KINDS = ("board", "box", "plenum", "point")
STRETCH_KINDS = ("tray", "conduit")


@dataclass(frozen=True)
class Node:
    id: str
    kind: str
    x_m: float
    y_m: float
    rise_m: float  # a plenum adds its height to every circuit that goes through it


@dataclass(frozen=True)
class Stretch:
    id: str
    start: str
    end: str
    kind: str


@dataclass(frozen=True)
class Route:
    circuit: str
    start: str
    end: str
    via: tuple


@dataclass(frozen=True)
class Sizing:
    cable_mm_by_section: tuple  # (section mm2, outside diameter mm), ascending
    default_cable_mm: float
    tray_sizes: tuple  # (width mm, useful height mm), smallest section first
    conduit_mm: tuple  # internal diameters, ascending
    tray_fill_pct: float
    conduit_fill_pct: dict  # "1", "2", "many"
    near_ratio: float  # a fill above this share of the limit is reported as near


@dataclass(frozen=True)
class Parameters:
    drawing_code: str
    nodes: tuple
    stretches: tuple
    routes: tuple
    sizing: Sizing
    text_height_m: float


def _choice(reader, key, allowed):
    value = reader.text(key)
    if value not in allowed:
        raise ParameterError(f"{reader._where(key)}: use one of {', '.join(allowed)}")
    return value


def _items(reader, key):
    items = reader.raw(key)
    if not isinstance(items, list) or not items:
        raise ParameterError(f"cable-routing.{key}: expected a non-empty list")
    return [ParameterReader(item, f"cable-routing.{key}[{i}]") for i, item in enumerate(items)]


def _node(r):
    kind = _choice(r, "kind", NODE_KINDS)
    return Node(r.text("id"), kind, r.number("x_m"), r.number("y_m"), r.number("rise_m", minimum=0) if kind == "plenum" else 0.0)


def _sizing(r):
    table = r.raw("cable_mm_by_section")
    if not isinstance(table, dict) or not table:
        raise ParameterError("cable-routing.sizing.cable_mm_by_section: expected section -> diameter")
    trays = tuple(sorted(((float(t["width_mm"]), float(t["useful_height_mm"])) for t in r.raw("tray_sizes")),
                         key=lambda t: (t[0] * t[1], t[0])))
    fill = r.raw("conduit_fill_pct")
    if set(fill) != {"1", "2", "many"}:
        raise ParameterError("cable-routing.sizing.conduit_fill_pct: give the limits for 1, 2 and many cables")
    return Sizing(tuple(sorted((float(k), float(v)) for k, v in table.items())), r.number("default_cable_mm", minimum=1),
                  trays, tuple(sorted(float(d) for d in r.raw("conduit_mm"))), r.number("tray_fill_pct", minimum=1, maximum=100),
                  {k: float(v) for k, v in fill.items()}, r.number("near_ratio", minimum=0, maximum=1))


def parse(raw):
    reader = ParameterReader(raw, "cable-routing")
    nodes = tuple(_node(r) for r in _items(reader, "nodes"))
    ids = {n.id for n in nodes}
    if len(ids) != len(nodes):
        raise ParameterError("cable-routing.nodes: a node appears twice")
    stretches = tuple(Stretch(r.text("id"), r.text("from"), r.text("to"), _choice(r, "kind", STRETCH_KINDS)) for r in _items(reader, "stretches"))
    for s in stretches:
        if {s.start, s.end} - ids:
            raise ParameterError(f"cable-routing.stretches: {s.id} joins a node that does not exist")
        if s.start == s.end:
            raise ParameterError(f"cable-routing.stretches: {s.id} starts and ends at the same node")
    routes = tuple(Route(r.text("circuit"), r.text("from"), r.text("to"), tuple(r.raw("via", []))) for r in _items(reader, "routes"))
    for route in routes:
        if {route.start, route.end, *route.via} - ids:
            raise ParameterError(f"cable-routing.routes: circuit {route.circuit} names a node that does not exist")
    if len({r.circuit for r in routes}) != len(routes):
        raise ParameterError("cable-routing.routes: a circuit appears twice")
    return Parameters(reader.text("drawing_code"), nodes, stretches, routes,
                      _sizing(ParameterReader(reader.raw("sizing"), "cable-routing.sizing")), reader.number("text_height_m", minimum=0.01))
