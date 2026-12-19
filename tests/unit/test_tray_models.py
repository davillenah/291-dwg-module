"""Our own tray models measured from a CAD library (CHG-048): data, own codes and names, and one solid per model."""
import unittest

from drawingharness.core.errors import ParameterError
from drawingharness.shared.trays import models as M
from drawingharness.shared.trays import outline as O

KEYS = {"part", "width_mm", "small_width_mm", "rail_mm", "angle_deg", "gauge", "variant", "type", "size", "size_mm",
        "width_from_mm", "width_to_mm", "thread_inch", "profile", "length_mm", "front_mm", "plan_mm", "side_mm",
        "bottom_mm", "notes"}


def extent(mesh, axis):
    values = [v[axis] for v in mesh["vertices"]]
    return max(values) - min(values)


class ModelDataTest(unittest.TestCase):
    def test_models_hold_only_sizes_and_measures_never_a_maker_name_or_code(self):
        table = M.table()
        self.assertEqual(table["status"], "pending review")
        for line, items in table["lines"].items():
            for m in items:
                self.assertLessEqual(set(m) - {"line"}, KEYS, (line, m))
                self.assertTrue(any(k.endswith("_mm") and isinstance(m[k], list) for k in m), (line, m))

    def test_every_model_has_its_own_unique_code_and_both_names(self):
        seen = set()
        for m in M.models():
            item = M.code_of(m)
            self.assertRegex(item["code"], r"^(BN|SB)-[A-Z]+")
            self.assertNotIn(item["code"], seen)
            seen.add(item["code"])
            self.assertTrue(item["name"]["en"] and item["name"]["es"])
        self.assertEqual(len(seen), 507)

    def test_the_lines_and_their_widths(self):
        self.assertEqual(M.widths("perforated"), [50, 100, 150, 200, 300, 450, 600])
        self.assertEqual(M.widths("ladder"), [150, 300, 450, 600])
        self.assertEqual(M.widths("wire-mesh"), [50, 100, 150, 200, 250, 300, 450, 600])
        self.assertEqual(sorted(M.table()["lines"]), ["accessories", "ladder", "perforated", "strut", "supports", "wire-mesh"])
        with self.assertRaises(ParameterError):
            M.models("unknown")
        with self.assertRaises(ParameterError):
            M.find("ladder", "straight", width_mm=123)

    def test_drawings_in_metres_and_views_that_disagree_are_noted(self):
        wire = M.find("wire-mesh", "straight", width_mm=100)
        self.assertIn("drawn in metres, scaled to mm", wire["notes"])
        self.assertEqual(wire["plan_mm"], [3000.0, 100.0])
        self.assertIn("front view +10.1 mm across against the plan", wire["notes"])


class ModelSolidTest(unittest.TestCase):
    def test_every_model_is_a_solid_that_fits_its_measured_views(self):
        shapes = {"drawn": 0, "parametric": 0, "outline": 0}
        for m in M.models():
            p = M.piece(m)
            self.assertTrue(p["mesh"]["vertices"] and p["mesh"]["faces"], p["code"])
            self.assertTrue(all(len(f) in (3, 4) for f in p["mesh"]["faces"]), p["code"])
            hull = M.solids()["models"].get(p["code"], {}).get("hull") and p["shape"] == "drawn"
            check = M.fits_within if hull else M.fits  # CHG-072: banded from views that disagree
            self.assertTrue(check(p["mesh"], m), (p["code"], M.extents_mm(p["mesh"]), M._envelope_mm(m)))
            shapes[p["shape"]] += 1
        self.assertEqual(sum(shapes.values()), 507)
        self.assertGreater(shapes["drawn"], 400)

    def test_a_tray_is_built_at_its_measured_width_height_and_length(self):
        p = M.piece(M.find("perforated", "straight", width_mm=100))
        self.assertEqual((p["code"], p["shape"]), ("BN-PER-100x49-22", "drawn"))
        self.assertAlmostEqual(extent(p["mesh"], 0), 3.0, places=2)
        self.assertAlmostEqual(extent(p["mesh"], 2), 0.050, places=2)
        ladder = M.piece(M.find("ladder", "straight", width_mm=300, rail_mm=90))
        self.assertEqual((ladder["code"], ladder["shape"]), ("BN-ESC-300x90-18", "drawn"))
        self.assertAlmostEqual(extent(ladder["mesh"], 2), 0.09, places=2)
        wire = M.piece(M.find("wire-mesh", "straight", width_mm=100))
        self.assertEqual((wire["shape"], M.extents_mm(wire["mesh"])), ("parametric", [3000.0, 100.0, 80.0]))

    def test_mitred_fittings_have_the_measured_short_footprint(self):
        elbow = M.piece(M.find("perforated", "elbow90", width_mm=100))
        self.assertEqual((elbow["code"], elbow["shape"]), ("BN-PER-C90-100x49", "drawn"))
        self.assertEqual(M.extents_mm(elbow["mesh"]), [176.0, 176.0, 50.2])
        cross = M.piece(M.find("perforated", "cross", width_mm=100))
        self.assertEqual(M.extents_mm(cross["mesh"])[:2], [250.2, 250.2])

    def test_a_front_view_drawn_turned_gives_the_height_of_the_rail(self):
        tee = M.piece(M.find("ladder", "tee", width_mm=150, rail_mm=115))
        self.assertIn("front view drawn turned", tee["notes"])
        self.assertAlmostEqual(M.extents_mm(tee["mesh"])[2], 116.3, places=1)

    def test_bends_and_reducers_keep_their_own_sizes(self):
        e30 = M.piece(M.find("ladder", "elbow30", width_mm=300, rail_mm=90))
        e60 = M.piece(M.find("ladder", "elbow60", width_mm=300, rail_mm=90))
        self.assertLess(extent(e30["mesh"], 0), extent(e60["mesh"], 0))
        left = M.piece(M.find("ladder", "reduction_left", width_mm=600, small_width_mm=300, rail_mm=90))
        self.assertEqual(left["code"], "BN-ESC-RIZ-600x90-18-R300")
        self.assertEqual(M.extents_mm(left["mesh"])[1:], [450.0, 91.2])

    def test_a_part_not_drawn_is_its_measured_outline_and_a_support_its_view(self):
        p = M.piece(M.find("perforated", "panel_entry", width_mm=100))
        self.assertEqual(p["shape"], "outline")
        self.assertEqual(M.extents_mm(p["mesh"]), [95.8, 150.8, 25.1])
        bracket = M.piece(M.find("supports", "bracket_heavy", size_mm=130))
        self.assertEqual((bracket["shape"], bracket["layer"]), ("drawn", "plan.mechanical-support"))
        self.assertEqual(M.extents_mm(bracket["mesh"]), [137.1, 45.0, 108.2])

    def test_outlines_are_keyed_by_our_own_codes_only(self):
        self.assertEqual(set(M.outlines()), {M.code_of(m)["code"] for m in M.models()})

    def test_supports_and_rods_take_their_sizes(self):
        rod = M.piece(M.find("accessories", "rod", thread_inch="3/8"))
        self.assertEqual((rod["code"], rod["group"]), ("SB-VR-3-8", "fastener"))
        strut = M.piece(M.models("strut", "strut")[0])
        self.assertEqual(strut["shape"], "drawn")


class OutlineSolidTest(unittest.TestCase):
    SQUARE = [(0, 0), (2, 0), (2, 2), (0, 2)]
    ELL = [(0, 0), (3, 0), (3, 1), (1, 1), (1, 3), (0, 3)]

    def test_caps_are_cut_into_triangles_that_cover_the_outline(self):
        triangles = O.triangulate(self.ELL)
        self.assertEqual(len(triangles), 4)
        self.assertAlmostEqual(sum(O.area([self.ELL[i] for i in t]) for t in triangles), 5.0)

    def test_a_prism_is_closed_every_edge_shared_by_two_faces(self):
        mesh = O.prism(self.ELL, 1.0)
        edges = {}
        for f in mesh["faces"]:
            for a, b in zip(f, f[1:] + f[:1]):
                edges[frozenset((a, b))] = edges.get(frozenset((a, b)), 0) + 1
        self.assertEqual(set(edges.values()), {2})

    def test_a_tub_has_walls_and_its_floor_only_when_asked(self):
        with_floor, rails = O.tub(self.SQUARE, 1.0, 0.1), O.tub(self.SQUARE, 1.0, 0.1, floor=False)
        self.assertEqual(len(with_floor["vertices"]) - len(rails["vertices"]), 8)
        self.assertLessEqual(max(v[0] for v in rails["vertices"]), 2.0)

    def test_a_front_view_stands_up(self):
        mesh = O.standing(self.SQUARE, 0.5)
        self.assertEqual([round(max(v[k] for v in mesh["vertices"]), 6) for k in range(3)], [2, 0.5, 2])


if __name__ == "__main__":
    unittest.main()
