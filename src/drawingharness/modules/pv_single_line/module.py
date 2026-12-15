"""Plugin facade of the PV single-line diagram: one IRAM sheet per inverter, as SVG and DXF."""
from dataclasses import dataclass
from pathlib import Path

from drawingharness.contracts.envelope import Output
from drawingharness.core import language
from drawingharness.core.errors import DiagramError
from drawingharness.core.formatting import compact
from drawingharness.core.module import Module
from drawingharness.core.storage import read_json, write_text
from drawingharness.knowledge.standards import default_standards
from drawingharness.modules.pv_single_line import domain, parameters
from drawingharness.shared.diagrams import render
from drawingharness.shared.styles import default_catalog
from drawingharness.shared.symbols import default_library
from drawingharness.shared.titleblock import load_spec

HERE = Path(__file__).parent


def words():
    return read_json(HERE / f"words.{language.current()}.json")


@dataclass(frozen=True)
class Results:
    pages: tuple
    data: dict  # what the photovoltaic design handed over and the labels show
    problem: str  # why the diagram could not be laid out, or ""
    context: dict


def code(prefix, number):
    return f"{prefix}-{number:02d}"


class PvSingleLineModule(Module):
    def __init__(self):
        self.spec, self.catalog, self.library = load_spec(default_standards()), default_catalog(), default_library()

    def parse(self, raw):
        return parameters.parse(raw)

    def _symbol_data(self):
        data = {}
        for symbol in domain.SYMBOLS:
            ports = {q["id"]: (q["x"], q["y"]) for q in self.library.ports(symbol)}
            data[symbol] = {"bottom": ports.get("bottom"), "height": self.library.resolve(symbol).size_mm[1]}
        return data

    def compute(self, p, requirements):
        data = {name: requirements.get(name) for name in ("dc.strings", "inverter.unit", "pv_module.datasheet", "dc.section", "ac.feeder", "grid.profile")}
        context = {name: requirements[f"drawing.{name}"] for name in ("sheet_format", "title_block", "free_zone", "identity", "modifications_list")}
        try:
            found, problem = domain.pages(data["dc.strings"], self._symbol_data(), context["free_zone"], p.layout, bool(data["ac.feeder"])), ""
        except DiagramError as error:
            found, problem = (), str(error)
        return Results(found, data, problem, context)

    def slots(self, p, r):
        module, unit, feeder = r.data["pv_module.datasheet"], r.data["inverter.unit"], r.data["ac.feeder"] or {}
        section = r.data["dc.section"]

        def texts(item):
            v = item.values
            if item.kind == "generator":
                return {"tag": v["string"], "power_wp": f"{len(v['modules'])} × {compact(module['pmax_w'])} Wp",
                        "voc": f"Voc {compact(module['voc_v'])} V" + (f" · {compact(section)} mm²" if section else ""), "isc": f"Isc {compact(module['isc_a'])} A"}
            if item.kind == "switch":
                g = v["group"]
                return {"tag": f"Q-DC{g.inverter}.{g.mppt}", "voltage": f"{compact(unit['vdc_max_v'])} V cc", "current": f"{compact(unit['mppt_current_a'])} A"}
            if item.kind == "spd":
                return {"class": p.spd_class, "impulse_current": f"{compact(p.spd_impulse_ka)} kA"}
            if item.kind == "inverter":
                return {"tag": f"INV-{v['inverter']}", "dc_input": f"{unit['mppt_count']} MPPT", "power": f"{compact(unit['pac_nom_kw'])} kW",
                        "ac_output": f"{compact(feeder['voltage_v'])} V ca" if feeder else ""}
            if item.kind == "cable":
                return {"tag": f"AC-{v['inverter']}", "cable_spec": f"{compact(feeder['section_mm2'])} mm²"}
            return {"poles": "4P", "curve_rating": f"{compact(feeder['breaker_a'])} A", "breaking_capacity": f"{compact(feeder['short_circuit_ka'])} kA"}
        return texts

    def outputs(self, p, r):
        title = words()["title"]
        sheets = [dict(code=code(p.drawing_code_prefix, g.number), title=f"{title} {g.board}", format=r.context["sheet_format"],
                       inverter=g.board, strings=list(g.circuits), svg=f"{code(p.drawing_code_prefix, g.number)}.svg",
                       dxf=f"{code(p.drawing_code_prefix, g.number)}.dxf") for g in r.pages]
        return [Output("pv_diagram.sheets", sheets, "-", "calculated")]

    def markers(self, p, r):
        w = words()
        rows = [f"| {w['sheet']} | {w['inverter']} | {w['strings']} |", "|---|---|---|"]
        rows += [f"| {code(p.drawing_code_prefix, g.number)} | {g.board} | {', '.join(g.circuits)} |" for g in r.pages]
        groups = domain.groups(r.data["dc.strings"])
        mppt = [f"| {w['inverter']} | MPPT | {w['strings']} |", "|---|---|---|"]
        mppt += [f"| INV-{g.inverter} | {g.mppt} | {', '.join(s['string'] for s in g.strings)} |" for g in groups]
        return {"SHEET_FORMAT": r.context["sheet_format"], "SHEETS_TABLE": "\n".join(rows), "MPPT_TABLE": "\n".join(mppt),
                "SPD_CLASS": p.spd_class, "SPD_KA": compact(p.spd_impulse_ka), "SHEET_COUNT": str(len(r.pages)),
                "OPEN_MATTERS": "\n".join(f"- {m}" for m in self._matters(r, w)) or w["no_matters"]}

    @staticmethod
    def _matters(r, w):
        found = [w["matters"]["layout"].format(problem=r.problem)] if r.problem else []
        found += [w["matters"]["no_ac"]] if not r.data["ac.feeder"] else []
        found += [w["matters"]["no_section"]] if not r.data["dc.section"] else []
        return found

    def serialize(self, p, r):
        return dict(pages=[dict(inverter=g.board, number=g.number, strings=list(g.circuits)) for g in r.pages], problem=r.problem)

    def blockers(self, p, r):
        return [words()["matters"]["layout"].format(problem=r.problem)] if r.problem else []

    def _fields(self, r, page, sheet):
        w, tb, who = words(), r.context["title_block"], r.context["identity"]
        return {"company": tb["company"], "drawn_name": tb["drawn_by"], "checked_name": tb["checked_by"], "approved_name": tb["approved_by"],
                "drawn_date": tb["issue_date"], "checked_date": tb["issue_date"], "approved_date": tb["issue_date"],
                "client": who.get("client", ""), "scale": w["not_to_scale"], "title": w["title"], "title_2": page.board,
                "drawing_number": sheet, "issue": f"{w['revision']} {tb['revision']} - {tb['status']}", "notes": f"{page.number}/{page.total}"}

    def figures(self, p, r, directory):
        ctx, lang, written, texts = r.context, language.current(), [], self.slots(p, r)
        for page in r.pages:
            sheet = code(p.drawing_code_prefix, page.number)
            fields = self._fields(r, page, sheet)
            body = render.scene_svg(page.items, self.library, texts, self.spec.cap_height_ratio, self.catalog.layer("sld.diagram").lineweight_mm)
            write_text(Path(directory) / f"{sheet}.svg", render.page_svg(self.spec, lang, ctx["sheet_format"], ctx["modifications_list"], body, fields))
            (Path(directory) / f"{sheet}.dxf").write_bytes(render.page_dxf(self.catalog, self.spec, self.library, texts, lang, ctx["sheet_format"],
                                                                         ctx["modifications_list"], page.items, fields, p.layout.curve_segments,
                                                                         self.catalog.text_style["font"]["regular"]))
            written += [Path(directory) / f"{sheet}.svg", Path(directory) / f"{sheet}.dxf"]
        return written
