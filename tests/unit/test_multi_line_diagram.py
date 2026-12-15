"""Multi-line diagram: busbar taps, pole counts, symbol pitch check and the example files."""
import tempfile
import unittest

from drawingharness.core.errors import DiagramError
from drawingharness.core.pipeline import Pipeline
from drawingharness.core.project import Project
from drawingharness.core.registry import Registry
from drawingharness.modules.multi_line_diagram import domain
from drawingharness.modules.multi_line_diagram.parameters import Layout
from drawingharness.shared.diagrams.scene import Line, Place
from tests.integration.test_examples import copy_example

LAYOUT = Layout(circuit_pitch_mm=110, conductor_pitch_mm=10, margin_mm=15, tap_mm=10, conductor_length_mm=20, text_height_mm=3.5, label_gap_mm=8, curve_segments=12)
ZONE = {"x_mm": 25, "y_mm": 10, "width_mm": 500, "height_mm": 400}
PORTS = {"top_L1": (0, 0), "top_L2": (10, 0), "top_L3": (20, 0), "bottom_L1": (0, 30), "bottom_L2": (10, 30), "bottom_L3": (20, 30)}
DATA = {"lv_mcb_3p_mld": {"ports": PORTS, "height": 40}, "lv_motor_3ph_3p_mld": {"ports": {"top_L1": (0, 0)}, "height": 30}}
MAPPING = {"protection": {"mcb": "lv_mcb_{poles}p_mld"}, "with_residual_current": {"mcb": ["lv_rcbo_{poles}p_mld"]},
           "load": {"motor": "lv_motor_3ph_{poles}p_mld"}}


def circuit(kind="motor", phases=3, phase="L123"):
    return {"board": "B", "id": "C1", "description": "load", "kind": kind, "phases": phases, "phase": phase, "power_w": 100, "ib_a": 1, "voltage_v": 400}


def plan(c, devices=True, data=DATA, bus_count=3, poles=3, rcd_ma=0):
    found = [{"id": "Q1", "circuit": "C1", "type": "mcb", "rcd_ma": rcd_ma}] if devices else []
    return domain.plan_board({"id": "B", "name": "Board"}, [c], found, [{"circuit": "C1", "section_mm2": 2.5, "material": "Cu"}], data,
                             set(data), MAPPING, ZONE, LAYOUT, lambda _: poles, bus_count)


class MultiLineTest(unittest.TestCase):
    def test_three_phase_circuit_taps_every_busbar_line_and_hangs_a_load(self):
        items = plan(circuit())[0].items
        places = [i for i in items if isinstance(i, Place)]
        self.assertEqual([p.kind for p in places], ["protection", "load"])
        taps = [i for i in items if isinstance(i, Line) and i.x1 == i.x2 and i.y1 < places[0].y]
        self.assertEqual(len(taps), 3)

    def test_busbar_has_one_line_per_conductor_at_the_conductor_pitch(self):
        horizontal = sorted({i.y1 for i in plan(circuit())[0].items if isinstance(i, Line) and i.y1 == i.y2})
        self.assertEqual([b - a for a, b in zip(horizontal, horizontal[1:])][:2], [10, 10])

    def test_single_phase_circuit_takes_its_phase_and_the_neutral(self):
        self.assertEqual(domain.bus_lines(circuit(phases=1, phase="L2"), 2, 4), [1, 3])
        with self.assertRaisesRegex(DiagramError, "neutral"):
            domain.bus_lines(circuit(phases=1, phase="L1"), 2, 3)
        with self.assertRaisesRegex(DiagramError, "phase"):
            domain.bus_lines(circuit(phases=1, phase="X"), 2, 4)

    def test_symbol_ports_must_match_the_conductor_pitch(self):
        wrong = {**DATA, "lv_mcb_3p_mld": {"ports": {**PORTS, "top_L2": (12, 0), "top_L3": (24, 0)}, "height": 40}}
        with self.assertRaisesRegex(DiagramError, "apart"):
            plan(circuit(), data=wrong)

    def test_missing_symbol_for_the_pole_count_is_an_error(self):
        with self.assertRaisesRegex(DiagramError, "no multi-line symbol"):
            plan(circuit(), poles=4, bus_count=4)

    def test_a_residual_current_device_is_drawn_when_the_library_has_its_poles(self):
        def protection(**kw):
            return [i.symbol for i in plan(**kw)[0].items if isinstance(i, Place) and i.kind == "protection"]
        two = {"top_L1": (0, 0), "top_N": (10, 0), "bottom_L1": (0, 30), "bottom_N": (10, 30)}
        data = {**DATA, "lv_mcb_2p_mld": {"ports": two, "height": 40}, "lv_rcbo_2p_mld": {"ports": two, "height": 40}}
        self.assertEqual(protection(c=circuit(kind="lighting", phases=1, phase="L1"), data=data, bus_count=4, poles=2, rcd_ma=30), ["lv_rcbo_2p_mld"])
        self.assertEqual(protection(c=circuit(), rcd_ma=30), ["lv_mcb_3p_mld"])  # no three-pole RCBO in the library

    def test_a_kind_without_load_symbol_ends_on_its_label(self):
        places = [i for i in plan(circuit(kind="lighting"))[0].items if isinstance(i, Place)]
        self.assertEqual([p.kind for p in places], ["protection"])


class ExampleSheetsTest(unittest.TestCase):
    def test_example_writes_the_multi_line_sheets(self):
        with tempfile.TemporaryDirectory() as temp:
            pipeline = Pipeline(Project.load(copy_example("office-building", temp)), Registry.discover(), draw_figures=True)
            pipeline.run()
            names = sorted(p.name for p in (pipeline.build / "multi-line-diagram" / "assets").iterdir())
            self.assertEqual(names, ["DWG-MLD-TG-01.dxf", "DWG-MLD-TG-01.svg", "DWG-MLD-TS1-01.dxf", "DWG-MLD-TS1-01.svg"])

    def test_list_and_transmittal_include_both_diagram_kinds_and_the_plan(self):
        with tempfile.TemporaryDirectory() as temp:
            pipeline = Pipeline(Project.load(copy_example("office-building", temp)), Registry.discover(), draw_figures=False)
            reports = {r.module_id: {o.name: o.value for o in r.envelope.outputs} for r in pipeline.run()}
            self.assertEqual(len(reports["sheet-list"]["sheets.list"]), 5)  # 2 single-line, 2 multi-line and the floor plan
            self.assertEqual(len(reports["transmittal"]["transmittal.document"]["files"]), 10)


if __name__ == "__main__":
    unittest.main()
