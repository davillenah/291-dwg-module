"""Plugin facade of the single-line diagram: lays out each board and writes its sheets as SVG and DXF."""
import re
from dataclasses import dataclass
from pathlib import Path

from drawingharness.contracts.envelope import Output
from drawingharness.core import language
from drawingharness.core.formatting import compact
from drawingharness.core.module import Module
from drawingharness.core.storage import read_json, write_text
from drawingharness.knowledge.standards import default_standards
from drawingharness.modules.single_line_diagram import domain, parameters
from drawingharness.shared.diagrams import labels, render, terminals
from drawingharness.shared.styles import default_catalog
from drawingharness.shared.symbols import default_library
from drawingharness.shared.titleblock import load_spec

HERE = Path(__file__).parent
SAFE = re.compile(r"[^A-Za-z0-9._-]+")
FONT_KEY = "font"


def words():
    return read_json(HERE / f"words.{language.current()}.json")


@dataclass(frozen=True)
class Results:
    pages: tuple
    unprotected: tuple
    circuit_count: int
    context: dict  # what the drawing basis published and the sheets need
    unfused: tuple = ()  # pilot lamps not fed through a fuse


def stem(prefix, board, number):
    """Drawing code of a page, also the name of its files."""
    return f"{prefix}-{SAFE.sub('-', board).strip('-')}-{number:02d}"


class SingleLineDiagramModule(Module):
    def __init__(self):
        self.spec, self.catalog, self.library = load_spec(default_standards()), default_catalog(), default_library()
        self.mapping = read_json(HERE / "symbols.json")

    def parse(self, raw):
        return parameters.parse(raw)

    def _symbol_data(self):
        """Port data of every mapped symbol: where the chain continues and how tall a terminal one is."""
        ids = {*self.mapping["protection"].values(), *(s for chain in self.mapping["with_residual_current"].values() for s in chain),
               self.mapping["cable"], *self.mapping["load"].values()}
        data = {}
        for symbol in ids:
            ports = {p["id"]: (p["x"], p["y"]) for p in self.library.ports(symbol)}
            data[symbol] = {"bottom": ports.get("bottom"), "height": self.library.resolve(symbol).size_mm[1], "ports": ports}
        return data

    @staticmethod
    def _table(p):
        """The rows under the columns, when the project asks for them, with their titles in the language of the run."""
        if not p.table_rows:
            return None
        return domain.Table(p.table_rows, words()["table_rows"], p.table_row_mm, labels.table_cell)

    @staticmethod
    def _voltage(circuit, system):
        return system["nominal_voltage_v"] if circuit["phases"] == 3 else system["phase_voltage_v"]

    def compute(self, p, requirements):
        system = requirements["supply.system"]
        circuits = [{**c, "voltage_v": self._voltage(c, system)} for c in requirements["loads.circuits"]]
        devices, feeders, symbols = requirements["protection.devices"], requirements["feeders.sections"], self._symbol_data()
        pages = []
        for board in requirements["loads.boards"]:
            own = [c for c in circuits if c["board"] == board["id"]]
            pages += domain.plan_board(board, own, devices, feeders, symbols, self.mapping, requirements["drawing.free_zone"], p.layout,
                                       self._table(p), tuple(self.mapping.get("group_types", ())))
        context = {name: requirements[f"drawing.{name}"] for name in ("sheet_format", "title_block", "free_zone", "identity", "modifications_list")}
        unfused = domain.unfused(devices, self.mapping.get("pilot_types", ()), self.mapping.get("fuse_types", ()))
        return Results(tuple(pages), tuple(domain.unprotected(circuits, devices)), len(circuits), context, tuple(unfused))

    def outputs(self, p, r):
        title = words()["title"]
        sheets = [dict(code=stem(p.drawing_code_prefix, g.board, g.number), title=f"{title} {g.board}", format=r.context["sheet_format"],
                       board=g.board, page=g.number, pages=g.total, circuits=list(g.circuits),
                       svg=f"{stem(p.drawing_code_prefix, g.board, g.number)}.svg", dxf=f"{stem(p.drawing_code_prefix, g.board, g.number)}.dxf")
                  for g in r.pages]
        return [Output("diagram.sheets", sheets, "-", "calculated")]

    def markers(self, p, r):
        w = words()
        rows = "\n".join(f"| {stem(p.drawing_code_prefix, g.board, g.number)} | {g.board} | {g.number} / {g.total} | {', '.join(g.circuits) or w['none']} |" for g in r.pages)
        head = f"| {w['sheet']} | {w['board']} | {w['page']} | {w['circuits']} |\n|---|---|---|---|\n"
        note = "\n".join(f"- {w['unprotected'].format(circuit=c)}" for c in r.unprotected) or w['all_protected']
        zone = r.context["free_zone"]
        return {"SHEET_FORMAT": r.context["sheet_format"], "PITCH": compact(p.layout.circuit_pitch_mm),
                "MARGIN": compact(p.layout.margin_mm), "COLUMNS": str(domain.columns_per_page(zone["width_mm"], p.layout)),
                "CODE_PREFIX": p.drawing_code_prefix, "BOARD_COUNT": str(len({g.board for g in r.pages})),
                "CIRCUIT_COUNT": str(r.circuit_count), "SHEET_COUNT": str(len(r.pages)), "SHEETS_TABLE": head + rows, "OPEN_MATTERS": note}

    def serialize(self, p, r):
        return dict(pages=[dict(board=g.board, number=g.number, total=g.total, circuits=list(g.circuits)) for g in r.pages],
                    unprotected=list(r.unprotected), circuit_count=r.circuit_count)

    def blockers(self, p, r):
        w = words()
        return [w["unprotected"].format(circuit=c) for c in r.unprotected]

    @staticmethod
    def _slots(item):
        return labels.slots_for(item.kind, item.values)

    def _fields(self, r, page, code):
        w, tb = words(), r.context["title_block"]
        who = r.context["identity"]
        return {"company": tb["company"], "drawn_name": tb["drawn_by"], "checked_name": tb["checked_by"], "approved_name": tb["approved_by"],
                "drawn_date": tb["issue_date"], "checked_date": tb["issue_date"], "approved_date": tb["issue_date"],
                "client": who.get("client", ""), "scale": w["not_to_scale"], "title": w["title"], "title_2": page.board,
                "drawing_number": code, "issue": f"{w['revision']} {tb['revision']} - {tb['status']}", "notes": f"{page.number}/{page.total}"}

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
        """A line still lying inside a symbol after the cut at its terminals (one drawn across it) must be redrawn; a pilot
        lamp not fed through a fuse must be."""
        spans, w = terminals.spans(self._symbol_data()), words()
        lines = [w["line_inside"].format(board=page.board, page=page.number, symbol=symbol)
                 for page in r.pages for _, symbol in terminals.lines_inside(page.items, spans)]
        return lines + [w["pilot_unfused"].format(device=d) for d in r.unfused]
