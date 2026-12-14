"""The items a diagram page is made of. Coordinates are paper millimetres, origin upper left, y down."""
from dataclasses import dataclass, field

DIAGRAM_ROLE, TEXT_ROLE = "sld.diagram", "sld.text"


@dataclass(frozen=True)
class Line:
    x1: float
    y1: float
    x2: float
    y2: float
    role: str = DIAGRAM_ROLE


@dataclass(frozen=True)
class Text:
    x: float
    y: float
    height: float
    content: str
    anchor: str = "middle"
    role: str = TEXT_ROLE


@dataclass(frozen=True)
class Place:
    """A symbol placed by its first upper port; ``values`` are the raw data its labels are made from."""
    kind: str
    symbol: str
    x: float
    y: float
    values: dict = field(default_factory=dict)


@dataclass(frozen=True)
class Page:
    board: str
    number: int
    total: int
    circuits: tuple
    items: tuple
