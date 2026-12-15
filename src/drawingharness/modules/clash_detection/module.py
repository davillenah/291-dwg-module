"""Plugin facade of the clash detection between disciplines."""
from pathlib import Path

from drawingharness.contracts.envelope import Output
from drawingharness.core import language
from drawingharness.core.formatting import compact
from drawingharness.core.module import Module
from drawingharness.core.storage import read_json
from drawingharness.modules.clash_detection import domain, parameters

HERE = Path(__file__).parent


def words():
    return read_json(HERE / f"words.{language.current()}.json")


class ClashDetectionModule(Module):
    def parse(self, raw):
        return parameters.parse(raw)

    def compute(self, p, requirements):
        return domain.detect(p.elements, p.rules)

    def outputs(self, p, r):
        rows = [dict(kind=c.kind, a=c.a, b=c.b, gap_m=c.gap_m, asked_m=c.asked_m, at_m=list(c.at)) for c in r]
        return [Output("coordination.clashes", rows, "m", "calculated")]

    def markers(self, p, r):
        w = words()
        by_id = {e.id: e for e in p.elements}
        head = [f"| {w['kind']} | {w['first']} | {w['second']} | {w['gap']} | {w['asked']} | {w['at']} |", "|---|---|---|---|---|---|"]
        rows = [f"| {w['kinds'][c.kind]} | {self._name(by_id[c.a])} | {self._name(by_id[c.b])} | {compact(c.gap_m)} | "
                f"{compact(c.asked_m) if c.asked_m else '-'} | ({compact(c.at[0])}; {compact(c.at[1])}) |" for c in r]
        rules = [f"| {w['pair']} | {w['separation']} |", "|---|---|"]
        rules += [f"| {x.a} - {x.b} | {w['ignored'] if x.ignore else compact(x.clearance_m)} |" for x in p.rules]
        count = {k: sum(1 for c in r if c.kind == k) for k in domain.RANK}
        return {"ELEMENTS": str(len(p.elements)), "DISCIPLINES": ", ".join(sorted({e.discipline for e in p.elements})),
                "TABLE_RULES": "\n".join(rules) if p.rules else w["no_rules"], "TABLE_CLASHES": "\n".join(head + rows) if r else w["no_clashes"],
                "HARD": str(count["hard"]), "MAINTENANCE": str(count["maintenance"]), "CLEARANCE": str(count["clearance"]),
                "OPEN_MATTERS": "\n".join(f"- {m}" for m in self._matters(r, w)) or w["no_matters"]}

    @staticmethod
    def _name(e):
        return f"{e.id} ({e.discipline}, {e.kind})"

    @staticmethod
    def _matters(r, w):
        return [w["matters"][c.kind].format(a=c.a, b=c.b) for c in r]

    def serialize(self, p, r):
        return dict(clashes=[dict(kind=c.kind, a=c.a, b=c.b, gap_m=c.gap_m) for c in r])

    def blockers(self, p, r):
        w = words()
        return [w["matters"]["hard"].format(a=c.a, b=c.b) for c in r if c.kind == "hard"]
