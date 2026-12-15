"""Plugin facade of the floor plan of luminaires and socket outlets."""
from dataclasses import dataclass
from pathlib import Path

from drawingharness.contracts.envelope import Output
from drawingharness.core import language
from drawingharness.core.formatting import compact
from drawingharness.core.storage import read_json
from drawingharness.core.module import Module
from drawingharness.modules.room_plan import domain, drawing, parameters, sheet
from drawingharness.shared.diagrams import render
from drawingharness.knowledge.standards import default_standards
from drawingharness.shared.styles import default_catalog
from drawingharness.shared.titleblock import load_spec

HERE = Path(__file__).parent
PREVIEW = "room_plan.png"
BASIS = ("sheet_format", "scale_denominator", "title_block", "free_zone", "identity", "modifications_list")


def words():
    return read_json(HERE / f"words.{language.current()}.json")


@dataclass(frozen=True)
class Results:
    placed: tuple
    counts: dict
    sources: tuple  # what the other designs handed over
    sheet: object = None  # sheet.Sheet, or None: no sheet asked for or the basis is missing
    context: dict = None  # format, scale, title block, free zone, identity and modifications list of the design basis
    sheet_issues: tuple = ()


class RoomPlanModule(Module):
    def __init__(self):
        self.catalog = default_catalog()
        self.symbols = read_json(HERE / "symbols.json")["symbols"]
        self.spec = load_spec(default_standards())

    def parse(self, raw):
        return parameters.parse(raw)

    def compute(self, p, requirements):
        lighting, power = requirements.get("interior.rooms") or [], requirements.get("sockets.positions") or []
        placed = domain.place(p.rooms, lighting, power, p.gap_m, p.size_tolerance_m)
        sources = tuple(name for name, data in (("lighting", lighting), ("power", power)) if data)
        if p.sheet is None:
            return Results(placed, domain.counts(placed), sources)
        context = {name: requirements.get(f"drawing.{name}") for name in BASIS}
        if any(value is None for value in context.values()):
            return Results(placed, domain.counts(placed), sources, None, None, (("basis", {}),))
        laid = sheet.lay_out(placed, self.symbols, context["free_zone"], context["scale_denominator"], p.symbol_size_m,
                             p.text_height_m, p.sheet.margin_mm, p.sheet.curve_segments)
        issues = () if laid.fits else (("fit", dict(width=laid.needed_mm[0], height=laid.needed_mm[1])),)
        return Results(placed, domain.counts(placed), sources, laid, context, issues)

    def outputs(self, p, r):
        rooms = [dict(id=x.id, x_m=x.x_m, y_m=x.y_m, length_m=x.length_m, width_m=x.width_m,
                      devices=[dict(kind=d.kind, tag=d.tag, x_m=round(d.x_m, 4), y_m=round(d.y_m, 4)) for d in x.devices])
                 for x in r.placed]
        out = [Output("plan.rooms", dict(drawing=f"{p.drawing_code}.dxf", rooms=rooms), "m", "calculated")]
        if r.sheet is not None:
            sheets = [dict(code=p.drawing_code, title=words()["title"], format=r.context["sheet_format"], board="", page=1, pages=1,
                           circuits=[], svg=f"{p.drawing_code}.svg", dxf=f"{p.drawing_code}-sheet.dxf")]
            out.append(Output("plan.sheets", sheets, "-", "calculated"))
        return out

    def markers(self, p, r):
        w = words()
        head = f"| {w['room']} | {w['legend']['luminaire']} | {w['legend']['socket']} | {w['legend']['socket_special']} | {w['size']} |\n|---|---|---|---|---|"
        rows = [f"| {x.name} | {sum(d.kind == 'luminaire' for d in x.devices)} | {sum(d.kind == 'socket' for d in x.devices)} | "
                f"{sum(d.kind == 'socket_special' for d in x.devices)} | {compact(x.length_m)} × {compact(x.width_m)} m |"
                for x in r.placed]
        return {"DRAWING": f"{p.drawing_code}.dxf", "TABLE_ROOMS": "\n".join([head, *rows]),
                "LUMINAIRES": str(r.counts["luminaire"]), "SOCKETS": str(r.counts["socket"] + r.counts["socket_special"]),
                "SOURCES": ", ".join(w["sources"][s] for s in r.sources) or w["sources"]["none"], "SHEET": self._sheet_text(p, r, w),
                "OPEN_MATTERS": "\n".join(f"- {m}" for m in self._matters(r, w)) or w["no_matters"]}

    @staticmethod
    def _scale(r, w):
        return w["scale"].format(denominator=compact(r.context["scale_denominator"]))

    def _sheet_text(self, p, r, w):
        if r.sheet is None or not r.sheet.fits:
            return "" if p.sheet is not None else w["no_sheet"]
        return w["sheet_text"].format(code=p.drawing_code, format=r.context["sheet_format"], scale=self._scale(r, w))

    def _matters(self, r, w):
        found = [w["issues"][issue].format(room=x.name) for x in r.placed for issue in x.issues]
        for issue, data in r.sheet_issues:
            if issue == "fit":
                zone = r.context["free_zone"]
                data = dict(data, scale=self._scale(r, w), format=r.context["sheet_format"],
                            zone_width=compact(round(zone["width_mm"], 1)), zone_height=compact(round(zone["height_mm"], 1)))
            found.append(w["sheet_issues"][issue].format(**{k: compact(v) if isinstance(v, float) else v for k, v in data.items()}))
        return found if r.sources else [w["issues"]["no_sources"]] + found

    def serialize(self, p, r):
        return dict(counts=r.counts, sources=list(r.sources), sheet_issues=[issue for issue, _ in r.sheet_issues],
                    rooms=[dict(id=x.id, issues=list(x.issues), devices=len(x.devices)) for x in r.placed])

    def blockers(self, p, r):
        return self._matters(r, words())

    def figures(self, p, r, directory):
        directory = Path(directory)
        font = self.catalog.text_style["font"]["regular"]
        (directory / f"{p.drawing_code}.dxf").write_bytes(
            drawing.dxf(self.catalog, font, r.placed, self.symbols, p.symbol_size_m, p.text_height_m))
        written = [directory / f"{p.drawing_code}.dxf",
                   drawing.preview(r.placed, self.symbols, p.symbol_size_m, words(), directory / PREVIEW)]
        if r.sheet is not None and r.sheet.fits:
            written += self._sheet_files(p, r, directory, font)
        return written

    def _sheet_files(self, p, r, directory, font):
        w, tb, who, ctx, lang = words(), r.context["title_block"], r.context["identity"], r.context, language.current()
        fields = {"company": tb["company"], "drawn_name": tb["drawn_by"], "checked_name": tb["checked_by"],
                  "approved_name": tb["approved_by"], "drawn_date": tb["issue_date"], "checked_date": tb["issue_date"],
                  "approved_date": tb["issue_date"], "client": who.get("client", ""), "scale": self._scale(r, w),
                  "title": w["title"], "title_2": who.get("site", ""), "drawing_number": p.drawing_code,
                  "issue": f"{w['revision']} {tb['revision']} - {tb['status']}", "notes": "1/1"}
        line_mm = self.catalog.layer("plan.architecture-walls").lineweight_mm
        body = render.scene_svg(r.sheet.items, None, None, self.spec.cap_height_ratio, line_mm)
        svg = render.page_svg(self.spec, lang, ctx["sheet_format"], ctx["modifications_list"], body, fields)
        dxf = render.page_dxf(self.catalog, self.spec, None, None, lang, ctx["sheet_format"], ctx["modifications_list"],
                              r.sheet.items, fields, p.sheet.curve_segments, font)
        (directory / f"{p.drawing_code}.svg").write_text(svg, encoding="utf-8")
        (directory / f"{p.drawing_code}-sheet.dxf").write_bytes(dxf)
        return [directory / f"{p.drawing_code}.svg", directory / f"{p.drawing_code}-sheet.dxf"]
