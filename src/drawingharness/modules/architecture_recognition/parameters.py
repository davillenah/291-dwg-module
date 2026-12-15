"""The source of the plan and the ranges the recognition works with. Every value is declared by the project."""
from dataclasses import dataclass

from drawingharness.core.errors import ParameterError
from drawingharness.core.parameters import ParameterReader
from drawingharness.modules.architecture_recognition.domain import Arc, Settings, Stroke
from drawingharness.modules.architecture_recognition.rooms import RoomSettings, Text


@dataclass(frozen=True)
class Source:
    dxf: str  # path of a DXF, relative to the project, or "" when the strokes are declared
    units_per_metre: float  # 0 when the DXF says it
    strokes: tuple
    arcs: tuple
    inserts: int = 0  # blocks of the DXF that were not read
    texts: tuple = ()  # rooms.Text written on the plan


@dataclass(frozen=True)
class Parameters:
    drawing_code: str
    source: Source
    settings: Settings
    text_height_m: float
    rooms: object = None  # RoomSettings, or None: corners are left as found and rooms are not sought


def _pair(reader, key):
    value = reader.raw(key)
    if not (isinstance(value, list) and len(value) == 2 and all(isinstance(v, (int, float)) for v in value) and 0 < value[0] < value[1]):
        raise ParameterError(f"{reader._where(key)}: expected [least, most] with 0 < least < most")
    return float(value[0]), float(value[1])


def _source(reader):
    dxf = reader.raw("dxf", "")
    strokes = tuple(Stroke((float(x[0]), float(x[1])), (float(x[2]), float(x[3])), float(x[4]) if len(x) > 4 else 0.0, "")
                    for x in reader.raw("lines", []))
    arcs = tuple(Arc((float(x[0]), float(x[1])), float(x[2]), float(x[3]), float(x[4]), "") for x in reader.raw("arcs", []))
    if bool(dxf) == bool(strokes):
        raise ParameterError("architecture-recognition.source: give either the DXF of the plan or its lines")
    texts = tuple(Text((float(x[0]), float(x[1])), str(x[2])) for x in reader.raw("texts", []))
    return Source(dxf, float(reader.raw("units_per_metre", 0) or 0), strokes, arcs, 0, texts)


def parse(raw):
    reader = ParameterReader(raw, "architecture-recognition")
    r = ParameterReader(reader.raw("recognition"), "architecture-recognition.recognition")
    settings = Settings(_pair(r, "thickness_m"), r.number("angle_tolerance_deg", minimum=0.1, maximum=10), r.number("min_overlap_factor", minimum=0.5),
                        _pair(r, "thickness_tolerance"), r.number("merge_gap_factor", minimum=0), r.number("min_length_factor", minimum=0.5),
                        r.integer("bins", minimum=5), r.integer("min_votes", minimum=1), r.number("touch_factor", minimum=0),
                        r.number("stray_share", minimum=0, maximum=1), _pair(r, "opening_m"))
    return Parameters(reader.text("drawing_code"), _source(ParameterReader(reader.raw("source"), "architecture-recognition.source")), settings,
                      reader.number("text_height_m", minimum=0.01), _rooms(reader))


def _rooms(reader):
    if reader.raw("rooms", None) is None:
        return None
    r = ParameterReader(reader.raw("rooms"), "architecture-recognition.rooms")
    return RoomSettings(r.number("join_reach_factor", minimum=0), r.integer("cells_per_wall", minimum=1),
                        r.integer("max_cells", minimum=50), r.number("min_area_m2", minimum=0))
