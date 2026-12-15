"""DWG-FV-02: modules and string paths from the placements and strings of the photovoltaic design."""
import unittest

from drawingharness.modules.pv_string_plan import domain


def placement(tag, east, north=0.0):
    return {"module": tag, "east_m": east, "north_m": north, "size_along_m": 1.0, "size_across_m": 2.0}


PLACEMENTS = [placement("M1", 0.5), placement("M2", 1.5), placement("M3", 2.5)]


class PvStringPlanTest(unittest.TestCase):
    def test_a_row_to_the_east_keeps_the_size_along_east(self):
        corners = domain.outline((0.5, 0.0), 1.0, 2.0, 90.0)
        xs, ys = {c[0] for c in corners}, {c[1] for c in corners}
        self.assertEqual((max(xs) - min(xs), max(ys) - min(ys)), (1.0, 2.0))

    def test_a_row_to_the_north_turns_the_outline(self):
        corners = domain.outline((0.0, 0.0), 1.0, 2.0, 0.0)
        self.assertEqual(max(c[1] for c in corners) - min(c[1] for c in corners), 1.0)

    def test_the_string_runs_through_its_modules_in_wiring_order(self):
        result = domain.plan(PLACEMENTS, [{"string": "S1", "modules": ["M3", "M1"], "circuit_length_m": 12}], 90.0, 2.0)
        self.assertEqual(result.strings[0].path, ((2.5, 0.0), (0.5, 0.0)))
        self.assertEqual(result.unwired, ("M2",))
        self.assertEqual(result.inverter, (2.0, 0.0))

    def test_unplaced_and_repeated_modules_are_found(self):
        result = domain.plan(PLACEMENTS, [{"string": "S1", "modules": ["M1", "M9"]}, {"string": "S2", "modules": ["M1"]}])
        self.assertEqual((result.unplaced, result.repeated, result.inverter), (("M9",), ("M1",), None))


if __name__ == "__main__":
    unittest.main()
