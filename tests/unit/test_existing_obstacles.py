"""CHG-052: raceways and access ladders already built, read from the base DXF, as obstacles for new trays."""
import tempfile
import unittest
from pathlib import Path

from drawingharness.core.errors import ParameterError
from drawingharness.modules.cable_routing.module import CableRoutingModule
from drawingharness.shared.dxf import reader
from drawingharness.shared.trays import existing
from tests.unit.test_cable_routing_trays import project

RULES = {"tray_layers": ("OTHER-TRAYS",), "tray_names": (r"^riser_\d+$",), "access_names": ("ladder",), "largest_m": 60}


def _dxf(*sections):
    body = []
    for name, entities in sections:
        body += ["0", "SECTION", "2", name] + entities + ["0", "ENDSEC"]
    return "\n".join(["0", "SECTION", "2", "HEADER", "9", "$INSUNITS", "70", "4", "0", "ENDSEC"] + body + ["0", "EOF"]) + "\n"


def _block(name, entities, base=(0, 0)):
    return ["0", "BLOCK", "2", name, "10", str(base[0]), "20", str(base[1])] + entities + ["0", "ENDBLK"]


def _line(a, b):
    return ["0", "LINE", "8", "0", "10", str(a[0]), "20", str(a[1]), "11", str(b[0]), "21", str(b[1])]


def _insert(name, layer, at, angle=0, scale=(1, 1)):
    return ["0", "INSERT", "8", layer, "2", name, "10", str(at[0]), "20", str(at[1]), "41", str(scale[0]),
            "42", str(scale[1]), "50", str(angle)]


BASE = _dxf(
    ("TABLES", ["0", "TABLE", "2", "BLOCK_RECORD", "0", "BLOCK_RECORD", "5", "1A", "2", "dyn_tray",
                "0", "BLOCK_RECORD", "5", "2B", "2", "*U7", "1001", "AcDbBlockRepBTag", "1070", "1", "1005", "1A",
                "0", "ENDTAB"]),
    ("BLOCKS", _block("*U7", _line((0, 0), (3000, 0)) + _line((0, 300), (3000, 300)))
     + _block("access ladder 1", _line((0, 0), (1000, 0)) + _line((0, 500), (1000, 500)))
     + _block("riser_300", _insert("access ladder 1", "0", (0, 0)), base=(0, 0))
     + _block("furniture", _line((0, 0), (500, 500)))),
    ("ENTITIES", _insert("*U7", "OTHER-TRAYS", (10000, 0)) + _insert("access ladder 1", "0", (0, 5000), angle=90)
     + _insert("riser_300", "0", (20000, 0), scale=(2, 2)) + _insert("furniture", "OTHER-TRAYS", (0, 0), scale=(200, 200))))


class ReaderTest(unittest.TestCase):
    def setUp(self):
        self.refs = reader.references(BASE, reader.units_per_metre(BASE))

    def test_an_anonymous_block_takes_the_name_of_its_dynamic_block(self):
        self.assertEqual([r.name for r in self.refs], ["dyn_tray", "access ladder 1", "riser_300", "furniture"])
        self.assertEqual(self.refs[0].block, "*U7")

    def test_the_outline_is_turned_scaled_and_in_metres(self):
        xs = [p[0] for p in self.refs[1].outline]
        ys = [p[1] for p in self.refs[1].outline]
        self.assertAlmostEqual(min(xs), -0.5)
        self.assertAlmostEqual(max(ys), 6.0)
        nested = self.refs[2].outline
        self.assertAlmostEqual(max(p[0] for p in nested), 22.0)

    def test_obstacles_follow_the_project_layers_and_names(self):
        found = existing.select(self.refs, RULES)
        self.assertEqual([o.kind for o in found], ["tray", "access", "tray"])  # the furniture is larger than largest_m


class CheckTest(unittest.TestCase):
    def setUp(self):
        self.tray = existing.Obstacle("t", "tray", ((0, 0), (10, 0), (10, 0.3), (0, 0.3)))
        self.ladder = existing.Obstacle("l", "access", ((20, 0), (21, 0), (21, 1), (20, 1)))

    def kinds(self, a, b, width=0.3, gap=0.05):
        return [c.kind for c in existing.check({"x": existing.band(a, b, width)}, [self.tray, self.ladder], gap)]

    def test_along_on_top_is_refused(self):
        self.assertEqual(self.kinds((1, 0.15), (9, 0.15)), ["on_top"])

    def test_a_square_crossing_from_side_to_side_is_accepted(self):
        self.assertEqual(self.kinds((5, -2), (5, 2)), ["crossing"])

    def test_ending_on_the_tray_is_not_a_crossing(self):
        self.assertEqual(self.kinds((5, -2), (5, 0.2)), ["on_top"])

    def test_beside_is_clear_or_too_near(self):
        self.assertEqual(self.kinds((1, 0.6), (9, 0.6)), [])
        self.assertEqual(self.kinds((1, 0.47), (9, 0.47)), ["near"])

    def test_an_access_ladder_is_never_covered(self):
        self.assertEqual(self.kinds((20.5, -2), (20.5, 3)), ["access"])


class ModuleTest(unittest.TestCase):
    REQ = {"loads.circuits": [{"id": "C1"}, {"id": "C2"}], "feeders.sections": []}

    def test_a_tray_on_an_existing_one_blocks_and_a_crossing_warns(self):
        items = [{"id": "old-1", "kind": "tray", "points": [[2, -0.2], [8, -0.2], [8, 0.2], [2, 0.2]]},
                 {"id": "old-2", "kind": "tray", "points": [[9.8, 1], [10.2, 1], [10.2, 4], [9.8, 4]]},
                 {"id": "old-3", "kind": "tray", "points": [[-1, 2.4], [12, 2.4], [12, 2.6], [-1, 2.6]]}]
        p = project({"existing": {"items": items, "gap_m": 0.05}})
        m = CableRoutingModule()
        r = m.compute(p, self.REQ)
        kinds = {(c.part, c.obstacle): c.kind for c in r.conflicts}
        self.assertEqual(kinds[("T1", "old-1")], "on_top")
        self.assertEqual(kinds[("T2", "old-2")], "on_top")
        self.assertEqual(kinds[("T2", "old-3")], "crossing")
        self.assertTrue(any("T1" in b and "old-1" in b for b in m.blockers(p, r)))
        self.assertTrue(any("old-3" in w for w in m.warnings(p, r)))

    def test_the_dxf_needs_the_words_that_find_the_obstacles(self):
        with self.assertRaises(ParameterError):
            project({"existing": {"dxf": "base.dxf", "gap_m": 0.05, "largest_m": 60}})

    def test_the_obstacles_are_read_from_the_base_dxf(self):
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, "base.dxf").write_text(BASE, encoding="utf-8")
            p = project({"existing": {"dxf": "base.dxf", "gap_m": 0.05, "largest_m": 60, "tray_layers": ["OTHER-TRAYS"],
                                      "access_names": ["ladder"]}})
            services = type("S", (), {"project_directory": Path(folder)})()
            got = CableRoutingModule().acquire(p, services)
        self.assertEqual(sorted(o.kind for o in got.existing.obstacles), ["access", "tray"])


if __name__ == "__main__":
    unittest.main()
