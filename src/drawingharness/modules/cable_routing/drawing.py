"""The network as DXF (real size, millimetres) and as a PNG coloured by fill. Drawing only."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from drawingharness.shared.dxf import DxfDocument  # noqa: E402

MM = 1000.0
ROLES = {"tray": "plan.electrical-tray", "conduit": "plan.electrical-conduit"}
NODE_ROLES = {"board": "plan.electrical-board", "box": "plan.electrical-box", "plenum": "plan.electrical-plenum",
              "point": "plan.plan-node"}
STATUS = {"ok": "#27ae60", "near": "#e67e22", "over": "#c0392b", None: "#95a5a6"}


def dxf(catalog, font, nodes, stretches, containers, labels, text_m):
    doc, text = DxfDocument(catalog, font), text_m * MM
    at = {n.id: (n.x_m * MM, n.y_m * MM) for n in nodes}
    for s in stretches:
        a, b = at[s.start], at[s.end]
        doc.line(ROLES[s.kind], a, b)
        if s.id in labels:
            doc.text("plan.plan-tag", ((a[0] + b[0]) / 2 + text, (a[1] + b[1]) / 2 + text), text, labels[s.id])
    for n in nodes:
        doc.circle(NODE_ROLES[n.kind], at[n.id], text)
        doc.text("plan.plan-tag", (at[n.id][0] + text * 1.5, at[n.id][1] - text * 1.5), text, n.id)
    return doc.to_bytes()


def preview(nodes, stretches, containers, text, path):
    at = {n.id: (n.x_m, n.y_m) for n in nodes}
    status = {c.stretch: c.status for c in containers}
    figure, axis = plt.subplots(figsize=(11, 6))
    for s in stretches:
        (x1, y1), (x2, y2) = at[s.start], at[s.end]
        axis.plot([x1, x2], [y1, y2], color=STATUS[status.get(s.id)], linewidth=4 if s.kind == "tray" else 1.5,
                  linestyle="-" if s.kind == "tray" else "--")
        axis.annotate(s.id, ((x1 + x2) / 2, (y1 + y2) / 2), textcoords="offset points", xytext=(3, 3), fontsize=7)
    for n in nodes:
        axis.plot(*at[n.id], marker={"board": "s", "box": "D", "plenum": "^", "point": "o"}[n.kind], color="#1f2a44", markersize=7)
        axis.annotate(n.id, at[n.id], textcoords="offset points", xytext=(4, -10), fontsize=7, color="#1f2a44")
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
