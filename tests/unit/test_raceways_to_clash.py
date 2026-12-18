"""CHG-019: the trays and conduits of `cable-routing` reach the clash check without being declared again."""
import unittest

from drawingharness.core.errors import ParameterError
from drawingharness.modules.cable_routing.module import CableRoutingModule
from drawingharness.modules.clash_detection.module import ClashDetectionModule
from tests.unit.test_cable_routing_trays import project

REQ = {"loads.circuits": [{"id": "C1"}, {"id": "C2"}], "feeders.sections": []}
DUCT = {"id": "D", "discipline": "hvac", "kind": "duct", "points": [[5, -3], [5, 3]], "width_m": 0.4, "z_bottom_m": 2.6,
        "z_top_m": 3.0}


class RacewaysToClashTest(unittest.TestCase):
    def setUp(self):
        p = project()
        m = CableRoutingModule()
        outputs = m.outputs(p, m.compute(p, REQ))
        self.elements = next(o for o in outputs if o.name == "raceways.elements").value

    def test_every_stretch_is_published_with_its_band_of_heights(self):
        tray = next(e for e in self.elements if e["id"] == "T1")
        self.assertAlmostEqual(tray["z_bottom_m"], 2.8 - 0.045)
        self.assertAlmostEqual(tray["z_top_m"], 2.8 + 0.045)
        self.assertEqual(tray["points"], [[0.0, 0.0], [10.0, 0.0]])

    def test_a_duct_through_a_published_tray_is_a_hard_clash(self):
        m = ClashDetectionModule()
        p = m.parse({"elements": [DUCT], "use_raceways": True})
        clashes = m.compute(p, {"raceways.elements": self.elements})
        self.assertIn(("hard", "T1"), {(c.kind, c.b if c.a == "D" else c.a) for c in clashes})
        self.assertTrue(m.blockers(p, clashes))
        self.assertIn("T1", m.markers(p, clashes)["TABLE_CLASHES"])

    def test_without_the_flag_published_raceways_are_ignored(self):
        m = ClashDetectionModule()
        p = m.parse({"elements": [DUCT]})
        self.assertFalse(m.compute(p, {"raceways.elements": self.elements}))

    def test_the_flag_needs_a_module_that_publishes_them(self):
        m = ClashDetectionModule()
        p = m.parse({"use_raceways": True})
        with self.assertRaises(ParameterError):
            m.compute(p, {})


if __name__ == "__main__":
    unittest.main()
