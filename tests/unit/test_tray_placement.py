"""Placed tray parts: ports in the frame of their views, footprints that keep the empty corner, reducers off fittings."""
import math
import unittest

from drawingharness.shared.trays import assembly as A
from drawingharness.shared.trays import models as M
from drawingharness.shared.trays import outline as O
from drawingharness.shared.trays import placement as P
from drawingharness.shared.trays import views as V

RULES = dict(A.rules(), slab_m=4.0)
LADDER = {"line": "ladder", "rail_mm": 90, "z_m": 3.0}


def _network(reducer_x):
    nodes = {"a": (0.0, 0.0), "b": (6.0, 0.0), "c": (6.0, 4.0), "r": (reducer_x, 0.0), "e": (12.0, 0.0)}
    runs = [dict(LADDER, id="A", width_mm=450, **{"from": "a", "to": "b"}),
            dict(LADDER, id="C", width_mm=450, **{"from": "b", "to": "c"}),
            dict(LADDER, id="R", width_mm=450, **{"from": "b", "to": "r"}),
            dict(LADDER, id="E", width_mm=300, **{"from": "r", "to": "e"})]
    return A.assemble(nodes, runs, RULES)


class OverlapTest(unittest.TestCase):
    def test_touching_is_not_overlap_and_a_corner_inside_is(self):
        square = [(0, 0), (1, 0), (1, 1), (0, 1)]
        self.assertFalse(O.overlap(square, [(1, 0), (2, 0), (2, 1), (1, 1)]))
        self.assertTrue(O.overlap(square, [(0.5, 0.5), (2, 0.5), (2, 2), (0.5, 2)]))
        self.assertTrue(O.overlap(square, list(square)))
        self.assertTrue(O.overlap(square, [(0.2, 0.2), (0.4, 0.2), (0.4, 0.4), (0.2, 0.4)]))

    def test_a_cross_shape_overlaps_through_its_edges(self):
        self.assertTrue(O.overlap([(0, 1), (3, 1), (3, 2), (0, 2)], [(1, 0), (2, 0), (2, 3), (1, 3)]))

    def test_clip_keeps_the_part_up_to_the_cut(self):
        self.assertEqual(O.clip_x([(0, 0), (3, 0), (3, 1), (0, 1)], 1.0), [(0, 0), (1.0, 0.0), (1.0, 1.0), (0, 1)])


class PortsTest(unittest.TestCase):
    def test_view_ports_of_a_tee_are_its_three_open_ends(self):
        code = M.code_of(M.find("ladder", "tee", width_mm=300, rail_mm=90))["code"]
        found = P.view_ports(code)
        self.assertEqual(len(found), 3)
        self.assertEqual(len({(round(dx), round(dy)) for _, _, dx, dy in found}), 3)

    def test_a_reducer_gives_the_wide_end_first(self):
        code = M.code_of(M.find("ladder", "reduction_central", width_mm=450, rail_mm=90, small_width_mm=300))["code"]
        wide, narrow = P.view_ports(code)
        self.assertNotEqual((wide[2], wide[3]), (narrow[2], narrow[3]))


class FootprintTest(unittest.TestCase):
    def setUp(self):
        self.solids = _network(9.0)
        self.tee = next(s for s in self.solids if s["id"] == "b:tee")

    def test_the_footprint_stands_where_the_mesh_stands(self):
        ring = P.footprint(self.tee)
        v = self.tee["mesh"]["vertices"]
        for k in (0, 1):
            self.assertAlmostEqual(min(p[k] for p in ring), min(p[k] for p in v), delta=0.005)
            self.assertAlmostEqual(max(p[k] for p in ring), max(p[k] for p in v), delta=0.005)

    def test_the_empty_corner_of_a_tee_is_not_part_of_it(self):
        ring = P.footprint(self.tee)
        xs, ys = [p[0] for p in ring], [p[1] for p in ring]
        corner = [(max(xs) - 0.05, max(ys) - 0.05), (max(xs) - 0.01, max(ys) - 0.05), (max(xs) - 0.01, max(ys) - 0.01),
                  (max(xs) - 0.05, max(ys) - 0.01)]
        self.assertFalse(O.overlap(ring, corner))

    def test_a_network_built_right_has_no_clashes(self):
        self.assertEqual(P.clashes(self.solids), [])

    def test_a_cut_straight_has_a_short_footprint(self):
        cut = next(s for s in self.solids if s["plan"] and s["plan"]["cut_mm"])
        ring = P.footprint(cut)
        span = max(math.dist(p, q) for p in ring for q in ring)
        self.assertLess(span, cut["plan"]["cut_mm"] / 1000 + 0.6)


class ReducerOffFittingTest(unittest.TestCase):
    def test_a_change_of_width_inside_the_arm_moves_to_the_end_of_the_arm(self):
        solids = _network(6.2)
        self.assertEqual(P.clashes(solids), [])
        tee = next(s for s in solids if s["id"] == "b:tee")
        reducer = next(s for s in solids if s["id"] == "r:reduction_central")
        tee_end = max(v[0] for v in tee["mesh"]["vertices"])
        self.assertAlmostEqual(min(v[0] for v in reducer["mesh"]["vertices"]), tee_end, delta=0.005)


@unittest.skipUnless(V.lines(M.code_of(M.find("ladder", "tee", width_mm=300, rail_mm=90))["code"]),
                     "the private views library is not here")
class PlacedLinesTest(unittest.TestCase):
    def test_the_view_lands_on_the_footprint(self):
        for s in (s for s in _network(9.0) if s["plan"]):
            lines = P.placed_lines(s)
            ring = P.footprint(s)
            xs = [v for p in lines for v in p[0::2]]
            ys = [v for p in lines for v in p[1::2]]
            self.assertAlmostEqual(min(xs), min(p[0] for p in ring), delta=0.005, msg=s["id"])
            self.assertAlmostEqual(max(ys), max(p[1] for p in ring), delta=0.005, msg=s["id"])


if __name__ == "__main__":
    unittest.main()
