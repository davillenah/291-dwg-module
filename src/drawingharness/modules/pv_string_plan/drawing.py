"""The plan as DXF (real size, millimetres) and as a PNG with one colour per string. Drawing only."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from drawingharness.shared.dxf import DxfDocument  # noqa: E402

MM = 1000.0


def _mm(point):
    return point[0] * MM, point[1] * MM


def dxf(catalog, font, result, text_m, inverter_m, module_tags):
    doc, text = DxfDocument(catalog, font), text_m * MM
    for m in result.modules:
        doc.polyline("pv.module", [_mm(c) for c in m.outline], closed=True)
        if module_tags:
            doc.text("pv.text", (m.centre[0] * MM - text, m.centre[1] * MM - text / 2), text * 0.6, m.tag)
    for s in result.strings:
        if len(s.path) > 1:
            doc.polyline("pv.dc", [_mm(c) for c in s.path])
        if s.path:
            start, end = _mm(s.path[0]), _mm(s.path[-1])
            doc.text("pv.text", (start[0], start[1] + text * 1.2), text, f"{s.tag} (+)")
            doc.text("pv.text", (end[0], end[1] + text * 1.2), text, f"{s.tag} (-)")
    if result.inverter:
        x, y, half = result.inverter[0] * MM, result.inverter[1] * MM, inverter_m * MM / 2
        doc.polyline("pv.inverter", [(x - half, y - half), (x + half, y - half), (x + half, y + half), (x - half, y + half)], closed=True)
        doc.text("pv.text", (x + half + text / 2, y), text, "INV")
    return doc.to_bytes()


def preview(result, text, path):
    figure, axis = plt.subplots(figsize=(12, 6))
    colours = plt.get_cmap("tab20")
    index = {s.tag: i for i, s in enumerate(result.strings)}
    for m in result.modules:
        xs, ys = zip(*(*m.outline, m.outline[0]))
        colour = colours(index[m.string] % 20) if m.string else "#bbbbbb"
        axis.fill(xs, ys, color=colour, alpha=0.35, linewidth=0)
        axis.plot(xs, ys, color="#1f2a44", linewidth=0.3)
    for s in result.strings:
        if s.path:
            xs, ys = zip(*s.path)
            axis.plot(xs, ys, color=colours(index[s.tag] % 20), linewidth=1.2)
            axis.annotate(s.tag, s.path[0], textcoords="offset points", xytext=(0, 6), fontsize=6, ha="center", weight="bold")
    if result.inverter:
        axis.plot(*result.inverter, marker="s", markersize=9, color="#1f2a44")
        axis.annotate(text["inverter"], result.inverter, textcoords="offset points", xytext=(6, 6), fontsize=7)
    axis.set_aspect("equal")
    axis.margins(0.05)
    axis.set_xlabel(text["east"])
    axis.set_ylabel(text["north"])
    axis.grid(alpha=0.3)
    axis.set_title(text["figure_title"], color="#1f2a44", weight="bold")
    figure.tight_layout()
    figure.savefig(path, dpi=150)
    plt.close(figure)
    return path
