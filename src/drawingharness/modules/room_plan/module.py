"""Plugin facade of the floor plan of luminaires and socket outlets."""
from dataclasses import dataclass
from pathlib import Path

from drawingharness.contracts.envelope import Output
from drawingharness.core import language
from drawingharness.core.formatting import compact
from drawingharness.core.storage import read_json
from drawingharness.core.module import Module
from drawingharness.modules.room_plan import domain, drawing, parameters
from drawingharness.shared.styles import default_catalog

HERE = Path(__file__).parent
PREVIEW = "room_plan.png"


def words():
    return read_json(HERE / f"words.{language.current()}.json")


@dataclass(frozen=True)
class Results:
    placed: tuple
    counts: dict
    sources: tuple  # what the other designs handed over


class RoomPlanModule(Module):
    def __init__(self):
        self.catalog = default_catalog()
        self.symbols = read_json(HERE / "symbols.json")["symbols"]

    def parse(self, raw):
        return parameters.parse(raw)

    def compute(self, p, requirements):
        lighting, power = requirements.get("interior.rooms") or [], requirements.get("sockets.positions") or []
        placed = domain.place(p.rooms, lighting, power, p.gap_m, p.size_tolerance_m)
        sources = tuple(name for name, data in (("lighting", lighting), ("power", power)) if data)
        return Results(placed, domain.counts(placed), sources)

    def outputs(self, p, r):
        rooms = [dict(id=x.id, x_m=x.x_m, y_m=x.y_m, length_m=x.length_m, width_m=x.width_m,
                      devices=[dict(kind=d.kind, tag=d.tag, x_m=round(d.x_m, 4), y_m=round(d.y_m, 4)) for d in x.devices])
                 for x in r.placed]
        return [Output("plan.rooms", dict(drawing=f"{p.drawing_code}.dxf", rooms=rooms), "m", "calculated")]

    def markers(self, p, r):
        w = words()
        head = f"| {w['room']} | {w['legend']['luminaire']} | {w['legend']['socket']} | {w['legend']['socket_special']} | {w['size']} |\n|---|---|---|---|---|"
        rows = [f"| {x.name} | {sum(d.kind == 'luminaire' for d in x.devices)} | {sum(d.kind == 'socket' for d in x.devices)} | "
                f"{sum(d.kind == 'socket_special' for d in x.devices)} | {compact(x.length_m)} × {compact(x.width_m)} m |"
                for x in r.placed]
        return {"DRAWING": f"{p.drawing_code}.dxf", "TABLE_ROOMS": "\n".join([head, *rows]),
                "LUMINAIRES": str(r.counts["luminaire"]), "SOCKETS": str(r.counts["socket"] + r.counts["socket_special"]),
                "SOURCES": ", ".join(w["sources"][s] for s in r.sources) or w["sources"]["none"],
                "OPEN_MATTERS": "\n".join(f"- {m}" for m in self._matters(r, w)) or w["no_matters"]}

    @staticmethod
    def _matters(r, w):
        found = [w["issues"][issue].format(room=x.name) for x in r.placed for issue in x.issues]
        return found if r.sources else [w["issues"]["no_sources"]] + found

    def serialize(self, p, r):
        return dict(counts=r.counts, sources=list(r.sources),
                    rooms=[dict(id=x.id, issues=list(x.issues), devices=len(x.devices)) for x in r.placed])

    def blockers(self, p, r):
        return self._matters(r, words())

    def figures(self, p, r, directory):
        directory = Path(directory)
        font = self.catalog.text_style["font"]["regular"]
        (directory / f"{p.drawing_code}.dxf").write_bytes(
            drawing.dxf(self.catalog, font, r.placed, self.symbols, p.symbol_size_m, p.text_height_m))
        return [directory / f"{p.drawing_code}.dxf",
                drawing.preview(r.placed, self.symbols, p.symbol_size_m, words(), directory / PREVIEW)]
