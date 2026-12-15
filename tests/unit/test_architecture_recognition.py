"""DWG-AR-01: walls and openings from the strokes of a plan (port of epc_draw.arch recognizers.walls)."""
import json
import unittest

from drawingharness.modules.architecture_recognition import domain, dxf_source, parameters
from tests.support import EXAMPLES

EXAMPLE = json.loads((EXAMPLES / "office-building" / "inputs" / "architecture-recognition.json").read_text(encoding="utf-8"))


def recognize(raw):
    p = parameters.parse(raw)
    return domain.recognize(p.source.strokes, p.source.arcs, p.settings)


class RecognitionTest(unittest.TestCase):
    def test_the_walls_of_the_plan_and_their_thickness(self):
        walls, _, thickness = recognize(EXAMPLE)
        self.assertAlmostEqual(thickness, 0.2)
        self.assertEqual(len(walls), 8)

    def test_a_door_a_window_and_an_opening(self):
        _, openings, _ = recognize(EXAMPLE)
        self.assertEqual(sorted((o.kind, o.width) for o in openings), [("door", 0.9), ("opening", 0.9), ("window", 1.5)])

    def test_a_dimension_line_is_no_wall(self):
        walls, _, _ = recognize(EXAMPLE)
        self.assertTrue(all(min(w.a[1], w.b[1]) >= 0 for w in walls))

    def test_strokes_without_a_thickness_give_no_wall(self):
        raw = {**EXAMPLE, "source": {"lines": [[0, 0, 10, 0], [0, 3, 10, 3]]}}
        self.assertEqual(recognize(raw), ((), (), None))

    def test_a_band_is_a_wall(self):
        raw = {**EXAMPLE, "source": {"lines": [[0, 0, 8, 0, 0.25], [0, 0, 0, 6, 0.25], [0, 6, 8, 6, 0.25]]}}
        walls, _, thickness = recognize(raw)
        self.assertAlmostEqual(thickness, 0.25)
        self.assertEqual(len(walls), 3)


DXF = "\n".join(["0", "SECTION", "2", "HEADER", "9", "$INSUNITS", "70", "4", "0", "ENDSEC", "0", "SECTION", "2", "ENTITIES",
                 "0", "LINE", "8", "WALLS", "10", "0", "20", "0", "11", "2000", "21", "0",
                 "0", "LWPOLYLINE", "8", "WALLS", "90", "3", "70", "0", "10", "0", "20", "200", "10", "2000", "20", "200", "10", "2000", "20", "1000",
                 "0", "ARC", "8", "DOORS", "10", "500", "20", "200", "40", "900", "50", "0", "51", "90",
                 "0", "INSERT", "8", "0", "2", "BLOCK", "10", "0", "20", "0", "0", "ENDSEC", "0", "EOF"])


class DxfSourceTest(unittest.TestCase):
    def test_the_units_come_from_the_header(self):
        self.assertEqual(dxf_source.units_per_metre(DXF), 1000.0)

    def test_lines_polylines_arcs_and_blocks(self):
        strokes, arcs, inserts = dxf_source.read(DXF, 1000.0)
        self.assertEqual([(s.a, s.b) for s in strokes], [((0, 0), (2, 0)), ((0, 0.2), (2, 0.2)), ((2, 0.2), (2, 1))])
        self.assertEqual((arcs[0].centre, arcs[0].radius, inserts), ((0.5, 0.2), 0.9, 1))


if __name__ == "__main__":
    unittest.main()
