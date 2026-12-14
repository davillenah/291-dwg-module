"""Plugin facade of the drawing basis: validates what the project declares and publishes it for every drawing."""
from dataclasses import asdict
from pathlib import Path

from drawingharness.contracts.envelope import Output
from drawingharness.core import language
from drawingharness.core.formatting import compact
from drawingharness.core.module import Module
from drawingharness.core.storage import read_json
from drawingharness.knowledge.standards import default_standards
from drawingharness.modules.design_basis import domain, parameters
from drawingharness.shared.styles import default_catalog
from drawingharness.shared.titleblock import load_spec


def words():
    return read_json(Path(__file__).parent / f"words.{language.current()}.json")


class DesignBasisModule(Module):
    def __init__(self):
        self.spec = load_spec(default_standards())
        self.catalog = default_catalog()

    def parse(self, raw):
        return parameters.parse(raw, tuple(self.spec.formats), self.catalog.discipline_ids())

    def compute(self, p, requirements):
        return domain.free_zone(self.spec, p.sheet_format, p.modifications_list, p.scale_denominator)

    def outputs(self, p, zone):
        return [Output("drawing.sheet_format", p.sheet_format, "-", "input"),
                Output("drawing.scale_denominator", p.scale_denominator, "-", "input"),
                Output("drawing.units", p.units, "-", "input"),
                Output("drawing.disciplines", list(p.disciplines), "-", "input"),
                Output("drawing.title_block", dict(p.title_block), "-", "input"),
                Output("drawing.free_zone", asdict(zone), "mm", "calculated"),
                Output("drawing.identity", dict(p.identity), "-", "input"),
                Output("drawing.modifications_list", p.modifications_list, "-", "input")]

    def markers(self, p, zone):
        w, who = words(), p.identity
        return {"CLIENT": who.get("client", w["dash"]), "SITE": who.get("site", w["dash"]),
                "LOCALITY": who.get("locality", w["dash"]), "SHEET_FORMAT": p.sheet_format,
                "MODIFICATIONS_LIST": w["yes"] if p.modifications_list else w["no"],
                "SCALE": f"1:{compact(p.scale_denominator)}", "UNITS": w["units"][p.units],
                "DISCIPLINES": ", ".join(self.catalog.discipline_name(d, language.current()) for d in p.disciplines),
                "COMPANY": p.title_block["company"], "DRAWN_BY": p.title_block["drawn_by"],
                "CHECKED_BY": p.title_block["checked_by"], "APPROVED_BY": p.title_block["approved_by"],
                "REVISION": p.title_block["revision"], "STATUS": p.title_block["status"], "ISSUE_DATE": p.title_block["issue_date"],
                "FREE_WIDTH": compact(round(zone.width_mm, 2)), "FREE_HEIGHT": compact(round(zone.height_mm, 2)),
                "REAL_WIDTH": compact(round(zone.real_width_m, 2)), "REAL_HEIGHT": compact(round(zone.real_height_m, 2))}

    def serialize(self, p, zone):
        return dict(identity=p.identity, sheet_format=p.sheet_format, modifications_list=p.modifications_list,
                    scale_denominator=p.scale_denominator, units=p.units, disciplines=list(p.disciplines),
                    title_block=p.title_block, free_zone=asdict(zone))
