"""Parameters of the list of drawings: the number the list starts at."""
from dataclasses import dataclass

from drawingharness.core.parameters import ParameterReader


@dataclass(frozen=True)
class Parameters:
    first_number: int


def parse(raw):
    return Parameters(ParameterReader(raw, "sheet-list").integer("first_number", minimum=0))
