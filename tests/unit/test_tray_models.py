"""Our own tray models measured from a CAD library (CHG-048): data, own codes and names, and one solid per model."""
import unittest

from drawingharness.core.errors import ParameterError
from drawingharness.shared.trays import models as M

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
    def test_every_model_gives_a_solid(self):
        shapes = {"parametric": 0, "envelope": 0}
        for m in M.models():
            p = M.piece(m)
            self.assertTrue(p["mesh"]["vertices"] and p["mesh"]["faces"], p["code"])
            shapes[p["shape"]] += 1
        self.assertEqual(sum(shapes.values()), 507)
        self.assertGreater(shapes["parametric"], shapes["envelope"])

    def test_a_tray_is_built_at_its_measured_width_height_and_length(self):
        p = M.piece(M.find("perforated", "straight", width_mm=100))
        self.assertEqual((p["code"], p["shape"]), ("BN-PER-100x49-22", "parametric"))
        self.assertAlmostEqual(extent(p["mesh"], 0), 3.0, places=2)
        self.assertAlmostEqual(extent(p["mesh"], 2), 0.049, places=2)
        ladder = M.piece(M.find("ladder", "straight", width_mm=300, rail_mm=90))
        self.assertEqual(ladder["code"], "BN-ESC-300x90-18")
        self.assertAlmostEqual(extent(ladder["mesh"], 2), 0.09, places=2)

    def test_bends_take_their_angle_and_reducers_their_narrow_width(self):
        e30 = M.piece(M.find("ladder", "elbow30", width_mm=300, rail_mm=90))
        e60 = M.piece(M.find("ladder", "elbow60", width_mm=300, rail_mm=90))
        self.assertLess(extent(e30["mesh"], 1), extent(e60["mesh"], 1))
        left = M.piece(M.find("ladder", "reduction_left", width_mm=600, small_width_mm=300, rail_mm=90))
        right = M.piece(M.find("ladder", "reduction_right", width_mm=600, small_width_mm=300, rail_mm=90))
        self.assertEqual(left["code"], "BN-ESC-RIZ-600x90-18-R300")
        ys = lambda p: sum(v[1] for v in p["mesh"]["vertices"]) / len(p["mesh"]["vertices"])
        self.assertAlmostEqual(ys(left), -ys(right), places=6)

    def test_a_part_without_a_builder_is_the_box_of_its_measured_views(self):
        p = M.piece(M.find("perforated", "panel_entry", width_mm=100))
        self.assertEqual(p["shape"], "envelope")
        self.assertEqual([round(extent(p["mesh"], a) * 1000, 1) for a in range(3)], [95.0, 150.0, 25.1])

    def test_supports_and_rods_take_their_sizes(self):
        rod = M.piece(M.find("accessories", "rod", thread_inch="3/8"))
        self.assertEqual((rod["code"], rod["shape"], rod["group"]), ("SB-VR-3-8", "parametric", "fastener"))
        self.assertAlmostEqual(min(extent(rod["mesh"], a) for a in range(3)), 0.0095, places=3)
        trapeze = M.piece(M.find("supports", "trapeze", size_mm=300))
        self.assertEqual((trapeze["shape"], trapeze["layer"]), ("parametric", "plan.mechanical-support"))


if __name__ == "__main__":
    unittest.main()
