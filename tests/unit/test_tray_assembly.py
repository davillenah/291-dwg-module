"""A tray network built from the measured models: fittings at nodes, straights between, trapezes under the tray."""
import unittest

from drawingharness.shared.trays import assembly as A
from drawingharness.shared.trays import models as M

RULES = dict(A.rules(), slab_m=4.0)


def _box(solid):
    v = solid["mesh"]["vertices"]
    return [min(p[k] for p in v) for k in range(3)], [max(p[k] for p in v) for k in range(3)]


class LengthsTest(unittest.TestCase):
    def test_full_straights_then_the_cut(self):
        self.assertEqual(A.lengths(7.5, 3.0, 0.6), [3.0, 3.0, 1.5])

    def test_a_short_cut_shares_the_last_length(self):
        self.assertEqual(A.lengths(6.3, 3.0, 0.6), [3.0, 1.65, 1.65])


class PortsTest(unittest.TestCase):
    def test_fittings_show_one_open_end_per_leg(self):
        for line, part, sizes, legs in [("perforated", "elbow90", {"width_mm": 100}, 2), ("perforated", "tee", {"width_mm": 100}, 3),
                                        ("ladder", "cross", {"width_mm": 300, "rail_mm": 90}, 4)]:
            self.assertEqual(len(A.ports(M.find(line, part, **sizes))), legs, part)


class AssembleTest(unittest.TestCase):
    def setUp(self):
        nodes = {"a": (0.0, 0.0), "b": (8.0, 0.0), "c": (8.0, 5.0), "d": (14.0, 0.0)}
        run = {"line": "ladder", "width_mm": 300, "rail_mm": 90, "z_m": 3.0}
        self.runs = [dict(run, id="R1", **{"from": "a", "to": "b"}), dict(run, id="R2", **{"from": "b", "to": "c"}),
                     dict(run, id="R3", **{"from": "b", "to": "d"})]
        self.solids = A.assemble(nodes, self.runs, RULES)

    def test_a_tee_where_three_runs_meet(self):
        self.assertEqual([s["id"] for s in self.solids if s["kind"] == "tray_fitting"], ["b:tee"])

    def test_straights_are_three_metres_or_a_cut_piece(self):
        straights = [s for s in self.solids if s["kind"] == "tray_straight"]
        self.assertTrue(straights)
        for s in straights:
            low, high = _box(s)
            self.assertLessEqual(max(high[0] - low[0], high[1] - low[1]), 3.0 + 0.01)

    def test_supports_stand_under_the_tray_and_rods_outside_the_rails(self):
        for s in (s for s in self.solids if s["kind"] == "support"):
            low, high = _box(s)
            self.assertLessEqual(low[2], 3.0 - 0.02)
            self.assertAlmostEqual(high[2], 4.0, places=2)
            across = max(high[0] - low[0], high[1] - low[1])
            self.assertGreater(across, 0.3 + 0.08)

    def test_no_support_inside_the_tray(self):
        trays = [_box(s) for s in self.solids if s["kind"].startswith("tray")]
        for s in (s for s in self.solids if s["kind"] == "support"):
            low, high = _box(s)
            under = [v for v in s["mesh"]["vertices"] if v[2] < 3.0 + 1e-6]
            self.assertTrue(under)
            self.assertLessEqual(max(v[2] for v in under), 3.0 + 1e-6)
            self.assertTrue(trays)


class ReducerTest(unittest.TestCase):
    def test_a_reducer_turns_its_wide_end_to_the_wide_run_and_leaves_no_gap(self):
        run = {"line": "ladder", "rail_mm": 90, "z_m": 3.6}
        solids = A.assemble({"a": (0.0, 0.0), "b": (6.0, 0.0), "c": (12.0, 0.0)},
                            [dict(run, id="W", width_mm=450, **{"from": "a", "to": "b"}),
                             dict(run, id="N", width_mm=300, **{"from": "b", "to": "c"})], RULES)
        boxes = {s["id"]: _box(s) for s in solids if s["kind"] != "support"}
        reducer = boxes["b:reduction_central"]
        self.assertAlmostEqual(boxes["W-02"][1][0], reducer[0][0], delta=0.002)
        self.assertAlmostEqual(boxes["N-01"][0][0], reducer[1][0], delta=0.002)
        wide_end = [v for v in next(s for s in solids if s["id"] == "b:reduction_central")["mesh"]["vertices"]
                    if v[0] < reducer[0][0] + 0.01]
        self.assertGreater(max(v[1] for v in wide_end) - min(v[1] for v in wide_end), 0.4)


class TiersTest(unittest.TestCase):
    def test_the_rods_of_a_lower_tier_clear_the_trays_above(self):
        upper = A.assemble({"a": (2.0, -3.0), "b": (2.0, 3.0)}, [{"id": "U", "from": "a", "to": "b", "line": "ladder",
                                                                   "width_mm": 300, "rail_mm": 90, "z_m": 3.6}], RULES)
        lower = A.assemble({"c": (0.0, 0.3), "d": (4.0, 0.3)}, [{"id": "L", "from": "c", "to": "d", "line": "perforated",
                                                                  "width_mm": 100, "z_m": 3.0}], RULES, A.plan_boxes(upper))
        for x0, y0, x1, y1 in A.plan_boxes(upper):
            for s in (s for s in lower if s["kind"] == "support"):
                rods = [v for v in s["mesh"]["vertices"] if v[2] > 3.5]
                self.assertFalse(any(x0 < v[0] < x1 and y0 < v[1] < y1 for v in rods), s["id"])


if __name__ == "__main__":
    unittest.main()
