"""Plugin facade of the PV string wiring plan."""
from pathlib import Path

from drawingharness.contracts.envelope import Output
from drawingharness.core import language
from drawingharness.core.formatting import compact
from drawingharness.core.module import Module
from drawingharness.core.storage import read_json
from drawingharness.modules.pv_string_plan import domain, drawing, parameters
from drawingharness.shared.styles import default_catalog

HERE = Path(__file__).parent
PREVIEW = "pv_string_plan.png"


def words():
    return read_json(HERE / f"words.{language.current()}.json")


class PvStringPlanModule(Module):
    def __init__(self):
        self.catalog = default_catalog()

    def parse(self, raw):
        return parameters.parse(raw)

    def compute(self, p, requirements):
        frame = requirements.get("layout.frame") or {}
        position = requirements.get("dc.inverter_position") or {}
        return domain.plan(requirements["layout.placements"], requirements["dc.strings"], float(frame.get("row_bearing_deg", 90.0)),
                           position.get("along_m"))

    def outputs(self, p, r):
        return [Output("pv_plan.strings", dict(drawing=f"{p.drawing_code}.dxf", modules=len(r.modules), strings=len(r.strings),
                                               wired=sum(bool(m.string) for m in r.modules)), "-", "calculated")]

    def markers(self, p, r):
        w = words()
        rows = [f"| {w['string']} | {w['inverter_col']} | {w['mppt']} | {w['modules']} | {w['length']} |", "|---|---|---|---|---|"]
        rows += [f"| {s.tag} | {s.inverter} | {s.mppt} | {len(s.path)} | {compact(round(s.length_m, 1))} |" for s in r.strings]
        return {"DRAWING": f"{p.drawing_code}.dxf", "TABLE_STRINGS": "\n".join(rows), "MODULES": str(len(r.modules)),
                "STRINGS": str(len(r.strings)), "INVERTERS": str(len({s.inverter for s in r.strings})),
                "OPEN_MATTERS": "\n".join(f"- {t}" for _, t in self._matters(r, w)) or w["no_matters"]}

    @staticmethod
    def _matters(r, w):
        m = w["matters"]
        found = [("unplaced", m["unplaced"].format(modules=", ".join(r.unplaced)))] if r.unplaced else []
        found += [("repeated", m["repeated"].format(modules=", ".join(r.repeated)))] if r.repeated else []
        found += [("unwired", m["unwired"].format(count=len(r.unwired)))] if r.unwired else []
        found += [("no_inverter", m["no_inverter"])] if r.inverter is None else []
        return found

    def serialize(self, p, r):
        return dict(strings=[dict(tag=s.tag, inverter=s.inverter, mppt=s.mppt, modules=len(s.path), length_m=s.length_m) for s in r.strings],
                    inverter=r.inverter, unplaced=list(r.unplaced), unwired=list(r.unwired), repeated=list(r.repeated))

    def blockers(self, p, r):
        return [t for kind, t in self._matters(r, words()) if kind in ("unplaced", "repeated")]

    def figures(self, p, r, directory):
        directory = Path(directory)
        target = directory / f"{p.drawing_code}.dxf"
        target.write_bytes(drawing.dxf(self.catalog, self.catalog.text_style["font"]["regular"], r, p.text_height_m,
                                       p.inverter_size_m, p.module_tags))
        return [target, drawing.preview(r, words(), directory / PREVIEW)]
