"""The elements each discipline places and the separations the project asks between disciplines. Every value is declared.

`use_raceways` (CHG-019): also check the trays and conduits `cable-routing` publishes (`raceways.elements`), so they
need not be declared again."""
from dataclasses import dataclass

from drawingharness.core.errors import ParameterError
from drawingharness.core.parameters import ParameterReader
from drawingharness.modules.clash_detection.domain import Element, Rule


@dataclass(frozen=True)
class Parameters:
    elements: tuple
    rules: tuple
    use_raceways: bool = False


def _element(reader):
    points = reader.raw("points")
    if not isinstance(points, list) or not points or not all(isinstance(p, list) and len(p) == 2 for p in points):
        raise ParameterError(f"{reader._where('points')}: expected a list of [x, y]")
    z0, z1 = reader.number("z_bottom_m"), reader.number("z_top_m")
    if z1 < z0:
        raise ParameterError(f"{reader._where('z_top_m')}: the top is under the bottom")
    return Element(reader.text("id"), reader.text("discipline"), reader.text("kind"), tuple((float(x), float(y)) for x, y in points),
                   reader.number("width_m", minimum=0), z0, z1, reader.number("clear_m", minimum=0, default=0))


def _rule(reader):
    return Rule(reader.text("a"), reader.text("b"), reader.number("clearance_m", minimum=0), bool(reader.raw("ignore", False)))


def parse(raw):
    reader = ParameterReader(raw, "clash-detection")
    use_raceways = bool(reader.raw("use_raceways", False))
    items = reader.raw("elements", [])
    if not isinstance(items, list) or not (items or use_raceways):
        raise ParameterError("clash-detection.elements: expected a non-empty list")
    elements = tuple(_element(ParameterReader(x, f"clash-detection.elements[{i}]")) for i, x in enumerate(items))
    if len({e.id for e in elements}) != len(elements):
        raise ParameterError("clash-detection.elements: an id appears twice")
    rules = tuple(_rule(ParameterReader(x, f"clash-detection.rules[{i}]")) for i, x in enumerate(reader.raw("rules", [])))
    return Parameters(elements, rules, use_raceways)
