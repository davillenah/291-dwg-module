"""Plugin facade of the multi-line diagram: lays out each board with its conductors and writes SVG and DXF sheets."""
import re
from dataclasses import dataclass
from pathlib import Path

from drawingharness.contracts.envelope import Output
from drawingharness.core import language
from drawingharness.core.formatting import compact
from drawingharness.core.module import Module
from drawingharness.core.storage import read_json, write_text
from drawingharness.knowledge.standards import default_standards
from drawingharness.modules.multi_line_diagram import domain, parameters
from drawingharness.shared.diagrams import labels, render, terminals
from drawingharness.shared.styles import default_catalog
from drawingharness.shared.symbols import default_library
from drawingharness.shared.titleblock import load_spec

HERE = Path(__file__).parent
SAFE = re.compile(r"[^A-Za-z0-9._-]+")


def words():
    return read_json(HERE / f"words.{language.current()}.json")


@dataclass(frozen=True)
class Results:
    pages: tuple
    circuit_count: int
    context: dict


def stem(prefix, board, number):
    return f"{prefix}-{SAFE.sub('-', board).strip('-')}-{number:02d}"


class MultiLineDiagramModule(Module):
    def __init__(self):
        self.spec, self.catalog, self.library = load_spec(default_standards()), default_catalog(), default_library()
        self.mapping = read_json(HERE / "symbols.json")

    def parse(self, raw):
        return parameters.parse(raw)

    def _symbol_data(self):
        """Ports (name -> position) and height of every symbol of the multi-line library."""
        return {r.catalog_id: {"ports": {q["id"]: (q["x"], q["y"]) for q in r.ports}, "height": r.size_mm[1]}
                for r in self.library.records if r.view == "mld"}

    def compute(self, p, requirements):
        system = requirements["supply.system"]
        circuits = [{**c, "voltage_v": system["nominal_voltage_v"] if c["phases"] == 3 else system["phase_voltage_v"]}
                    for c in requirements["loads.circuits"]]
        data = self._symbol_data()
        poles_of = lambda c: domain.pole_count(c, p.poles_single_phase, p.poles_three_phase)  # noqa: E731
        pages = []
        for board in requirements["loads.boards"]:
            own = [c for c in circuits if c["board"] == board["id"]]
            pages += domain.plan_board(board, own, requirements["protection.devices"], requirements["feeders.sections"], data, set(data),
                                       self.mapping, requirements["drawing.free_zone"], p.layout, poles_of, p.poles_three_phase)
        context = {n: requirements[f"drawing.{n}"] for n in ("sheet_format", "title_block", "free_zone", "identity", "modifications_list")}
        return Results(tuple(pages), len(circuits), context)

    def outputs(self, p, r):
        title = words()["title"]
        sheets = [dict(code=stem(p.drawing_code_prefix, g.board, g.number), title=f"{title} {g.board}", format=r.context["sheet_format"],
                       board=g.board, page=g.number, pages=g.total, circuits=list(g.circuits),
                       svg=f"{stem(p.drawing_code_prefix, g.board, g.number)}.svg", dxf=f"{stem(p.drawing_code_prefix, g.board, g.number)}.dxf")
                  for g in r.pages]
        return [Output("multiline.sheets", sheets, "-", "calculated")]

    def markers(self, p, r):
        w, lay = words(), p.layout
        rows = "\n".join(f"| {stem(p.drawing_code_prefix, g.board, g.number)} | {g.board} | {g.number} / {g.total} | {', '.join(g.circuits) or w['none']} |" for g in r.pages)
        head = f"| {w['sheet']} | {w['board']} | {w['page']} | {w['circuits']} |\n|---|---|---|---|\n"
        return {"SHEET_FORMAT": r.context["sheet_format"], "PITCH": compact(lay.circuit_pitch_mm), "CONDUCTOR_PITCH": compact(lay.conductor_pitch_mm),
                "POLES_SINGLE": str(p.poles_single_phase), "POLES_THREE": str(p.poles_three_phase), "CODE_PREFIX": p.drawing_code_prefix,
                "BOARD_COUNT": str(len({g.board for g in r.pages})), "CIRCUIT_COUNT": str(r.circuit_count), "SHEET_COUNT": str(len(r.pages)),
                "SHEETS_TABLE": head + rows}

    def serialize(self, p, r):
        return dict(pages=[dict(board=g.board, number=g.number, total=g.total, circuits=list(g.circuits)) for g in r.pages], circuit_count=r.circuit_count)

    @staticmethod
    def _slots(item):
        return labels.slots_for(item.kind, item.values)

    def _fields(self, r, page, code):
        w, tb, who = words(), r.context["title_block"], r.context["identity"]
        return {"company": tb["company"], "drawn_name": tb["drawn_by"], "checked_name": tb["checked_by"], "approved_name": tb["approved_by"],
                "drawn_date": tb["issue_date"], "checked_date": tb["issue_date"], "approved_date": tb["issue_date"],
                "client": who.get("client", ""), "scale": w["not_to_scale"], "title": w["title"], "title_2": page.board, "drawing_number": code,
                "issue": f"{w['revision']} {tb['revision']} - {tb['status']}", "notes": f"{page.number}/{page.total}"}

    def figures(self, p, r, directory):
        """Write the SVG and DXF of every page."""
        ctx, lang, written = r.context, language.current(), []
        for page in r.pages:
            code = stem(p.drawing_code_prefix, page.board, page.number)
            fields = self._fields(r, page, code)
            body = render.scene_svg(page.items, self.library, self._slots, self.spec.cap_height_ratio, self.catalog.layer("sld.diagram").lineweight_mm)
            svg = render.page_svg(self.spec, lang, ctx["sheet_format"], ctx["modifications_list"], body, fields)
            dxf = render.page_dxf(self.catalog, self.spec, self.library, self._slots, lang, ctx["sheet_format"], ctx["modifications_list"], page.items, fields,
                                  p.layout.curve_segments, self.catalog.text_style["font"]["regular"])
            write_text(Path(directory) / f"{code}.svg", svg)
            (Path(directory) / f"{code}.dxf").write_bytes(dxf)
            written += [Path(directory) / f"{code}.svg", Path(directory) / f"{code}.dxf"]
        return written

    def warnings(self, p, r):
        """A line still lying inside a symbol after the cut at its terminals (one drawn across it) must be redrawn."""
        spans, w = terminals.spans(self._symbol_data()), words()
        return [w["line_inside"].format(board=page.board, page=page.number, symbol=symbol)
                for page in r.pages for _, symbol in terminals.lines_inside(page.items, spans)]
