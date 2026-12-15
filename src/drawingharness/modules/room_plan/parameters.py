"""How the rooms of the other designs are put together on one plan: their names, where each sits and the drawing sizes."""
from dataclasses import dataclass

from drawingharness.core.errors import ParameterError
from drawingharness.core.parameters import ParameterReader


@dataclass(frozen=True)
class Room:
    id: str
    name: str
    lighting_room: str  # "": no luminaires drawn
    power_room: str  # "": no outlets drawn
    origin: object  # (x, y) in metres, or None: laid in a row after the previous room


@dataclass(frozen=True)
class SheetLayout:
    """How the plan is put on an IRAM sheet; the format, scale and title block come from the design basis."""
    margin_mm: float
    curve_segments: int  # straight lines a symbol circle is drawn with


@dataclass(frozen=True)
class Parameters:
    drawing_code: str
    symbol_size_m: float
    text_height_m: float
    gap_m: float
    size_tolerance_m: float
    rooms: tuple
    sheet: object = None  # SheetLayout, or None: the plan is drawn at real size only


def _room(reader):
    has_x, has_y = reader.raw("origin_x_m", None) is not None, reader.raw("origin_y_m", None) is not None
    if has_x != has_y:
        raise ParameterError(f"{reader._where('origin_x_m')}: give both origin_x_m and origin_y_m, or none")
    origin = (reader.number("origin_x_m"), reader.number("origin_y_m")) if has_x else None
    room = Room(reader.text("id"), reader.text("name"), reader.text("lighting_room", ""), reader.text("power_room", ""), origin)
    if not room.lighting_room and not room.power_room:
        raise ParameterError(f"{reader._where('id')}: name a lighting_room, a power_room or both")
    return room


def parse(raw):
    reader = ParameterReader(raw, "room-plan")
    items = reader.raw("rooms")
    if not isinstance(items, list) or not items:
        raise ParameterError("room-plan.rooms: expected a non-empty list")
    rooms = tuple(_room(ParameterReader(item, f"room-plan.rooms[{i}]")) for i, item in enumerate(items))
    if len({r.id for r in rooms}) != len(rooms):
        raise ParameterError("room-plan.rooms: a room appears twice")
    return Parameters(reader.text("drawing_code"), reader.number("symbol_size_m", minimum=0.01),
                      reader.number("text_height_m", minimum=0.01), reader.number("gap_m", minimum=0),
                      reader.number("size_tolerance_m", minimum=0), rooms, _sheet(reader))


def _sheet(reader):
    if reader.raw("sheet", None) is None:
        return None
    sheet = ParameterReader(reader.raw("sheet"), "room-plan.sheet")
    return SheetLayout(sheet.number("margin_mm", minimum=0), sheet.integer("curve_segments", minimum=8))
