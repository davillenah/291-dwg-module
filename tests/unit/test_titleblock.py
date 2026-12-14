"""IRAM sheets: geometry follows the standard data, texts are placeholders, nothing is hard-coded."""
import copy
import re
import unittest
from xml.etree import ElementTree

from drawingharness.core.errors import SheetError
from drawingharness.knowledge.standards import Standards
from drawingharness.shared.titleblock import build_sheet, fill_fields, load_spec
from tests.support import ROOT

FORMATS = ("A0", "A1", "A2", "A3", "A4")


class SheetTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spec = load_spec(Standards(ROOT / "knowledge" / "standards"))

    def test_every_format_is_valid_svg_in_both_languages(self):
        for name in FORMATS:
            for language in ("es", "en"):
                with self.subTest(format=name, language=language):
                    ElementTree.fromstring(build_sheet(self.spec, name, language, True)["svg"])

    def test_block_sits_in_the_corner_of_the_useful_zone(self):
        for name in FORMATS:
            with self.subTest(format=name):
                g = build_sheet(self.spec, name)["geometry"]
                u0, v0, u1, v1 = g["zone"]
                rx, ry = g["block"]
                self.assertEqual((rx + self.spec.block["width"], ry + self.spec.block["height"]), (u1, v1))
                self.assertGreaterEqual(rx, u0)
                self.assertGreaterEqual(ry - self.spec.block["modifications_height"], v0)

    def test_a4_has_no_coordinates_and_a0_has_twelve_columns(self):
        a4 = build_sheet(self.spec, "A4")["svg"]
        self.assertNotIn(">M<", a4)
        self.assertIn(">M<", build_sheet(self.spec, "A0")["svg"])

    def test_modifications_list_is_optional(self):
        self.assertNotIn('id="mods"', build_sheet(self.spec, "A3")["svg"])
        self.assertIn('id="mods"', build_sheet(self.spec, "A3", modifications=True)["svg"])

    def test_text_is_placeholders_and_fill_escapes_values(self):
        svg = build_sheet(self.spec, "A3")["svg"]
        self.assertIn("{title}", svg)
        filled = fill_fields(svg, {"title": "A & <B>"})
        self.assertIn("A &amp; &lt;B&gt;", filled)
        self.assertIsNone(re.search(r"\{[a-z_0-9]+\}", filled))

    def test_legends_follow_the_language(self):
        self.assertIn("Dibujado por:", build_sheet(self.spec, "A3", "es")["svg"])
        self.assertIn("Drawn by:", build_sheet(self.spec, "A3", "en")["svg"])

    def test_unknown_format_or_language_is_an_error(self):
        with self.assertRaises(SheetError):
            build_sheet(self.spec, "A5")
        with self.assertRaises(SheetError):
            build_sheet(self.spec, "A3", "fr")

    def test_a_changed_standard_value_changes_the_drawing(self):
        wider = copy.deepcopy(self.spec.pens)
        wider["frame"] = 2.0
        changed = type(self.spec)(**{**self.spec.__dict__, "pens": wider})
        self.assertIn('stroke-width="2.0"', build_sheet(changed, "A3")["svg"])
        self.assertNotIn('stroke-width="2.0"', build_sheet(self.spec, "A3")["svg"])

    def test_same_input_gives_same_bytes(self):
        self.assertEqual(build_sheet(self.spec, "A1", "en", True), build_sheet(self.spec, "A1", "en", True))


if __name__ == "__main__":
    unittest.main()
