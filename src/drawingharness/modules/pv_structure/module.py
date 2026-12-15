"""Plugin facade of the structure sheets of a photovoltaic installation on a structure: general plan, supports and
access ladder. Each sheet is drawn when its section is declared."""
from dataclasses import dataclass
from pathlib import Path

from drawingharness.contracts.envelope import Output
from drawingharness.core import language
from drawingharness.core.formatting import compact
from drawingharness.core.module import Module
from drawingharness.core.storage import read_json
from drawingharness.modules.pv_structure import domain, drawing, parameters
from drawingharness.shared.styles import default_catalog

HERE = Path(__file__).parent


def words():
    return read_json(HERE / f"words.{language.current()}.json")


@dataclass(frozen=True)
class Results:
    sheets: dict  # kind -> (code, domain.Sheet)
    module: str


class PvStructureModule(Module):
    def __init__(self):
        self.catalog = default_catalog()

    def parse(self, raw):
        return parameters.parse(raw)

    def compute(self, p, requirements):
        w, text, sheets = words(), p.text_height_mm, {}
        placements, geometry = requirements["layout.placements"], requirements["structure.geometry"]
        sheet = requirements.get("pv_module.datasheet") or {}
        if p.general:
            position = requirements.get("dc.inverter_position") or {}
            sheets["general"] = (p.general.code, domain.general_plan(
                p.general, placements, geometry["length_m"], position.get("along_m"), text, w["general"]))
        if p.supports:
            length = max(max(q["size_along_m"], q["size_across_m"]) for q in placements) * 1000
            sheets["supports"] = (p.supports.code, domain.supports(p.supports, requirements["array.tilt"], length,
                                                                    geometry["length_m"], text))
        if p.ladder:
            sheets["ladder"] = (p.ladder.code, domain.ladder(p.ladder, text))
        return Results(sheets, f"{sheet.get('brand', '')} {sheet.get('model', '')}".strip())

    def outputs(self, p, r):
        return [Output("pv_structure.sheets", [dict(kind=k, dxf=f"{code}.dxf") for k, (code, _) in r.sheets.items()],
                       "-", "calculated")]

    def markers(self, p, r):
        w = words()
        rows = [f"| {w['sheet']} | {w['code']} | {w['facts']} |", "|---|---|---|"]
        for kind, (code, sheet) in r.sheets.items():
            facts = w["facts_" + kind].format(**{k: (compact(round(v, 1)) if isinstance(v, float) else v)
                                                   for k, v in sheet.facts.items()})
            rows.append(f"| {w['kind_' + kind]} | {code} | {facts} |")
        missing = [w["kind_" + k] for k in ("general", "supports", "ladder") if k not in r.sheets]
        figures = "\n\n".join(
            f"![](./assets/pv_structure_{kind}.png){{ width=95% }}\n\n::: {{custom-style=\"Anexo\"}}\n"
            f"{w['figure']} {n}. {w['kind_' + kind]} ({code}).\n:::" for n, (kind, (code, _)) in enumerate(r.sheets.items(), 1))
        return {"TABLE": "\n".join(rows), "FIGURES": figures,
                "OPEN_MATTERS": w["missing"].format(sheets=", ".join(missing)) if missing else w["no_matters"]}

    def serialize(self, p, r):
        return {kind: dict(code=code, **sheet.facts) for kind, (code, sheet) in r.sheets.items()}

    def figures(self, p, r, directory):
        directory, w, found = Path(directory), words(), []
        font = self.catalog.text_style["font"]["regular"]
        for kind, (code, sheet) in r.sheets.items():
            target = directory / f"{code}.dxf"
            target.write_bytes(drawing.dxf(self.catalog, font, sheet))
            found += [target, drawing.preview(sheet, w["kind_" + kind], directory / f"pv_structure_{kind}.png")]
        return found
