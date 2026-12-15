"""DWG-FV-03: AC single-line diagram of the photovoltaic installation."""
import unittest

from drawingharness.core import language
from drawingharness.core.errors import DiagramError
from drawingharness.modules.pv_ac_single_line import domain
from drawingharness.modules.pv_ac_single_line.module import PvAcSingleLineModule, words
from drawingharness.shared.diagrams.scene import Place

ZONE = {"x_mm": 20.0, "y_mm": 10.0, "width_mm": 800.0, "height_mm": 500.0}
RAW = {"drawing_code": "FV-DU-03", "meter_accuracy_class": "1",
       "layout": {"column_pitch_mm": 120, "margin_mm": 10, "tap_mm": 12, "text_height_mm": 5, "curve_segments": 16}}
FEEDER = {"section_mm2": 16, "breaker_a": 80, "main_breaker_a": 160, "length_m": 15, "rcd_ma": 30, "short_circuit_ka": 6, "voltage_v": 400}
SHEET = {"drawing.sheet_format": "A1", "drawing.title_block": {}, "drawing.free_zone": ZONE, "drawing.identity": {}, "drawing.modifications_list": False}


def requirements(**change):
    return {**SHEET, "ac.feeder": FEEDER, "inverter.units": 2, "inverter.unit": {"pac_nom_kw": 40}, "ac.ct_ratio": "200/5",
            "grid.profile": {"board": "3F+N 400 V", "export_limit_kw": 40}, **change}


class LayoutTest(unittest.TestCase):
    def setUp(self):
        self.module = PvAcSingleLineModule()
        self.p = self.module.parse(RAW)

    def test_one_column_per_inverter_under_the_general_protection_and_the_meter(self):
        r = self.module.compute(self.p, requirements())
        kinds = [i.kind for i in r.page.items if isinstance(i, Place)]
        self.assertEqual(kinds[:4], ["ct", "main", "rcd", "meter"])
        self.assertEqual(kinds.count("inverter"), 2)
        self.assertEqual(kinds.count("breaker"), 2)

    def test_without_the_ct_ratio_there_is_no_meter_and_it_is_said(self):
        for code in ("es", "en"):
            with self.subTest(language=code), language.use(code):
                r = self.module.compute(self.p, requirements(**{"ac.ct_ratio": None}))
                self.assertNotIn("meter", [i.kind for i in r.page.items if isinstance(i, Place)])
                self.assertIn(words()["matters"]["no_meter"], self.module.markers(self.p, r)["OPEN_MATTERS"])
                self.assertEqual(self.module.blockers(self.p, r), [])

    def test_labels_carry_the_values_of_the_design(self):
        r = self.module.compute(self.p, requirements())
        texts = self.module.slots(self.p, r)
        found = {i.kind: texts(i) for i in r.page.items if isinstance(i, Place)}
        self.assertEqual(found["rcd"]["sensitivity"], "30 mA")
        self.assertEqual(found["breaker"]["curve_rating"], "80 A")
        self.assertIn("200/5", found["ct"]["tag"])

    def test_too_many_inverters_do_not_fit_and_block(self):
        r = self.module.compute(self.p, requirements(**{"inverter.units": 9}))
        self.assertIsNone(r.page)
        self.assertEqual(len(self.module.blockers(self.p, r)), 1)
        with self.assertRaises(DiagramError):
            domain.page(9, True, self.module._symbol_data(), ZONE, self.p.layout, "B")


if __name__ == "__main__":
    unittest.main()
