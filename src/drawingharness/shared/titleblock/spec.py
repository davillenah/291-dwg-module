"""The values a sheet is drawn with, read from the ``iram-sheet`` standard (every one pending review)."""
from dataclasses import dataclass

from drawingharness.core.errors import SheetError

STANDARD = "iram-sheet"


@dataclass(frozen=True)
class SheetFormat:
    """One paper format: size, filing margin, other margins and the coordinate grid (0 columns: none)."""
    name: str
    width_mm: float
    height_mm: float
    margin_left_mm: float
    margin_mm: float
    columns: int
    rows: int


@dataclass(frozen=True)
class SheetSpec:
    """Every number the builders need: formats, pens, text heights, block geometry and marks."""
    formats: dict
    pens: dict
    text_mm: dict
    block: dict
    columns: tuple
    legend_height_mm: float
    strip_mm: float
    layout: dict
    marks: dict
    cap_height_ratio: float

    def format(self, name):
        """The format by name (``A3``); an unknown format is an error."""
        try:
            return self.formats[name.upper()]
        except KeyError:
            raise SheetError(f"unknown sheet format {name!r}: use one of {', '.join(self.formats)}") from None


def _formats(rows):
    return {name: SheetFormat(name, v["width_mm"], v["height_mm"], v["margin_left_mm"], v["margin_other_mm"], v["columns"], v["rows"])
            for name, v in rows.items()}


def load_spec(standards):
    """Build the spec from a ``Standards`` object (anything with ``table(name, id)``)."""
    def value(table_id):
        return standards.table(STANDARD, table_id)["value"]
    return SheetSpec(_formats(value("sheet-formats")), value("default-pens"), value("default-text-heights"),
                     value("default-block-dimensions"), tuple(value("title-block-columns")), value("title-block-legend-height"),
                     value("coordinate-strip-width")["with_coordinates"], value("title-block-fig-2-layout"), value("sheet-marks"),
                     value("lettering")["cap_height_ratio"])
