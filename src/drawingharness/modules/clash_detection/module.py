"""Plugin facade of the clash detection between disciplines."""
from pathlib import Path

from drawingharness.contracts.envelope import Output
from drawingharness.core import language
from drawingharness.core.formatting import compact
from drawingharness.core.module import Module
from drawingharness.core.storage import read_json
from drawingharness.core.errors import ParameterError
from drawingharness.modules.clash_detection import domain, parameters

HERE = Path(__file__).parent


def words():
    return read_json(HERE / f"words.{language.current()}.json")


class ClashDetectionModule(Module):
    def parse(self, raw):
        return parameters.parse(raw)

    def compute(self, p, requirements):
        return domain.detect(self.elements(p, requirements), p.rules)

    @staticmethod
    def elements(p, requirements):
        """The declared elements, and the raceways `cable-routing` published when the project asks for them."""
        if not p.use_raceways:
            return p.elements
        published = requirements.get("raceways.elements")
        if published is None:
            raise ParameterError("clash-detection.use_raceways: no module of the project publishes raceways.elements")
        taken = {e.id for e in p.elements}
        found = [domain.Element(e["id"], e["discipline"], e["kind"], tuple(tuple(x) for x in e["points"]), e["width_m"],
                                e["z_bottom_m"], e["z_top_m"], 0.0) for e in published if e["id"] not in taken]
        return p.elements + tuple(found)

    def outputs(self, p, r):
        rows = [dict(kind=c.kind, a=c.a, b=c.b, gap_m=c.gap_m, asked_m=c.asked_m, at_m=list(c.at)) for c in r]
        return [Output("coordination.clashes", rows, "m", "calculated")]

    def markers(self, p, r):
        w = words()
        by_id = {e.id: e for e in p.elements}
        head = [f"| {w['kind']} | {w['first']} | {w['second']} | {w['gap']} | {w['asked']} | {w['at']} |", "|---|---|---|---|---|---|"]
        rows = [f"| {w['kinds'][c.kind]} | {self._name(by_id, c.a)} | {self._name(by_id, c.b)} | {compact(c.gap_m)} | "
                f"{compact(c.asked_m) if c.asked_m else '-'} | ({compact(c.at[0])}; {compact(c.at[1])}) |" for c in r]
        rules = [f"| {w['pair']} | {w['separation']} |", "|---|---|"]
        rules += [f"| {x.a} - {x.b} | {w['ignored'] if x.ignore else compact(x.clearance_m)} |" for x in p.rules]
        count = {k: sum(1 for c in r if c.kind == k) for k in domain.RANK}
        return {"ELEMENTS": str(len(p.elements)), "DISCIPLINES": ", ".join(sorted({e.discipline for e in p.elements})),
                "TABLE_RULES": "\n".join(rules) if p.rules else w["no_rules"], "TABLE_CLASHES": "\n".join(head + rows) if r else w["no_clashes"],
                "HARD": str(count["hard"]), "MAINTENANCE": str(count["maintenance"]), "CLEARANCE": str(count["clearance"]),
                "OPEN_MATTERS": "\n".join(f"- {m}" for m in self._matters(r, w)) or w["no_matters"]}

    @staticmethod
    def _name(by_id, ident):
        """An element with its discipline and kind; a published raceway (not declared here) by its id."""
        e = by_id.get(ident)
        return f"{e.id} ({e.discipline}, {e.kind})" if e else ident

    @staticmethod
    def _matters(r, w):
        return [w["matters"][c.kind].format(a=c.a, b=c.b) for c in r]

    def serialize(self, p, r):
        return dict(clashes=[dict(kind=c.kind, a=c.a, b=c.b, gap_m=c.gap_m) for c in r])

    def blockers(self, p, r):
        w = words()
        return [w["matters"]["hard"].format(a=c.a, b=c.b) for c in r if c.kind == "hard"]
