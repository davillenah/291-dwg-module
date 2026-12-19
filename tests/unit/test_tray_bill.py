"""CHG-060: the parts of the drawn trays counted on the plan: straights in sections, bends, tees, crosses, reducers."""
import unittest

from drawingharness.modules.cable_routing import layout
from tests.unit.test_cable_routing_trays import NODES, SIZES, tray


def parts(rows):
    return {(r["part"], r["width_mm"], r["other_mm"]): (r["count"], r["length_m"]) for r in rows}


class BillTest(unittest.TestCase):
    def test_a_tee_and_its_straights(self):
        runs = [tray("a", (-10000, 0), (0, 0)), tray("b", (0, 0), (10000, 0)), tray("c", (0, 0), (0, -10000))]
        found = parts(layout.bill(layout.plan(NODES, runs, SIZES), runs, SIZES.joint_pitch))
        self.assertEqual(found[("tee", 300, 0.0)], (1, 0.0))
        count, metres = found[("straight", 300, 0.0)]
        self.assertLess(metres, 30.0)  # the straights stop at the tee
        self.assertEqual(count, 9)  # three runs of 8.8 m, each cut from three 3 m sections

    def test_a_turn_is_a_bend_and_a_width_change_a_reducer(self):
        runs = [tray("a", (10000, 0), (0, 0)), tray("b", (0, 0), (0, 10000))]
        found = parts(layout.bill(layout.plan(NODES, runs, SIZES), runs, SIZES.joint_pitch))
        self.assertEqual(found[("bend", 300, 0.0)][0], 1)
        runs = [tray("a", (-10000, 0), (0, 0), 300), tray("b", (0, 0), (10000, 0), 200)]
        found = parts(layout.bill(layout.plan(NODES, runs, SIZES), runs, SIZES.joint_pitch))
        self.assertEqual(found[("reducer", 300, 200)][0], 1)
        self.assertIn(("straight", 200, 0.0), found)


if __name__ == "__main__":
    unittest.main()
