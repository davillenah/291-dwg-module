"""CHG-061: every generated network laid as one tray network: shared lines, close lines joined, taps gathered, no dead end."""
import math
import unittest

from drawingharness.modules.cable_routing import network
from drawingharness.modules.cable_routing.parameters import Node

RULES = {"row_tolerance_m": 0.6, "width_m": 0.3, "gap_m": 0.05, "share_m": 1.0, "fitting_cost_m": 2.0,
         "crossing_cost_m": 2.0, "drop_cost": 3.0}


def nodes(*items):
    return [Node(i, kind, x, y, 0.0) for i, kind, x, y in items]


def trays(stretches, made):
    at = {n.id: (n.x_m, n.y_m) for n in made}
    return [(at[s.start], at[s.end]) for s in stretches if s.kind == "tray"]


def lines(runs):
    return sorted({("h", round(a[1], 3)) if abs(a[1] - b[1]) < 1e-9 else ("v", round(a[0], 3)) for a, b in runs})


class OneNetworkTest(unittest.TestCase):
    def setUp(self):
        self.made = nodes(("S", "board", 0.0, 0.0), ("I1", "box", 4.0, 5.0), ("I2", "box", 8.0, 5.0),
                          ("O1", "box", 6.0, 5.2), ("O2", "box", 10.0, 5.2))

    def build(self, **rules):
        made, stretches = network.build(self.made, [("S", ("I1", "I2")), ("S", ("O1", "O2"))], [], {**RULES, **rules})
        return made, stretches, trays(stretches, made)

    def test_two_kinds_of_load_share_one_tray_where_their_lines_meet(self):
        _, _, runs = self.build()
        length = sum(math.dist(a, b) for a, b in runs)
        self.assertEqual(len(runs), len({tuple(sorted(r)) for r in runs}))
        alone = sum(network.generate((0.0, 0.0), [(q.id, q.x_m, q.y_m) for q in self.made[k:k + 2]], [], RULES).length_m for k in (1, 3))
        self.assertLess(length, alone)

    def test_close_lines_join_but_not_the_line_of_a_source(self):
        made = nodes(("S", "board", 0.0, 0.0), ("A", "box", 4.0, 5.0), ("B", "box", 8.0, 5.0), ("C", "box", 6.0, 5.4), ("D", "box", 10.0, 5.4))
        runs = [((0.0, 5.0), (8.0, 5.0)), ((0.0, 5.4), (10.0, 5.4)), ((0.0, 0.0), (0.0, 5.4))]
        move, merged = network._snap(runs, [(0.0, 0.0)], 0.5)
        self.assertEqual(lines(merged), [("h", 5.4), ("v", 0.0)])
        self.assertEqual(move((4.0, 5.0)), (4.0, 5.4))
        move, _ = network._snap([((0.0, 0.0), (8.0, 0.0)), ((0.0, 0.3), (8.0, 0.3))], [(0.0, 0.0)], 0.5)
        self.assertEqual(move((3.0, 0.3)), (3.0, 0.0))
        self.assertTrue(made)

    def test_taps_closer_than_the_least_spacing_share_one_point(self):
        pieces = [((0.0, 0.0), (10.0, 0.0))]
        found = network._gather({"A": (3.0, 0.0), "B": (3.2, 0.0), "C": (9.9, 0.0)}, pieces, 0.5)
        self.assertEqual(found, {"A": (3.0, 0.0), "B": (3.0, 0.0), "C": (10.0, 0.0)})

    def test_a_dead_end_is_cut_back(self):
        pieces = [((0.0, 0.0), (5.0, 0.0)), ((5.0, 0.0), (7.0, 0.0)), ((5.0, 0.0), (5.0, 3.0))]
        kept = network._trim(pieces, {network._key((0.0, 0.0)), network._key((5.0, 3.0))})
        self.assertEqual(kept, [((0.0, 0.0), (5.0, 0.0)), ((5.0, 0.0), (5.0, 3.0))])

    def test_every_load_still_gets_its_drop(self):
        made, stretches, _ = self.build(merge_m=0.5, min_spacing_m=0.4)
        reached = {s.end for s in stretches if s.kind == "conduit"} | {s.start for s in stretches} | {s.end for s in stretches}
        self.assertTrue({"I1", "I2", "O1", "O2"} <= reached)


if __name__ == "__main__":
    unittest.main()
