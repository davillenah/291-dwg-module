"""Tray parts ported from EPC-291 (CHG-019): catalogue, own codes, 3D meshes of every kind, tee and cross, supports,
fasteners, the parts library and the wall brackets, and their DXF."""
import math
import unittest

from drawingharness.core.errors import DxfError, ParameterError
from drawingharness.shared.dxf import DxfDocument
from drawingharness.shared.styles import default_catalog
from drawingharness.shared.trays import brackets as B
from drawingharness.shared.trays import catalogue as C
from drawingharness.shared.trays import codes, drawing, library
from drawingharness.shared.trays import solid as S
from drawingharness.shared.trays.junction import junction_mesh

P = {"rail": 0.002, "rung": 0.03, "rung_thick": 0.015, "rung_pitch": 0.3, "foot": 0.015, "curl": 0.012,
     "slot_pitch": 0.1, "slot": 0.05, "slot_height": 0.012, "floor_margin": 0.02, "wire": 0.004, "wire_pitch": 0.05}
RUN = [(3.0, -3.5, 0.0), (3.0, -1.5, 0.0), (3.0, -0.75, 0.6), (3.0, 0.75, 0.6), (3.0, 1.5, 0.0), (3.0, 3.5, 0.0)]


def reference_p():
    ladder = C.ladder(C.reference_sizes()["ladder"], C.reference_catalogue())
    return {k: ladder[k + "_m"] for k in library.LADDER_KEYS}


def valid(mesh):
    count = len(mesh["vertices"])
    return mesh["faces"] and all(3 <= len(f) <= 4 and all(0 <= i < count for i in f) for f in mesh["faces"])


class CodesTest(unittest.TestCase):
    def test_codes_follow_prefix_kind_fitting_size(self):
        self.assertEqual(codes.code("ladder", 300, 90), "BN-ESC-300x90")
        self.assertEqual(codes.code("perforated", 200, 60, "elbow90"), "BN-PER-C90-200x60")
        self.assertEqual(codes.code("ladder", 300, 90, gauge="18", finish="Z"), "BN-ESC-300x90-18Z")

    def test_fittings_of_parts(self):
        self.assertEqual([codes.fitting_of("elbow", 45), codes.fitting_of("elbow", 90), codes.fitting_of("elbow", 60)],
                         ["elbow45", "elbow90", "elbow_adjustable"])
        self.assertIsNone(codes.fitting_of("bracket"))

    def test_names_are_bilingual_and_unknown_ones_are_parameter_errors(self):
        name = codes.name("wire-mesh", "tee")
        self.assertTrue(name["en"] and name["es"])
        for call in (lambda: codes.code("x", 1, 1), lambda: codes.code("ladder", 1, 1, "x"), lambda: codes.part("x", "1")):
            with self.assertRaises(ParameterError):
                call()


class CatalogueTest(unittest.TestCase):
    def test_reference_data_is_pending_review(self):
        self.assertEqual(C.reference_catalogue()["status"], "pending review")
        self.assertEqual(C.reference_sizes()["status"], "pending review")

    def test_rail_gauge_and_covers_come_from_the_catalogue(self):
        cat = C.reference_catalogue()
        self.assertEqual(C.rail_gauge(cat, 150), "14")  # the 150 rail exists only in the heavy gauge
        self.assertEqual(C.rail_gauge(cat, 90), cat["default"]["gauge"])
        self.assertLess(C.cover_thickness_mm(cat, 150, "Z"), C.cover_thickness_mm(cat, 600, "Z"))
        self.assertEqual(C.thread_turns(cat, "M6", 25), 25)

    def test_sizes_are_ordered_by_free_section(self):
        rows = C.sizes(C.reference_catalogue())
        self.assertEqual(rows, sorted(rows, key=lambda r: (r[0] * r[2], r[0])))
        self.assertEqual(set(C.fill_candidates(C.reference_catalogue())[0]), {"width_mm", "useful_mm", "rail_mm"})


class SolidTest(unittest.TestCase):
    def test_the_path_climbs_to_the_height_of_the_run_and_comes_back(self):
        path = S.path3d(RUN, 0.3, 0.3)
        self.assertAlmostEqual(max(p[2] for p in path), 0.6, places=6)
        self.assertEqual((path[0][2], path[-1][2]), (0.0, 0.0))

    def test_a_vertical_bend_can_be_a_few_straight_links(self):
        run = [(0, 0, 0), (2, 0, 0), (2, 0, 1)]
        self.assertLess(len(S.path3d(run, 0.0, 0.5, 5)), len(S.path3d(run, 0.0, 0.5, 8)))

    def test_a_straight_ladder_has_two_rails_and_a_rung_every_pitch(self):
        p = {"rail": 2.0, "rung": 30.0, "rung_thick": 3.0, "rung_pitch": 300.0}
        mesh = S.ladder_mesh([(0.0, 0.0, 0.0), (3000.0, 0.0, 0.0)], 300.0, 100.0, p)
        self.assertEqual(len(mesh["faces"]) // 6, 2 + 10)

    def test_rails_of_neighbouring_stretches_meet_at_a_mitre(self):
        turns = S._miters([(0, 0, 0), (1, 0, 0), (1, 1, 0)])
        self.assertEqual([tuple(round(x, 6) + 0.0 for x in t) for t in turns], [(0.0, 1.0, 0.0), (-1.0, 1.0, 0.0), (-1.0, 0.0, 0.0)])

    def test_every_kind_has_a_mesh_and_their_shapes_differ(self):
        path = [(0, 0, 0), (1, 0, 0), (1, 1, 0)]
        counts = {k: len(S.tray_mesh(path, 0.3, 0.09, P, k)["faces"]) for k in ("ladder", "perforated", "solid", "wire-mesh", "channel")}
        self.assertTrue(all(c > 0 for c in counts.values()))
        self.assertGreater(counts["perforated"], counts["solid"])  # the slots split the floor
        self.assertEqual(counts["channel"], 3 * 6 * 2)  # floor and two walls, each a closed plate, on each stretch
        self.assertGreater(counts["wire-mesh"], 10 * counts["channel"])
        with self.assertRaises(ParameterError):
            S.tray_mesh(path, 0.3, 0.09, P, "escalera")

    def test_rail_section_is_a_c_with_foot_and_rolled_edge_and_side_slots(self):
        section = S.rail_section(0.09, 0.015, 0.012)
        self.assertEqual((section[0], section[1], max(h for _, h in section)), ((0.015, 0.0), (0.0, 0.0), 0.09))
        plain = {k: v for k, v in P.items() if not k.startswith("slot")}
        straight = [(0, 0, 0), (1, 0, 0)]
        self.assertGreater(len(S.ladder_mesh(straight, 0.3, 0.09, P)["faces"]), len(S.ladder_mesh(straight, 0.3, 0.09, plain)["faces"]))

    def test_a_cover_is_a_closed_plate_over_the_rails(self):
        p = {"rail": 0.002, "rung": 0.03, "rung_thick": 0.015, "rung_pitch": 0.3}
        open_tray = S.ladder_mesh([(0, 0, 0), (1, 0, 0)], 0.3, 0.09, p)
        closed = S.ladder_mesh([(0, 0, 0), (1, 0, 0)], 0.3, 0.09, dict(p, cover=0.004))
        self.assertEqual(len(closed["faces"]), len(open_tray["faces"]) + 6)

    def test_joints_carry_four_bolts_every_section_length(self):
        p = {"rail": 0.002, "rung": 0.03, "rung_thick": 0.015, "rung_pitch": 0.3}
        plain = S.ladder_mesh([(0, 0, 0), (7, 0, 0)], 0.3, 0.09, p)
        bolted = S.ladder_mesh([(0, 0, 0), (7, 0, 0)], 0.3, 0.09, dict(p, joint=3.0, bolt=0.016))
        self.assertEqual(len(bolted["faces"]) - len(plain["faces"]), 2 * 4 * 6)

    def test_the_perforated_floor_is_a_sheet_with_round_holes(self):
        p = reference_p()
        perforated = S.tray_mesh([(0, 0, 0), (1, 0, 0)], 0.3, 0.09, p, "perforated")
        solid = S.tray_mesh([(0, 0, 0), (1, 0, 0)], 0.3, 0.09, p, "solid")
        self.assertGreater(len(perforated["faces"]), len(solid["faces"]) + 6 * 25 * 6 - 10)

    def test_reducers_of_every_kind_narrow_to_the_small_width(self):
        for kind in ("ladder", "perforated", "solid", "wire-mesh", "channel"):
            with self.subTest(kind=kind):
                mesh = S.reducer_mesh((0, 0, 0), (0.6, 0, 0), (0.3, 0.15), 0.09, reference_p(), kind)
                self.assertTrue(valid(mesh))
                far = [v[1] for v in mesh["vertices"] if v[0] > 0.59]
                self.assertLess(max(far) - min(far), 0.3)

    def test_a_tray_is_a_solid_with_its_layer(self):
        sol = S.solid("T1", "T1", [(0.0, 0.0, 2.4), (3.0, 0.0, 2.4)], "plan.electrical-tray", 0.3, 0.1, P, 0.3, 0.3, "solid")
        self.assertEqual((sol["kind"], sol["tray_kind"], sol["layer"]), ("tray", "solid", "plan.electrical-tray"))
        self.assertTrue(valid(sol["mesh"]))


class JunctionTest(unittest.TestCase):
    def test_the_rails_of_a_tee_round_the_inside_corners_and_none_crosses_the_opening(self):
        width, radius = 0.3, 0.3
        mesh = junction_mesh("ladder", width, 0.09, reference_p(), 1.2, radius, (1,))
        reach = width / 2 + radius
        points = mesh["vertices"]
        rails_in_opening = [(x, y) for x, y, _ in points if abs(x) < width / 2 - 0.01 and width / 2 + 0.03 < y < reach - 0.01
                            and abs(abs(x) - width / 2) < 0.002]
        self.assertEqual(rails_in_opening, [])
        corner = (-reach, reach)
        near = [math.hypot(x - corner[0], y - corner[1]) for x, y, _ in points
                if x < 0 and y > 0.1 and math.hypot(x - corner[0], y - corner[1]) < radius + 0.01]
        self.assertTrue(near and abs(min(near) - radius) < 0.003)  # the rail turns on the inside radius

    def test_a_cross_for_every_kind_with_rails_and_none_for_wire_mesh_or_channel(self):
        for kind in ("ladder", "perforated", "solid"):
            self.assertTrue(valid(junction_mesh(kind, 0.3, 0.09, reference_p(), 1.2, 0.3, (-1, 1))))
        for kind in ("wire-mesh", "channel"):
            self.assertIsNone(junction_mesh(kind, 0.3, 0.09, reference_p(), 1.2, 0.3, (1,)))


class LibraryTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items = library.pieces(0.3, 0.09)
        cls.by_code = {p["code"]: p for p in cls.items}

    def test_every_kind_has_its_straight_and_fittings(self):
        for kind in ("ESC", "PER", "CIE", "ALA", "CAN"):
            for fitting in ("", "C90", "C45", "CV", "T", "X", "RC", "RL", "CAJ", "FIN", "UN", "TP"):
                if kind == "ALA" and fitting == "TP":
                    continue  # a wire-mesh tray takes no cover
                self.assertIn("-".join(x for x in ("BN", kind, fitting, "300x90") if x), self.by_code)
        self.assertNotIn("BN-ALA-TP-300x90", self.by_code)
        self.assertIn("BN-CIE-DIV-300x90", self.by_code)
        self.assertNotIn("BN-ESC-DIV-300x90", self.by_code)  # a divider stands on a floor

    def test_supports_fasteners_and_accessories_are_there(self):
        for code in ("BN-ESC-MP-300x90", "BN-ESC-MR-300x90", "SB-TRA-300x90", "SB-VR-M10x500", "SB-PRF-41x41x1000",
                     "SB-GRA-M10", "SB-PLT-M10", "SB-BUL-M6x25", "SB-TUE-M6", "SB-ARA-M6", "SB-MAN-M10",
                     "BN-ESC-TC90-300x90", "BN-ESC-TC45-300x90", "BN-ESC-TCA-300x90", "BN-ESC-TT-300x90", "BN-ESC-TX-300x90",
                     "BN-ESC-TV-300x90", "BN-ESC-MG-300x90", "BN-ESC-UNL-300x90", "BN-ESC-UA-300x90", "SB-PUM-190x190",
                     "SB-BUC-M6x25", "SB-BUC-3-8x25", "SB-RET-M6", "SB-GSU-M10", "SB-GFI-M6", "SB-GPT-M6"):
            self.assertIn(code, self.by_code)

    def test_codes_are_unique_bilingual_and_every_piece_is_a_valid_mesh_on_a_catalogued_role(self):
        self.assertEqual(len(self.by_code), len(self.items))
        roles = set(library.ROLES.values())
        for p in self.items:
            self.assertTrue(p["name"]["en"] and p["name"]["es"])
            self.assertTrue(valid(p["mesh"]), p["code"])
            self.assertIn(p["layer"], roles)

    def test_the_tee_is_one_piece_for_every_width(self):
        for width in (0.15, 0.3, 0.6):
            by_code = {p["code"]: p for p in library.pieces(width, 0.09)}
            self.assertTrue(by_code[f"BN-ESC-T-{round(width * 1000)}x90"]["mesh"]["faces"])

    def test_values_the_old_code_fixed_come_from_the_drawing_sizes(self):
        sizes = C.reference_sizes()
        narrow = dict(sizes, library=dict(sizes["library"], reduction_ratio=0.25))
        wide = {p["code"]: p for p in library.pieces(0.3, 0.09, sizes=narrow)}["BN-ESC-RC-300x90"]
        far = [v[1] for v in wide["mesh"]["vertices"] if v[0] > sizes["library"]["leg_m"] - 0.01]
        self.assertLess(max(far) - min(far), 0.3 * 0.25 + 0.02)

    def test_a_wrong_size_is_a_parameter_error(self):
        with self.assertRaises(ParameterError):
            library.pieces(0, 0.09)

    def test_a_piece_is_written_to_dxf_in_millimetres(self):
        text = drawing.piece_dxf(self.by_code["SB-BUL-M6x25"], default_catalog(), "arial.ttf").decode("cp1252")
        self.assertIn("3DFACE", text)
        self.assertTrue(text.endswith("0\nEOF\n"))
        doc = drawing.solids_document([self.by_code["BN-ESC-300x90"]], default_catalog(), "arial.ttf")
        xs = [float(v) for code, v in zip(doc.to_text().split("\n")[::2], doc.to_text().split("\n")[1::2]) if code == "10"]
        self.assertGreater(max(xs), 2900.0)  # a 3 m straight, in millimetres


class DxfFaceTest(unittest.TestCase):
    def test_a_face_needs_three_or_four_corners_and_a_triangle_repeats_its_last(self):
        doc = DxfDocument(default_catalog(), "arial.ttf")
        doc.face("plan.electrical-tray", [(0, 0, 0), (1, 0, 0), (1, 1, 1)])
        self.assertIn("13\n1\n23\n1\n33\n1\n", doc.to_text())
        with self.assertRaises(DxfError):
            doc.face("plan.electrical-tray", [(0, 0, 0), (1, 0, 0)])


TRAY = {"id": "t1", "width_m": 0.3, "height_m": 0.1, "level": "L0", "path": [[0, 0, 2.5], [4, 0, 2.5]]}
SPEC = {"spacing_m": 2.0, "reach_m": 0.5}


def wall(y0, y1, z0=0.0, z1=3.0):
    return ((-1.0, y0, z0), (5.0, y1, z1))


class BracketsTest(unittest.TestCase):
    def test_a_bracket_sits_on_the_wall_beside_the_tray(self):
        made = B.brackets([TRAY], [wall(0.4, 0.6)], SPEC)
        self.assertEqual([m["support"] for m in made], ["wall_bracket"] * 2)  # two places along 4 m at 2 m
        ys = [v[1] for v in made[0]["mesh"]["vertices"]]
        self.assertAlmostEqual(max(ys), 0.4)  # the plate is against the face of the wall
        self.assertAlmostEqual(min(ys), -0.15)  # the arm runs under the whole width of the tray
        self.assertEqual((made[0]["layer"], made[0]["run"]), ("plan.mechanical-support", "t1"))

    def test_the_nearer_wall_wins_and_a_far_or_higher_wall_gets_nothing(self):
        both = B.brackets([TRAY], [wall(0.4, 0.6), wall(-1.0, -0.8)], SPEC)
        self.assertTrue(all(max(v[1] for v in m["mesh"]["vertices"]) > 0 for m in both))
        self.assertEqual(B.brackets([TRAY], [wall(2.0, 2.2)], SPEC), [])
        self.assertEqual(B.brackets([TRAY], [wall(0.4, 0.6, 3.5, 6.0)], SPEC), [])

    def test_the_spec_needs_both_values_and_no_default_is_assumed(self):
        for spec in ({"spacing_m": 2.0}, dict(SPEC, heavy_over_m=-1), "x"):
            with self.assertRaises(ParameterError):
                B.brackets([TRAY], [], spec)

    def test_a_tray_wider_than_the_given_width_gets_the_heavy_bracket(self):
        made = B.brackets([TRAY], [wall(0.4, 0.6)], dict(SPEC, heavy_over_m=0.25))
        self.assertEqual([m["support"] for m in made], ["wall_bracket_heavy"] * 2)
        self.assertAlmostEqual(max(v[1] for v in made[0]["mesh"]["vertices"]), 0.4)
        self.assertEqual(B.brackets([TRAY], [wall(0.4, 0.6)], dict(SPEC, heavy_over_m=0.5))[0]["support"], "wall_bracket")


if __name__ == "__main__":
    unittest.main()
