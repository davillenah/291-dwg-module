"""CHG-040: the DXF of a diagram takes each symbol from its master DXF block, not from its SVG."""
import unittest

from drawingharness.shared.dxf import DxfDocument
from drawingharness.shared.styles import default_catalog
from drawingharness.shared.symbols import default_library
from drawingharness.shared.symbols.dxf_blocks import add_master_block, master_path
from drawingharness.shared.symbols.dxf_source import block_entities, read_dxf

ROLES = {"geometry": "sld.diagram", "text": "sld.text"}


class MasterBlocksTest(unittest.TestCase):
    def setUp(self):
        self.library = default_library()
        self.catalog = default_catalog()

    def test_every_electrical_symbol_with_a_master_is_written(self):
        doc = DxfDocument(self.catalog, self.catalog.text_style["font"]["regular"])
        written = 0
        for record in self.library.records:
            path = master_path(record)
            if path is None:
                continue
            add_master_block(doc, record.id.upper(), read_dxf(path), path.stem, ROLES, 24)
            written += 1
        self.assertGreater(written, 150)
        self.assertTrue(doc.to_bytes())

    def test_lines_and_texts_keep_their_place(self):
        record = self.library.resolve("lv_mcb")
        path = master_path(record)
        doc = DxfDocument(self.catalog, self.catalog.text_style["font"]["regular"])
        add_master_block(doc, "MCB", read_dxf(path), path.stem, ROLES, 24)
        source = block_entities(read_dxf(path), path.stem)
        lines = [e for e in source if e.kind == "LINE"]
        written = [item for item in doc.blocks["MCB"] if item[0] == (0, "LINE")]
        self.assertEqual(len(written), len(lines))
        first = dict(written[0][2:])
        self.assertAlmostEqual(first[10], lines[0].number("10"))
        self.assertAlmostEqual(first[21], lines[0].number("21"))
        texts = [e for e in source if e.kind == "TEXT"]
        self.assertEqual(len([i for i in doc.blocks["MCB"] if i[0] == (0, "TEXT")]), len(texts))
        self.assertFalse([i for i in doc.blocks["MCB"] if i[0] == (0, "ATTDEF")])


if __name__ == "__main__":
    unittest.main()
