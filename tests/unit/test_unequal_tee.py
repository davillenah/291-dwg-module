"""CHG-069: a tee whose branch is narrower than the main run keeps the branch's width, in plan and in 3D."""
import math
import unittest

from drawingharness.modules.cable_routing import layout
from drawingharness.shared.trays import fitting_lines
from drawingharness.shared.trays.junction import junction_mesh
from tests.unit.test_cable_routing_trays import NODES, SIZES, tray


def runs():
    return [tray("a", (-10000, 0), (0, 0), 300), tray("b", (0, 0), (10000, 0), 300), tray("c", (0, 0), (0, -10000), 100)]


class UnequalTeeTest(unittest.TestCase):
    def test_the_junction_keeps_both_widths(self):
        j = layout.junctions(NODES, runs())["O"]
        self.assertEqual((j["type"], j["width"], j["branch_width"], j["branches"]), ("tee", 300, 100, ("c",)))

    def test_each_run_stops_at_its_own_side_of_the_tee(self):
        drawn = layout.plan(NODES, runs(), SIZES)
        ends = {ids[0]: min(math.dist(p, (0, 0)) for p in (points[0], points[-1])) for ids, points in drawn["runs"]}
        quarter = SIZES.joint_pitch / 4
        self.assertAlmostEqual(ends["a"], 50 + SIZES.radius + quarter)  # half the branch plus the radius
        self.assertAlmostEqual(ends["c"], 150 + SIZES.radius + quarter)  # half the main run plus the radius

    def test_the_branch_of_the_plan_piece_is_narrow(self):
        lines = fitting_lines("tee", 300, SIZES, branch=100)
        far_branch = [ln for ln in lines if min(ln[0][1], ln[1][1]) < -(150 + SIZES.radius) - 1]
        self.assertTrue(far_branch)
        self.assertLessEqual(max(abs(x) for ln in far_branch for x, _ in ln), 50 + 1e-6)
        equal = fitting_lines("tee", 300, SIZES)
        self.assertEqual(equal, fitting_lines("tee", 300, SIZES, branch=300))

    def test_the_3d_piece_has_a_narrow_branch(self):
        from drawingharness.modules.cable_routing.drawing import _mesh_sizes
        mesh = junction_mesh("ladder", 0.3, 0.09, _mesh_sizes(0.09, 300), 0.5, 0.3, (1,), 0.1, 0.7)
        branch = [v for v in mesh["vertices"] if v[1] > 0.45 + 0.01]
        self.assertTrue(branch)
        self.assertLessEqual(max(abs(v[0]) for v in branch), 0.05 + 0.01)

    def test_the_bill_counts_the_tee_with_both_widths(self):
        drawn = layout.plan(NODES, runs(), SIZES)
        rows = layout.bill(drawn, runs(), SIZES.joint_pitch)
        self.assertIn(("tee", 300, 100), [(r["part"], r["width_mm"], r["other_mm"]) for r in rows])


if __name__ == "__main__":
    unittest.main()
