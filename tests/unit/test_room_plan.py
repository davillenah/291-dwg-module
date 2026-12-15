"""DWG-PL-01: luminaires of the lighting design and outlets of the low-voltage design on one plan."""
import unittest

from drawingharness.core.errors import ParameterError
from drawingharness.modules.room_plan import domain, parameters

LIGHTING = [{"id": "L1", "length_m": 6, "width_m": 4, "positions": [{"tag": "LU1", "x_m": 1.5, "y_m": 2, "z_m": 3}]}]
POWER = [{"room": "P1", "length_m": 6, "width_m": 4, "family": "TUG",
          "openings": [{"wall": "south", "offset_m": 0.4, "width_m": 0.9}],
          "outlets": [{"tag": "T1", "x_m": 5, "y_m": 0, "z_m": 0.3, "wall": "south", "free": True}]},
         {"room": "P2", "length_m": 3, "width_m": 3, "family": "TUE", "openings": [], "outlets": [{"tag": "T1", "x_m": 0, "y_m": 1.5}]}]


def rooms(*items):
    return parameters.parse({"drawing_code": "E-PL-01", "symbol_size_m": 0.3, "text_height_m": 0.15, "gap_m": 2,
                             "size_tolerance_m": 0.05, "rooms": list(items)}).rooms


class RoomPlanTest(unittest.TestCase):
    def test_both_designs_meet_in_one_room(self):
        placed = domain.place(rooms({"id": "A", "name": "Office", "lighting_room": "L1", "power_room": "P1"}),
                              LIGHTING, POWER, 2, 0.05)
        self.assertEqual([d.kind for d in placed[0].devices], ["luminaire", "socket"])
        self.assertEqual(placed[0].openings, ((0.4, 0.0, 1.3, 0.0),))
        self.assertEqual(placed[0].issues, ())

    def test_rooms_without_origin_follow_in_a_row(self):
        placed = domain.place(rooms({"id": "A", "name": "A", "lighting_room": "L1"}, {"id": "B", "name": "B", "power_room": "P2"}),
                              LIGHTING, POWER, 2, 0.05)
        self.assertEqual((placed[1].x_m, placed[1].y_m), (8.0, 0.0))  # 6 m of the first room and the gap
        self.assertEqual(placed[1].devices[0].kind, "socket_special")
        self.assertEqual(placed[1].devices[0].x_m, 8.0)

    def test_designs_that_disagree_on_the_size_are_an_open_matter(self):
        placed = domain.place(rooms({"id": "A", "name": "A", "lighting_room": "L1", "power_room": "P2"}), LIGHTING, POWER, 2, 0.05)
        self.assertIn("size", placed[0].issues)

    def test_a_room_not_handed_over_is_an_open_matter(self):
        placed = domain.place(rooms({"id": "A", "name": "A", "lighting_room": "X"}), LIGHTING, POWER, 2, 0.05)
        self.assertEqual(placed[0].issues, ("lighting",))

    def test_a_room_needs_a_source_and_both_coordinates(self):
        for item in ({"id": "A", "name": "A"}, {"id": "A", "name": "A", "lighting_room": "L1", "origin_x_m": 0}):
            with self.subTest(item=item), self.assertRaises(ParameterError):
                rooms(item)


if __name__ == "__main__":
    unittest.main()
