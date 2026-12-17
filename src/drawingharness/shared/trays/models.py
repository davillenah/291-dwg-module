"""Our own tray models measured from a CAD library (`data/models.json`), each with its own code, name and 3D solid.

    models("perforated", "elbow90")                       -> [model]   every model of a line, or of one part
    widths("perforated")                                  -> [50, 100, 150, 200, 300, 450, 600]
    find("ladder", "straight", width_mm=300, rail_mm=90)  -> model
    piece(model)                                          -> {"id", "code", "name", "group", "layer", "shape", "mesh", ...}

A model: line, part, the sizes its name gives (width_mm, rail_mm, angle_deg, gauge...), the measured extents of its
views (front_mm, plan_mm, side_mm, bottom_mm) and notes on views that disagree or were drawn in metres. The `shape`
of a piece is "parametric" when one of our builders draws the part at the model's sizes, and "envelope" when the part
is shown by the box of its measured views until a builder is written for it. Maker names and codes are not kept.
"""
import json
from functools import lru_cache
from pathlib import Path

from drawingharness.core.errors import ParameterError
from drawingharness.shared.trays import accessories as A
from drawingharness.shared.trays import codes
from drawingharness.shared.trays import hardware as H
from drawingharness.shared.trays.catalogue import reference_sizes
from drawingharness.shared.trays.library import ROLES, part_mesh

TRAY_LINES = ("perforated", "ladder", "wire-mesh")
GROUPS = {"supports": "support", "strut": "support", "accessories": "fastener"}
BENDS = {"elbow30": "elbow_adjustable", "elbow60": "elbow_adjustable", "elbow_adjustable": "elbow_adjustable",
         "vertical_up": "vertical_bend", "vertical_down": "vertical_bend", "link": "vertical_bend",
         "reduction_right": "reduction_side", "reduction_left": "reduction_side",
         "cover_vertical_up": "cover_link", "cover_vertical_down": "cover_link"}
BUILT = ("straight", "elbow90", "elbow45", "tee", "cross", "reduction_central", "divider", "splice", "cover",
         "cover_elbow90", "cover_elbow45", "cover_tee", "cover_cross") + tuple(BENDS)
MM = 1000.0
INCH_MM = 25.4


@lru_cache(maxsize=1)
def table():
    return json.loads((Path(__file__).with_name("data") / "models.json").read_text(encoding="utf-8"))


def models(line=None, part=None):
    lines = table()["lines"]
    if line is not None and line not in lines:
        raise ParameterError(f"tray model line {line!r} is unknown; use one of: {', '.join(lines)}")
    return [dict(m, line=name) for name, items in lines.items() if line in (None, name)
            for m in items if part in (None, m["part"])]


def widths(line):
    return sorted({m["width_mm"] for m in models(line, "straight") if m.get("width_mm")})


def find(line, part, **sizes):
    """The first model of a line and part whose sizes are the given ones."""
    for m in models(line, part):
        if all(m.get(k) == v for k, v in sizes.items()):
            return m
    raise ParameterError(f"no {line} {part} model with {sizes}")


def height_mm(m):
    """The height a tray model stands at: its rail height, else the measured front height of its line's straights."""
    if m.get("rail_mm"):
        return m["rail_mm"]
    straights = [s["front_mm"][1] for s in models(m["line"], "straight") if s.get("front_mm")]
    return round(sorted(straights)[len(straights) // 2]) if straights else round(_envelope_mm(m)[2])


def _size_text(m):
    for key in ("size_mm", "width_mm", "profile", "size"):
        if m.get(key):
            return str(m[key]) + (f"-{m['length_mm']}" if m.get("length_mm") else "")
    if m.get("width_from_mm"):
        return f"{m['width_from_mm']}-{m['width_to_mm']}"
    if m.get("thread_inch"):
        return m["thread_inch"].replace("/", "-")
    return "x".join(str(round(v)) for v in _envelope_mm(m)[:2])


def code_of(m):
    """Our own code and bilingual name of a model."""
    names = codes.names()
    if m["line"] in TRAY_LINES and m["part"] in names["fittings"]:
        kind = m["line"]
        if m.get("width_mm"):
            item = {"code": codes.code(kind, m["width_mm"], height_mm(m), m["part"], m.get("gauge", "")),
                    "name": codes.name(kind, m["part"])}
        else:
            item = {"code": "-".join(x for x in (names["prefix"], names["kinds"][kind]["code"],
                                                 names["fittings"][m["part"]]["code"], str(height_mm(m))) if x),
                    "name": codes.name(kind, m["part"])}
    else:
        item = codes.part(m["part"], _size_text(m))
    return dict(item, code=item["code"] + _variant(m))


def _variant(m):
    """What tells apart models of one part and size: the narrow width of a reducer, a variant letter, a clamp type."""
    if m.get("small_width_mm"):
        return f"-R{m['small_width_mm']}"
    if m.get("variant"):
        return "-" + m["variant"]
    if m.get("type"):
        return "-" + m["type"].replace("G-", "T").replace("GF-", "TF")
    return ""


def _envelope_mm(m):
    """(x, y, z) of the box the measured views give: plan across and along, front height."""
    plan, front, side = m.get("plan_mm"), m.get("front_mm"), m.get("side_mm") or m.get("bottom_mm")
    x, y = plan if plan else (front[0] if front else side[0], side[0] if side and front else 0.0)
    z = front[1] if front else (side[1] if side else min(x, y))
    return [max(v, 1.0) for v in (x, y, z)]


def _tray_mesh(m):
    w, h = m["width_mm"] / MM, height_mm(m) / MM
    sizes = {}
    if m["part"] in ("elbow30", "elbow60", "elbow_adjustable") and m.get("angle_deg"):
        sizes["adjustable_elbow_deg"] = m["angle_deg"]
    if m.get("small_width_mm"):
        sizes["reduction_ratio"] = m["small_width_mm"] / m["width_mm"]
    if m["part"] == "straight" and m.get("plan_mm"):
        sizes["straight_m"] = max(m["plan_mm"]) / MM
    mesh = part_mesh(m["line"], BENDS.get(m["part"], m["part"]), w, h, **sizes)
    if m["part"] in ("vertical_down", "cover_vertical_down"):
        mesh = _mirrored(mesh, 2)
    if m["part"] == "reduction_left":
        mesh = _mirrored(mesh, 1)
    return mesh


def _mirrored(mesh, axis):
    flip = [[-c if i == axis else c for i, c in enumerate(v)] for v in mesh["vertices"]]
    return {"vertices": flip, "faces": [list(reversed(f)) for f in mesh["faces"]]}


def _support_mesh(m):
    """The parts our hardware builders draw, at the model's sizes; None for the others."""
    q, b = reference_sizes()["library"], reference_sizes()["bracket"]
    size = m.get("size_mm", 0) / MM
    if m["part"] in ("trapeze", "trapeze_bar"):
        return H.trapeze(q, size, _envelope_mm(m)[2] / MM if m["part"] == "trapeze" else 0.05)
    if m["part"] == "bracket_wall":
        return H.wall_bracket(q, size, size, b["arm_m"], b["plate_m"], b["plate_height_m"])
    if m["part"] == "bracket_heavy":
        return H.heavy_bracket(q, size, size)
    if m["part"] == "strut" and m.get("length_mm"):
        return H.strut(dict(q, strut_m=m["plan_mm"][0] / MM), m["length_mm"] / MM)
    if m["part"] == "rod":
        return H.rod(dict(q, rod_m=_inches(m["thread_inch"]) / MM, rod_len_m=max(_envelope_mm(m)) / MM))
    if m["part"] == "suspension_clamp" and m["line"] != "wire-mesh":
        return A.suspension_clamp(q)
    if m["part"] == "fixing_clamp":
        return A.fixing_clamp(q)
    return None


def _inches(text):
    top, bottom = text.split("/")
    return int(top) / int(bottom) * INCH_MM


def piece(m):
    """One model as a solid: our code and name, the group and layer role, its shape and mesh in metres."""
    item = code_of(m)
    if m["line"] in TRAY_LINES and m["part"] in BUILT and m.get("width_mm"):
        group, mesh = "tray", _tray_mesh(m)
    else:
        group = "tray" if m["line"] in TRAY_LINES else GROUPS[m["line"]]
        mesh = _support_mesh(m) if group != "tray" else None
    shape = "parametric" if mesh else "envelope"
    if mesh is None:
        x, y, z = (v / MM for v in _envelope_mm(m))
        mesh = H.block((x / 2, 0.0, z / 2), (x, y, z))
    return {"id": item["code"], "code": item["code"], "name": item["name"], "group": group, "layer": ROLES[group],
            "kind": "tray_part", "line": m["line"], "part": m["part"], "shape": shape, "notes": m.get("notes", []),
            "mesh": mesh}
