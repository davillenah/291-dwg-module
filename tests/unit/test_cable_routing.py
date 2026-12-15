"""DWG-MC-03: routes over the drawn network and size of each tray and conduit (port of epc_draw.plan routing/sizing)."""
import unittest

from drawingharness.core.errors import ParameterError
from drawingharness.modules.cable_routing import domain, parameters

SIZING = {"cable_mm_by_section": {"1.5": 9, "2.5": 10.5, "4": 12}, "default_cable_mm": 14,
          "tray_sizes": [{"width_mm": 100, "useful_height_mm": 40}, {"width_mm": 200, "useful_height_mm": 40}],
          "conduit_mm": [16, 20], "tray_fill_pct": 40, "conduit_fill_pct": {"1": 53, "2": 31, "many": 40}, "near_ratio": 0.85}


def network(routes, stretches=None):
    return parameters.parse({
        "drawing_code": "X", "text_height_m": 0.1, "sizing": SIZING, "routes": routes,
        "nodes": [{"id": "A", "kind": "board", "x_m": 0, "y_m": 0}, {"id": "B", "kind": "point", "x_m": 3, "y_m": 4},
                  {"id": "C", "kind": "box", "x_m": 3, "y_m": 8}, {"id": "P", "kind": "plenum", "x_m": 0, "y_m": 8, "rise_m": 3}],
        "stretches": stretches or [{"id": "T1", "from": "A", "to": "B", "kind": "tray"}, {"id": "K1", "from": "B", "to": "C", "kind": "conduit"},
                                   {"id": "K2", "from": "A", "to": "P", "kind": "conduit"}, {"id": "K3", "from": "P", "to": "C", "kind": "conduit"}]})


class CableRoutingTest(unittest.TestCase):
    def test_the_shortest_way_and_its_length(self):
        p = network([{"circuit": "C1", "from": "A", "to": "C"}])
        (r,) = domain.route(p.nodes, p.stretches, p.routes)
        self.assertEqual(r.stretches, ("T1", "K1"))
        self.assertAlmostEqual(r.length_m, 9.0)  # 5 m along the tray and 4 m of conduit

    def test_a_used_conduit_is_blocked_and_a_plenum_adds_its_height(self):
        p = network([{"circuit": "C1", "from": "A", "to": "C"}, {"circuit": "C2", "from": "A", "to": "C"}])
        second = domain.route(p.nodes, p.stretches, p.routes)[1]
        self.assertEqual(second.stretches, ("K2", "K3"))
        self.assertAlmostEqual(second.length_m, 8 + 3 + 3)

    def test_no_way_when_every_conduit_is_taken(self):
        p = network([{"circuit": "C1", "from": "A", "to": "C"}, {"circuit": "C2", "from": "A", "to": "C"},
                     {"circuit": "C3", "from": "A", "to": "C"}])
        self.assertFalse(domain.route(p.nodes, p.stretches, p.routes)[2].found)

    def test_the_smallest_size_within_the_fill_limit(self):
        sizing = network([{"circuit": "C1", "from": "A", "to": "B"}]).sizing
        self.assertEqual(domain.size_container("conduit", (10.5,), sizing)[0], (16.0,))  # 43 % of 53 %
        size, used, limit, fits = domain.size_container("tray", (12.0,) * 20, sizing)
        self.assertEqual((size, fits), ((200.0, 40.0), True))  # 28 % of the 200 mm tray, 57 % of the 100 mm one
        self.assertFalse(domain.size_container("conduit", (12.0, 12.0, 12.0), sizing)[3])

    def test_the_cable_takes_the_next_section_up(self):
        sizing = network([{"circuit": "C1", "from": "A", "to": "B"}]).sizing
        self.assertEqual(domain.cable_mm(2, sizing), 10.5)
        self.assertEqual(domain.cable_mm(None, sizing), 14)

    def test_a_stretch_must_join_existing_nodes(self):
        with self.assertRaises(ParameterError):
            network([{"circuit": "C1", "from": "A", "to": "B"}], [{"id": "T1", "from": "A", "to": "Z", "kind": "tray"}])


if __name__ == "__main__":
    unittest.main()
