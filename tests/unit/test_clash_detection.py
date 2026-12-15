"""DWG-CO-01: clashes between disciplines (port of epc_draw.plan.clash)."""
import unittest

from drawingharness.core import language
from drawingharness.core.errors import ParameterError
from drawingharness.modules.clash_detection import domain, parameters
from drawingharness.modules.clash_detection.module import ClashDetectionModule


def element(ident, discipline, points, width=0.1, z=(2.6, 2.7), clear=0.0, kind="run"):
    return domain.Element(ident, discipline, kind, tuple(points), width, z[0], z[1], clear)


TRAY = element("T", "electrical", [(0, 0), (10, 0)])


class DetectTest(unittest.TestCase):
    def test_crossing_at_the_same_height_is_a_hard_clash(self):
        (c,) = domain.detect((TRAY, element("D", "hvac", [(5, -3), (5, 3)], width=0.4, z=(2.5, 2.9))), ())
        self.assertEqual((c.kind, c.at), ("hard", (5.0, 0.0)))

    def test_one_above_the_other_is_short_of_the_asked_clearance_only(self):
        duct = element("D", "hvac", [(5, -3), (5, 3)], width=0.4, z=(2.75, 3.15))
        self.assertEqual(domain.detect((TRAY, duct), ()), ())
        (c,) = domain.detect((TRAY, duct), (domain.Rule("electrical", "hvac", 0.1),))
        self.assertEqual((c.kind, c.gap_m, c.asked_m), ("clearance", 0.05, 0.1))

    def test_the_free_space_of_an_equipment(self):
        unit = element("U", "hvac", [(0, 1)], width=1.0, z=(0, 1.8), clear=0.8)
        pipe = element("P", "plumbing", [(-2, 2), (2, 2)], width=0.0, z=(0.5, 0.6))
        (c,) = domain.detect((unit, pipe), ())
        self.assertEqual((c.kind, c.gap_m), ("maintenance", 0.5))

    def test_one_discipline_is_not_checked_against_itself_and_ignore_rules_hold(self):
        other = element("T2", "electrical", [(5, -1), (5, 1)])
        self.assertEqual(domain.detect((TRAY, other), ()), ())
        duct = element("D", "hvac", [(5, -3), (5, 3)], z=(2.5, 2.9))
        self.assertEqual(domain.detect((TRAY, duct), (domain.Rule("electrical", "hvac", 0, ignore=True),)), ())

    def test_the_most_specific_rule_wins(self):
        rules = (domain.Rule("*", "*", 0.5), domain.Rule("electrical", "hvac", 0.1))
        self.assertEqual(domain.rule_for(rules, TRAY, element("D", "hvac", [(0, 1)])).clearance_m, 0.1)


class ModuleTest(unittest.TestCase):
    RAW = {"elements": [{"id": "T", "discipline": "electrical", "kind": "tray", "points": [[0, 0], [10, 0]], "width_m": 0.1,
                         "z_bottom_m": 2.6, "z_top_m": 2.7},
                        {"id": "D", "discipline": "hvac", "kind": "duct", "points": [[5, -3], [5, 3]], "width_m": 0.4,
                         "z_bottom_m": 2.5, "z_top_m": 2.9}]}

    def test_a_hard_clash_blocks_and_is_worded_in_both_languages(self):
        module = ClashDetectionModule()
        p = module.parse(self.RAW)
        r = module.compute(p, {})
        for code in ("es", "en"):
            with self.subTest(language=code), language.use(code):
                self.assertEqual(len(module.blockers(p, r)), 1)
                self.assertIn("T", module.markers(p, r)["OPEN_MATTERS"])

    def test_inputs_are_checked(self):
        bad = dict(self.RAW, elements=[dict(self.RAW["elements"][0], z_top_m=1.0)])
        with self.assertRaises(ParameterError):
            parameters.parse(bad)
        with self.assertRaises(ParameterError):
            parameters.parse(dict(self.RAW, elements=[self.RAW["elements"][0]] * 2))


if __name__ == "__main__":
    unittest.main()
