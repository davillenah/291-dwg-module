"""C-PL: structure sheets of a photovoltaic generator on a structure; counts and spacings derived, the rest declared."""
import unittest

from drawingharness.core.errors import ParameterError
from drawingharness.modules.pv_structure import domain, parameters


def placement(tag, along, size=1.0, row=1):
    return {"module": tag, "row": row, "along_m": along, "across_m": 0.0, "size_along_m": size, "size_across_m": 2.0}


LABELS_S = {k: k + " {mm}" for k in ("overhang", "chords", "arm", "free", "walkway", "tray", "span")}
LABELS_S.update(module="M", section_title="S", plan_title="P")
LABELS_L = {"climb": "{mm}", "extension": "{mm}", "cage_from": "{mm}", "landing": "L", "front": "F", "side": "S", "hoop": "H"}
RAW = {"text_height_mm": 100,
       "general_plan": {"drawing_code": "C-1", "post_spacing_m": 10, "first_post_m": 0, "inverter_label": "INV",
                        "joint_gap_m": 0.05, "levels": [{"name": "G", "height_mm": 0}, {"name": "T", "height_mm": 5000}]},
       "supports": {"drawing_code": "C-2", "arm_length_mm": 2500, "overhang_mm": 1000, "chord_spacing_mm": 1400,
                    "chord_size_mm": 80, "post_width_mm": 150, "arm_spacing_mm": 2500, "walkway_width_mm": 800,
                    "tray_width_mm": 300, "free_height_mm": 850, "span_mm": 10000, "labels": LABELS_S},
       "ladder": {"drawing_code": "C-3", "climb_mm": 5070, "extension_mm": 1100, "width_mm": 500,
                  "max_rung_spacing_mm": 300, "cage_from_mm": 2500, "cage_width_mm": 680, "cage_depth_mm": 680,
                  "hoop_spacing_mm": 900, "labels": LABELS_L}}
WORDS = {"first": "{module}", "last": "{module}", "plan": "P", "elevation": "E"}


class PvStructureTest(unittest.TestCase):
    def test_a_gap_as_wide_as_a_joint_is_a_joint_and_a_normal_gap_is_not(self):
        found = domain.joints([placement("M1", 0.5), placement("M2", 1.52), placement("M3", 2.64)], 0.05)
        self.assertEqual(len(found), 1)
        self.assertAlmostEqual(found[0][1], 0.12)

    def test_the_cage_is_closed_by_a_hoop_at_the_top(self):
        self.assertEqual(domain.hoop_levels(2500, 6170, 750), (2500, 3250, 4000, 4750, 5500, 6170))
        self.assertEqual(domain.hoop_levels(2500, 4000, 750), (2500, 3250, 4000))

    def test_posts_cover_the_structure_at_their_spacing(self):
        self.assertEqual(domain.posts(30.0, 10.0, 0.0), (0.0, 10.0, 20.0, 30.0))
        self.assertEqual(domain.posts(134.0, 10.0, 0.0)[-2:], (130.0, 134.0))

    def test_the_ladder_takes_the_fewest_equal_steps_within_the_largest_spacing(self):
        sheet = domain.ladder(parameters.parse(RAW).ladder, 100)
        self.assertEqual(sheet.facts["steps"], 17)  # 5070 / 300 = 16.9
        self.assertLessEqual(sheet.facts["rung_pitch_mm"], 300)
        self.assertEqual(sheet.facts["height_mm"], 6170)

    def test_the_general_plan_counts_modules_joints_and_posts(self):
        p = parameters.parse(RAW)
        sheet = domain.general_plan(p.general, [placement("M1", 0.5), placement("M2", 1.6)], 20.0, 10.0, 100, WORDS)
        self.assertEqual((sheet.facts["modules"], sheet.facts["joints"], sheet.facts["posts"]), (2, 1, 3))

    def test_the_supports_count_the_arms_of_the_structure(self):
        sheet = domain.supports(parameters.parse(RAW).supports, 45.0, 2384, 20.0, 100)
        self.assertEqual((sheet.facts["arms_per_span"], sheet.facts["arms"]), (5, 9))

    def test_a_sheet_not_declared_is_not_drawn(self):
        raw = {k: v for k, v in RAW.items() if k != "ladder"}
        self.assertIsNone(parameters.parse(raw).ladder)

    def test_a_missing_dimension_is_reported(self):
        raw = dict(RAW, supports={k: v for k, v in RAW["supports"].items() if k != "span_mm"})
        with self.assertRaises(ParameterError):
            parameters.parse(raw)


if __name__ == "__main__":
    unittest.main()
