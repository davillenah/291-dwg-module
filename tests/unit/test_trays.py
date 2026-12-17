"""Tray geometry ported from EPC-291 (CHG-019): straight runs of every kind, fittings, crossings, side view, riser."""
import math
import unittest

from drawingharness.core.errors import ParameterError
from drawingharness.shared import trays
from drawingharness.shared.dxf import DxfDocument
from drawingharness.shared.styles import default_catalog

SIZES = trays.TraySizes(lip=15.0, rung_pitch=300.0, rung_width=30.0, slot_pitch=100.0, slot_length=60.0,
                        wire_pitch=100.0, radius=300.0, joint_pitch=3000.0, support_spacing=1500.0,
                        support_channel=41.0, support_overhang=25.0, support_rod=10.0)
OPTIONS = {"elbow_adjustable": {"degrees": 60.0}, "reduction_central": {"small": 200.0},
           "reduction_side": {"small": 200.0}, "vertical_bend": {"depth": 100.0}}


def reach_y(lines):
    return max(max(a[1], b[1]) for a, b in lines), min(min(a[1], b[1]) for a, b in lines)


class PathTest(unittest.TestCase):
    def test_a_corner_is_rounded_with_points_at_the_radius(self):
        path = trays.fillet_path([(0, 0), (1000, 0), (1000, 1000)], 300.0)
        centre = (700.0, 300.0)
        arc = [p for p in path if 700 - 1e-6 <= p[0] <= 1000 + 1e-6 and 0 - 1e-6 <= p[1] <= 300 + 1e-6]
        self.assertTrue(all(abs(math.dist(p, centre) - 300.0) < 1e-6 for p in arc))

    def test_a_corner_too_short_for_the_arc_stays_square(self):
        self.assertEqual(trays.fillet_path([(0, 0), (100, 0), (100, 100)], 300.0), [(0, 0), (100, 0), (100, 100)])

    def test_offset_is_to_the_left_and_mitred(self):
        side = trays.offset_path([(0, 0), (10, 0), (10, 10)], 1.0)
        self.assertEqual([(round(x, 9), round(y, 9)) for x, y in side], [(0, 1), (9, 1), (9, 10)])

    def test_stations_never_fall_at_the_ends(self):
        self.assertEqual([p for p, _ in trays.stations([(0, 0), (10, 0)], 5.0)], [(5.0, 0.0)])


class StraightTrayTest(unittest.TestCase):
    def test_every_kind_draws_and_stays_within_its_width(self):
        for kind in trays.KINDS:
            with self.subTest(kind=kind):
                lines = trays.tray_lines([(0, 0), (6000, 0)], kind, 300.0, SIZES)
                top, bottom = reach_y(lines)
                self.assertGreaterEqual(len(lines), 3)  # a channel: two edges and one joint
                self.assertAlmostEqual(top, 150.0)
                self.assertAlmostEqual(bottom, -150.0)

    def test_a_ladder_has_two_rungs_edges_per_pitch_and_a_joint_per_section(self):
        lines = trays.tray_lines([(0, 0), (6000, 0)], "ladder", 300.0, SIZES)
        across = [ln for ln in lines if abs(ln[0][0] - ln[1][0]) < 1e-9]
        self.assertEqual(len(across), 19 * 2 + 1)  # rungs every 300 mm inside 6 m, one joint at 3 m

    def test_a_channel_has_no_return_lip(self):
        channel = trays.tray_lines([(0, 0), (1000, 0)], "channel", 300.0, SIZES)
        solid = trays.tray_lines([(0, 0), (1000, 0)], "solid", 300.0, SIZES)
        self.assertEqual(len(solid) - len(channel), 2)

    def test_an_unknown_kind_is_a_parameter_error(self):
        with self.assertRaises(ParameterError):
            trays.tray_lines([(0, 0), (1, 0)], "escalera", 300.0, SIZES)

    def test_supports_every_spacing_with_two_rods(self):
        shapes = trays.support_shapes([(0, 0), (6000, 0)], 300.0, SIZES)
        self.assertEqual((len(shapes["lines"]), len(shapes["circles"])), (3 * 4, 3 * 2))

    def test_supports_need_a_spacing(self):
        sizes = trays.TraySizes(15, 300, 30, 100, 60, 100, 300, 3000)
        with self.assertRaises(ParameterError):
            trays.support_shapes([(0, 0), (6000, 0)], 300.0, sizes)


class FittingsTest(unittest.TestCase):
    def test_every_fitting_draws_lines(self):
        for name in trays.FITTINGS:
            with self.subTest(name=name):
                self.assertGreater(len(trays.fitting_lines(name, 300.0, SIZES, **OPTIONS.get(name, {}))), 4)

    def test_an_unknown_fitting_is_a_parameter_error(self):
        with self.assertRaises(ParameterError):
            trays.fitting_lines("x", 300.0, SIZES)

    def test_design_values_are_never_assumed(self):
        for name in ("elbow_adjustable", "reduction_central", "reduction_side", "vertical_bend"):
            with self.subTest(name=name), self.assertRaises(ParameterError):
                trays.fitting_lines(name, 300.0, SIZES)

    def test_the_same_input_gives_the_same_lines(self):
        self.assertEqual(trays.fitting_lines("tee", 300.0, SIZES), trays.fitting_lines("tee", 300.0, SIZES))

    def test_the_cross_has_four_arms_and_the_tee_three(self):
        top, bottom = reach_y(trays.fitting_lines("cross", 300.0, SIZES))
        self.assertEqual((round(top), round(bottom)), (1200, -1200))
        top, bottom = reach_y(trays.fitting_lines("tee", 300.0, SIZES))
        self.assertLess(top, 400.0)  # the tee has no branch upwards
        self.assertEqual(round(bottom), -1200)

    def test_fittings_take_the_kind_of_the_run(self):
        ladder = trays.fitting_lines("elbow90", 300.0, SIZES)
        mesh = trays.fitting_lines("elbow90", 300.0, SIZES, kind="wire-mesh")
        self.assertNotEqual(ladder, mesh)


class LevelsTest(unittest.TestCase):
    def test_the_higher_run_is_the_upper_one(self):
        (c,) = trays.crossings([(0, 0, 600), (10, 0, 600)], [(5, -5, 0), (5, 5, 0)], 300)
        self.assertEqual((c["upper"], c["ok"], c["gap"], c["at"]), ("a", True, 600, (5.0, 0.0)))

    def test_too_little_gap_is_a_conflict(self):
        (c,) = trays.crossings([(0, 0, 100), (10, 0, 100)], [(5, -5, 0), (5, 5, 0)], 300)
        self.assertFalse(c["ok"])

    def test_parallel_runs_do_not_cross(self):
        self.assertEqual(trays.crossings([(0, 0, 0), (10, 0, 0)], [(0, 5, 0), (10, 5, 0)], 300), [])

    def test_a_line_under_the_upper_tray_is_cut(self):
        pieces = trays.break_under([((0.0, 0.0), (10.0, 0.0))], [(5.0, -5.0), (5.0, 5.0)], 2.0, 0.5)
        self.assertEqual(sorted(round(p[1][0] - p[0][0], 6) for p in pieces), [3.5, 3.5])

    def test_a_line_away_from_it_stays(self):
        line = ((0.0, 20.0), (10.0, 20.0))
        self.assertEqual(trays.break_under([line], [(5.0, -5.0), (5.0, 5.0)], 2.0, 0.5), [line])

    def test_a_rise_gives_a_side_view_with_two_edges(self):
        out = trays.profile([(0, 0, 0), (5, 0, 0), (5, 0, 3), (10, 0, 3)], 1.0, 0.5)
        self.assertGreater(len(out["lines"]), 4)

    def test_the_riser_has_a_frame_and_two_diagonals(self):
        self.assertEqual(len(trays.riser((0, 0), 2, 4)["lines"]), 6)


class DxfTest(unittest.TestCase):
    def test_tray_lines_go_into_a_dxf_on_the_tray_layer(self):
        doc = DxfDocument(default_catalog(), "arial.ttf")
        for a, b in trays.tray_lines([(0, 0), (6000, 0), (6000, 4000)], "ladder", 300.0, SIZES):
            doc.line("plan.electrical-tray", a, b)
        text = doc.to_text()
        self.assertIn("LINE", text)
        self.assertTrue(text.endswith("0\nEOF\n"))


if __name__ == "__main__":
    unittest.main()
