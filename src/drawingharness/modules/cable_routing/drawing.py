"""The network as DXF (real size, millimetres) and as a PNG coloured by fill, and, when the project gives how its trays
look, every tray drawn as what it is and the 3D model of the trays and conduits with the sections cut through it.
Drawing only."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from drawingharness.modules.cable_routing import layout  # noqa: E402
from drawingharness.shared import scene3d  # noqa: E402
from drawingharness.shared.dxf import DxfDocument  # noqa: E402
from drawingharness.shared.trays import TraySizes, catalogue, junction, solid  # noqa: E402

MM = 1000.0
ROLES = {"tray": "plan.electrical-tray", "conduit": "plan.electrical-conduit"}
NODE_ROLES = {"board": "plan.electrical-board", "box": "plan.electrical-box", "plenum": "plan.electrical-plenum",
              "point": "plan.plan-node"}
STATUS = {"ok": "#27ae60", "near": "#e67e22", "over": "#c0392b", None: "#95a5a6"}


def tray_width_mm(stretch, sized, sizing):
    """The width a tray is drawn with: the size adopted, or the narrowest size when it carries nothing."""
    return sized[stretch.id].size[0] if stretch.id in sized else min(w for w, _ in sizing.tray_sizes)


def trays_of(p, containers):
    """The tray stretches as `layout.Tray`, in millimetres."""
    at = {n.id: (n.x_m * MM, n.y_m * MM) for n in p.nodes}
    sized = {c.stretch: c for c in containers}
    return [layout.Tray(s.id, s.start, s.end, at[s.start], at[s.end], tray_width_mm(s, sized, p.sizing), p.tray_kind_of(s),
                        p.z_of(s), s.compartments) for s in p.stretches if s.kind == "tray"]


def _real_trays(doc, p, containers, crossings):
    at = {n.id: (n.x_m * MM, n.y_m * MM) for n in p.nodes}
    sizes = trays_sizes(p)
    runs = trays_of(p, containers)
    drawn = layout.plan(at, runs, sizes)
    for lines in layout.broken(drawn, runs, crossings, p.trays.crossing_clearance_mm).values():
        for a, b in lines:
            doc.line(ROLES["tray"], a, b)
    for a, b in drawn["fittings"]:
        doc.line(ROLES["tray"], a, b)


def bill(p, containers):
    """The parts of the drawn trays (CHG-060), counted on the plan the drawing is made of; none without `trays`."""
    if not p.trays:
        return []
    at = {n.id: (n.x_m * MM, n.y_m * MM) for n in p.nodes}
    sizes = trays_sizes(p)
    runs = trays_of(p, containers)
    return layout.bill(layout.plan(at, runs, sizes), runs, sizes.joint_pitch)


def trays_sizes(p):
    return TraySizes(**p.trays.sizes_mm)


def dxf(catalog, font, p, containers, labels, crossings=()):
    nodes, stretches, text_m = p.nodes, p.stretches, p.text_height_m
    doc, text = DxfDocument(catalog, font), text_m * MM
    at = {n.id: (n.x_m * MM, n.y_m * MM) for n in nodes}
    if p.trays:
        _real_trays(doc, p, containers, crossings)
    for s in stretches:
        a, b = at[s.start], at[s.end]
        if not (p.trays and s.kind == "tray"):
            doc.line(ROLES[s.kind], a, b)
        if s.id in labels:
            doc.text("plan.plan-tag", ((a[0] + b[0]) / 2 + text, (a[1] + b[1]) / 2 + text), text, labels[s.id])
    for n in nodes:
        doc.circle(NODE_ROLES[n.kind], at[n.id], text)
        doc.text("plan.plan-tag", (at[n.id][0] + text * 1.5, at[n.id][1] - text * 1.5), text, n.id)
    return doc.to_bytes()


LABELLED = 60  # above this many stretches only boards, boxes and plenums are named, so a large network stays readable


def preview(nodes, stretches, containers, text, path, obstacles=()):
    at = {n.id: (n.x_m, n.y_m) for n in nodes}
    status = {c.stretch: c.status for c in containers}
    crowded = len(stretches) > LABELLED
    figure, axis = plt.subplots(figsize=(16, 9) if crowded else (11, 6))
    for ob in obstacles:
        ring = list(ob.outline) + [ob.outline[0]]
        axis.fill([p[0] for p in ring], [p[1] for p in ring], color="#b8b8b8" if ob.kind == "tray" else "#e0a040", alpha=0.6,
                  linewidth=0)
    for s in stretches:
        (x1, y1), (x2, y2) = at[s.start], at[s.end]
        axis.plot([x1, x2], [y1, y2], color=STATUS[status.get(s.id)], linewidth=(2.5 if crowded else 4) if s.kind == "tray" else 1,
                  linestyle="-" if s.kind == "tray" else "--")
        if not crowded:
            axis.annotate(s.id, ((x1 + x2) / 2, (y1 + y2) / 2), textcoords="offset points", xytext=(3, 3), fontsize=7)
    for n in nodes:
        if crowded and n.kind == "point":
            continue
        axis.plot(*at[n.id], marker={"board": "s", "box": "D", "plenum": "^", "point": "o"}[n.kind], color="#1f2a44",
                  markersize=4 if crowded else 7)
        axis.annotate(n.id, at[n.id], textcoords="offset points", xytext=(4, -10), fontsize=6 if crowded else 7, color="#1f2a44")
    handles = [plt.Line2D([], [], color=STATUS[k], linewidth=3, label=text["status"][k]) for k in ("ok", "near", "over")]
    handles += [plt.Line2D([], [], color="#1f2a44", linewidth=4, label=text["kinds"]["tray"]),
                plt.Line2D([], [], color="#1f2a44", linewidth=1.5, linestyle="--", label=text["kinds"]["conduit"])]
    axis.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, -0.1), ncol=5, frameon=False, fontsize=8)
    axis.set_aspect("equal")
    axis.margins(0.08)
    axis.set_xlabel("x (m)")
    axis.set_ylabel("y (m)")
    axis.grid(alpha=0.3)
    axis.set_title(text["figure_title"], color="#1f2a44", weight="bold")
    figure.tight_layout()
    figure.savefig(path, dpi=150)
    plt.close(figure)
    return path


MESH_KEYS = ("rail", "rung", "rung_thick", "rung_pitch", "foot", "curl", "lip", "jog", "slot_pitch", "slot", "slot_height",
             "floor_margin", "hole_pitch", "hole", "wire", "wire_pitch", "joint", "bolt")


def _mesh_sizes(rail_m, width_mm):
    """The detail sizes of the 3D tray parts: the reference kept with the harness (pending review)."""
    ladder = catalogue.ladder(catalogue.reference_sizes()["ladder"], catalogue.reference_catalogue(), rail_m * MM, width_mm)
    return {k: ladder[k + "_m"] for k in MESH_KEYS}


def _placed(mesh, at, u, z):
    """A mesh made along +x at the origin, turned to `u` and moved to the plan point `at` (m) at height `z`."""
    return {"vertices": [[at[0] + x * u[0] - y * u[1], at[1] + x * u[1] + y * u[0], z + h] for x, y, h in mesh["vertices"]],
            "faces": mesh["faces"]}


def _junction_mesh(j, rail_m, sizes_mm, z):
    """The 3D piece of a tee, cross or reducer, placed as the plan places it."""
    radius = sizes_mm.radius / MM
    if j["type"] in ("tee", "cross"):
        width = j["width"] / MM
        p = _mesh_sizes(rail_m, j["width"])
        branch = j.get("branch_width")
        arm = layout.trim(j, sizes_mm, "" if branch else None) / MM  # the main arms; the branches reach half the run
        mesh = junction.junction_mesh(j["kind"], width, rail_m, p, arm, radius, (1,) if j["type"] == "tee" else (-1, 1),
                                      branch / MM if branch else None, layout.trim(j, sizes_mm) / MM)
        u = (-j["u"][0], -j["u"][1])  # the 3D tee has its branch to +y, the plan one to -y
    else:
        big, small, length = j["big"] / MM, j["small"] / MM, j["big"] / MM
        p = _mesh_sizes(rail_m, j["big"])
        mesh = solid.join(solid.tray_mesh([(-1.5 * length, 0, 0), (-0.5 * length, 0, 0)], big, rail_m, p, j["kind"]),
                          solid.reducer_mesh((-0.5 * length, 0, 0), (0.5 * length, 0, 0), (big, small), rail_m, p, j["kind"]),
                          solid.tray_mesh([(0.5 * length, 0, 0), (1.5 * length, 0, 0)], small, rail_m, p, j["kind"]))
        u = j["u"]
    if mesh is None:  # wire-mesh and channel trays have no one-piece junction
        return None
    return _placed(mesh, (j["at"][0] / MM, j["at"][1] / MM), u, z)


def _tray_solids(p, containers):
    """Every run of trays between its fittings, with its bends, and every fitting, as solids at their heights."""
    at = {n.id: (n.x_m * MM, n.y_m * MM) for n in p.nodes}
    sizes_mm, rail_m = trays_sizes(p), p.trays.rail_height_mm / MM
    runs = {t.id: t for t in trays_of(p, containers)}
    drawn = layout.plan(at, list(runs.values()), sizes_mm)
    found = []
    for ids, points in drawn["runs"]:
        t = runs[ids[0]]
        path = [(x / MM, y / MM, t.z_m) for x, y in points]
        item = solid.solid(t.id, "+".join(ids), path, ROLES["tray"], t.width / MM, rail_m, _mesh_sizes(rail_m, t.width),
                           sizes_mm.radius / MM + t.width / MM / 2, 0.0, t.kind)
        found.append(dict(item, discipline="electrical"))
    for node, j in drawn["junctions"].items():
        z = next(runs[i].z_m for i in drawn["owner"] if node in (runs[i].start, runs[i].end))
        mesh = _junction_mesh(j, rail_m, sizes_mm, z) if j["type"] in ("tee", "cross", "reducer") else None
        if mesh:
            found.append({"id": f"{node}:{j['type']}", "tag": "", "kind": "tray_fitting", "discipline": "electrical",
                          "level": "", "layer": ROLES["tray"], "mesh": mesh})
    return found


def model(p, containers):
    """The 3D scene of the trays and conduits, in metres: each run of trays of its kind and size at its height, with its
    bends and fittings, each conduit a tube of its diameter."""
    at = {n.id: (n.x_m, n.y_m) for n in p.nodes}
    sized = {c.stretch: c for c in containers}
    solids = _tray_solids(p, containers)
    for s in p.stretches:
        if s.kind == "tray":
            continue
        diameter = (sized[s.id].size[0] if s.id in sized else p.sizing.conduit_mm[0]) / MM
        path = [(*at[s.start], p.z_of(s)), (*at[s.end], p.z_of(s))]
        solids.append({"id": s.id, "tag": s.id, "kind": "conduit", "discipline": "electrical", "level": "",
                       "layer": ROLES["conduit"], "mesh": scene3d.swept(path, "round", diameter)})
    return scene3d.scene(solids)
