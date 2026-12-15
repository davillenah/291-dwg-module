"""Layout of the sheets and the surge protection the project chose. Every value is declared by the project."""
from dataclasses import dataclass

from drawingharness.core.parameters import ParameterReader


@dataclass(frozen=True)
class Layout:
    string_pitch_mm: float
    margin_mm: float
    tap_mm: float
    text_height_mm: float
    curve_segments: int


@dataclass(frozen=True)
class Parameters:
    layout: Layout
    drawing_code_prefix: str
    spd_class: str  # as the project names it, for example "T2"
    spd_impulse_ka: float


def parse(raw):
    root = ParameterReader(raw, "pv-single-line")
    reader = root.section("layout")
    layout = Layout(reader.number("string_pitch_mm", minimum=1), reader.number("margin_mm", minimum=0),
                    reader.number("tap_mm", minimum=1), reader.number("text_height_mm", minimum=0.5),
                    reader.integer("curve_segments", minimum=1))
    spd = root.section("dc_surge_protection")
    return Parameters(layout, root.text("drawing_code_prefix"), spd.text("class"), spd.number("impulse_current_ka", minimum=0.1))
