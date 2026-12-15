"""Plugin facade of the transmittal."""
from pathlib import Path

from drawingharness.contracts.envelope import Output
from drawingharness.core import language
from drawingharness.core.module import Module
from drawingharness.core.storage import read_json
from drawingharness.modules.transmittal import domain, parameters


def words():
    return read_json(Path(__file__).parent / f"words.{language.current()}.json")


class TransmittalModule(Module):
    def parse(self, raw):
        return parameters.parse(raw)

    def compute(self, p, requirements):
        return dict(files=domain.file_rows(requirements["sheets.list"], [*requirements["diagram.sheets"], *requirements.get("multiline.sheets", []),
                                                  *requirements.get("plan.sheets", [])]), title_block=requirements["drawing.title_block"])

    def outputs(self, p, r):
        document = dict(number=p.number, recipient=p.recipient, purpose=p.purpose, issue_date=r["title_block"]["issue_date"], files=r["files"])
        return [Output("transmittal.document", document, "-", "calculated")]

    def markers(self, p, r):
        w = words()
        head = f"| {w['code']} | {w['title']} | {w['file']} | {w['type']} | {w['revision']} |\n|---|---|---|---|---|\n"
        body = "\n".join(f"| {f['code']} | {f['title']} | {f['file']} | {f['kind']} | {f['revision']} |" for f in r["files"])
        return {"NUMBER": p.number, "RECIPIENT": p.recipient, "PURPOSE": p.purpose, "ISSUE_DATE": r["title_block"]["issue_date"],
                "FILE_COUNT": str(len(r["files"])), "FILE_TABLE": head + body}

    def serialize(self, p, r):
        return dict(number=p.number, recipient=p.recipient, purpose=p.purpose, files=r["files"])
