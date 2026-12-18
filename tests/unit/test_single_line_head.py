"""CHG-039: head equipment hanging from the busbar, a switch-disconnector at the foot of the machine, pilots behind fuses."""
import unittest

from drawingharness.modules.single_line_diagram import domain
from tests.unit.test_single_line_diagram import LAYOUT, MAPPING, SYMBOLS, ZONE, circuit

MAP = {**MAPPING, "protection": {**MAPPING["protection"], "lbs": "i", "fusible_gg": "f", "pilot_lamp": "h"}}
SYM = {**SYMBOLS, "i": {"bottom": (0, 25), "height": 30}, "f": {"bottom": (0, 20), "height": 25}, "h": {"bottom": (0, 15), "height": 20}}
WIDE = {**ZONE, "width_mm": 700}


def devices(pilot_up="F1"):
    return [{"id": "QG", "circuit": "", "type": "lbs", "in_a": 63, "upstream": ""},
            {"id": "F1", "circuit": "", "type": "fusible_gg", "in_a": 2, "upstream": "QG"},
            {"id": "H1", "circuit": "", "type": "pilot_lamp", "upstream": pilot_up, "description": "L1"},
            {"id": "Q0", "circuit": "C0", "type": "mcb", "upstream": "QG"},
            {"id": "S0", "circuit": "C0", "type": "lbs", "upstream": "Q0"},
            {"id": "Q1", "circuit": "C1", "type": "mcb", "upstream": "QG"}]


def places(page):
    return [i for i in page.items if isinstance(i, domain.Place)]


class HeadTest(unittest.TestCase):
    def setUp(self):
        circuits = [circuit(0), circuit(1)]
        self.page = domain.plan_board({"id": "B", "name": "Board"}, circuits, devices(), [{"circuit": "C0"}], SYM, MAP, WIDE, LAYOUT)[0]

    def test_the_fuse_and_its_pilot_hang_first_from_the_busbar(self):
        fuse, pilot = (next(p for p in places(self.page) if p.symbol == s) for s in ("f", "h"))
        self.assertEqual(fuse.x, pilot.x)
        self.assertEqual(pilot.y, fuse.y + 20)
        self.assertLess(fuse.x, min(p.x for p in places(self.page) if p.kind == "load"))
        self.assertEqual(self.page.circuits, ("C0", "C1"))

    def test_the_isolator_sits_between_the_cable_and_the_load(self):
        column = [p for p in places(self.page) if p.x == next(p.x for p in places(self.page) if p.values.get("id") == "S0")]
        self.assertEqual([p.symbol for p in column], ["p", "c", "i", "l"])

    def test_a_pilot_behind_a_breaker_is_reported(self):
        self.assertEqual(domain.unfused(devices(), ("pilot_lamp",), ("fusible_gg",)), [])
        self.assertEqual(domain.unfused(devices("QG"), ("pilot_lamp",), ("fusible_gg",)), ["H1"])


if __name__ == "__main__":
    unittest.main()
