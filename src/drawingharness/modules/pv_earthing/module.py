"""Plugin facade of the PV earthing diagram: one IRAM sheet, as SVG and DXF."""
from dataclasses import dataclass
from pathlib import Path

from drawingharness.contracts.envelope import Output
from drawingharness.core import language
from drawingharness.core.errors import DiagramError
from drawingharness.core.formatting import compact
from drawingharness.core.module import Module
from drawingharness.core.storage import read_json, write_text
from drawingharness.knowledge.standards import default_standards
from drawingharness.modules.pv_earthing import domain, parameters
from drawingharness.shared.diagrams import render
from drawingharness.shared.styles import default_catalog
from drawingharness.shared.symbols import default_library
from drawingharness.shared.titleblock import load_spec

HERE = Path(__file__).parent
CONTEXT = ("sheet_format", "title_block", "free_zone", "identity", "modifications_list")
DATA = ("inverter.units", "earthing.system", "earthing.max_resistance", "protection.rcd_ma", "dc.bonding_section")
SLOTS = {domain.FRAMES: ("tag", "power_wp", "voc", "isc"), domain.INVERTER: ("tag", "dc_input", "ac_output", "power"),
         domain.ELECTRODE: ("tag",)}


def words():
    return read_json(HERE / f"words.{language.current()}.json")


@dataclass(frozen=True)
class Results:
    page: object  # the Page, or None when it does not fit
    data: dict
    problem: str
    context: dict


class PvEarthingModule(Module):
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

    @staticmethod
    def labels(p, data, w):
        """Header and conductor wording with the values of the design; a value it did not give is said, never guessed."""
        rcd, section, limit = data["protection.rcd_ma"], data["dc.bonding_section"], data["earthing.max_resistance"]
        header = w["header"].format(system=data["earthing.system"]) + (w["rcd"].format(ma=compact(rcd)) if rcd else "")
        size = w["section"].format(mm2=compact(section)) if section else w["section_open"]
        bonding = w["bonding"].format(section=size, material=(" " + p.conductor_material) if p.conductor_material else "")
        earthing = w["earthing"] + (w["limit"].format(ohm=compact(round(limit))) if limit else "")
        return header, {"bonding": bonding, "earthing": earthing, "board": w["board"]}

    def compute(self, p, requirements):
        data = {name: requirements.get(name) for name in DATA}
        context = {name: requirements[f"drawing.{name}"] for name in CONTEXT}
        header, labels = self.labels(p, data, words())
        try:
            found = domain.page(int(data["inverter.units"]), self._symbol_data(), context["free_zone"], p.layout, header,
                                labels)
            return Results(found, data, "", context)
        except DiagramError as error:
            return Results(None, data, str(error), context)

    def slots(self, p, r):
        w = words()

        def texts(item):
            values = dict.fromkeys(SLOTS[item.symbol], "")
            n = item.values.get("inverter")
            values["tag"] = {"frames": w["frames"].format(n=n), "inverter": f"INV-{n}", "electrode": w["electrode"]}[item.kind]
            return values
        return texts

    def outputs(self, p, r):
        sheets = [dict(code=p.drawing_code, title=words()["title"], format=r.context["sheet_format"], svg=f"{p.drawing_code}.svg",
                       dxf=f"{p.drawing_code}.dxf")] if r.page else []
        return [Output("pv_earthing.sheets", sheets, "-", "calculated")]

    def markers(self, p, r):
        w, d = words(), r.data
        none = w["none"]
        rows = [f"| {w['item']} | {w['value']} |", "|---|---|",
                f"| {w['system']} | {d['earthing.system']} |",
                f"| {w['rcd_row']} | {compact(d['protection.rcd_ma']) + ' mA' if d['protection.rcd_ma'] else none} |",
                f"| {w['limit_row']} | {compact(round(d['earthing.max_resistance'])) + ' Ω' if d['earthing.max_resistance'] else none} |",
                f"| {w['section_row']} | {compact(d['dc.bonding_section']) + ' mm²' if d['dc.bonding_section'] else none} |",
                f"| {w['columns']} | {d['inverter.units']} |"]
        return {"SHEET": p.drawing_code, "SHEET_FORMAT": r.context["sheet_format"], "TABLE": "\n".join(rows),
                "OPEN_MATTERS": "\n".join(f"- {m}" for m in self._matters(r, w)) or w["no_matters"]}

    @staticmethod
    def _matters(r, w):
        found = [w["matters"]["layout"].format(problem=r.problem)] if r.problem else []
        found += [w["matters"][key] for key, name in (("no_section", "dc.bonding_section"), ("no_limit", "earthing.max_resistance"))
                  if not r.data[name]]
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
