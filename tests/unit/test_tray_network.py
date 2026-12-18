"""CHG-053: a tray network with the fewest trays and fittings: one run per row of loads, one spine, obstacles kept."""
import math
import unittest

from drawingharness.modules.cable_routing import network
from drawingharness.shared.trays import existing

RULES = {"row_tolerance_m": 0.6, "width_m": 0.3, "gap_m": 0.05, "share_m": 1.0, "fitting_cost_m": 2.0,
         "crossing_cost_m": 2.0, "drop_cost": 3.0}


def _row(y, xs, prefix):
    return [(f"{prefix}{i}", x, y) for i, x in enumerate(xs)]


def _on_some_run(point, runs):
    return any(abs(math.dist(a, point) + math.dist(point, b) - math.dist(a, b)) < 1e-6 for a, b in runs)


class RowsTest(unittest.TestCase):
    def test_loads_in_line_make_one_row(self):
        loads = _row(5.0, [2, 4, 6], "a") + _row(5.3, [8], "b") + _row(8.0, [2, 4], "c")
        self.assertEqual([len(r) for r in network.rows(loads, "x", 0.6)], [4, 2])


class GenerateTest(unittest.TestCase):
    def setUp(self):
        self.loads = _row(5.0, [2, 4, 6, 8, 10], "a") + _row(8.0, [2, 4, 6, 8, 10], "b") + _row(11.0, [2, 4, 6, 8, 10], "c")

    def test_one_run_per_row_and_one_spine(self):
        found = network.generate((0.0, 0.0), self.loads, [], RULES)
        self.assertEqual(len({round(a[1], 3) for a, b in found.runs if abs(a[1] - b[1]) < 1e-9} - {0.0}), 3)
        kinds = sorted(k for _, k in found.fittings)
        self.assertLessEqual(len(kinds), 4)
        self.assertNotIn("cross", kinds)
        for load, tap, drop in found.taps:
            self.assertTrue(_on_some_run(tap, found.runs), load)
            self.assertAlmostEqual(drop, 0.0)

    def test_a_row_moves_beside_an_existing_tray_and_never_on_it(self):
        old = existing.Obstacle("old", "tray", ((1.0, 4.85), (11.0, 4.85), (11.0, 5.15), (1.0, 5.15)))
        found = network.generate((0.0, 0.0), self.loads, [old], RULES)
        bands = {str(i): existing.band(a, b, RULES["width_m"]) for i, (a, b) in enumerate(found.runs)}
        kinds = [c.kind for c in existing.check(bands, [old], 0.0)]
        self.assertNotIn("on_top", kinds)
        row = [a[1] for a, b in found.runs if abs(a[1] - b[1]) < 1e-9 and 4.0 < a[1] < 6.0]
        self.assertTrue(row)
        self.assertGreaterEqual(abs(row[0] - 5.0), 0.15 + 0.15 + 0.05 - 1e-6)

    def test_a_row_near_the_feed_shares_its_straight_instead_of_two_parallel_trays(self):
        loads = _row(0.0, [2, 4, 6, 8], "a") + _row(5.0, [2, 4, 6, 8], "b")
        found = network.generate((0.0, 0.4), loads, [], RULES)
        for axis in (0, 1):
            levels = sorted({round(a[1 - axis], 6) for a, b in found.runs if abs(a[1 - axis] - b[1 - axis]) < 1e-9})
            self.assertTrue(all(b - a > RULES["share_m"] for a, b in zip(levels, levels[1:])), levels)

    def test_overlapping_runs_on_one_line_are_one_run(self):
        self.assertEqual(network._merge([((0, 0), (5, 0)), ((3, 0), (8, 0)), ((0, 1), (2, 1))]),
                         [((0, 0), (8, 0)), ((0, 1), (2, 1))])

    def test_an_access_ladder_is_never_covered(self):
        ladder = existing.Obstacle("ladder", "access", ((-0.5, 2.0), (0.5, 2.0), (0.5, 3.0), (-0.5, 3.0)))
        found = network.generate((0.0, 0.0), self.loads, [ladder], RULES)
        bands = {str(i): existing.band(a, b, RULES["width_m"]) for i, (a, b) in enumerate(found.runs)}
        self.assertEqual([c.kind for c in existing.check(bands, [ladder], 0.0) if c.kind == "access"], [])

    def test_fewer_fittings_than_a_tee_per_load(self):
        found = network.generate((0.0, 0.0), self.loads, [], RULES)
        self.assertLess(len(found.fittings), len(self.loads) / 3)


if __name__ == "__main__":
    unittest.main()
