"""The DXF block is the master drawing of each symbol: its SVG and catalogue record are written from it."""
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from drawingharness.core.errors import SymbolError
from drawingharness.shared.symbols.dxf_source import block_entities, decode_text, read_dxf, symbol_from_dxf
from drawingharness.shared.symbols.library import LIBRARY_ROOT, SymbolLibrary
from drawingharness.shared.symbols.sync import stale, sync

NAME = "291_E_LV_SLD_IEC60617_ammeter"
FOLDER = LIBRARY_ROOT / "sld-lv-symbol"


def _block(*entities):
    body = "\n".join("\n".join(["0", kind] + [x for pair in codes for x in pair]) for kind, codes in entities)
    return "\n".join(["0", "SECTION", "2", "BLOCKS", "0", "BLOCK", "8", "0", "2", "S", "70", "0", body,
                      "0", "ENDBLK", "0", "ENDSEC", "0", "EOF"])


RECORD = {"id": "s", "file": "S.svg", "ports": [{"id": "top", "x": 0, "y": 0, "dir": "up"}],
          "title": {"en": "Test", "es": "Prueba"}, "label_slots": [{"key": "tag", "example": "-Q9"}]}


class SymbolSyncTest(unittest.TestCase):
    def test_every_svg_matches_its_dxf(self):
        self.assertEqual(stale(), [], "edit the DXF and run 'python harness.py symbols sync'")

    def test_a_change_in_the_dxf_reaches_the_svg_and_the_catalogue(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            shutil.copytree(FOLDER, root / FOLDER.name)
            dxf = root / FOLDER.name / f"{NAME}.dxf"
            text = read_dxf(dxf)
            changed = text.replace("\nA\n", "\nAMP\n", 1)
            self.assertNotEqual(text, changed)
            dxf.write_bytes(changed.encode("cp1252"))
            self.assertEqual([p.name for p in stale(root)], [f"{NAME}.svg"])
            sync(root)
            self.assertEqual(stale(root), [])
            self.assertIn(">AMP<", (root / FOLDER.name / f"{NAME}.svg").read_text(encoding="utf-8"))
            catalogue = json.loads((root / FOLDER.name / "catalog.json").read_text(encoding="utf-8"))
            record = next(r for r in catalogue["symbols"] if r["file"] == f"{NAME}.svg")
            self.assertIn("AMP", record["fixed_texts"])
            self.assertIn("ammeter", " ".join(SymbolLibrary(root).ids()))

    def test_lines_texts_and_slots_are_written_in_svg_axes(self):
        dxf = _block(("LINE", [("8", "0"), ("62", "5"), ("10", "0"), ("20", "0"), ("11", "0"), ("21", "-10")]),
                     ("TEXT", [("8", "0"), ("10", "1"), ("20", "-2"), ("40", "1.7"), ("1", "%%c\\U+03C6"),
                               ("7", "ARIAL_BLACK")]),
                     ("ATTDEF", [("8", "0"), ("10", "-7"), ("20", "-2.2"), ("40", "2.5"), ("1", "Tag"), ("72", "2"),
                                 ("11", "-7"), ("21", "-2.2"), ("2", "TAG")]))
        svg, record = symbol_from_dxf(dxf, "S", RECORD)
        self.assertIn('<line x1="0" y1="0" x2="0" y2="10" stroke="#0000ff"', svg)
        self.assertIn('font-weight="bold"', svg)
        self.assertIn('data-key="tag" data-example="-Q9" x="-7" y="2.2"', svg)
        self.assertEqual(record["fixed_texts"], ["⌀φ"])
        self.assertEqual(record["label_slots"][0]["example"], "-Q9")
        self.assertEqual(record["ports"], RECORD["ports"])
        self.assertIn("Generated from S.dxf", svg)

    def test_circles_and_arcs_are_written_in_svg_axes(self):
        dxf = _block(("CIRCLE", [("8", "0"), ("10", "1"), ("20", "2"), ("40", "1.5")]),
                     ("ARC", [("8", "0"), ("10", "0"), ("20", "0"), ("40", "2"), ("50", "0"), ("51", "90")]))
        svg, record = symbol_from_dxf(dxf, "S", RECORD)
        self.assertIn('<circle cx="1" cy="-2" r="1.5" fill="none"', svg)
        self.assertIn('d="M2 0 A2 2 0 0 0 0 -2"', svg)
        self.assertEqual(record["viewBox"]["y"], -3.5)

    def test_an_unsupported_entity_is_an_error(self):
        dxf = _block(("ELLIPSE", [("8", "0"), ("10", "0"), ("20", "0")]))
        with self.assertRaisesRegex(SymbolError, "ELLIPSE"):
            symbol_from_dxf(dxf, "S", RECORD)

    def test_a_block_that_is_not_there_is_an_error(self):
        with self.assertRaisesRegex(SymbolError, "no block named T"):
            block_entities(_block(), "T")

    def test_only_the_library_dxf_files_may_be_published(self):
        from tests.unit.test_governance import load_privacy_tool
        tool = load_privacy_tool()
        self.assertFalse(tool.forbidden_path(f"src/drawingharness/shared/symbols/library/sld-lv-symbol/{NAME}.dxf"))
        self.assertTrue(tool.forbidden_path("examples/office-building/plan.dxf"))
        for path in FOLDER.parent.rglob("291_E_*.dxf"):
            with self.subTest(file=path.name):
                self.assertFalse(tool.forbidden_path(path.relative_to(FOLDER.parents[5]).as_posix()))

    def test_dxf_unicode_escapes_are_decoded(self):
        self.assertEqual(decode_text("I\\U+0394n 90%%d"), "IΔn 90°")


if __name__ == "__main__":
    unittest.main()
