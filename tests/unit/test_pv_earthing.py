"""DWG-FV-04: earthing diagram of the photovoltaic installation."""
import unittest

from drawingharness.core import language
from drawingharness.core.errors import DiagramError
from drawingharness.modules.pv_earthing import domain
from drawingharness.modules.pv_earthing.module import PvEarthingModule, words
from drawingharness.shared.diagrams.scene import Line, Place, Text

ZONE = {"x_mm": 20.0, "y_mm": 10.0, "width_mm": 800.0, "height_mm": 500.0}
RAW = {"drawing_code": "FV-DU-04", "conductor_material": "Cu",
       "layout": {"column_pitch_mm": 120, "margin_mm": 10, "tap_mm": 12, "text_height_mm": 5, "curve_segments": 16}}
SHEET = {"drawing.sheet_format": "A1", "drawing.title_block": {}, "drawing.free_zone": ZONE, "drawing.identity": {},
         "drawing.modifications_list": False}


def requirements(**change):
    return {**SHEET, "inverter.units": 2, "earthing.system": "TT", "earthing.max_resistance": 1666.67,
            "protection.rcd_ma": 30, "dc.bonding_section": 6, **change}


class EarthingDiagramTest(unittest.TestCase):
    def setUp(self):
        self.module = PvEarthingModule()
        self.p = self.module.parse(RAW)

    def test_frames_and_inverter_of_each_column_and_one_electrode(self):
        r = self.module.compute(self.p, requirements())
        kinds = [i.kind for i in r.page.items if isinstance(i, Place)]
        self.assertEqual((kinds.count("frames"), kinds.count("inverter"), kinds.count("electrode")), (2, 2, 1))

    def test_every_drop_reaches_the_bonding_conductor(self):
        r = self.module.compute(self.p, requirements())
        lines = [i for i in r.page.items if isinstance(i, Line)]
        bus = max((l for l in lines if l.y1 == l.y2), key=lambda l: abs(l.x2 - l.x1))
        drops = [l for l in lines if l.x1 == l.x2 and l.y2 == bus.y1]
        self.assertEqual(len(drops), 5)  # two frames, two inverters and the board
        self.assertTrue(all(min(bus.x1, bus.x2) <= l.x1 <= max(bus.x1, bus.x2) for l in drops))

    def test_labels_carry_the_values_of_the_design(self):
        with language.use("es"):
            r = self.module.compute(self.p, requirements())
            said = " ".join(i.content for i in r.page.items if isinstance(i, Text))
        self.assertIn("TT", said)
        self.assertIn("30 mA", said)
        self.assertIn("6 mm² Cu", said)
        self.assertIn("1667 Ω", said)

    def test_a_value_the_design_did_not_give_is_said_and_never_guessed(self):
        for code in ("es", "en"):
            with self.subTest(language=code), language.use(code):
                r = self.module.compute(self.p, requirements(**{"dc.bonding_section": None, "earthing.max_resistance": None}))
                said = " ".join(i.content for i in r.page.items if isinstance(i, Text))
                self.assertIn(words()["section_open"], said)
                matters = self.module.markers(self.p, r)["OPEN_MATTERS"]
                self.assertIn(words()["matters"]["no_section"], matters)
                self.assertIn(words()["matters"]["no_limit"], matters)
                self.assertEqual(self.module.blockers(self.p, r), [])

    def test_too_many_inverters_do_not_fit_and_block(self):
        r = self.module.compute(self.p, requirements(**{"inverter.units": 9}))
        self.assertIsNone(r.page)
        self.assertEqual(len(self.module.blockers(self.p, r)), 1)
        with self.assertRaises(DiagramError):
            domain.page(9, self.module._symbol_data(), ZONE, self.p.layout, "H", {"bonding": "", "earthing": "", "board": ""})


if __name__ == "__main__":
    unittest.main()
