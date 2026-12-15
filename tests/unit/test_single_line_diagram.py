"""Single-line diagram: pure layout, pagination, errors and the files written for the example."""
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree

from drawingharness.core.errors import DiagramError
from drawingharness.core.pipeline import Pipeline
from drawingharness.core.project import Project
from drawingharness.core.registry import Registry
from drawingharness.modules.single_line_diagram import domain
from drawingharness.modules.single_line_diagram.parameters import Layout
from tests.integration.test_examples import copy_example

LAYOUT = Layout(circuit_pitch_mm=75, margin_mm=15, tap_mm=10, text_height_mm=3.5, label_gap_mm=8, curve_segments=12)
ZONE = {"x_mm": 25, "y_mm": 10, "width_mm": 400, "height_mm": 300}
SYMBOLS = {"p": {"bottom": (0, 30), "height": 40}, "c": {"bottom": (0, 60), "height": 67}, "l": {"bottom": None, "height": 25}}
MAPPING = {"protection": {"mcb": "p", "mccb": "p"}, "with_residual_current": {"mcb": ["r"], "mccb": ["p", "d"]}, "cable": "c",
           "load": {"lighting": "l"}}
SYMBOLS = {**SYMBOLS, "r": {"bottom": (0, 35), "height": 40}, "d": {"bottom": (0, 32), "height": 40}}


def circuit(i):
    return {"board": "B", "id": f"C{i}", "description": f"load {i}", "kind": "lighting", "phases": 1, "voltage_v": 230, "power_w": 100, "ib_a": 1}


def plan(count, devices=True, mapping=MAPPING, zone=ZONE):
    circuits = [circuit(i) for i in range(count)]
    found = [{"id": f"Q{i}", "circuit": f"C{i}", "type": "mcb"} for i in range(count)] if devices else []
    feeders = [{"circuit": c["id"]} for c in circuits]
    return domain.plan_board({"id": "B", "name": "Board"}, circuits, found, feeders, SYMBOLS, mapping, zone, LAYOUT)


class LayoutTest(unittest.TestCase):
    def test_columns_that_do_not_fit_continue_on_a_new_page(self):
        self.assertEqual(domain.columns_per_page(400, LAYOUT), 4)
        pages = plan(10)
        self.assertEqual([len(p.circuits) for p in pages], [4, 4, 2])
        self.assertEqual({p.total for p in pages}, {3})

    def test_symbols_hang_port_to_port_from_the_busbar(self):
        places = [i for i in plan(1)[0].items if isinstance(i, domain.Place)]
        self.assertEqual([p.kind for p in places], ["protection", "cable", "load"])
        self.assertEqual([p.y for p in places], [places[0].y, places[0].y + 30, places[0].y + 90])

    def test_a_residual_current_device_has_its_own_symbol(self):
        def symbols(device):
            board = domain.plan_board({"id": "B", "name": "Board"}, [circuit(0)], [{"id": "Q0", "circuit": "C0", **device}], [], SYMBOLS,
                                      MAPPING, ZONE, LAYOUT)
            return [i.symbol for i in board[0].items if isinstance(i, domain.Place) and i.kind == "protection"]
        self.assertEqual(symbols({"type": "mcb"}), ["p"])
        self.assertEqual(symbols({"type": "mcb", "rcd_ma": 30}), ["r"])
        self.assertEqual(symbols({"type": "mccb", "rcd_ma": 300}), ["p", "d"])

    def test_a_circuit_without_protection_is_drawn_and_listed(self):
        page = plan(1, devices=False)[0]
        self.assertEqual([i.kind for i in page.items if isinstance(i, domain.Place)], ["cable", "load"])
        self.assertEqual(domain.unprotected([circuit(0)], []), ["C0"])

    def test_missing_symbol_mapping_is_an_error(self):
        with self.assertRaisesRegex(DiagramError, "mcb"):
            plan(1, mapping={**MAPPING, "protection": {}})

    def test_a_column_taller_than_the_zone_is_an_error(self):
        with self.assertRaisesRegex(DiagramError, "free zone"):
            plan(1, zone={**ZONE, "height_mm": 100})

    def test_a_board_without_circuits_still_has_one_page(self):
        self.assertEqual(len(plan(0)), 1)


class ExampleSheetsTest(unittest.TestCase):
    def test_example_writes_valid_svg_and_dxf_for_each_page(self):
        with tempfile.TemporaryDirectory() as temp:
            pipeline = Pipeline(Project.load(copy_example("office-building", temp)), Registry.discover(), draw_figures=True)
            pipeline.run()
            assets = pipeline.build / "single-line-diagram" / "assets"
            names = sorted(p.name for p in assets.iterdir())
            self.assertEqual(names, ["DWG-SLD-TG-01.dxf", "DWG-SLD-TG-01.svg", "DWG-SLD-TS1-01.dxf", "DWG-SLD-TS1-01.svg"])
            svg = (assets / "DWG-SLD-TG-01.svg").read_text(encoding="utf-8")
            ElementTree.fromstring(svg)
            self.assertIn("Tablero general", svg)
            self.assertNotIn("{", svg)
            self.assertIn(b"AC1009", (assets / "DWG-SLD-TG-01.dxf").read_bytes())

    def test_same_run_gives_same_files(self):
        def files():
            with tempfile.TemporaryDirectory() as temp:
                pipeline = Pipeline(Project.load(copy_example("office-building", temp)), Registry.discover(), draw_figures=True)
                pipeline.run()
                return {p.name: p.read_bytes() for p in (pipeline.build / "single-line-diagram" / "assets").iterdir()}
        self.assertEqual(files(), files())


if __name__ == "__main__":
    unittest.main()
