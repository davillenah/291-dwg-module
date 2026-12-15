"""Plugin facade of the architecture recognition."""
from dataclasses import dataclass, replace
from pathlib import Path

from drawingharness.contracts.envelope import Output
from drawingharness.core import language
from drawingharness.core.errors import ParameterError
from drawingharness.core.formatting import compact
from drawingharness.core.module import Module
from drawingharness.core.storage import read_json
from drawingharness.modules.architecture_recognition import domain, drawing, dxf_source, parameters, rooms
from drawingharness.shared.styles import default_catalog

HERE = Path(__file__).parent
PREVIEW = "architecture_recognition.png"


def words():
    return read_json(HERE / f"words.{language.current()}.json")


@dataclass(frozen=True)
class Results:
    walls: tuple
    openings: tuple
    thickness: float  # None when no wall stood out
    strokes: tuple
    inserts: int  # blocks of the source not read
    rooms: tuple = ()


class ArchitectureRecognitionModule(Module):
    def __init__(self):
        self.catalog = default_catalog()

    def parse(self, raw):
        return parameters.parse(raw)

    def acquire(self, p, services):
        """Read the DXF the project hands over; declared strokes need nothing."""
        if not p.source.dxf:
            return p
        if services.project_directory is None:
            raise ParameterError("architecture-recognition.source: the project folder is not known")
        strokes, arcs, inserts, texts = dxf_source.load(services.project_directory / p.source.dxf, p.source.units_per_metre)
        return replace(p, source=replace(p.source, strokes=tuple(strokes), arcs=tuple(arcs), inserts=inserts, texts=tuple(texts)))

    def compute(self, p, requirements):
        walls, openings, thickness = domain.recognize(p.source.strokes, p.source.arcs, p.settings)
        if p.rooms is None or thickness is None:
            return Results(walls, openings, thickness, p.source.strokes, p.source.inserts)
        walls = rooms.close_joins(walls, thickness, p.rooms.join_reach_factor)
        found = rooms.find_rooms(walls, openings, thickness, p.source.texts, p.rooms)
        return Results(walls, openings, thickness, p.source.strokes, p.source.inserts, found)

    def outputs(self, p, r):
        walls = [dict(id=w.id, a=list(w.a), b=list(w.b), thickness_m=w.thickness) for w in r.walls]
        openings = [dict(id=o.id, kind=o.kind, centre=list(o.centre), width_m=o.width, angle_deg=round(o.theta, 2)) for o in r.openings]
        found = [dict(id=x.id, name=x.name, area_m2=x.area_m2, label=list(x.label)) for x in r.rooms]  # empty when not sought
        return [Output("architecture.walls", walls, "m", "calculated"), Output("architecture.openings", openings, "m", "calculated"),
                Output("architecture.rooms", found, "m", "calculated")]

    def markers(self, p, r):
        w = words()
        walls = [f"| {w['wall']} | {w['from']} | {w['to']} | {w['length']} | {w['thickness']} |", "|---|---|---|---|---|"]
        walls += [f"| {x.id} | {self._point(x.a)} | {self._point(x.b)} | {compact(round(domain.length(x.a, x.b), 2))} | {compact(x.thickness)} |" for x in r.walls]
        openings = [f"| {w['opening']} | {w['kind']} | {w['centre']} | {w['width']} |", "|---|---|---|---|"]
        openings += [f"| {o.id} | {w['kinds'][o.kind]} | {self._point(o.centre)} | {compact(o.width)} |" for o in r.openings]
        s = p.settings
        return {"DRAWING": f"{p.drawing_code}.dxf", "SOURCE": p.source.dxf or w["declared"], "STROKES": str(len(r.strokes)),
                "THICKNESS_RANGE": f"{compact(s.thickness_m[0])} - {compact(s.thickness_m[1])}",
                "OPENING_RANGE": f"{compact(s.opening_m[0])} - {compact(s.opening_m[1])}",
                "THICKNESS": compact(r.thickness) if r.thickness else "-", "WALL_COUNT": str(len(r.walls)), "OPENING_COUNT": str(len(r.openings)),
                "TABLE_WALLS": "\n".join(walls), "TABLE_OPENINGS": "\n".join(openings), "ROOMS": self._rooms(p, r, w),
                "OPEN_MATTERS": "\n".join(f"- {m}" for m in self._matters(r, w)) or w["no_matters"]}

    def _rooms(self, p, r, w):
        if p.rooms is None:
            return w["rooms_not_sought"]
        if not r.rooms:
            return w["no_rooms"]
        head = [f"| {w['room']} | {w['name']} | {w['area']} | {w['label']} |", "|---|---|---|---|"]
        rows = [f"| {x.id} | {x.name or w['unnamed']} | {compact(x.area_m2)} | {self._point(x.label)} |" for x in r.rooms]
        return w["rooms_text"].format(count=len(r.rooms)) + "\n\n" + "\n".join(head + rows)

    @staticmethod
    def _point(p):
        return f"({compact(round(p[0], 2))}; {compact(round(p[1], 2))})"

    @staticmethod
    def _matters(r, w):
        found = [w["matters"]["no_walls"]] if r.thickness is None else []
        found += [w["matters"]["inserts"].format(count=r.inserts)] if r.inserts else []
        found += [w["matters"]["unnamed"].format(rooms=", ".join(x.id for x in r.rooms if not x.name))] if any(not x.name for x in r.rooms) else []
        found += [w["matters"]["check"]] if r.walls else []
        return found

    def serialize(self, p, r):
        return dict(thickness_m=r.thickness, walls=len(r.walls), openings=[o.kind for o in r.openings], strokes=len(r.strokes), inserts=r.inserts,
                    rooms=[dict(id=x.id, name=x.name, area_m2=x.area_m2) for x in r.rooms])

    def blockers(self, p, r):
        return [words()["matters"]["no_walls"]] if r.thickness is None else []

    def figures(self, p, r, directory):
        directory = Path(directory)
        target = directory / f"{p.drawing_code}.dxf"
        target.write_bytes(drawing.dxf(self.catalog, self.catalog.text_style["font"]["regular"], r.walls, r.openings, p.text_height_m))
        return [target, drawing.preview(r.strokes, r.walls, r.openings, words(), directory / PREVIEW)]
