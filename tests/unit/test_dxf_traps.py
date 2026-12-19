"""CHG-067: the known traps of the DXF library, guarded."""
import unittest

from drawingharness.shared.dxf.boxes import crosses, overlap, segment_box
from drawingharness.shared.dxf.checks import layouts_without_page_setup, unnamed_anonymous_blocks
from drawingharness.shared.dxf.measure import mtext_extent, text_extent


def dxf(*pairs):
    return "\n".join(str(x) for p in pairs for x in p) + "\n"


class MeasureTest(unittest.TestCase):
    def test_a_leader_text_of_width_zero_is_one_wide_line(self):
        wide, tall = mtext_extent("TABLERO SECCIONAL 1", 2.5, 0.0)
        self.assertGreater(wide, 30)
        self.assertEqual(tall, 2.5)
        narrow, taller = mtext_extent("TABLERO SECCIONAL 1", 2.5, 25.0)
        self.assertLessEqual(narrow, 25.0)
        self.assertGreater(taller, 2.5)

    def test_widths_come_from_the_font(self):
        self.assertGreater(text_extent("WWW", 2.5)[0], text_extent("iii", 2.5)[0] * 3)
        self.assertLess(text_extent("A", 2.5, narrow=True)[0], text_extent("A", 2.5)[0])
        self.assertEqual(text_extent("a\nb", 3.0)[1], 3.0 + 5.0)
        with self.assertRaises(ValueError):
            mtext_extent("x", 2.5, -1)


class BoxTest(unittest.TestCase):
    def test_horizontal_and_vertical_lines_are_kept(self):
        window = (0, 0, 10, 10)
        self.assertTrue(crosses((2, 5), (8, 5), window))
        self.assertTrue(crosses((5, -3), (5, 20), window))
        self.assertTrue(crosses((10, 2), (15, 2), window))  # on the edge
        self.assertFalse(crosses((11, 2), (15, 2), window))
        flat = segment_box((2, 5), (8, 5))
        self.assertGreater(flat[3], flat[1])
        self.assertTrue(overlap(flat, (3, 5, 4, 6)))


class FileTest(unittest.TestCase):
    def test_layouts_and_anonymous_blocks(self):
        text = dxf((0, "SECTION", 2, "TABLES"), (0, "BLOCK_RECORD", 2, "*U1", 5, "A1", 1001, "AcDbBlockRepBTag", 1005, "B0"),
                   (0, "BLOCK_RECORD", 2, "VALVE", 5, "B0"), (0, "ENDSEC"),
                   (0, "SECTION", 2, "ENTITIES"), (0, "INSERT", 2, "*U1"), (0, "INSERT", 2, "*U7"), (0, "INSERT", 2, "*U7"), (0, "ENDSEC"),
                   (0, "SECTION", 2, "OBJECTS"), (0, "LAYOUT", 1, "", 4, "", 44, 0, 45, 0, 100, "AcDbLayout", 1, "Layout1"),
                   (0, "LAYOUT", 1, "", 4, "ISO_A3_(420.00_x_297.00_MM)", 44, 420, 45, 297, 100, "AcDbLayout", 1, "A3"),
                   (0, "LAYOUT", 4, "", 100, "AcDbLayout", 1, "Model"), (0, "ENDSEC"), (0, "EOF"))
        self.assertEqual(layouts_without_page_setup(text), ["Layout1"])
        self.assertEqual(unnamed_anonymous_blocks(text), ["*U7"])


if __name__ == "__main__":
    unittest.main()
