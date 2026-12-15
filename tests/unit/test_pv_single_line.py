"""DWG-FV-01: one sheet per inverter, strings grouped on their MPPT input."""
import unittest

from drawingharness.core.errors import DiagramError
from drawingharness.modules.pv_single_line import domain, parameters
from drawingharness.shared.diagrams.scene import Place

SYMBOLS = {s: {"bottom": (0, 10), "height": 20} for s in domain.SYMBOLS}
ZONE = {"x_mm": 0, "y_mm": 0, "width_mm": 400, "height_mm": 400}
LAYOUT = parameters.parse({"drawing_code_prefix": "FV", "dc_surge_protection": {"class": "T2", "impulse_current_ka": 20},
                           "layout": {"string_pitch_mm": 50, "margin_mm": 10, "tap_mm": 10, "text_height_mm": 3, "curve_segments": 8}}).layout


def string(tag, inverter, mppt):
    return {"string": tag, "inverter": inverter, "mppt": mppt, "modules": ["M1", "M2"]}


STRINGS = [string("S1", 1, 1), string("S2", 1, 1), string("S3", 1, 2), string("S4", 2, 1)]


class PvSingleLineTest(unittest.TestCase):
    def test_strings_are_grouped_by_inverter_and_mppt(self):
        found = domain.groups(STRINGS)
        self.assertEqual([(g.inverter, g.mppt, len(g.strings)) for g in found], [(1, 1, 2), (1, 2, 1), (2, 1, 1)])

    def test_one_sheet_per_inverter_with_its_switches(self):
        pages = domain.pages(STRINGS, SYMBOLS, ZONE, LAYOUT, ac=True)
        self.assertEqual([p.circuits for p in pages], [("S1", "S2", "S3"), ("S4",)])
        kinds = [i.kind for i in pages[0].items if isinstance(i, Place)]
        self.assertEqual(kinds.count("switch"), 2)
        self.assertEqual(kinds[-3:], ["inverter", "cable", "breaker"])

    def test_without_the_ac_feeder_the_output_is_not_drawn(self):
        kinds = [i.kind for i in domain.pages(STRINGS, SYMBOLS, ZONE, LAYOUT)[0].items if isinstance(i, Place)]
        self.assertNotIn("breaker", kinds)

    def test_too_many_strings_for_the_sheet(self):
        with self.assertRaises(DiagramError):
            domain.pages([string(f"S{i}", 1, 1) for i in range(9)], SYMBOLS, ZONE, LAYOUT)


if __name__ == "__main__":
    unittest.main()
