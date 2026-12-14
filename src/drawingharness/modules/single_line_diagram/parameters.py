"""Layout parameters of the single-line diagram. Every value is declared by the project: nothing has a default."""
from dataclasses import dataclass

from drawingharness.core.parameters import ParameterReader


@dataclass(frozen=True)
class Layout:
    circuit_pitch_mm: float
    margin_mm: float
    tap_mm: float
    text_height_mm: float
    label_gap_mm: float
    curve_segments: int


@dataclass(frozen=True)
class Parameters:
    layout: Layout
    drawing_code_prefix: str


def parse(raw):
    root = ParameterReader(raw, "single-line-diagram")
    reader = root.section("layout")
    layout = Layout(reader.number("circuit_pitch_mm", minimum=1), reader.number("margin_mm", minimum=0),
                    reader.number("tap_mm", minimum=0), reader.number("text_height_mm", minimum=0.5),
                    reader.number("label_gap_mm", minimum=0), reader.integer("curve_segments", minimum=1))
    return Parameters(layout, root.text("drawing_code_prefix"))
