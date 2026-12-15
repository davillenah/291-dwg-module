"""DWG-PL-01: luminaires of the lighting design and outlets of the low-voltage design on one plan."""
import unittest

from drawingharness.core.errors import ParameterError
from drawingharness.core import language
from drawingharness.modules.room_plan import domain, parameters, sheet
from drawingharness.modules.room_plan.module import RoomPlanModule
from drawingharness.shared.diagrams.scene import Line, Text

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


SYMBOLS = {"luminaire": [{"t": "circle", "r": 0.5}], "socket": [{"t": "line", "a": [-0.5, 0.0], "b": [0.5, 0.0]}],
           "socket_special": [{"t": "circle", "r": 0.5}]}
ZONE = {"x_mm": 20.0, "y_mm": 10.0, "width_mm": 400.0, "height_mm": 250.0}


class SheetTest(unittest.TestCase):
    def setUp(self):
        self.placed = domain.place(rooms({"id": "A", "name": "Office", "lighting_room": "L1", "power_room": "P1"}),
                                   LIGHTING, POWER, 2, 0.05)

    def test_the_plan_sits_at_the_lower_left_of_the_zone_at_the_scale_and_turned_over(self):
        laid = sheet.lay_out(self.placed, SYMBOLS, ZONE, 50, 0.3, 0.15, 10, 12)
        self.assertTrue(laid.fits)
        self.assertEqual(laid.needed_mm, (140.0, 100.0))  # 6 x 4 m at 1:50 = 120 x 80 mm, and the margins
        walls = [i for i in laid.items if isinstance(i, Line) and i.role == sheet.WALL_ROLE]
        self.assertEqual((walls[0].x1, walls[0].y1, walls[0].x2), (30.0, 250.0, 150.0))  # south wall at the bottom
        self.assertEqual(walls[2].y1, 170.0)  # north wall 80 mm above it
        tags = [i.content for i in laid.items if isinstance(i, Text) and i.role == sheet.TAG_ROLE]
        self.assertEqual(tags, ["LU1", "T1"])
        circle = [i for i in laid.items if isinstance(i, Line) and i.role == sheet.DEVICE_ROLES["luminaire"]]
        self.assertEqual(len(circle), 12)

    def test_a_plan_larger_than_the_zone_does_not_fit(self):
        laid = sheet.lay_out(self.placed, SYMBOLS, ZONE, 10, 0.3, 0.15, 10, 12)
        self.assertFalse(laid.fits)
        self.assertEqual(laid.needed_mm, (620.0, 420.0))

    def test_the_sheet_section_is_optional_and_checked(self):
        base = {"drawing_code": "E", "symbol_size_m": 0.3, "text_height_m": 0.15, "gap_m": 2, "size_tolerance_m": 0.05,
                "rooms": [{"id": "A", "name": "A", "lighting_room": "L1"}]}
        self.assertIsNone(parameters.parse(base).sheet)
        self.assertEqual(parameters.parse(dict(base, sheet={"margin_mm": 5, "curve_segments": 16})).sheet.curve_segments, 16)
        with self.assertRaises(ParameterError):
            parameters.parse(dict(base, sheet={"margin_mm": 5, "curve_segments": 3}))

    def test_a_sheet_without_the_design_basis_or_too_large_is_an_open_matter(self):
        module = RoomPlanModule()
        raw = {"drawing_code": "E", "symbol_size_m": 0.3, "text_height_m": 0.15, "gap_m": 2, "size_tolerance_m": 0.05,
               "rooms": [{"id": "A", "name": "Office", "lighting_room": "L1"}], "sheet": {"margin_mm": 10, "curve_segments": 12}}
        p = module.parse(raw)
        given = {"interior.rooms": LIGHTING}
        basis = {"drawing.sheet_format": "A3", "drawing.scale_denominator": 10, "drawing.title_block": {}, "drawing.free_zone": ZONE,
                 "drawing.identity": {}, "drawing.modifications_list": False}
        for language_id in ("es", "en"):
            with self.subTest(language=language_id), language.use(language_id):
                self.assertEqual(len(module.blockers(p, module.compute(p, given))), 1)
                found = module.blockers(p, module.compute(p, {**given, **basis}))
                self.assertIn("620", found[0])
                self.assertEqual([o.name for o in module.outputs(p, module.compute(p, {**given, **basis}))], ["plan.rooms", "plan.sheets"])


if __name__ == "__main__":
    unittest.main()
