"""Layout of the sheet and the drawing code. Every value is declared by the project."""
from dataclasses import dataclass

from drawingharness.core.parameters import ParameterReader


@dataclass(frozen=True)
class Layout:
    column_pitch_mm: float
    margin_mm: float
    tap_mm: float
    text_height_mm: float
    curve_segments: int


@dataclass(frozen=True)
class Parameters:
    layout: Layout
    drawing_code: str
    meter_accuracy_class: str  # as the project names it, "" when not chosen yet


def parse(raw):
    root = ParameterReader(raw, "pv-ac-single-line")
    reader = root.section("layout")
    layout = Layout(reader.number("column_pitch_mm", minimum=1), reader.number("margin_mm", minimum=0),
                    reader.number("tap_mm", minimum=1), reader.number("text_height_mm", minimum=0.5),
                    reader.integer("curve_segments", minimum=1))
    return Parameters(layout, root.text("drawing_code"), root.text("meter_accuracy_class", ""))
