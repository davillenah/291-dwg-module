"""Layout parameters of the multi-line diagram. Every value is declared by the project: nothing has a default."""
from dataclasses import dataclass

from drawingharness.core.parameters import ParameterReader


@dataclass(frozen=True)
class Layout:
    circuit_pitch_mm: float
    conductor_pitch_mm: float
    margin_mm: float
    tap_mm: float
    conductor_length_mm: float
    text_height_mm: float
    label_gap_mm: float
    curve_segments: int


@dataclass(frozen=True)
class Parameters:
    layout: Layout
    poles_single_phase: int
    poles_three_phase: int
    drawing_code_prefix: str


def parse(raw):
    root = ParameterReader(raw, "multi-line-diagram")
    r = root.section("layout")
    layout = Layout(r.number("circuit_pitch_mm", minimum=1), r.number("conductor_pitch_mm", minimum=0.1), r.number("margin_mm", minimum=0),
                    r.number("tap_mm", minimum=0), r.number("conductor_length_mm", minimum=0), r.number("text_height_mm", minimum=0.5),
                    r.number("label_gap_mm", minimum=0), r.integer("curve_segments", minimum=1))
    poles = root.section("poles")
    return Parameters(layout, poles.integer("single_phase", minimum=1, maximum=4), poles.integer("three_phase", minimum=3, maximum=4),
                      root.text("drawing_code_prefix"))
