"""The standard-library DXF writer: structure, catalogue-driven layers and, when ezdxf is installed, readability."""
import math
import tempfile
import unittest
from pathlib import Path

from drawingharness.core.errors import DxfError, StyleError
from drawingharness.shared.dxf import DxfDocument
from drawingharness.shared.styles import default_catalog


def sample():
    doc = DxfDocument(default_catalog(), "arial.ttf")
    doc.define_block("SYM_BOX")
    doc.polyline("plan.electrical-board", [(0, 0), (1, 0), (1, 1), (0, 1)], closed=True, block="SYM_BOX")
    doc.line("sld.diagram", (0, 0), (10.5, 0))
    doc.circle("plan.electrical-chamber", (5, 5), 0.5)
    doc.text("sld.text", (1, 1), 2.5, "TGBT-01")
    doc.insert("plan.electrical-board", "SYM_BOX", (3, 3), rotation=90.0)
    return doc


class DxfWriterTest(unittest.TestCase):
    def test_file_has_the_sections_in_order_and_ends(self):
        text = sample().to_text()
        order = [text.index(f"2\n{n}\n") for n in ("HEADER", "TABLES", "BLOCKS", "ENTITIES")]
        self.assertEqual(order, sorted(order))
        self.assertTrue(text.endswith("0\nEOF\n"))

    def test_layers_come_from_the_catalogue(self):
        text = sample().to_text()
        self.assertIn("291-E-DIAG-TEXT", text)
        self.assertIn("\n0\n", text)

    def test_unknown_role_block_or_duplicate_is_an_error(self):
        doc = sample()
        with self.assertRaises(StyleError):
            doc.line("plan.nothing", (0, 0), (1, 1))
        with self.assertRaises(DxfError):
            doc.insert("sld.diagram", "MISSING", (0, 0))
        with self.assertRaises(DxfError):
            doc.define_block("SYM_BOX")

    def test_same_input_gives_same_bytes(self):
        self.assertEqual(sample().to_text(), sample().to_text())

    def test_readable_by_ezdxf_when_available(self):
        try:
            import ezdxf
        except ImportError:
            self.skipTest("ezdxf not installed: only used to verify the output")
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "out.dxf"
            path.write_text(sample().to_text(), encoding="utf-8", newline="\n")
            document = ezdxf.readfile(path)
        kinds = sorted(e.dxftype() for e in document.modelspace())
        self.assertEqual(kinds, ["CIRCLE", "INSERT", "LINE", "TEXT"])
        self.assertIn("SYM_BOX", document.blocks)
        self.assertIn("291-E-DIAG", document.layers)
        self.assertEqual(document.layers.get("291-E-DIAG").color, 5)
        self.assertEqual(len(list(document.blocks.get("SYM_BOX"))), 1)


if __name__ == "__main__":
    unittest.main()


class SymbolBlockTest(unittest.TestCase):
    ROLES = {"geometry": "sld.diagram", "text": "sld.text"}

    @classmethod
    def setUpClass(cls):
        from drawingharness.shared.symbols import default_library
        cls.library = default_library()

    def convert(self, doc, name, symbol_id):
        from drawingharness.shared.dxf.svg_blocks import add_symbol_block
        add_symbol_block(doc, name, self.library.markup(symbol_id), self.ROLES, 12, 0.72)

    def test_every_diagram_symbol_converts_to_a_block(self):
        doc = DxfDocument(default_catalog(), "arial.ttf")
        for i, record in enumerate(self.library.records):
            with self.subTest(symbol=record.id):
                self.convert(doc, f"B{i}", record.id)
        self.assertEqual(len(doc.blocks), len(self.library.records))

    def test_circle_and_lines_of_a_symbol_keep_their_geometry(self):
        doc = DxfDocument(default_catalog(), "arial.ttf")
        self.convert(doc, "LOAD", "lv_motor_3ph")
        text = doc.to_text()
        self.assertIn("POLYLINE", text)  # the motor circle is a path of four curves
        self.assertIn("LINE", text)

    def test_svg_y_is_flipped_and_rotation_composes(self):
        from drawingharness.shared.dxf.svg_blocks import transform_matrix, _apply
        m = transform_matrix("translate(0 50) rotate(-90)")
        x, y = _apply(m, (10, 0))
        self.assertAlmostEqual(x, 0, places=6)
        self.assertAlmostEqual(y, 40, places=6)

    def test_a_circular_arc_of_a_path_is_followed(self):
        from drawingharness.shared.dxf.svg_blocks import flatten_path
        [(points, closed)] = flatten_path("M2 0 A2 2 0 0 0 0 -2", 2)
        self.assertFalse(closed)
        self.assertAlmostEqual(points[1][0], math.sqrt(2)); self.assertAlmostEqual(points[1][1], -math.sqrt(2))
        self.assertAlmostEqual(points[-1][0], 0); self.assertAlmostEqual(points[-1][1], -2)

    def test_unsupported_transform_is_an_error(self):
        from drawingharness.shared.dxf.svg_blocks import transform_matrix
        with self.assertRaises(DxfError):
            transform_matrix("scale(2)")

    def test_converted_blocks_are_readable_by_ezdxf_when_available(self):
        try:
            import ezdxf
        except ImportError:
            self.skipTest("ezdxf not installed")
        doc = DxfDocument(default_catalog(), "arial.ttf")
        self.convert(doc, "MCB", "lv_mcb")
        doc.insert("sld.diagram", "MCB", (100, 100))
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "s.dxf"
            path.write_text(doc.to_text(), encoding="utf-8", newline="\n")
            document = ezdxf.readfile(path)
        self.assertGreater(len(list(document.blocks.get("MCB"))), 5)


class TextEncodingTest(unittest.TestCase):
    def test_accents_survive_and_other_characters_fall_back(self):
        doc = DxfDocument(default_catalog(), "arial.ttf")
        doc.text("sld.text", (0, 0), 2.5, "Iluminación 2,5 mm² – 日")
        data = doc.to_bytes()
        self.assertIn("Iluminación 2,5 mm² –".encode("cp1252"), data)
        self.assertIn(rb"\U+65E5", data)

    def test_ezdxf_reads_the_accents_back_when_available(self):
        try:
            import ezdxf
        except ImportError:
            self.skipTest("ezdxf not installed")
        doc = DxfDocument(default_catalog(), "arial.ttf")
        doc.text("sld.text", (0, 0), 2.5, "Iluminación")
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "t.dxf"
            path.write_bytes(doc.to_bytes())
            texts = [e.dxf.text for e in ezdxf.readfile(path).modelspace()]
        self.assertEqual(texts, ["Iluminación"])
