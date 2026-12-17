"""The 3D scene of a project: the services of every discipline (and the building, when given) together, its files,
and the sections cut through all of it. Ported from EPC-291 (`epc_draw.plan.scene3d`, ADR 0006, CHG-019).

A scene is plain data, in metres, z up:
    {"schema_version": "1.0", "units": "m", "solids": [{"id", "tag", "kind", "discipline", "level", "layer", "mesh"}], "box"}
where `layer` is a role of the layer catalogue and `mesh` is {"vertices": [[x, y, z]], "faces": [[i, j, k(, l)]]}.

    scene(solids)                  -> a scene
    merge(scenes)                  -> one scene with the solids of all of them
    groups(scene)                  -> one entry per discipline and layer, with how many solids
    obj_text(scene)                -> a Wavefront OBJ, which every 3D program opens
    dxf_document(scene, ...)       -> a 3D DXF: every face a 3DFACE on the layer of its solid, in millimetres
    cut(scene, axis, at_m, look)   -> the section by a vertical plane: what it cuts (a tray is its rectangle, a conduit its
                                      circle), each with its tag and levels, and the edges beyond it up to `depth_m`
    section_document(section, ...) -> that section as a 2D DXF in millimetres: cut outlines closed, what is beyond as
                                      lines, and the tag, size and levels of every cut service

A section is as detailed as the model; it is the base of a fabrication detail, not the finished detail.
"""
import math

from drawingharness.core.errors import ParameterError
from drawingharness.shared.dxf import DxfDocument

MM = 1000.0
LOOKS = ("+", "-")
EPS = 1e-7
TAG_ROLE = "plan.plan-tag"


def _box_of(solids):
    points = [v for s in solids for v in s["mesh"]["vertices"]]
    if not points:
        return None
    return [[min(p[i] for p in points) for i in range(3)], [max(p[i] for p in points) for i in range(3)]]


def check(scene):
    """Raises ParameterError when the data is not a scene."""
    if not isinstance(scene, dict) or scene.get("schema_version") != "1.0" or not isinstance(scene.get("solids"), list):
        raise ParameterError("a 3D scene needs schema_version 1.0 and a list of solids")
    for s in scene["solids"]:
        mesh = s.get("mesh") if isinstance(s, dict) else None
        if not isinstance(mesh, dict) or not isinstance(mesh.get("vertices"), list) or not isinstance(mesh.get("faces"), list):
            raise ParameterError(f"solid {s.get('id') if isinstance(s, dict) else s!r}: it has no mesh")
        if any(not 0 <= i < len(mesh["vertices"]) for f in mesh["faces"] for i in f):
            raise ParameterError(f"solid {s.get('id')}: a face names a vertex that does not exist")


def scene(solids):
    solids = list(solids)
    return {"schema_version": "1.0", "units": "m", "solids": solids, "box": _box_of(solids)}


def merge(scenes):
    """The solids of several scenes (the building, each discipline, each floor) as one scene, in the order given."""
    for sc in scenes:
        check(sc)
    return scene([s for sc in scenes for s in sc["solids"]])


def group_of(solid):
    return f"{solid.get('discipline') or '-'} / {solid.get('layer') or solid.get('kind') or '-'}"


def groups(sc):
    """One entry per discipline and layer, in the order they first appear."""
    check(sc)
    out = {}
    for s in sc["solids"]:
        g = group_of(s)
        out.setdefault(g, {"group": g, "discipline": s.get("discipline", ""), "layer": s.get("layer", ""), "solids": 0})
        out[g]["solids"] += 1
    return list(out.values())


def obj_text(sc):
    """A Wavefront OBJ of the scene in metres (z up): one object per solid, grouped by discipline and layer."""
    check(sc)
    lines = ["# 3D scene, metres, z up"]
    offset = 1
    for s in sc["solids"]:
        lines += [f"o {s.get('tag') or s.get('id')}", f"g {group_of(s).replace(' / ', '_').replace(' ', '_')}"]
        lines += [f"v {v[0]:.4f} {v[1]:.4f} {v[2]:.4f}" for v in s["mesh"]["vertices"]]
        for f in s["mesh"]["faces"]:
            ids = [i for n, i in enumerate(f) if n == 0 or i != f[n - 1]]  # a triangle may repeat its last vertex
            lines.append("f " + " ".join(str(i + offset) for i in ids))
        offset += len(s["mesh"]["vertices"])
    return "\n".join(lines) + "\n"


def dxf_document(sc, catalog, font, scale=MM):
    """The scene as a 3D DXF document: every face of every solid on the layer of its role, in millimetres."""
    check(sc)
    doc = DxfDocument(catalog, font)
    for s in sc["solids"]:
        doc.mesh(s["layer"], s["mesh"], scale)
    return doc


def _plane_frame(axis, look):
    """For a vertical plane on `axis` seen towards `look`: the index of the axis, of the other horizontal axis and
    the sign that turns it into `u`, left to right for the viewer."""
    if axis not in ("x", "y") or look not in LOOKS:
        raise ParameterError("a section plane is on axis x or y and looks towards + or -")
    i = 0 if axis == "x" else 1
    return i, 1 - i, 1.0 if (axis == "y") == (look == "+") else -1.0


def _crossing(a, b, i, at):
    da, db = a[i] - at, b[i] - at
    if (da > EPS and db > EPS) or (da < -EPS and db < -EPS) or abs(da - db) < EPS:
        return None
    t = da / (da - db)
    return [a[k] + (b[k] - a[k]) * t for k in range(3)]


def _face_segment(points, i, at):
    """The stretch of a face that lies in the plane: its two crossing points, or None."""
    hits = []
    for a, b in zip(points, points[1:] + points[:1]):
        p = _crossing(a, b, i, at) if a != b else None
        if p is not None and not any(math.dist(p, q) < 1e-6 for q in hits):
            hits.append(p)
    return hits[:2] if len(hits) >= 2 else None


def _grow(loop, left):
    for n, (a, b) in enumerate(left):
        at_a, at_b = math.dist(loop[-1], a) < 1e-5, math.dist(loop[-1], b) < 1e-5
        if at_a or at_b:
            loop.append(b if at_a else a)
            left.pop(n)
            return True
    return False


def _loops(segments):
    """Segments joined end to end into outlines."""
    left = [list(s) for s in segments]
    loops = []
    while left:
        loop = left.pop()
        while _grow(loop, left):
            pass
        loops.append(loop[:-1] if len(loop) > 2 and math.dist(loop[0], loop[-1]) < 1e-5 else loop)
    return loops


def _cut_loops(mesh, i, j, sign, at):
    v = mesh["vertices"]
    segs = [seg for f in mesh["faces"] for seg in [_face_segment([v[k] for k in f], i, at)] if seg]
    flat = [[[round(p[j] * sign, 4), round(p[2], 4)] for p in seg] for seg in segs]
    return [loop for loop in _loops(flat) if len(loop) >= 3]


def _measured(loops):
    """Middle, bottom and top levels and size as it is ordered (diameter or width by height, millimetres)."""
    us, zs = [p[0] for loop in loops for p in loop], [p[1] for loop in loops for p in loop]
    centre = [round(sum(us) / len(us), 4), round(sum(zs) / len(zs), 4)]
    width, height = round(max(us) - min(us), 4), round(max(zs) - min(zs), 4)
    is_round = len(loops[0]) > 4 and abs(width - height) < 1e-3
    size = f"D{round(width * 1000)}" if is_round else f"{round(width * 1000)}x{round(height * 1000)}"
    return {"centre": centre, "level_m": centre[1], "bottom_m": round(min(zs), 4), "top_m": round(max(zs), 4), "size": size}


def _reaches(mesh, i, at):
    values = [v[i] for v in mesh["vertices"]]
    return bool(values) and min(values) - EPS <= at <= max(values) + EPS


def _described(s):
    return {key: s.get(key, "") for key in ("id", "tag", "kind", "discipline", "layer")}


def _cut_solid(s, i, j, sign, at):
    loops = _cut_loops(s["mesh"], i, j, sign, at) if _reaches(s["mesh"], i, at) else []
    return dict(_described(s), loops=loops, **_measured(loops)) if loops else None


def _beyond(p, i, at, direction, depth):
    d = (p[i] - at) * direction
    return d > EPS and (depth is None or d <= depth)


def _edges(mesh):
    done = set()
    for f in mesh["faces"]:
        done |= {(min(a, b), max(a, b)) for a, b in zip(f, f[1:] + f[:1]) if a != b}
    return sorted(done)


def _seen_solid(s, i, j, sign, at, direction, depth):
    """The edges of a solid wholly beyond the plane (within the depth), projected on it, as a wireframe."""
    v = s["mesh"]["vertices"]
    edges = []
    for a, b in _edges(s["mesh"]):
        if _beyond(v[a], i, at, direction, depth) and _beyond(v[b], i, at, direction, depth):
            e = sorted([[round(v[a][j] * sign, 4), round(v[a][2], 4)], [round(v[b][j] * sign, 4), round(v[b][2], 4)]])
            if e[0] != e[1] and e not in edges:
                edges.append(e)
    return dict(_described(s), edges=edges) if edges else None


def _box2(points):
    if not points:
        return None
    return [min(p[0] for p in points), min(p[1] for p in points), max(p[0] for p in points), max(p[1] for p in points)]


def cut(sc, axis, at_m, look="+", depth_m=None):
    """The section of the whole scene by the vertical plane `axis` = `at_m`, seen towards `look`, with what lies up to
    `depth_m` beyond it (everything when None): {"cut", "seen", "box": [u0, z0, u1, z1]} in metres."""
    check(sc)
    if not isinstance(at_m, (int, float)) or isinstance(at_m, bool):
        raise ParameterError("a section plane needs its position in metres")
    i, j, sign = _plane_frame(axis, look)
    direction = 1.0 if look == "+" else -1.0
    cuts = [c for c in (_cut_solid(s, i, j, sign, at_m) for s in sc["solids"]) if c]
    seen = [e for e in (_seen_solid(s, i, j, sign, at_m, direction, depth_m) for s in sc["solids"]) if e]
    points = [p for c in cuts for loop in c["loops"] for p in loop] + [p for e in seen for edge in e["edges"] for p in edge]
    return {"schema_version": "1.0", "kind": "section", "units": "m",
            "plane": {"axis": axis, "at_m": at_m, "look": look, "depth_m": depth_m}, "cut": cuts, "seen": seen,
            "box": _box2(points)}


def is_service(c):
    """A cut element worth a tag: anything but the building itself."""
    return bool(c["tag"]) and c["discipline"] != "architecture"


def dimension_points(section):
    """Where a chain of dimensions across a section measures: the ends of the building cut (when it is) and the middle
    of every cut service, left to right."""
    services = [c["centre"][0] for c in section["cut"] if is_service(c)]
    walls = [p[0] for c in section["cut"] if not is_service(c) for loop in c["loops"] for p in loop]
    ends = [min(walls), max(walls)] if walls and services else []
    return sorted({round(u, 3) for u in services + ends})


def tag_text(c):
    return f"{c['tag']} {c['size']} {c['level_m']:+.2f} (BOT {c['bottom_m']:+.2f})"


def section_document(section, catalog, font, text_m, scale=MM):
    """The section as a 2D DXF document in millimetres: cut outlines closed on the layer of each solid, what is beyond
    as lines, and by every cut service its tag, size, middle level and bottom level ("B2 300x100 +2.60 (BOT +2.55)")."""
    if not isinstance(section, dict) or section.get("kind") != "section":
        raise ParameterError("this is not a section: cut the scene first")
    doc = DxfDocument(catalog, font)
    height = text_m * scale
    for e in section["seen"]:
        for a, b in e["edges"]:
            doc.line(e["layer"], (a[0] * scale, a[1] * scale), (b[0] * scale, b[1] * scale))
    for c in section["cut"]:
        for loop in c["loops"]:
            doc.polyline(c["layer"], [(u * scale, z * scale) for u, z in loop], closed=True)
        if is_service(c):
            top = max(p[1] for loop in c["loops"] for p in loop)
            doc.text(TAG_ROLE, (c["centre"][0] * scale, top * scale + height / 2), height, tag_text(c), anchor="middle")
    return doc


def _sweep_frame(a, b):
    """Two unit vectors square to the stretch and to each other: `side` (horizontal unless vertical) and `up`."""
    d = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
    flat = math.hypot(d[0], d[1])
    if flat < 1e-9:  # a vertical stretch: its section lies in the plan
        return (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)
    side = (-d[1] / flat, d[0] / flat, 0.0)
    n = math.sqrt(d[0] ** 2 + d[1] ** 2 + d[2] ** 2)
    u = (d[0] / n, d[1] / n, d[2] / n)
    up = (u[1] * side[2] - u[2] * side[1], u[2] * side[0] - u[0] * side[2], u[0] * side[1] - u[1] * side[0])
    return side, (up if up[2] >= 0 else (-up[0], -up[1], -up[2]))


def _ring(section, width, height, sides):
    w, h = width / 2, height / 2
    if section == "round":
        return [(w * math.cos(2 * math.pi * k / sides), w * math.sin(2 * math.pi * k / sides)) for k in range(sides)]
    return [(-w, -h), (w, -h), (w, h), (-w, h)]


def _prism(a, b, ring, vertices, faces):
    """One straight stretch as a closed prism: its section at each end, the sides and the two caps."""
    side, up = _sweep_frame(a, b)
    base, n = len(vertices), len(ring)
    for p in (a, b):
        vertices += [[round(p[i] + s * side[i] + u * up[i], 4) for i in range(3)] for s, u in ring]
    faces += [[base + k, base + (k + 1) % n, base + n + (k + 1) % n, base + n + k] for k in range(n)]
    if n == 4:
        faces += [[base + 3, base + 2, base + 1, base], [base + 4, base + 5, base + 6, base + 7]]
        return
    centre = len(vertices)
    vertices += [[round(c, 4) for c in a], [round(c, 4) for c in b]]
    faces += [[centre, base + (k + 1) % n, base + k] for k in range(n)]
    faces += [[centre + 1, base + n + k, base + n + (k + 1) % n] for k in range(n)]


def swept(path, section, width, height=None, sides=16):
    """A run as one prism per straight stretch of its path: `section` "round" (width is the diameter) or "rect"."""
    if section not in ("round", "rect"):
        raise ParameterError("a swept section is round or rect")
    ring = _ring(section, width, width if height is None else height, sides)
    vertices, faces = [], []
    for a, b in zip(path, path[1:]):
        if tuple(a) != tuple(b):
            _prism(tuple(a), tuple(b), ring, vertices, faces)
    return {"vertices": vertices, "faces": faces}
