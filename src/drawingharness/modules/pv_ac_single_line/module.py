"""Plugin facade of the PV AC single-line diagram: one IRAM sheet, as SVG and DXF."""
from dataclasses import dataclass
from pathlib import Path

from drawingharness.contracts.envelope import Output
from drawingharness.core import language
from drawingharness.core.errors import DiagramError
from drawingharness.core.formatting import compact
from drawingharness.core.module import Module
from drawingharness.core.storage import read_json, write_text
from drawingharness.knowledge.standards import default_standards
from drawingharness.modules.pv_ac_single_line import domain, parameters
from drawingharness.shared.diagrams import render
from drawingharness.shared.styles import default_catalog
from drawingharness.shared.symbols import default_library
from drawingharness.shared.titleblock import load_spec

HERE = Path(__file__).parent
CONTEXT = ("sheet_format", "title_block", "free_zone", "identity", "modifications_list")
DATA = ("ac.feeder", "inverter.units", "inverter.unit", "ac.ct_ratio", "grid.profile")


def words():
    return read_json(HERE / f"words.{language.current()}.json")


@dataclass(frozen=True)
class Results:
    page: object  # the Page, or None when it does not fit
    data: dict
    problem: str
    context: dict


class PvAcSingleLineModule(Module):
    def __init__(self):
        self.spec, self.catalog, self.library = load_spec(default_standards()), default_catalog(), default_library()

    def parse(self, raw):
        return parameters.parse(raw)

    def _symbol_data(self):
        data = {}
        for symbol in domain.SYMBOLS:
            ports = {q["id"]: (q["x"], q["y"]) for q in self.library.ports(symbol)}
            data[symbol] = {"bottom": ports.get("bottom"), "secondary": ports.get("secondary"), "height": self.library.resolve(symbol).size_mm[1]}
        return data

    def _board(self, data, w):
        grid = data["grid.profile"] or {}
        name = grid.get("board") or w["board"]
        limit = grid.get("export_limit_kw")
        return name + (f" · {w['export_limit'].format(kw=compact(limit))}" if limit else "")

    def compute(self, p, requirements):
        data = {name: requirements.get(name) for name in DATA}
        context = {name: requirements[f"drawing.{name}"] for name in CONTEXT}
        try:
            found = domain.page(int(data["inverter.units"]), bool(data["ac.ct_ratio"]), self._symbol_data(), context["free_zone"],
                                p.layout, self._board(data, words()))
            return Results(found, data, "", context)
        except DiagramError as error:
            return Results(None, data, str(error), context)

    def slots(self, p, r):
        feeder, unit, ratio = r.data["ac.feeder"], r.data["inverter.unit"], r.data["ac.ct_ratio"]
        w = words()
        labels = {"ct": {"tag": f"TI {ratio}"}, "meter": {"tag": "M1", "ct_ratio": ratio or "", "accuracy_class": p.meter_accuracy_class, "model": ""},
                  "main": {"tag": f"Q0 {compact(feeder['main_breaker_a'])} A"},
                  "rcd": {"poles": "4P", "rated_current": f"{compact(feeder['main_breaker_a'])} A", "sensitivity": f"{compact(feeder['rcd_ma'])} mA"}}

        def texts(item):
            n = item.values.get("inverter")
            if item.kind == "breaker":
                return {"poles": "4P", "curve_rating": f"{compact(feeder['breaker_a'])} A", "breaking_capacity": f"{compact(feeder['short_circuit_ka'])} kA"}
            if item.kind == "cable":
                return {"tag": f"AC-{n}", "cable_spec": f"{compact(feeder['section_mm2'])} mm² · {compact(feeder['length_m'])} m"}
            if item.kind == "inverter":
                return {"tag": f"INV-{n}", "power": f"{compact(unit['pac_nom_kw'])} kW", "ac_output": f"{compact(feeder['voltage_v'])} V {w['ac']}", "dc_input": ""}
            return labels[item.kind]
        return texts

    def outputs(self, p, r):
        sheets = [dict(code=p.drawing_code, title=words()["title"], format=r.context["sheet_format"], svg=f"{p.drawing_code}.svg",
                       dxf=f"{p.drawing_code}.dxf")] if r.page else []
        return [Output("pv_ac_diagram.sheets", sheets, "-", "calculated")]

    def markers(self, p, r):
        w, feeder, grid = words(), r.data["ac.feeder"], r.data["grid.profile"] or {}
        rows = [f"| {w['item']} | {w['value']} |", "|---|---|",
                f"| {w['inverters']} | {r.data['inverter.units']} × {compact(r.data['inverter.unit']['pac_nom_kw'])} kW |",
                f"| {w['breaker']} | {compact(feeder['breaker_a'])} A · {compact(feeder['short_circuit_ka'])} kA |",
                f"| {w['cable']} | {compact(feeder['section_mm2'])} mm² · {compact(feeder['length_m'])} m |",
                f"| {w['main']} | {compact(feeder['main_breaker_a'])} A · {compact(feeder['rcd_ma'])} mA |",
                f"| {w['ct']} | {r.data['ac.ct_ratio'] or w['none']} |",
                f"| {w['export']} | {compact(grid['export_limit_kw']) + ' kW' if grid.get('export_limit_kw') else w['none']} |"]
        return {"SHEET": p.drawing_code, "SHEET_FORMAT": r.context["sheet_format"], "TABLE": "\n".join(rows),
                "OPEN_MATTERS": "\n".join(f"- {m}" for m in self._matters(r, w)) or w["no_matters"]}

    @staticmethod
    def _matters(r, w):
        found = [w["matters"]["layout"].format(problem=r.problem)] if r.problem else []
        found += [w["matters"]["no_meter"]] if not r.data["ac.ct_ratio"] else []
        return found

    def serialize(self, p, r):
        return dict(drawn=r.page is not None, problem=r.problem, inverters=r.data["inverter.units"])

    def blockers(self, p, r):
        return [words()["matters"]["layout"].format(problem=r.problem)] if r.problem else []

    def figures(self, p, r, directory):
        if r.page is None:
            return []
        w, tb, who, ctx, lang = words(), r.context["title_block"], r.context["identity"], r.context, language.current()
        fields = {"company": tb["company"], "drawn_name": tb["drawn_by"], "checked_name": tb["checked_by"], "approved_name": tb["approved_by"],
                  "drawn_date": tb["issue_date"], "checked_date": tb["issue_date"], "approved_date": tb["issue_date"],
                  "client": who.get("client", ""), "scale": w["not_to_scale"], "title": w["title"], "title_2": who.get("site", ""),
                  "drawing_number": p.drawing_code, "issue": f"{w['revision']} {tb['revision']} - {tb['status']}", "notes": "1/1"}
        texts = self.slots(p, r)
        body = render.scene_svg(r.page.items, self.library, texts, self.spec.cap_height_ratio, self.catalog.layer("sld.diagram").lineweight_mm)
        svg, dxf = Path(directory) / f"{p.drawing_code}.svg", Path(directory) / f"{p.drawing_code}.dxf"
        write_text(svg, render.page_svg(self.spec, lang, ctx["sheet_format"], ctx["modifications_list"], body, fields))
        dxf.write_bytes(render.page_dxf(self.catalog, self.spec, self.library, texts, lang, ctx["sheet_format"], ctx["modifications_list"],
                                        r.page.items, fields, p.layout.curve_segments, self.catalog.text_style["font"]["regular"]))
        return [svg, dxf]
