"""The recognized walls and openings as DXF (millimetres) and as a PNG over the source strokes. Drawing only."""
import math

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from drawingharness.shared.dxf import DxfDocument  # noqa: E402

MM = 1000.0
COLOURS = {"door": "#c0392b", "window": "#2980b9", "opening": "#27ae60"}


def faces(wall):
    """The two faces of a wall from its centre line and thickness."""
    dx, dy = wall.b[0] - wall.a[0], wall.b[1] - wall.a[1]
    size = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / size * wall.thickness / 2, dx / size * wall.thickness / 2
    return [(wall.a[0] + nx, wall.a[1] + ny), (wall.b[0] + nx, wall.b[1] + ny), (wall.b[0] - nx, wall.b[1] - ny), (wall.a[0] - nx, wall.a[1] - ny)]


def dxf(catalog, font, walls, openings, text_m):
    doc, text = DxfDocument(catalog, font), text_m * MM
    for w in walls:
        doc.polyline("plan.architecture-walls", [(x * MM, y * MM) for x, y in faces(w)], closed=True)
    for o in openings:
        r = math.radians(o.theta)
        half = (math.cos(r) * o.width / 2, math.sin(r) * o.width / 2)
        doc.line("plan.architecture-openings", ((o.centre[0] - half[0]) * MM, (o.centre[1] - half[1]) * MM),
                 ((o.centre[0] + half[0]) * MM, (o.centre[1] + half[1]) * MM))
        doc.text("plan.architecture-labels", (o.centre[0] * MM + text, o.centre[1] * MM + text), text, o.id)
    return doc.to_bytes()


def preview(strokes, walls, openings, text, path):
    figure, axis = plt.subplots(figsize=(11, 7))
    for x in strokes:
        axis.plot([x.a[0], x.b[0]], [x.a[1], x.b[1]], color="#bbbbbb", linewidth=0.6)
    for w in walls:
        xs, ys = zip(*(faces(w) + [faces(w)[0]]))
        axis.fill(xs, ys, color="#1f2a44", alpha=0.75)
    for o in openings:
        axis.plot(*o.centre, marker="o", color=COLOURS[o.kind], markersize=8)
        axis.annotate(o.id, o.centre, textcoords="offset points", xytext=(5, 5), fontsize=7)
    handles = [plt.Line2D([], [], color="#1f2a44", linewidth=5, label=text["walls"])]
    handles += [plt.Line2D([], [], marker="o", linestyle="", color=COLOURS[k], label=text["kinds"][k]) for k in COLOURS]
    axis.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, -0.1), ncol=4, frameon=False, fontsize=8)
    axis.set_aspect("equal")
    axis.margins(0.05)
    axis.set_xlabel("x (m)")
    axis.set_ylabel("y (m)")
    axis.grid(alpha=0.3)
    axis.set_title(text["figure_title"], color="#1f2a44", weight="bold")
    figure.tight_layout()
    figure.savefig(path, dpi=150)
    plt.close(figure)
    return path
