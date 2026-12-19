"""Plugin facade of the cable routing and raceway sizing."""
from dataclasses import dataclass, replace
from pathlib import Path

from drawingharness.contracts.envelope import Output
from drawingharness.core import language
from drawingharness.core.errors import ParameterError
from drawingharness.core.formatting import compact
from drawingharness.core.module import Module
from drawingharness.core.storage import read_json
from drawingharness.modules.cable_routing import domain, drawing, network, parameters
from drawingharness.shared import scene3d
from drawingharness.shared.dxf import reader
from drawingharness.shared.trays import existing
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
    misplaced: tuple = ()  # circuits in a tray with compartments that name none of them
    crossings: tuple = ()  # trays that cross in plan at different heights
    conflicts: tuple = ()  # new trays against what is already built (existing.Conflict)


def size_text(container):
    return f"{compact(container.size[0])} × {compact(container.size[1])} mm" if container.kind == "tray" else f"Ø {compact(container.size[0])} mm"


class CableRoutingModule(Module):
    def __init__(self):
        self.catalog = default_catalog()

    def parse(self, raw):
        return parameters.parse(raw)

    def acquire(self, p, services):
        """Read the raceways and ladders already built from the DXF of the base, when the project gives it, then lay out
        the networks the project asks to generate."""
        return self._generated(self._read_existing(p, services))

    @staticmethod
    def _generated(p):
        if p.generate is None:
            return p
        obstacles = p.existing.obstacles if p.existing else ()
        nodes, made = network.build(p.nodes, p.generate.networks, obstacles, p.generate.rules)
        return replace(p, nodes=nodes, stretches=p.stretches + made)

    @staticmethod
    def _read_existing(p, services):
        if p.existing is None or not p.existing.dxf:
            return p
        if services.project_directory is None:
            raise ParameterError("cable-routing.existing: the project folder is not known")
        path = services.project_directory / p.existing.dxf
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError as error:
            raise ParameterError(f"cable-routing.existing.dxf: {path} cannot be read ({error.strerror})") from None
        scale = p.existing.units_per_metre or reader.units_per_metre(text)
        if not scale:
            raise ParameterError("cable-routing.existing: the DXF does not say its units: declare units_per_metre")
        found = existing.select(reader.references(text, scale), p.existing.rules)
        return replace(p, existing=replace(p.existing, obstacles=p.existing.obstacles + tuple(found)))

    def compute(self, p, requirements):
        circuits = {c["id"] for c in requirements["loads.circuits"]}
        feeders = {f["circuit"]: f for f in requirements["feeders.sections"]}
        known = tuple(r for r in p.routes if r.circuit in circuits)
        results = domain.route(p.nodes, p.stretches, known)
        cables = {c: [domain.cable_mm(feeders.get(c, {}).get("section_mm2"), p.sizing)] * int(feeders.get(c, {}).get("parallel", 1))
                  for c in circuits}
        compartment_of = {r.circuit: r.compartment for r in p.routes}
        found, misplaced = domain.containers(p.stretches, p.nodes, results, cables, p.sizing, compartment_of)
        crossed = domain.crossings(p.nodes, p.stretches, p.z_of, p.trays.crossing_min_gap_mm / 1000) if p.trays else ()
        routed = {r.circuit for r in p.routes}
        return Results(results, found, tuple(sorted(routed - circuits)), tuple(sorted(circuits - routed)), misplaced, crossed,
                       self._conflicts(p, found))

    @staticmethod
    def _conflicts(p, found):
        """The tray stretches, as bands of the width adopted, against the raceways and ladders already built."""
        if p.existing is None:
            return ()
        at = {n.id: (n.x_m, n.y_m) for n in p.nodes}
        width = {c.stretch: c.size[0] / 1000 for c in found if c.kind == "tray"}
        least = p.sizing.tray_sizes[0][0] / 1000 if p.sizing.tray_sizes else 0.0
        parts = {s.id: existing.band(at[s.start], at[s.end], width.get(s.id, least)) for s in p.stretches if s.kind == "tray"}
        return tuple(existing.check(parts, p.existing.obstacles, p.existing.gap_m))

    def outputs(self, p, r):
        routes = [dict(circuit=x.circuit, found=x.found, length_m=x.length_m, rise_m=x.rise_m, stretches=list(x.stretches))
                  for x in r.routes]
        sized = [dict(stretch=c.stretch, kind=c.kind, length_m=c.length_m, circuits=list(c.circuits), size_mm=list(c.size),
                      used_pct=c.used_pct, limit_pct=c.limit_pct, status=c.status,
                      **({"compartments": [dict(id=i, circuits=list(cs), used_pct=u) for i, cs, u in c.compartments]}
                         if c.compartments else {})) for c in r.containers]
        return [Output("routes.circuits", routes, "m", "calculated"), Output("raceways.sized", sized, "-", "calculated"),
                Output("raceways.elements", self._elements(p, r), "m", "calculated"),
                Output("raceways.bill", drawing.bill(p, r.containers), "-", "calculated")]

    @staticmethod
    def _elements(p, r):
        """Every tray and conduit as an element of the clash check: its axis in plan, its width and the band of heights
        it fills (the axis height plus and minus half the rail, or half the diameter); none without `trays`."""
        if p.trays is None:
            return []
        at = {n.id: [n.x_m, n.y_m] for n in p.nodes}
        size = {c.stretch: c.size[0] / 1000 for c in r.containers}
        least = {"tray": p.sizing.tray_sizes[0][0] / 1000, "conduit": p.sizing.conduit_mm[0] / 1000}
        found = []
        for s in p.stretches:
            width = size.get(s.id, least[s.kind])
            half = p.trays.rail_height_mm / 2000 if s.kind == "tray" else width / 2
            found.append(dict(id=s.id, discipline="electrical", kind=s.kind, points=[at[s.start], at[s.end]], width_m=width,
                              z_bottom_m=round(p.z_of(s) - half, 4), z_top_m=round(p.z_of(s) + half, 4)))
        return found

    def markers(self, p, r):
        w = words()
        routes = [f"| {w['circuit']} | {w['length']} | {w['rise']} | {w['stretches']} |", "|---|---|---|---|"]
        routes += [f"| {x.circuit} | {compact(round(x.length_m, 1)) if x.found else w['no_way']} | {compact(round(x.rise_m, 1))} | {', '.join(x.stretches)} |"
                   for x in r.routes]
        sized = [f"| {w['stretch']} | {w['kind']} | {w['circuits']} | {w['size']} | {w['fill']} | {w['state']} |", "|---|---|---|---|---|---|"]
        for c in r.containers:
            sized.append(f"| {c.stretch} | {w['kinds'][c.kind]} | {', '.join(c.circuits)} | {size_text(c)} | {compact(c.used_pct)} % / {compact(c.limit_pct)} % | {w['status'][c.status]} |")
            sized += [f"| {c.stretch} / {name} | {w['compartment']} | {', '.join(cs)} | | {compact(u)} % / {compact(c.limit_pct)} % | |"
                      for name, cs, u in c.compartments]
        s = p.sizing
        return {"DRAWING": f"{p.drawing_code}.dxf", "TABLE_ROUTES": "\n".join(routes), "TABLE_RACEWAYS": "\n".join(sized),
                "TRAY_FILL": compact(s.tray_fill_pct), "CONDUIT_FILL": " / ".join(compact(s.conduit_fill_pct[k]) for k in ("1", "2", "many")),
                "NEAR": compact(round(s.near_ratio * 100)), "NODES": str(len(p.nodes)), "STRETCHES": str(len(p.stretches)),
                "ROUTED": str(sum(x.found for x in r.routes)), "TRAY_BILL": self._bill(p, r, w),
                "OPEN_MATTERS": "\n".join(f"- {m}" for _, m in self._matters(r, w)) or w["no_matters"]}

    @staticmethod
    def _bill(p, r, w):
        """The parts of the drawn trays as a table (CHG-060), or a line when the trays are drawn as lines."""
        rows = drawing.bill(p, r.containers)
        if not rows:
            return w["bill"]["none"]
        b = w["bill"]
        table = [f"| {b['part']} | {w['kind']} | {b['width']} | {b['count']} | {b['length']} |", "|---|---|---|---|---|"]
        for x in rows:
            width = compact(x["width_mm"]) + (f" / {compact(x['other_mm'])}" if x["other_mm"] else "")
            length = compact(round(x["length_m"], 1)) if x["part"] == "straight" else w["dash"]
            table.append(f"| {b['parts'][x['part']]} | {b['kinds'].get(x['kind'], x['kind'])} | {width} | {x['count']} | {length} |")
        return "\n".join(table)

    @staticmethod
    def _matters(r, w):
        """(kind, text) of every open matter; a circuit left without a route is reported but does not block."""
        m = w["matters"]
        found = [("no_way", m["no_way"].format(circuit=x.circuit)) for x in r.routes if not x.found]
        found += [("over", m["over"].format(stretch=c.stretch)) for c in r.containers if c.status == "over"]
        found += [("unknown", m["unknown"].format(circuit=c)) for c in r.unknown]
        found += [("compartment", m["compartment"].format(circuit=x.circuit, stretch=x.stretch)) for x in r.misplaced]
        found += [("crossing", m["crossing"].format(upper=c.upper, lower=c.lower, gap=compact(round(c.gap_m * 1000))))
                  for c in r.crossings if not c.ok]
        found += [(c.kind, m[c.kind].format(stretch=c.part, obstacle=c.obstacle)) for c in r.conflicts if c.kind in ("on_top", "access")]
        found += [("unrouted", m["unrouted"].format(circuits=", ".join(r.unrouted)))] if r.unrouted else []
        return found

    def serialize(self, p, r):
        return dict(routes=[x.__dict__ for x in r.routes], containers=[c.__dict__ for c in r.containers],
                    unknown=list(r.unknown), unrouted=list(r.unrouted), misplaced=[x.__dict__ for x in r.misplaced],
                    crossings=[c.__dict__ for c in r.crossings], conflicts=[c.__dict__ for c in r.conflicts])

    def blockers(self, p, r):
        return [text for kind, text in self._matters(r, words()) if kind != "unrouted"]

    def warnings(self, p, r):
        m = words()["matters"]
        return [m["near"].format(stretch=c.part, obstacle=c.obstacle, gap=compact(round(c.gap_m * 1000))) for c in r.conflicts
                if c.kind == "near"] + [m["crossing_existing"].format(stretch=c.part, obstacle=c.obstacle) for c in r.conflicts
                                        if c.kind == "crossing"]

    def figures(self, p, r, directory):
        directory = Path(directory)
        labels = {c.stretch: size_text(c) for c in r.containers}
        font = self.catalog.text_style["font"]["regular"]
        (directory / f"{p.drawing_code}.dxf").write_bytes(drawing.dxf(self.catalog, font, p, r.containers, labels, r.crossings))
        files = [directory / f"{p.drawing_code}.dxf", drawing.preview(p.nodes, p.stretches, r.containers, words(), directory / PREVIEW,
                                                                         p.existing.obstacles if p.existing else ())]
        return files + (self._model(p, r, directory, font) if p.trays else [])

    def _model(self, p, r, directory, font):
        """The 3D model of the trays and conduits (DXF and OBJ) and every section asked for, as 2D DXF."""
        model = drawing.model(p, r.containers)
        files = [directory / f"{p.drawing_code}_3D.dxf", directory / f"{p.drawing_code}_3D.obj"]
        files[0].write_bytes(scene3d.dxf_document(model, self.catalog, font).to_bytes())
        files[1].write_text(scene3d.obj_text(model), encoding="utf-8")
        for s in p.sections:
            section = scene3d.cut(model, s.axis, s.at_m, s.look, s.depth_m)
            path = directory / f"{p.drawing_code}_{s.name}.dxf"
            path.write_bytes(scene3d.section_document(section, self.catalog, font, p.text_height_m).to_bytes())
            files.append(path)
        return files
