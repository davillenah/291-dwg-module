"""The sheets as DXF (model space, millimetres) and as PNG previews. Drawing only."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from drawingharness.shared.dxf import DxfDocument  # noqa: E402

COLOURS = {"pv.module": "#1f4e9c", "pv.structure": "#555555", "pv.access": "#e07b00", "pv.dim": "#888888",
           "pv.text": "#1f2a44", "pv.inverter": "#1f2a44"}
ALIGN = {"start": "left", "middle": "center", "end": "right"}


def dxf(catalog, font, sheet):
    doc = DxfDocument(catalog, font)
    for item in sheet.items:
        kind, layer = item[0], item[1]
        if kind == "line":
            doc.line(layer, item[2], item[3])
        elif kind == "poly":
            doc.polyline(layer, item[2], closed=item[3])
        else:
            doc.text(layer, item[2], item[3], item[4], anchor=item[5])
    return doc.to_bytes()


def preview(sheet, title, path, size=(14, 7)):
    figure, axis = plt.subplots(figsize=size)
    for item in sheet.items:
        kind, layer = item[0], item[1]
        colour = COLOURS.get(layer, "#000000")
        if kind == "line":
            axis.plot(*zip(item[2], item[3]), color=colour, linewidth=0.6)
        elif kind == "poly":
            points = list(item[2]) + ([item[2][0]] if item[3] else [])
            axis.plot(*zip(*points), color=colour, linewidth=0.6)
        else:
            axis.annotate(item[4], item[2], fontsize=6, ha=ALIGN[item[5]], color=colour)
            axis.plot(*item[2], alpha=0)  # so the view reaches every text
    axis.set_aspect("equal")
    axis.axis("off")
    axis.margins(0.03)
    axis.set_title(title, color="#1f2a44", weight="bold")
    figure.tight_layout()
    figure.savefig(path, dpi=150)
    plt.close(figure)
    return path
