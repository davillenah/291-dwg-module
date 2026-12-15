"""What the drawing needs besides the design: its code, the size of the texts and of the inverter mark."""
from dataclasses import dataclass

from drawingharness.core.parameters import ParameterReader


@dataclass(frozen=True)
class Parameters:
    drawing_code: str
    text_height_m: float
    module_tags: bool  # write the tag of every module
    inverter_size_m: float


def parse(raw):
    reader = ParameterReader(raw, "pv-string-plan")
    return Parameters(reader.text("drawing_code"), reader.number("text_height_m", minimum=0.01),
                      bool(reader.raw("module_tags", True)), reader.number("inverter_size_m", minimum=0.1))
