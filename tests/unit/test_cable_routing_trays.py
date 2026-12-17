"""DWG-MC-03 with the trays drawn as what they are (CHG-019): fittings at the nodes, compartments, crossings at
different heights, and the 3D model with its sections."""
import tempfile
import unittest
from pathlib import Path

from drawingharness.core.errors import ParameterError
from drawingharness.modules.cable_routing import domain, drawing, layout, parameters
from drawingharness.modules.cable_routing.module import CableRoutingModule
from drawingharness.shared import scene3d
from drawingharness.shared.trays import TraySizes

SIZES = TraySizes(lip=15, rung_pitch=300, rung_width=30, slot_pitch=100, slot_length=60, wire_pitch=100, radius=300,
                  joint_pitch=3000)
SIZING = {"cable_mm_by_section": {"1.5": 9, "2.5": 10.5, "4": 12}, "default_cable_mm": 14,
          "tray_sizes": [{"width_mm": 100, "useful_height_mm": 40}, {"width_mm": 200, "useful_height_mm": 40},
                         {"width_mm": 300, "useful_height_mm": 80}],
          "conduit_mm": [16, 20], "tray_fill_pct": 40, "conduit_fill_pct": {"1": 53, "2": 31, "many": 40}, "near_ratio": 0.85}
TRAYS = {"kind": "ladder", "z_m": 2.8, "rail_height_mm": 90, "crossing_clearance_mm": 50, "crossing_min_gap_mm": 300,
         "drawing_mm": {"lip": 15, "rung_pitch": 300, "rung_width": 30, "slot_pitch": 100, "slot_length": 60,
                        "wire_pitch": 100, "radius": 300, "joint_pitch": 3000}}


def tray(ident, a, b, width=300, kind="ladder", compartments=()):
    names = {(0, 0): "O", (10000, 0): "E", (-10000, 0): "W", (0, 10000): "N", (0, -10000): "S", (20000, 0): "F"}
    return layout.Tray(ident, names[a], names[b], a, b, width, kind, 2.8, compartments)


NODES = {"O": (0, 0), "E": (10000, 0), "W": (-10000, 0), "N": (0, 10000), "S": (0, -10000), "F": (20000, 0)}


def project(extra=None, routes=None, stretches=None):
    raw = {"drawing_code": "X", "text_height_m": 0.1, "sizing": SIZING, "trays": TRAYS,
           "nodes": [{"id": "A", "kind": "board", "x_m": 0, "y_m": 0}, {"id": "B", "kind": "point", "x_m": 10, "y_m": 0},
                     {"id": "C", "kind": "box", "x_m": 10, "y_m": 5}, {"id": "D", "kind": "point", "x_m": 5, "y_m": -3},
                     {"id": "G", "kind": "point", "x_m": 5, "y_m": 3}],
           "stretches": stretches or [
               {"id": "T1", "from": "A", "to": "B", "kind": "tray",
                "compartments": [{"id": "power", "share": 0.6}, {"id": "data", "share": 0.4}]},
               {"id": "T2", "from": "B", "to": "C", "kind": "tray"},
               {"id": "T3", "from": "D", "to": "G", "kind": "tray", "z_m": 3.4}],
           "routes": routes or [{"circuit": "C1", "from": "A", "to": "C", "compartment": "power"},
                                {"circuit": "C2", "from": "A", "to": "C", "compartment": "data"}]}
    raw.update(extra or {})
    return parameters.parse(raw)


class FittingsAtNodesTest(unittest.TestCase):
    def test_a_tee_a_cross_and_a_reducer_are_recognised(self):
        tee = layout.junctions(NODES, [tray("a", (0, 0), (10000, 0)), tray("b", (0, 0), (-10000, 0)), tray("c", (0, 0), (0, 10000))])
        self.assertEqual(tee["O"]["type"], "tee")
        cross = layout.junctions(NODES, [tray("a", (0, 0), (10000, 0)), tray("b", (0, 0), (-10000, 0)),
                                         tray("c", (0, 0), (0, 10000)), tray("d", (0, 0), (0, -10000))])
        self.assertEqual(cross["O"]["type"], "cross")
        reducer = layout.junctions(NODES, [tray("a", (-10000, 0), (0, 0), 300), tray("b", (0, 0), (10000, 0), 150)])
        self.assertEqual((reducer["O"]["type"], reducer["O"]["big"], reducer["O"]["small"]), ("reducer", 300, 150))

    def test_the_branch_of_a_tee_points_the_way_of_the_third_tray(self):
        for branch_end in ((0, 10000), (0, -10000)):
            runs = [tray("a", (0, 0), (10000, 0)), tray("b", (0, 0), (-10000, 0)), tray("c", (0, 0), branch_end)]
            drawn = layout.plan(NODES, runs, SIZES)
            ys = [p[1] for a, b in drawn["fittings"] for p in (a, b)]
            far = max(ys) if branch_end[1] > 0 else -min(ys)
            near = -min(ys) if branch_end[1] > 0 else max(ys)
            self.assertGreater(far, 800)  # the arm of the branch
            self.assertLess(near, 200)  # nothing on the other side but the rail

    def test_runs_stop_where_the_fitting_starts(self):
        runs = [tray("a", (0, 0), (10000, 0)), tray("b", (0, 0), (-10000, 0)), tray("c", (0, 0), (0, 10000))]
        drawn = layout.plan(NODES, runs, SIZES)
        cut = layout.trim(drawn["junctions"]["O"], SIZES)
        xs = [abs(p[0]) for a, b in drawn["lines"]["a"] for p in (a, b)]
        self.assertAlmostEqual(min(xs), cut)

    def test_two_trays_at_an_angle_are_one_run_with_a_bend(self):
        drawn = layout.plan(NODES, [tray("a", (10000, 0), (0, 0)), tray("b", (0, 0), (0, 10000))], SIZES)
        self.assertEqual(drawn["owner"], {"a": drawn["owner"]["a"], "b": drawn["owner"]["a"]})
        self.assertEqual(drawn["fittings"], [])

    def test_a_meeting_that_is_no_fitting_stays_open(self):
        runs = [tray("a", (0, 0), (10000, 0), kind="ladder"), tray("b", (0, 0), (-10000, 0), kind="solid"),
                tray("c", (0, 0), (0, 10000))]
        self.assertEqual(layout.junctions(NODES, runs)["O"]["type"], "open")

    def test_a_branch_of_another_kind_leaves_the_arm_of_the_trunk_tee(self):
        runs = [tray("a", (0, 0), (10000, 0)), tray("b", (0, 0), (-10000, 0)), tray("c", (0, 0), (0, 10000), kind="perforated")]
        tee = layout.junctions(NODES, runs)["O"]
        self.assertEqual((tee["type"], tee["kind"]), ("tee", "ladder"))

    def test_a_tray_at_another_height_passes_by_the_fitting(self):
        low = layout.Tray("d", "O", "S", (0, 0), (0, -10000), 300, "wire-mesh", 2.0)
        runs = [tray("a", (0, 0), (10000, 0)), tray("b", (0, 0), (-10000, 0)), tray("c", (0, 0), (0, 10000)), low]
        self.assertEqual(layout.junctions(NODES, runs)["O"]["type"], "tee")

    def test_dividers_run_along_a_tray_with_compartments(self):
        split = tray("a", (0, 0), (10000, 0), compartments=(("power", 0.5), ("data", 0.5)))
        plain = tray("a", (0, 0), (10000, 0))
        self.assertEqual(len(layout.plan(NODES, [split], SIZES)["lines"]["a"]) - len(layout.plan(NODES, [plain], SIZES)["lines"]["a"]), 1)


class CompartmentsTest(unittest.TestCase):
    def test_each_compartment_holds_its_cables_within_the_fill(self):
        sizing = project().sizing
        size, used, _, fits = domain.size_compartments([0.5, 0.5], [[12.0] * 10, []], sizing)
        self.assertTrue(fits)
        self.assertEqual(size, (200.0, 40.0))  # 10 cables of 12 mm fill 57 % of half of 100 mm, 28 % of half of 200 mm
        self.assertEqual(used[1], 0.0)

    def test_the_tray_reports_every_compartment_and_a_circuit_without_one(self):
        module = CableRoutingModule()
        p = project(routes=[{"circuit": "C1", "from": "A", "to": "C", "compartment": "power"},
                            {"circuit": "C2", "from": "A", "to": "C"}])
        r = module.compute(p, {"loads.circuits": [{"id": "C1"}, {"id": "C2"}],
                               "feeders.sections": [{"circuit": "C1", "section_mm2": 2.5}, {"circuit": "C2", "section_mm2": 4}]})
        t1 = next(c for c in r.containers if c.stretch == "T1")
        self.assertEqual([name for name, _, _ in t1.compartments], ["power", "data"])
        self.assertEqual([(x.circuit, x.stretch) for x in r.misplaced], [("C2", "T1")])
        self.assertTrue(any("C2" in b for b in module.blockers(p, r)))

    def test_compartments_must_add_up_and_belong_to_a_tray(self):
        bad = [{"id": "T1", "from": "A", "to": "B", "kind": "tray", "compartments": [{"id": "x", "share": 0.5}]}]
        with self.assertRaises(ParameterError):
            project(stretches=bad)
        conduit = [{"id": "K1", "from": "A", "to": "B", "kind": "conduit", "compartments": [{"id": "x", "share": 1}]}]
        with self.assertRaises(ParameterError):
            project(stretches=conduit)


class CrossingsTest(unittest.TestCase):
    def test_a_crossing_with_too_little_gap_is_an_open_matter(self):
        p = project()
        (c,) = domain.crossings(p.nodes, p.stretches, p.z_of, p.trays.crossing_min_gap_mm / 1000)
        self.assertEqual((c.upper, c.lower, c.ok), ("T3", "T1", True))  # 0.6 m apart
        low = project(stretches=[{"id": "T1", "from": "A", "to": "B", "kind": "tray"},
                                 {"id": "T3", "from": "D", "to": "G", "kind": "tray", "z_m": 2.9}],
                      routes=[{"circuit": "C1", "from": "A", "to": "B"}])
        (c,) = domain.crossings(low.nodes, low.stretches, low.z_of, low.trays.crossing_min_gap_mm / 1000)
        self.assertFalse(c.ok)

    def test_the_lower_tray_is_broken_under_the_upper_one(self):
        p = project()
        runs = drawing.trays_of(p, ())
        crossed = domain.crossings(p.nodes, p.stretches, p.z_of, 0.3)
        drawn = layout.plan({n.id: (n.x_m * 1000, n.y_m * 1000) for n in p.nodes}, runs, SIZES)
        whole = drawn["lines"][drawn["owner"]["T1"]]
        cut = layout.broken(drawn, runs, crossed, 50)[drawn["owner"]["T1"]]
        under = [ln for ln in cut for x in (ln[0][0], ln[1][0]) if 4950 < x < 5050 and abs(ln[0][1]) < 200]
        self.assertGreater(len(cut), len(whole))
        self.assertEqual(under, [])


class ModelTest(unittest.TestCase):
    def test_the_model_has_every_stretch_at_its_height_and_sections_are_cut(self):
        p = project({"sections": [{"name": "S1", "axis": "x", "at_m": 2.0, "look": "+", "depth_m": 5}]})
        module = CableRoutingModule()
        r = module.compute(p, {"loads.circuits": [{"id": "C1"}, {"id": "C2"}], "feeders.sections": []})
        model = drawing.model(p, r.containers)
        self.assertEqual([(s["id"], s["tag"]) for s in model["solids"]], [("T1", "T1+T2"), ("T3", "T3")])  # T1 and T2 bend
        t3 = next(s for s in model["solids"] if s["id"] == "T3")
        self.assertGreater(min(v[2] for v in t3["mesh"]["vertices"]), 3.2)
        with tempfile.TemporaryDirectory() as tmp:
            files = module.figures(p, r, tmp)
            names = sorted(Path(f).name for f in files)
            self.assertEqual(names, ["X.dxf", "X_3D.dxf", "X_3D.obj", "X_S1.dxf", "cable_routing.png"])
            self.assertIn("3DFACE", (Path(tmp) / "X_3D.dxf").read_text(encoding="cp1252"))
            self.assertIn("T1+T2 ", (Path(tmp) / "X_S1.dxf").read_text(encoding="cp1252"))

    def test_a_tee_of_the_plan_is_a_tee_in_the_model(self):
        p = project(stretches=[{"id": "T1", "from": "A", "to": "B", "kind": "tray"}, {"id": "T2", "from": "B", "to": "C", "kind": "tray"},
                               {"id": "T4", "from": "B", "to": "E", "kind": "tray"}],
                    routes=[{"circuit": "C1", "from": "A", "to": "C"}],
                    extra={"nodes": [{"id": "A", "kind": "board", "x_m": 0, "y_m": 0}, {"id": "B", "kind": "point", "x_m": 10, "y_m": 0},
                                     {"id": "C", "kind": "box", "x_m": 10, "y_m": 5}, {"id": "E", "kind": "point", "x_m": 20, "y_m": 0}]})
        model = drawing.model(p, ())
        tee = next(s for s in model["solids"] if s["id"] == "B:tee")
        ys = [v[1] for v in tee["mesh"]["vertices"]]
        self.assertGreater(max(ys), 0.8)  # the branch goes towards C (+y)
        self.assertGreater(min(ys), -0.3)

    def test_without_trays_there_is_no_model_and_sections_are_refused(self):
        raw = {"drawing_code": "X", "text_height_m": 0.1, "sizing": SIZING,
               "nodes": [{"id": "A", "kind": "board", "x_m": 0, "y_m": 0}, {"id": "B", "kind": "point", "x_m": 1, "y_m": 0}],
               "stretches": [{"id": "T1", "from": "A", "to": "B", "kind": "tray"}], "routes": [{"circuit": "C1", "from": "A", "to": "B"}]}
        self.assertIsNone(parameters.parse(raw).trays)
        with self.assertRaises(ParameterError):
            parameters.parse(dict(raw, sections=[{"name": "S", "axis": "x", "at_m": 0, "look": "+"}]))


class SceneTest(unittest.TestCase):
    def box(self, ident, x0, x1, layer="plan.electrical-tray", discipline="electrical"):
        mesh = scene3d.swept([(x0, 0, 2), (x1, 0, 2)], "rect", 0.3, 0.1)
        return {"id": ident, "tag": ident, "kind": "tray", "discipline": discipline, "level": "", "layer": layer, "mesh": mesh}

    def test_merge_groups_and_obj(self):
        sc = scene3d.merge([scene3d.scene([self.box("A", 0, 1)]), scene3d.scene([self.box("B", 2, 3)])])
        self.assertEqual([g["solids"] for g in scene3d.groups(sc)], [2])
        self.assertEqual(scene3d.obj_text(sc).count("\nf "), 12)
        with self.assertRaises(ParameterError):
            scene3d.merge([{"schema_version": "1.0", "solids": [{"id": "x"}]}])

    def test_a_cut_gives_the_section_of_what_it_crosses_and_what_lies_beyond(self):
        sc = scene3d.scene([self.box("A", 0, 4), self.box("B", 5, 6)])
        section = scene3d.cut(sc, "x", 2.0, "+", 5.0)
        (c,) = section["cut"]
        self.assertEqual((c["tag"], c["size"], c["level_m"]), ("A", "300x100", 2.0))
        self.assertEqual([e["id"] for e in section["seen"]], ["A", "B"])  # the far end of A and all of B
        self.assertEqual(scene3d.cut(sc, "x", 2.0, "+", 1.0)["seen"], [])
        self.assertEqual(scene3d.cut(sc, "x", 2.0, "-", 5.0)["seen"][0]["id"], "A")
        self.assertEqual(scene3d.tag_text(c), "A 300x100 +2.00 (BOT +1.95)")

    def test_a_round_run_is_cut_as_a_circle_and_named_by_its_diameter(self):
        tube = {"id": "K", "tag": "K", "kind": "conduit", "discipline": "electrical", "layer": "plan.electrical-conduit",
                "mesh": scene3d.swept([(0, 0, 1), (4, 0, 1)], "round", 0.05)}
        (c,) = scene3d.cut(scene3d.scene([tube]), "x", 1.0)["cut"]
        self.assertEqual(c["size"], "D50")

    def test_wrong_planes_are_refused(self):
        sc = scene3d.scene([self.box("A", 0, 4)])
        for args in (("z", 1.0, "+"), ("x", 1.0, "up"), ("x", "1", "+")):
            with self.assertRaises(ParameterError):
                scene3d.cut(sc, *args)


if __name__ == "__main__":
    unittest.main()
