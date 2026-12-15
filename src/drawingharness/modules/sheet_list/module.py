"""Plugin facade of the list of drawings."""
from pathlib import Path

from drawingharness.contracts.envelope import Output
from drawingharness.core import language
from drawingharness.core.module import Module
from drawingharness.core.storage import read_json
from drawingharness.modules.sheet_list import domain, parameters


def words():
    return read_json(Path(__file__).parent / f"words.{language.current()}.json")


class SheetListModule(Module):
    def parse(self, raw):
        return parameters.parse(raw)

    def compute(self, p, requirements):
        return domain.sheet_rows([*requirements["diagram.sheets"], *requirements.get("multiline.sheets", []), *requirements.get("plan.sheets", [])], requirements["drawing.title_block"], p.first_number)

    def outputs(self, p, rows):
        return [Output("sheets.list", rows, "-", "calculated")]

    def markers(self, p, rows):
        w = words()
        head = f"| {w['number']} | {w['code']} | {w['title']} | {w['format']} | {w['revision']} | {w['status']} | {w['date']} |\n|---|---|---|---|---|---|---|\n"
        body = "\n".join(f"| {r['number']} | {r['code']} | {r['title']} | {r['format']} | {r['revision']} | {r['status']} | {r['issue_date']} |" for r in rows)
        return {"SHEET_COUNT": str(len(rows)), "FIRST_NUMBER": str(p.first_number), "SHEET_LIST": head + body}

    def serialize(self, p, rows):
        return dict(first_number=p.first_number, sheets=rows)
