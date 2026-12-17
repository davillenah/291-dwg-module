"""Parts as their drawings give them: prisms, extruded sections, swept rails, views; and the exact plan line work."""
import os
import tempfile
import unittest
from pathlib import Path

from drawingharness.shared.trays import drawn as D
from drawingharness.shared.trays import views as V

SQUARE = {"r": [[0, 0, 10, 0, 10, 10, 0, 10]], "t": [0, 1, 2, 0, 2, 3]}


def size(mesh):
    return [round(max(v[k] for v in mesh["vertices"]) - min(v[k] for v in mesh["vertices"]), 6) for k in range(3)]


class DrawnTest(unittest.TestCase):
    def test_a_prism_stands_between_its_heights(self):
        mesh = D.pieces_mesh([dict(SQUARE, k="prism", z=[2, 5])], {})
        self.assertEqual(size(mesh), [0.01, 0.01, 0.003])
        self.assertEqual(min(v[2] for v in mesh["vertices"]), 0.0)

    def test_a_section_runs_along_x(self):
        self.assertEqual(size(D.pieces_mesh([dict(SQUARE, k="extrude", len=3000)], {})), [3.0, 0.01, 0.01])

    def test_a_rail_is_swept_with_its_inside_to_the_left(self):
        mesh = D.pieces_mesh([{"k": "sweep", "a": [0, 0], "b": [0, 500]}], {"p": SQUARE}, profile="p")
        self.assertEqual(size(mesh), [0.01, 0.5, 0.01])

    def test_a_view_stands_along_the_axes_asked(self):
        piece = dict(SQUARE, k="view")
        self.assertEqual(size(D.pieces_mesh([piece], {}, 40, axes=(0, 2, 1))), [0.01, 0.04, 0.01])
        self.assertEqual(size(D.pieces_mesh([piece], {}, 40, axes=(2, 0, 1))), [0.01, 0.04, 0.01])
        self.assertEqual(size(D.pieces_mesh([piece], {}, 40, axes=(0, 1, 2))), [0.01, 0.01, 0.04])

    def test_a_web_stands_along_x_between_its_sides(self):
        self.assertEqual(size(D.pieces_mesh([dict(SQUARE, k="side", y=[0, 1.5])], {})), [0.01, 0.0015, 0.01])


class CutTest(unittest.TestCase):
    def stretch(self, x0, x1):
        ring = [x0, 0, x1, 0, x1, 50, x0, 50]
        return {"k": "prism", "r": [ring], "t": [0, 1, 2, 0, 2, 3], "z": [0, 1.5], "x": [x0, x1], "b": [0, 50]}

    def test_stretches_past_the_cut_go_and_the_one_it_falls_in_is_plain(self):
        pieces = [self.stretch(0, 100), self.stretch(100, 200), self.stretch(200, 300),
                  dict(SQUARE, k="extrude", len=300)]
        out = D.cut(pieces, 150)
        stretches = [p for p in out if "x" in p]
        self.assertEqual([p["x"] for p in stretches], [[0, 100], [100, 150]])
        self.assertTrue(stretches[1]["plain"])
        self.assertEqual([p["len"] for p in out if p["k"] == "extrude"], [150])
        self.assertEqual(size(D.pieces_mesh(out, {}))[0], 0.15)


class ViewsTest(unittest.TestCase):
    def test_a_cut_keeps_the_lines_up_to_it_and_closes_it(self):
        out = V.cut([[0, 0, 3000, 0], [0, 100, 3000, 100], [2900, 0, 2900, 100]], 1200)
        self.assertEqual(out, [[0, 0, 1200, 0.0], [0, 100, 1200, 100.0], [1200, 0, 1200, 100]])

    def test_views_come_from_the_private_library_or_nothing(self):
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, "X-1.json").write_text('{"plan": [[0, 0, 5, 5]]}', encoding="utf-8")
            old = os.environ.get(V.ENVIRONMENT)
            os.environ[V.ENVIRONMENT] = folder
            try:
                self.assertEqual(V.lines("X-1"), [[0, 0, 5, 5]])
                self.assertIsNone(V.lines("X-1", "side"))
                self.assertIsNone(V.lines("missing"))
            finally:
                if old is None:
                    os.environ.pop(V.ENVIRONMENT)
                else:
                    os.environ[V.ENVIRONMENT] = old


if __name__ == "__main__":
    unittest.main()
