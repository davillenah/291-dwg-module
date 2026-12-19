"""CHG-072: a part banded from all its views stands inside its measured box and is as tall; others must fit it."""
import unittest

from drawingharness.shared.trays import drawn as D
from drawingharness.shared.trays import models as M


def block(x, y, z):
    piece = {"k": "prism", "r": [[0, 0, x, 0, x, y, 0, y]], "t": [0, 1, 2, 0, 2, 3], "z": [0, z]}
    return D.pieces_mesh([piece], {})


MEASURED = {"plan_mm": [33.0, 37.0], "front_mm": [33.0, 47.0]}  # the plan's centre lines reach past the part


class HullFitTest(unittest.TestCase):
    def test_inside_the_measured_box_and_as_tall(self):
        self.assertTrue(M.fits_within(block(13, 18, 48), MEASURED))
        self.assertFalse(M.fits(block(13, 18, 48), MEASURED))

    def test_not_taller_nor_wider_than_the_box(self):
        self.assertFalse(M.fits_within(block(13, 18, 60), MEASURED))
        self.assertFalse(M.fits_within(block(50, 18, 47), MEASURED))

    def test_the_banded_parts_are_drawn(self):
        found = {M.code_of(m)["code"]: m for m in M.models()}
        for code in ("SB-NIP-1-2", "SB-TRA-300", "BN-PER-RFN-100x49"):
            self.assertEqual(M.piece(found[code])["shape"], "drawn", code)


if __name__ == "__main__":
    unittest.main()
