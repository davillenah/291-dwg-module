"""The plan as DXF (real size, millimetres) and as a PNG preview. Drawing only: the places come from the domain."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from drawingharness.shared.dxf import DxfDocument  # noqa: E402

MM = 1000.0
ROLES = {"luminaire": "plan.electrical-luminaire", "socket": "plan.electrical-socket-general",
         "socket_special": "plan.electrical-socket-special"}
COLORS = {"luminaire": "#d4a017", "socket": "#c0392b", "socket_special": "#8e44ad"}


def _primitives(doc, role, block, primitives, size_mm):
    for p in primitives:
        if p["t"] == "circle":
            doc.circle(role, (0.0, 0.0), p["r"] * size_mm, block=block)
        else:
            doc.line(role, (p["a"][0] * size_mm, p["a"][1] * size_mm), (p["b"][0] * size_mm, p["b"][1] * size_mm), block=block)


def dxf(catalog, font, placed, symbols, symbol_size_m, text_height_m):
    doc, size, text = DxfDocument(catalog, font), symbol_size_m * MM, text_height_m * MM
    for kind, role in ROLES.items():
        doc.define_block(kind.upper())
        _primitives(doc, role, kind.upper(), symbols[kind], size)
    for room in placed:
        if not room.length_m:
            continue
        x, y, length, width = room.x_m * MM, room.y_m * MM, room.length_m * MM, room.width_m * MM
        doc.polyline("plan.architecture-walls", [(x, y), (x + length, y), (x + length, y + width), (x, y + width)], closed=True)
        for x1, y1, x2, y2 in room.openings:
            doc.line("plan.architecture-openings", (x1 * MM, y1 * MM), (x2 * MM, y2 * MM))
        doc.text("plan.architecture-labels", (x + text, y + width - 2.5 * text), text * 1.5, room.name)
        for device in room.devices:
            at = (device.x_m * MM, device.y_m * MM)
            doc.insert(ROLES[device.kind], device.kind.upper(), at)
            doc.text("plan.plan-tag", (at[0] + size * 0.6, at[1] + size * 0.6), text, device.tag)
    return doc.to_bytes()


def _symbol(axis, primitives, x, y, size, color):
    for p in primitives:
        if p["t"] == "circle":
            axis.add_patch(plt.Circle((x, y), p["r"] * size, fill=False, color=color, linewidth=1))
        else:
            axis.plot([x + p["a"][0] * size, x + p["b"][0] * size], [y + p["a"][1] * size, y + p["b"][1] * size],
                      color=color, linewidth=1)


def preview(placed, symbols, symbol_size_m, text, path):
    figure, axis = plt.subplots(figsize=(12, 6))
    for room in placed:
        if not room.length_m:
            continue
        axis.add_patch(plt.Rectangle((room.x_m, room.y_m), room.length_m, room.width_m, fill=False, color="#1f2a44", linewidth=2))
        for x1, y1, x2, y2 in room.openings:
            axis.plot([x1, x2], [y1, y2], color="white", linewidth=4)
            axis.plot([x1, x2], [y1, y2], color="#7f8c8d", linewidth=1, linestyle="--")
        axis.text(room.x_m + 0.15, room.y_m + room.width_m - 0.15, room.name, ha="left", va="top",
                  fontsize=8, color="#1f2a44")
        for device in room.devices:
            _symbol(axis, symbols[device.kind], device.x_m, device.y_m, symbol_size_m, COLORS[device.kind])
    handles = [plt.Line2D([], [], marker="o", linestyle="", markerfacecolor="none", color=COLORS[k], label=text["legend"][k])
               for k in COLORS]
    axis.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=3, frameon=False)
    axis.set_aspect("equal")
    axis.autoscale_view()
    axis.margins(0.05)
    axis.set_xlabel("x (m)")
    axis.set_ylabel("y (m)")
    axis.set_title(text["figure_title"], color="#1f2a44", weight="bold")
    figure.tight_layout()
    figure.savefig(path, dpi=150)
    plt.close(figure)
    return path
