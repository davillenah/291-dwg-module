"""CHG-059: no escape a CAD program shows raw, and one name per symbol (the tag, or the kind when there is no tag)."""
import unittest

from drawingharness.shared.dxf.document import _text
from drawingharness.shared.symbols.dxf_blocks import _is_label
from drawingharness.shared.symbols.dxf_source import Entity
from drawingharness.shared.symbols.library import LIBRARY_ROOT, default_library


class TextTest(unittest.TestCase):
    def test_no_master_holds_the_delta_escape(self):
        found = [p.name for p in LIBRARY_ROOT.rglob("*.dxf") if "\\U+0394" in p.read_text(encoding="cp1252")]
        self.assertEqual(found, [])

    def test_minus_and_subscripts_are_written_plain(self):
        self.assertEqual(_text("CO₂ −5 V"), "CO2 -5 V")
        self.assertEqual(_text("φ"), "\\U+03C6")


class NameTest(unittest.TestCase):
    def setUp(self):
        self.library = default_library()

    def test_the_kind_is_the_fixed_text_of_the_tag_column(self):
        label = self.library.type_label("lv_rccb")
        self.assertEqual(label["content"], "RCCB")
        self.assertNotIn(">RCCB<", self.library.markup("lv_rccb", {"tag": "Q1"}))
        self.assertIn(">RCCB<", self.library.markup("lv_rccb", {}))

    def test_the_block_leaves_out_the_kind(self):
        label = self.library.type_label("lv_mcb")
        text = Entity("TEXT")
        text.codes = [("1", label["content"]), ("10", str(label["x"])), ("20", "0"), ("40", "2")]
        self.assertTrue(_is_label(text, label))
        self.assertFalse(_is_label(text, None))


if __name__ == "__main__":
    unittest.main()
