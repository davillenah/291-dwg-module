"""The library of parts of a tray system as 3D solids, each with our own code and bilingual name.

Every kind of tray (ladder, perforated, solid, wire-mesh, channel) in every fitting (straight, elbows 90, 45 and
adjustable, vertical bend, tee, cross, central and side reducers, end cap, splice plate, divider) with the cover of each,
the supports (wall, heavy and adjustable brackets, trapeze hanger, threaded rod, strut channel, rod clamp, ceiling and
mounting plates, clamps) and the fasteners (bolts, nut, washer, coupler).

    pieces(width_m, height_m, catalogue=None, sizes=None, gauge="", finish="") -> [piece]
    part_mesh(kind, fitting, width_m, height_m, **sizes)  -> mesh of one fitting or cover at any size

`catalogue` and `sizes` default to the extract kept with the harness (`data/`, pending review); a project may give
its own. A piece: id, code, name, group (tray, support, fastener), layer role, path and mesh, in metres.
"""
import math

from drawingharness.core.errors import ParameterError
from drawingharness.shared.trays import accessories as A
from drawingharness.shared.trays import catalogue as C
from drawingharness.shared.trays import codes
from drawingharness.shared.trays import hardware as H
from drawingharness.shared.trays.junction import junction_mesh
from drawingharness.shared.trays.plan import KINDS
from drawingharness.shared.trays.solid import cover_mesh, join, path3d, reducer_mesh, side_reducer, tray_mesh

ROLES = {"tray": "plan.electrical-tray", "support": "plan.mechanical-support", "fastener": "plan.mechanical-support"}
LADDER_KEYS = ("rail", "rung", "rung_thick", "rung_pitch", "foot", "curl", "lip", "jog", "slot_pitch", "slot",
               "slot_height", "floor_margin", "hole_pitch", "hole", "wire", "wire_pitch", "joint", "bolt")
FITTINGS = ("straight", "elbow90", "elbow45", "elbow_adjustable", "vertical_bend", "tee", "cross", "reduction_central",
            "reduction_side", "end", "splice", "divider")
COVERS = {"straight": "cover", "elbow90": "cover_elbow90", "elbow45": "cover_elbow45",
          "elbow_adjustable": "cover_adjustable", "tee": "cover_tee", "cross": "cover_cross", "vertical_bend": "cover_link"}
COVERED_KINDS = ("ladder", "perforated", "solid", "channel")  # a wire-mesh tray takes no cover
ACCESSORY_BOLT, UNION_BOLT = "M6", "3/8"  # the bolt sets of the catalogue (`threads`)


class _Set:
    """The sizes of one library: tray sizes `p`, part sizes `q`, inside radius, and the catalogue."""

    def __init__(self, catalogue, sizes, height_m, width_m, gauge, finish):
        self.cat = catalogue
        ladder = C.ladder(sizes["ladder"], catalogue, height_m * 1000, width_m * 1000, finish, gauge)
        self.p = {k: ladder[k + "_m"] for k in LADDER_KEYS}
        self.cover = {"cover": ladder["cover_m"], "cover_wide": ladder["cover_wide_m"],
                      "cover_wide_from": ladder["cover_wide_from_m"]}
        self.q = dict(sizes["library"], divider_thick_m=C.divider_thickness_mm(catalogue, finish) / 1000)
        self.bracket = sizes["bracket"]
        self.radius = ladder["elbow_radius_m"]
        self.links = ladder["vertical_links"]
        self.sheet = (gauge, finish)

    def pitch(self, size):
        return C.thread_pitch_m(self.cat, size)


def _piece(code, group, mesh):
    xs = [v[0] for v in mesh["vertices"]] or [0.0]
    return {"id": code["code"], "code": code["code"], "name": code["name"], "group": group, "layer": ROLES[group],
            "kind": "tray_part", "path": [[round(min(xs), 4), 0.0, 0.0], [round(max(xs) + 1e-3, 4), 0.0, 0.0]],
            "mesh": mesh}


def _tray_code(kind, width, height, fitting, sheet=("", "")):
    return {"code": codes.code(kind, width * 1000, height * 1000, fitting, *sheet), "name": codes.name(kind, fitting)}


def _legs(q, width, radius):
    """(leg, side, axis radius) of a bend: the axis turns on the inside radius plus half the width."""
    axis = radius + width / 2
    return max(q["leg_m"], 2 * axis + 0.1), max(q["side_m"], 2 * axis + 0.1), axis


def _bend_axes(s, width):
    """The 3D axis of every bend of the library, by fitting."""
    q = s.q
    leg, side, radius = _legs(q, width, s.radius)
    turns = {"elbow90": 90.0, "elbow45": 45.0, "elbow_adjustable": float(q["adjustable_elbow_deg"])}
    axes = {}
    for fitting, degrees in turns.items():
        a = math.radians(degrees)
        end = (leg + side * math.cos(a), side * math.sin(a), 0) if degrees != 90.0 else (leg, leg, 0)
        axes[fitting] = path3d([(0, 0, 0), (leg, 0, 0), end], radius, radius, s.links)
    run = [(0, 0, 0), (q["leg_m"], 0, 0), (q["leg_m"] + q["side_m"], 0, q["side_m"])]
    axes["vertical_bend"] = path3d(run, s.radius, s.radius, s.links)
    return axes


def _junction(kind, width, depth, s, fitting):
    leg, p = s.q["leg_m"], s.p
    mesh = junction_mesh(kind, width, depth, p, width / 2 + s.radius + leg, s.radius, (1,) if fitting == "tee" else (-1, 1))
    if mesh:
        return mesh
    parts = [tray_mesh([(-leg, 0, 0), (leg, 0, 0)], width, depth, p, kind), tray_mesh([(0, 0, 0), (0, leg, 0)], width, depth, p, kind)]
    if fitting == "cross":
        parts.append(tray_mesh([(0, -leg, 0), (0, 0, 0)], width, depth, p, kind))
    return join(*parts)


def _plate(size, at):
    return H.block(at, size)


def _accessory(kind, width, depth, s, fitting):
    q, p = s.q, s.p
    if fitting == "end":
        end = _plate((q["end_thick_m"], width, depth), (q["leg_m"] + q["end_thick_m"] / 2, 0, 0))
        return join(tray_mesh([(0, 0, 0), (q["leg_m"], 0, 0)], width, depth, p, kind), end)
    if fitting == "divider":
        return _plate((q["straight_m"], q["divider_thick_m"], depth * 0.9), (q["straight_m"] / 2, 0, 0))
    n, t = q["splice_len_m"], q["splice_thick_m"]  # splice
    return join(*[_plate((n, t, depth * 0.7), (0.0, sd * (width / 2 + t / 2), 0)) for sd in (-1, 1)])


def _fitting(kind, width, depth, s, fitting):
    p = s.p
    if fitting == "straight":
        return tray_mesh([(0, 0, 0), (s.q["straight_m"], 0, 0)], width, depth, p, kind)
    if fitting in ("elbow90", "elbow45", "elbow_adjustable", "vertical_bend"):
        return tray_mesh(_bend_axes(s, width)[fitting], width, depth, p, kind)
    if fitting in ("tee", "cross"):
        return _junction(kind, width, depth, s, fitting)
    if fitting in ("reduction_central", "reduction_side"):
        leg, small = s.q["leg_m"], width * s.q["reduction_ratio"]
        reduced = reducer_mesh((0, 0, 0), (leg, 0, 0), (width, small), depth, p, kind)
        return reduced if fitting == "reduction_central" else side_reducer(reduced, leg, (width, small))
    return _accessory(kind, width, depth, s, fitting)


def _cover_axes(s, fitting, width):
    """The axes of the stretches a fitting is made of, for its cover."""
    bends = _bend_axes(s, width)
    if fitting in bends:
        return [bends[fitting]]
    arm = width / 2 + s.radius + s.q["leg_m"]
    arms = {"straight": [[(0, 0, 0), (s.q["straight_m"], 0, 0)]], "tee": [[(-arm, 0, 0), (arm, 0, 0)], [(0, 0, 0), (0, arm, 0)]],
            "cross": [[(-arm, 0, 0), (arm, 0, 0)], [(0, -arm, 0), (0, arm, 0)]]}
    return arms[fitting]


def _covers(width, depth, s):
    p = dict(s.p, **s.cover)
    out = []
    for kind in COVERED_KINDS:
        for fitting, cover in COVERS.items():
            mesh = join(*[cover_mesh(axis, width, depth, p) for axis in _cover_axes(s, fitting, width)])
            out.append(_piece(_tray_code(kind, width, depth, cover, s.sheet), "tray", mesh))
    return out


def _trays(width, depth, s):
    out = []
    for kind in KINDS:
        for fitting in FITTINGS:
            if fitting == "divider" and kind in ("ladder", "wire-mesh"):
                continue  # a divider stands on a floor
            mesh = _fitting(kind, width, depth, s, fitting)
            out.append(_piece(_tray_code(kind, width, depth, fitting, s.sheet), "tray", mesh))
    return out


def _supports(width, depth, s):
    q, b = s.q, s.bracket
    size = f"{round(width * 1000)}x{round(depth * 1000)}"
    rod, strut = f"M{round(q['rod_m'] * 1000)}", round(q["strut_m"] * 1000)
    reach = width / 2 + q["wall_gap_m"]
    named = [(_tray_code("ladder", width, depth, "bracket_wall"), H.wall_bracket(q, width, reach, b["arm_m"], b["plate_m"], b["plate_height_m"])),
             (_tray_code("ladder", width, depth, "bracket_heavy"), H.heavy_bracket(q, width, reach)),
             (codes.part("trapeze", size), H.trapeze(q, width, q["trapeze_drop_m"])),
             (codes.part("rod", f"{rod}x{round(q['rod_len_m'] * 1000)}"), H.rod(q)),
             (codes.part("strut", f"{strut}x{strut}x{round(q['strut_len_m'] * 1000)}"), H.strut(q)),
             (codes.part("clamp", rod), H.clamp(q)), (codes.part("ceiling_plate", rod), H.ceiling_plate(q))]
    return [_piece(c, "support", m) for c, m in named]


def _fasteners(s):
    q = s.q
    m = f"M{round(q['bolt_m'] * 1000)}"
    named = [(codes.part("bolt", f"{m}x{round(q['bolt_len_m'] * 1000)}"), H.bolt(q, s.pitch(ACCESSORY_BOLT))),
             (codes.part("nut", m), H.nut(q)), (codes.part("washer", m), H.washer(q)),
             (codes.part("coupler", f"M{round(q['rod_m'] * 1000)}"), H.coupler(q))]
    return [_piece(c, "fastener", mesh) for c, mesh in named]


def _accessories(width, depth, s):
    q = s.q

    def mm(x):
        return round(x * 1000)

    supports = [(_tray_code("ladder", width, depth, "bracket_adjustable"), A.adjustable_bracket(q, width, q["adjustable_reach_m"])),
                (_tray_code("ladder", width, depth, "splice_lateral"), A.lateral_splice(q, depth)),
                (_tray_code("ladder", width, depth, "union_articulated"), A.articulated_union(q, depth)),
                (codes.part("mounting_plate", f"{mm(q['plate_m'])}x{mm(q['plate_m'])}"), A.mounting_plate(q))]
    fasteners = [(codes.part("carriage_bolt", f"M{mm(q['bolt_m'])}x{mm(q['bolt_len_m'])}"), A.carriage_bolt(q, q["bolt_m"], s.pitch(ACCESSORY_BOLT))),
                 (codes.part("carriage_bolt", f"3-8x{mm(q['bolt_len_m'])}"), A.carriage_bolt(q, q["bolt38_m"], s.pitch(UNION_BOLT))),
                 (codes.part("retainer_bolt", f"M{mm(q['bolt_m'])}"), A.retainer_bolt(q, s.pitch(ACCESSORY_BOLT))),
                 (codes.part("suspension_clamp", f"M{mm(q['rod_m'])}"), A.suspension_clamp(q)),
                 (codes.part("fixing_clamp", f"M{mm(q['bolt_m'])}"), A.fixing_clamp(q)),
                 (codes.part("ground_clamp", f"M{mm(q['bolt_m'])}"), A.grounding_clamp(q))]
    return [_piece(c, "support", m) for c, m in supports] + [_piece(c, "fastener", m) for c, m in fasteners]


def pieces(width_m=0.3, height_m=0.09, catalogue=None, sizes=None, gauge="", finish=""):
    """Every part of the system for a tray `width_m` wide and `height_m` high (rail height), one solid each."""
    if width_m <= 0 or height_m <= 0:
        raise ParameterError("tray library: width_m and height_m must be greater than 0")
    s = _Set(catalogue or C.reference_catalogue(), sizes or C.reference_sizes(), height_m, width_m, gauge, finish)
    return (_trays(width_m, height_m, s) + _covers(width_m, height_m, s) + _supports(width_m, height_m, s)
            + _fasteners(s) + _accessories(width_m, height_m, s))


def part_mesh(kind, fitting, width_m, height_m, **sizes):
    """The mesh of one fitting or cover of `kind` at any width and height; `sizes` change sizes of the library
    (`adjustable_elbow_deg`, `reduction_ratio`, `straight_m`, `leg_m`...) for this part only."""
    s = _Set(C.reference_catalogue(), C.reference_sizes(), height_m, width_m, "", "")
    s.q = dict(s.q, **sizes)
    covered = {cover: fitting for fitting, cover in COVERS.items()}
    if fitting in covered:
        axes = _cover_axes(s, covered[fitting], width_m)
        return join(*[cover_mesh(axis, width_m, height_m, dict(s.p, **s.cover)) for axis in axes])
    if fitting not in FITTINGS:
        raise ParameterError(f"tray fitting {fitting!r} has no builder; use one of: {', '.join(FITTINGS + tuple(covered))}")
    return _fitting(kind, width_m, height_m, s, fitting)
