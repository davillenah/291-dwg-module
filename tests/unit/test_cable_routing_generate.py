"""CHG-045: the tray network generated from the loads and what is built, routed and sized like a drawn one."""
import tempfile
import time
import unittest
from pathlib import Path

from drawingharness.core.errors import ParameterError
from drawingharness.modules.cable_routing import drawing, parameters
from drawingharness.modules.cable_routing.module import CableRoutingModule, words
from tests.unit.test_cable_routing_trays import SIZING, TRAYS

RULES = {"row_tolerance_m": 0.6, "width_m": 0.3, "gap_m": 0.05, "share_m": 1.0, "fitting_cost_m": 2.0,
         "crossing_cost_m": 2.0, "drop_cost": 3.0}


def _project(rows=3, per_row=5, existing=None):
    nodes = [{"id": "A", "kind": "board", "x_m": 0, "y_m": 0}]
    loads = []
    for r in range(rows):
        for k in range(per_row):
            ident = f"L{r}-{k}"
            nodes.append({"id": ident, "kind": "box", "x_m": 2 + 2 * k, "y_m": 5 + 3 * r + 0.2 * (k % 2)})
            loads.append(ident)
    raw = {"drawing_code": "X", "text_height_m": 0.1, "sizing": SIZING, "trays": TRAYS, "nodes": nodes,
           "routes": [{"circuit": f"C-{q}", "from": "A", "to": q} for q in loads],
           "generate": {"networks": [{"source": "A", "loads": loads}], "rules": RULES}}
    if existing:
        raw["existing"] = existing
    return parameters.parse(raw), loads


def _services():
    return type("S", (), {"project_directory": None})()


class GenerateTest(unittest.TestCase):
    def test_every_load_is_reached_and_trays_are_few(self):
        p, loads = _project()
        m = CableRoutingModule()
        p = m.acquire(p, _services())
        r = m.compute(p, {"loads.circuits": [{"id": f"C-{q}"} for q in loads], "feeders.sections": []})
        self.assertTrue(all(x.found for x in r.routes))
        trays = [s for s in p.stretches if s.kind == "tray"]
        drops = [s for s in p.stretches if s.kind == "conduit"]
        self.assertLessEqual(len(drops), len(loads))
        self.assertTrue(all(s.end in loads for s in drops))
        at = {n.id: (n.x_m, n.y_m) for n in p.nodes}
        self.assertTrue(all(abs(at[s.start][1] - at[s.end][1]) <= 0.2 + 1e-9 for s in drops))
        self.assertTrue(trays)

    def test_the_layout_keeps_off_an_existing_tray(self):
        old = {"items": [{"id": "old", "kind": "tray", "points": [[1, 4.8], [11, 4.8], [11, 5.1], [1, 5.1]]}], "gap_m": 0.05}
        p, loads = _project(existing=old)
        m = CableRoutingModule()
        p = m.acquire(p, _services())
        r = m.compute(p, {"loads.circuits": [{"id": f"C-{q}"} for q in loads], "feeders.sections": []})
        self.assertFalse([c for c in r.conflicts if c.kind in ("on_top", "access")])

    def test_a_large_network_is_laid_out_quickly_and_drawn_readably(self):
        p, loads = _project(rows=10, per_row=20)
        m = CableRoutingModule()
        start = time.time()
        p = m.acquire(p, _services())
        self.assertLess(time.time() - start, 20)
        r = m.compute(p, {"loads.circuits": [{"id": f"C-{q}"} for q in loads], "feeders.sections": []})
        with tempfile.TemporaryDirectory() as folder:
            path = drawing.preview(p.nodes, p.stretches, r.containers, words(), Path(folder) / "big.png")
            self.assertTrue(path.is_file())

    def test_the_networks_name_nodes_that_exist(self):
        p, _ = _project()
        with self.assertRaises(ParameterError):
            parameters.parse({"drawing_code": "X", "text_height_m": 0.1, "sizing": SIZING,
                              "nodes": [{"id": "A", "kind": "board", "x_m": 0, "y_m": 0}],
                              "routes": [{"circuit": "C", "from": "A", "to": "A"}],
                              "generate": {"networks": [{"source": "A", "loads": ["Z"]}], "rules": RULES}})


if __name__ == "__main__":
    unittest.main()
