"""The network the person draws (nodes and stretches), the way each circuit must go, and the sizes the project buys.

Optional, for drawing the trays as what they are: `trays` (kind, height, rail height and drawing sizes of the trays, and
the clearances of a crossing), per stretch its `tray_kind`, `z_m` and `compartments`, per route its `compartment`, and
the `sections` cut through the 3D model.

Optional, instead of `stretches`: `generate` (CHG-045), the networks to lay out (a source node and the load nodes it
feeds) and the weights of the layout (`network`): the trays and the drops to the loads are made from them.

Optional, for keeping new trays off what is already built: `existing` (CHG-052), the raceways of other systems and the
access ladders of the base plan, read from its DXF (`dxf`, by the project's layers and name patterns) or declared
(`items`), with the least gap kept beside them.
"""
from dataclasses import dataclass, field

from drawingharness.core.errors import ParameterError
from drawingharness.core.parameters import ParameterReader
from drawingharness.shared.trays.existing import Obstacle

NODE_KINDS = ("board", "box", "plenum", "point")
STRETCH_KINDS = ("tray", "conduit")
TRAY_KINDS = ("ladder", "perforated", "solid", "wire-mesh", "channel")
DRAWING_KEYS = ("lip", "rung_pitch", "rung_width", "slot_pitch", "slot_length", "wire_pitch", "radius", "joint_pitch")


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
    tray_kind: str = ""  # empty: the kind of `trays`
    z_m: float = None  # height of the axis; None: the height of `trays`
    compartments: tuple = ()  # ((id, share of the width), ...) from left to right walking from start to end


@dataclass(frozen=True)
class Route:
    circuit: str
    start: str
    end: str
    via: tuple
    compartment: str = ""


@dataclass(frozen=True)
class TrayDrawing:
    """How trays are drawn: their kind and height by default, their rail height, the drawing sizes (mm) and the
    clearance around an upper tray and the least gap between two trays that cross."""
    kind: str
    z_m: float
    rail_height_mm: float
    sizes_mm: dict
    crossing_clearance_mm: float
    crossing_min_gap_mm: float


@dataclass(frozen=True)
class Section:
    name: str
    axis: str
    at_m: float
    look: str
    depth_m: float = None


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
class Generate:
    """The networks to lay out ((source node, (load nodes, ...)), ...) and the rules of `network.generate`."""
    networks: tuple
    rules: dict


@dataclass(frozen=True)
class Existing:
    """What is already built: the obstacles declared or read from the base DXF, and how they are recognised there."""
    dxf: str
    units_per_metre: float  # 0: from the DXF header
    rules: dict  # tray_layers, tray_names, access_names, largest_m
    gap_m: float
    obstacles: tuple = ()


@dataclass(frozen=True)
class Parameters:
    drawing_code: str
    nodes: tuple
    stretches: tuple
    routes: tuple
    sizing: Sizing
    text_height_m: float
    trays: TrayDrawing = None  # None: the network is drawn as lines, with no 3D model
    sections: tuple = field(default_factory=tuple)
    existing: Existing = None
    generate: Generate = None

    def z_of(self, stretch):
        return stretch.z_m if stretch.z_m is not None else self.trays.z_m

    def tray_kind_of(self, stretch):
        return stretch.tray_kind or self.trays.kind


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


def _compartments(r):
    items = r.raw("compartments", [])
    if not items:
        return ()
    if not isinstance(items, list):
        raise ParameterError(f"{r._where('compartments')}: expected a list")
    found = []
    for i, item in enumerate(items):
        c = ParameterReader(item, f"{r._where('compartments')}[{i}]")
        found.append((c.text("id"), c.number("share", minimum=0.01, maximum=1)))
    if len({c[0] for c in found}) != len(found) or abs(sum(c[1] for c in found) - 1) > 1e-6:
        raise ParameterError(f"{r._where('compartments')}: give each compartment once, with shares that add up to 1")
    return tuple(found)


def _stretch(r):
    kind = _choice(r, "kind", STRETCH_KINDS)
    tray_kind = _choice(r, "tray_kind", TRAY_KINDS) if "tray_kind" in r.data else ""
    z = r.number("z_m", minimum=0) if "z_m" in r.data else None
    compartments = _compartments(r)
    if compartments and kind != "tray":
        raise ParameterError(f"{r._where('compartments')}: only a tray has compartments")
    return Stretch(r.text("id"), r.text("from"), r.text("to"), kind, tray_kind, z, compartments)


def _trays(reader):
    if "trays" not in reader.data:
        return None
    r = reader.section("trays")
    sizes = r.section("drawing_mm")
    return TrayDrawing(_choice(r, "kind", TRAY_KINDS), r.number("z_m", minimum=0), r.number("rail_height_mm", minimum=1),
                       {k: float(sizes.number(k, minimum=0.1)) for k in DRAWING_KEYS},
                       r.number("crossing_clearance_mm", minimum=0), r.number("crossing_min_gap_mm", minimum=0))


def _sections(reader, trays):
    items = reader.raw("sections", [])
    if items and trays is None:
        raise ParameterError("cable-routing.sections: a section needs the 3D model, give `trays` first")
    found = []
    for i, item in enumerate(items or []):
        r = ParameterReader(item, f"cable-routing.sections[{i}]")
        found.append(Section(r.text("name"), _choice(r, "axis", ("x", "y")), r.number("at_m"), _choice(r, "look", ("+", "-")),
                             r.number("depth_m", minimum=0.01) if "depth_m" in r.data else None))
    if len({s.name for s in found}) != len(found):
        raise ParameterError("cable-routing.sections: a section name appears twice")
    return tuple(found)


def _texts(reader, key):
    value = reader.raw(key, [])
    if not isinstance(value, list) or not all(isinstance(v, str) for v in value):
        raise ParameterError(f"{reader._where(key)}: expected a list of texts")
    return tuple(value)


def _obstacle(r):
    points = r.raw("points")
    if not isinstance(points, list) or len(points) < 3:
        raise ParameterError(f"{r._where('points')}: expected at least three [x, y] points")
    return Obstacle(r.text("id"), _choice(r, "kind", ("tray", "access")), tuple((float(x), float(y)) for x, y in points))


def _existing(reader):
    if "existing" not in reader.data:
        return None
    r = reader.section("existing")
    dxf = r.text("dxf", "")
    items = tuple(_obstacle(ParameterReader(item, f"cable-routing.existing.items[{i}]"))
                  for i, item in enumerate(r.raw("items", []) or []))
    rules = {"tray_layers": _texts(r, "tray_layers"), "tray_names": _texts(r, "tray_names"),
             "access_names": _texts(r, "access_names"), "largest_m": r.number("largest_m", minimum=0.1) if dxf else 0.0}
    if dxf and not (rules["tray_layers"] or rules["tray_names"] or rules["access_names"]):
        raise ParameterError("cable-routing.existing: say which layers or block names of the DXF are trays or ladders")
    if not dxf and not items:
        raise ParameterError("cable-routing.existing: give the DXF of the base or the items")
    units = r.number("units_per_metre", minimum=0.001) if "units_per_metre" in r.data else 0.0
    return Existing(dxf, units, rules, r.number("gap_m", minimum=0), items)


GENERATE_RULES = ("row_tolerance_m", "width_m", "gap_m", "share_m", "fitting_cost_m", "crossing_cost_m", "drop_cost")
OPTIONAL_RULES = ("merge_m", "min_spacing_m")  # one tray network: close lines joined, least spacing of nodes (CHG-061)


def _generate(reader, ids):
    if "generate" not in reader.data:
        return None
    r = reader.section("generate")
    networks = []
    for i, item in enumerate(r.raw("networks", []) or []):
        n = ParameterReader(item, f"cable-routing.generate.networks[{i}]")
        loads = tuple(n.raw("loads", []))
        if not loads or {n.text("source"), *loads} - ids:
            raise ParameterError(f"{n._where('loads')}: give the source and its loads as nodes that exist")
        networks.append((n.text("source"), loads))
    if not networks:
        raise ParameterError("cable-routing.generate.networks: expected a non-empty list")
    rules = r.section("rules")
    found = {k: rules.number(k, minimum=0) for k in GENERATE_RULES}
    found.update({k: rules.number(k, minimum=0, default=0) for k in OPTIONAL_RULES})
    return Generate(tuple(networks), found)


def parse(raw):
    reader = ParameterReader(raw, "cable-routing")
    nodes = tuple(_node(r) for r in _items(reader, "nodes"))
    ids = {n.id for n in nodes}
    if len(ids) != len(nodes):
        raise ParameterError("cable-routing.nodes: a node appears twice")
    generate = _generate(reader, ids)
    stretches = tuple(_stretch(r) for r in _items(reader, "stretches")) if "stretches" in reader.data or not generate else ()
    for s in stretches:
        if {s.start, s.end} - ids:
            raise ParameterError(f"cable-routing.stretches: {s.id} joins a node that does not exist")
        if s.start == s.end:
            raise ParameterError(f"cable-routing.stretches: {s.id} starts and ends at the same node")
    routes = tuple(Route(r.text("circuit"), r.text("from"), r.text("to"), tuple(r.raw("via", [])), r.text("compartment", ""))
                   for r in _items(reader, "routes"))
    for route in routes:
        if {route.start, route.end, *route.via} - ids:
            raise ParameterError(f"cable-routing.routes: circuit {route.circuit} names a node that does not exist")
    if len({r.circuit for r in routes}) != len(routes):
        raise ParameterError("cable-routing.routes: a circuit appears twice")
    trays = _trays(reader)
    return Parameters(reader.text("drawing_code"), nodes, stretches, routes,
                      _sizing(ParameterReader(reader.raw("sizing"), "cable-routing.sizing")), reader.number("text_height_m", minimum=0.01),
                      trays, _sections(reader, trays), _existing(reader), generate)
