"""Checks of a DXF file as a CAD program shows it, on the standard library (CHG-063).

    background_fills(text)  -> [Fill]: every HATCH or SOLID whose colour is 7 (white on a dark background, black on a white
                               one), its own or its layer's; on a dark background it covers whatever is under it

Colour 7 follows the background, so the check render on white never shows the defect: a zone is drawn as an outline,
and a fill, when it is needed, takes an explicit colour.
"""
from dataclasses import dataclass

from drawingharness.shared.dxf.reader import _first, _sections

FILLS = ("HATCH", "SOLID")
BACKGROUND = 7
BY_LAYER = 256


@dataclass(frozen=True)
class Fill:
    kind: str
    layer: str
    where: str  # "model" or the name of the block holding it


def _layer_colours(tables):
    """{layer name: colour} of the LAYER table; a layer turned off keeps its colour as a negative number."""
    return {_first(fields, "2"): abs(int(_first(fields, "62", BACKGROUND))) for kind, fields in tables if kind == "LAYER"}


def _colour(fields, layers):
    own = int(_first(fields, "62", BY_LAYER))
    if own == BY_LAYER or own == 0:  # by layer, or by block (taken as the layer of the block's own entity)
        return layers.get(_first(fields, "8", "0"), BACKGROUND)
    return abs(own)


def background_fills(text):
    """The fills of colour 7 of the model space and of every block, in file order."""
    sections = _sections(text)
    layers = _layer_colours(sections.get("TABLES", ()))
    found, block = [], "model"
    for kind, fields in sections.get("BLOCKS", ()):
        if kind == "BLOCK":
            block = _first(fields, "2", "")
        elif kind in FILLS and _colour(fields, layers) == BACKGROUND and _first(fields, "420") is None:
            found.append(Fill(kind, _first(fields, "8", "0"), block))
    for kind, fields in sections.get("ENTITIES", ()):
        if kind in FILLS and _colour(fields, layers) == BACKGROUND and _first(fields, "420") is None:
            found.append(Fill(kind, _first(fields, "8", "0"), "model"))
    return found
