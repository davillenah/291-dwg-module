"""DWG-AR-01: corners closed and rooms found and named (port of epc_draw.arch recognizers.tidy, rooms and room_names)."""
import json
import unittest

from drawingharness.core import language
from drawingharness.modules.architecture_recognition import domain, dxf_source, parameters, rooms
from drawingharness.modules.architecture_recognition.module import ArchitectureRecognitionModule
from tests.support import EXAMPLES

EXAMPLE = json.loads((EXAMPLES / "office-building" / "inputs" / "architecture-recognition.json").read_text(encoding="utf-8"))
EXAMPLE.pop("rooms", None)  # each test says whether it asks for the rooms
SETTINGS = rooms.RoomSettings(join_reach_factor=1.5, cells_per_wall=2, max_cells=400, min_area_m2=1.0)
# a 8 x 4 m box of 0.2 m bands, split by a wall that stops 0.15 m short of the north wall
BOX = [[0, 0, 8, 0, 0.2], [8, 0, 8, 4, 0.2], [8, 4, 0, 4, 0.2], [0, 4, 0, 0, 0.2], [5, 0, 5, 3.85, 0.2]]
TEXTS = [[2, 2, "Cocina"], [6.5, 2.4, "Baño"], [6.5, 1.8, "12,5 m²"], [20, 20, "Fuera"]]


def raw(**extra):
    return {**EXAMPLE, "source": {"lines": BOX, "texts": TEXTS}, **extra}


class CornersTest(unittest.TestCase):
    def test_a_wall_that_stops_short_is_brought_to_the_wall_across_it(self):
        p = parameters.parse(raw())
        walls, _, thickness = domain.recognize(p.source.strokes, p.source.arcs, p.settings)
        short = next(w for w in walls if abs(w.a[0] - 5) < 1e-6 and abs(w.b[0] - 5) < 1e-6)
        self.assertAlmostEqual(max(short.a[1], short.b[1]), 3.85, places=3)
        joined = rooms.close_joins(walls, thickness, 1.5)
        inner = next(w for w in joined if abs(w.a[0] - 5) < 1e-6 and abs(w.b[0] - 5) < 1e-6)
        self.assertAlmostEqual(max(inner.a[1], inner.b[1]), 4.0, places=3)


class RoomsTest(unittest.TestCase):
    def setUp(self):
        p = parameters.parse(raw())
        walls, openings, thickness = domain.recognize(p.source.strokes, p.source.arcs, p.settings)
        self.found = rooms.find_rooms(rooms.close_joins(walls, thickness, 1.5), openings, thickness, p.source.texts, SETTINGS)

    def test_the_walls_close_two_rooms_with_their_area(self):
        self.assertEqual(len(self.found), 2)
        areas = sorted(r.area_m2 for r in self.found)
        self.assertAlmostEqual(areas[0], 2.8 * 3.8, delta=0.6)  # 3 x 4 m between axes, less half a wall all round
        self.assertAlmostEqual(areas[1], 4.8 * 3.8, delta=0.8)

    def test_each_room_takes_the_name_written_inside_it_and_not_its_figures(self):
        self.assertEqual(sorted(r.name for r in self.found), ["Baño", "Cocina"])

    def test_a_room_with_no_text_has_no_name(self):
        p = parameters.parse(raw())
        walls, openings, thickness = domain.recognize(p.source.strokes, p.source.arcs, p.settings)
        found = rooms.find_rooms(walls, openings, thickness, (), SETTINGS)
        self.assertTrue(all(r.name == "" for r in found))


class DxfTextsTest(unittest.TestCase):
    def test_text_and_mtext_are_read_at_their_insertion_point(self):
        dxf = "\n".join(["0", "SECTION", "2", "ENTITIES", "0", "TEXT", "8", "A", "10", "2000", "20", "1000", "1", "Cocina",
                         "0", "MTEXT", "8", "A", "10", "500", "20", "500", "1", "{\\fArial;Sala\\Pde estar}", "0", "ENDSEC", "0", "EOF"])
        found = dxf_source.texts(dxf, 1000.0)
        self.assertEqual([(t.at, t.value) for t in found], [((2.0, 1.0), "Cocina"), ((0.5, 0.5), "Sala de estar")])


class ModuleTest(unittest.TestCase):
    def test_rooms_are_published_and_reported_in_both_languages(self):
        module = ArchitectureRecognitionModule()
        p = module.parse(raw(rooms={"join_reach_factor": 1.5, "cells_per_wall": 2, "max_cells": 400, "min_area_m2": 1}))
        r = module.compute(p, {})
        self.assertEqual([o.name for o in module.outputs(p, r)], ["architecture.walls", "architecture.openings", "architecture.rooms"])
        for language_id, word in (("es", "Cocina"), ("en", "Cocina")):
            with self.subTest(language=language_id), language.use(language_id):
                self.assertIn(word, module.markers(p, r)["ROOMS"])

    def test_without_the_rooms_section_nothing_changes(self):
        module = ArchitectureRecognitionModule()
        p = module.parse(raw())
        outputs = {o.name: o.value for o in module.outputs(p, module.compute(p, {}))}
        self.assertEqual(outputs["architecture.rooms"], [])


if __name__ == "__main__":
    unittest.main()
