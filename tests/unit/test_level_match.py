"""CHG-055: the risers of a floor plan found again on its roof plan, each with its own shift."""
import unittest

from drawingharness.shared import level_match as L
from drawingharness.shared.dxf.reader import Reference


def _ref(name, x, y):
    return Reference(name, name, "0", (x, y), 0.0, (1, 1), ((x - 0.15, y - 0.15), (x + 0.15, y - 0.15), (x + 0.15, y + 0.15), (x - 0.15, y + 0.15)))


class LevelMatchTest(unittest.TestCase):
    def setUp(self):
        self.lower = L.marks([_ref("riser_300", 0, 0), _ref("riser_300", 10, 0), _ref("riser_600", 20, 5), _ref("chair", 1, 1)],
                             [r"riser_(\d+)"])
        self.upper = L.marks([_ref("riser_300", 500.4, 0.1), _ref("riser_300", 510.0, -0.5), _ref("riser_600", 520.2, 5)],
                             [r"riser_(\d+)"])

    def test_marks_keep_their_size_as_tag(self):
        self.assertEqual([m[2] for m in self.lower], ["300", "300", "600"])

    def test_each_riser_keeps_its_own_shift(self):
        found = L.match(self.lower, self.upper, (500.0, 0.0), 1.0)
        self.assertEqual(found.unmatched, ())
        shifts = {a: tuple(round(v, 3) for v in s) for a, _, s in found.pairs}
        self.assertEqual(shifts["riser_300#1"], (0.4, 0.1))
        self.assertEqual(shifts["riser_300#2"], (0.0, -0.5))
        self.assertEqual(shifts["riser_600#3"], (0.2, 0.0))

    def test_a_riser_with_no_partner_takes_the_median(self):
        found = L.match(self.lower + [("riser_300#9", (40.0, 0.0), "300")], self.upper, (500.0, 0.0), 1.0)
        self.assertEqual(found.unmatched, ("riser_300#9",))
        self.assertEqual(tuple(round(v, 3) for v in found.shift("riser_300#9")), (0.2, 0.0))

    def test_sizes_never_pair(self):
        found = L.match([("a", (0.0, 0.0), "300")], [("b", (500.0, 0.0), "600")], (500.0, 0.0), 1.0)
        self.assertEqual(found.pairs, ())


if __name__ == "__main__":
    unittest.main()
