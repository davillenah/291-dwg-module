"""CHG-063: no fill of colour 7, which shows white on a dark background and covers the plan."""
import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from drawingharness.cli import main
from drawingharness.core.errors import DxfError
from drawingharness.shared.dxf import DxfDocument
from drawingharness.shared.dxf.checks import background_fills
from drawingharness.shared.styles.catalog import default_catalog


def dxf(*pairs):
    return "\n".join(str(x) for p in pairs for x in p) + "\n"


TEXT = dxf((0, "SECTION", 2, "TABLES"), (0, "LAYER", 2, "ZONE", 62, 7), (0, "LAYER", 2, "EQUIP", 62, 3), (0, "ENDSEC"),
           (0, "SECTION", 2, "ENTITIES"), (0, "HATCH", 8, "ZONE"), (0, "HATCH", 8, "EQUIP"), (0, "SOLID", 8, "EQUIP", 62, 7),
           (0, "HATCH", 8, "ZONE", 62, 1), (0, "ENDSEC"), (0, "EOF"))


class FillTest(unittest.TestCase):
    def test_fills_of_colour_seven_are_found_by_layer_or_by_entity(self):
        self.assertEqual([(f.kind, f.layer) for f in background_fills(TEXT)], [("HATCH", "ZONE"), ("SOLID", "EQUIP")])

    def test_the_command_fails_when_one_is_found(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "plan.dxf"
            path.write_text(TEXT, encoding="cp1252")
            with redirect_stdout(io.StringIO()) as out:
                self.assertEqual(main(["check-dxf", str(path)]), 1)
        self.assertIn("2 fill(s) of colour 7", out.getvalue())

    def test_the_writer_refuses_a_fill_on_a_layer_of_colour_seven(self):
        catalog = default_catalog()
        role = next((r for r in catalog.roles() if catalog.layer(r).color == 7), None)
        if role is None:
            self.skipTest("no layer of colour 7 in the catalogue")
        with self.assertRaises(DxfError):
            DxfDocument(catalog, "Arial").solid(role, [(0, 0), (1, 0), (0, 1)])


if __name__ == "__main__":
    unittest.main()
