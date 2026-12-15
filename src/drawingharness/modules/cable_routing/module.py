"""Plugin facade of the cable routing and raceway sizing."""
from dataclasses import dataclass
from pathlib import Path

from drawingharness.contracts.envelope import Output
from drawingharness.core import language
from drawingharness.core.formatting import compact
from drawingharness.core.module import Module
from drawingharness.core.storage import read_json
from drawingharness.modules.cable_routing import domain, drawing, parameters
from drawingharness.shared.styles import default_catalog

HERE = Path(__file__).parent
PREVIEW = "cable_routing.png"


def words():
    return read_json(HERE / f"words.{language.current()}.json")


@dataclass(frozen=True)
class Results:
    routes: tuple
    containers: tuple
    unknown: tuple  # circuits routed that the low-voltage design does not have
    unrouted: tuple  # circuits of the low-voltage design without a route


def size_text(container):
    return f"{compact(container.size[0])} × {compact(container.size[1])} mm" if container.kind == "tray" else f"Ø {compact(container.size[0])} mm"


class CableRoutingModule(Module):
    def __init__(self):
        self.catalog = default_catalog()

    def parse(self, raw):
        return parameters.parse(raw)

    def compute(self, p, requirements):
        circuits = {c["id"] for c in requirements["loads.circuits"]}
        feeders = {f["circuit"]: f for f in requirements["feeders.sections"]}
        known = tuple(r for r in p.routes if r.circuit in circuits)
        results = domain.route(p.nodes, p.stretches, known)
        cables = {c: [domain.cable_mm(feeders.get(c, {}).get("section_mm2"), p.sizing)] * int(feeders.get(c, {}).get("parallel", 1))
                  for c in circuits}
        found = domain.containers(p.stretches, p.nodes, results, cables, p.sizing)
        routed = {r.circuit for r in p.routes}
        return Results(results, found, tuple(sorted(routed - circuits)), tuple(sorted(circuits - routed)))

    def outputs(self, p, r):
        routes = [dict(circuit=x.circuit, found=x.found, length_m=x.length_m, rise_m=x.rise_m, stretches=list(x.stretches))
                  for x in r.routes]
        sized = [dict(stretch=c.stretch, kind=c.kind, length_m=c.length_m, circuits=list(c.circuits), size_mm=list(c.size),
                      used_pct=c.used_pct, limit_pct=c.limit_pct, status=c.status) for c in r.containers]
        return [Output("routes.circuits", routes, "m", "calculated"), Output("raceways.sized", sized, "-", "calculated")]

    def markers(self, p, r):
        w = words()
        routes = [f"| {w['circuit']} | {w['length']} | {w['rise']} | {w['stretches']} |", "|---|---|---|---|"]
        routes += [f"| {x.circuit} | {compact(round(x.length_m, 1)) if x.found else w['no_way']} | {compact(round(x.rise_m, 1))} | {', '.join(x.stretches)} |"
                   for x in r.routes]
        sized = [f"| {w['stretch']} | {w['kind']} | {w['circuits']} | {w['size']} | {w['fill']} | {w['state']} |", "|---|---|---|---|---|---|"]
        sized += [f"| {c.stretch} | {w['kinds'][c.kind]} | {', '.join(c.circuits)} | {size_text(c)} | {compact(c.used_pct)} % / {compact(c.limit_pct)} % | {w['status'][c.status]} |"
                  for c in r.containers]
        s = p.sizing
        return {"DRAWING": f"{p.drawing_code}.dxf", "TABLE_ROUTES": "\n".join(routes), "TABLE_RACEWAYS": "\n".join(sized),
                "TRAY_FILL": compact(s.tray_fill_pct), "CONDUIT_FILL": " / ".join(compact(s.conduit_fill_pct[k]) for k in ("1", "2", "many")),
                "NEAR": compact(round(s.near_ratio * 100)), "NODES": str(len(p.nodes)), "STRETCHES": str(len(p.stretches)),
                "ROUTED": str(sum(x.found for x in r.routes)),
                "OPEN_MATTERS": "\n".join(f"- {m}" for _, m in self._matters(r, w)) or w["no_matters"]}

    @staticmethod
    def _matters(r, w):
        """(kind, text) of every open matter; a circuit left without a route is reported but does not block."""
        m = w["matters"]
        found = [("no_way", m["no_way"].format(circuit=x.circuit)) for x in r.routes if not x.found]
        found += [("over", m["over"].format(stretch=c.stretch)) for c in r.containers if c.status == "over"]
        found += [("unknown", m["unknown"].format(circuit=c)) for c in r.unknown]
        found += [("unrouted", m["unrouted"].format(circuits=", ".join(r.unrouted)))] if r.unrouted else []
        return found

    def serialize(self, p, r):
        return dict(routes=[x.__dict__ for x in r.routes], containers=[c.__dict__ for c in r.containers],
                    unknown=list(r.unknown), unrouted=list(r.unrouted))

    def blockers(self, p, r):
        return [text for kind, text in self._matters(r, words()) if kind != "unrouted"]

    def figures(self, p, r, directory):
        directory = Path(directory)
        labels = {c.stretch: size_text(c) for c in r.containers}
        (directory / f"{p.drawing_code}.dxf").write_bytes(drawing.dxf(self.catalog, self.catalog.text_style["font"]["regular"],
                                                                       p.nodes, p.stretches, r.containers, labels, p.text_height_m))
        return [directory / f"{p.drawing_code}.dxf", drawing.preview(p.nodes, p.stretches, r.containers, words(), directory / PREVIEW)]
