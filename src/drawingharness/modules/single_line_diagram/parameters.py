"""Layout parameters of the single-line diagram. Every value is declared by the project: nothing has a default."""
from dataclasses import dataclass

from drawingharness.core.errors import ParameterError
from drawingharness.core.parameters import ParameterReader


@dataclass(frozen=True)
class Layout:
    circuit_pitch_mm: float
    margin_mm: float
    tap_mm: float
    text_height_mm: float
    label_gap_mm: float
    curve_segments: int


TABLE_ROWS = ("circuit", "description", "power_kw", "ib_a", "phases", "cable", "length_m", "device")


@dataclass(frozen=True)
class Parameters:
    layout: Layout
    drawing_code_prefix: str
    table_rows: tuple = ()  # rows written under the columns (CHG-014), in order; none: no table
    table_row_mm: float = 0.0


def parse(raw):
    root = ParameterReader(raw, "single-line-diagram")
    reader = root.section("layout")
    layout = Layout(reader.number("circuit_pitch_mm", minimum=1), reader.number("margin_mm", minimum=0),
                    reader.number("tap_mm", minimum=0), reader.number("text_height_mm", minimum=0.5),
                    reader.number("label_gap_mm", minimum=0), reader.integer("curve_segments", minimum=1))
    if "table" not in root.data:
        return Parameters(layout, root.text("drawing_code_prefix"))
    table = root.section("table")
    rows = table.raw("rows")
    if not isinstance(rows, list) or not rows or set(rows) - set(TABLE_ROWS):
        raise ParameterError(f"single-line-diagram.table.rows: choose among {', '.join(TABLE_ROWS)}")
    return Parameters(layout, root.text("drawing_code_prefix"), tuple(rows), table.number("row_mm", minimum=1))
