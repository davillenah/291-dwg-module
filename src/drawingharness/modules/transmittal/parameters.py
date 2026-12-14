"""Parameters of the transmittal: its number, recipient and purpose, all declared by the project."""
from dataclasses import dataclass

from drawingharness.core.parameters import ParameterReader


@dataclass(frozen=True)
class Parameters:
    number: str
    recipient: str
    purpose: str


def parse(raw):
    root = ParameterReader(raw, "transmittal")
    return Parameters(root.text("number"), root.text("recipient"), root.text("purpose"))
