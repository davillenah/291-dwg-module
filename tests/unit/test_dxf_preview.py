"""CHG-062: a check view of a DXF with its texts, colour 7 following the background, light and dark."""
import unittest

from drawingharness.shared.dxf.preview import aci_rgb, decode, preview_svg


def dxf(*pairs):
    return "\n".join(str(x) for p in pairs for x in p) + "\n"


TEXT = dxf((0, "SECTION", 2, "TABLES"), (0, "LAYER", 2, "A", 62, 7, 70, 0), (0, "LAYER", 2, "OFF", 62, -3, 70, 0), (0, "ENDSEC"),
           (0, "SECTION", 2, "BLOCKS"), (0, "BLOCK", 2, "B", 10, 0, 20, 0), (0, "LINE", 8, "A", 62, 0, 10, 0, 20, 0, 11, 1, 21, 0),
           (0, "ENDBLK"), (0, "ENDSEC"),
           (0, "SECTION", 2, "ENTITIES"), (0, "TEXT", 8, "A", 10, 5, 20, 5, 40, 2.5, 1, "I\\U+0394n %%c20"),
           (0, "MTEXT", 8, "A", 10, 0, 20, 10, 40, 2, 71, 1, 1, "{\\fArial|b1;TG}\\PXY"),
           (0, "LINE", 8, "OFF", 10, 0, 20, 0, 11, 9, 21, 9), (0, "INSERT", 8, "A", 2, "B", 10, 20, 20, 0, 62, 1),
           (0, "ENDSEC"), (0, "EOF"))


class PreviewTest(unittest.TestCase):
    def test_colour_seven_follows_the_background(self):
        self.assertEqual((aci_rgb(7, "light"), aci_rgb(7, "dark")), ("#000000", "#ffffff"))
        self.assertEqual(aci_rgb(1, "dark"), "#ff0000")
        self.assertTrue(aci_rgb(30, "light").startswith("#"))

    def test_texts_are_drawn_decoded(self):
        self.assertEqual(decode("I\\U+0394n %%c20"), "IΔn Ø20")
        self.assertEqual(decode("{\\fArial|b1;TG}\\PX"), "TG\nX")
        svg = preview_svg(TEXT, "dark")
        self.assertIn(">IΔn Ø20<", svg)
        self.assertIn('fill="#ffffff"', svg)

    def test_layers_off_are_left_out_and_blocks_are_followed_with_their_colour(self):
        svg = preview_svg(TEXT, "light")
        self.assertNotIn("9.000,-9.000", svg)
        self.assertIn('stroke="#ff0000"', svg)  # the line of the block is by block, and the insert is red
        with self.assertRaises(ValueError):
            preview_svg(TEXT, "grey")


if __name__ == "__main__":
    unittest.main()
