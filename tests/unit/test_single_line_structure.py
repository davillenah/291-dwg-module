"""CHG-014: groups of circuits under one residual-current device, incomers above the busbar, the table of circuits."""
import unittest

from drawingharness.core.errors import DiagramError
from drawingharness.modules.single_line_diagram import domain
from tests.unit.test_single_line_diagram import LAYOUT, MAPPING, SYMBOLS, ZONE, circuit

MAP = {**MAPPING, "protection": {**MAPPING["protection"], "rccb": "g", "lbs": "i"}}
SYM = {**SYMBOLS, "g": {"bottom": (0, 30), "height": 40}, "i": {"bottom": (0, 25), "height": 30}}
WIDE = {**ZONE, "width_mm": 700}


def devices(groups=True, incomer=True):
    found = [{"id": f"Q{i}", "circuit": f"C{i}", "type": "mcb", "upstream": ("G1" if groups and i in (1, 2, 3) else "M" if incomer else "")}
             for i in range(5)]
    if groups:
        found.append({"id": "G1", "circuit": "", "type": "rccb", "rcd_ma": 30, "in_a": 40, "icu_ka": 6, "upstream": "M" if incomer else ""})
    if incomer:
        found.append({"id": "M", "circuit": "", "type": "lbs", "in_a": 63, "icu_ka": 10, "upstream": ""})
    return found


def plan(found, zone=WIDE, table=None):
    circuits = [circuit(i) for i in range(5)]
    return domain.plan_board({"id": "B", "name": "Board"}, circuits, found, [], SYM, MAP, zone, LAYOUT, table, ("rccb",))


class StructureTest(unittest.TestCase):
    def test_a_group_takes_its_circuits_and_an_incomer_stays_above(self):
        units, incomers = domain.structure([circuit(i) for i in range(5)], devices(), ("rccb",))
        self.assertEqual([u[0] for u in units], ["circuit", "group", "circuit"])
        self.assertEqual([c["id"] for c in units[1][2]], ["C1", "C2", "C3"])
        self.assertEqual([d["id"] for d in incomers], ["M"])

    def test_without_upstream_nothing_changes(self):
        units, incomers = domain.structure([circuit(i) for i in range(5)], devices(False, False), ("rccb",))
        self.assertEqual([u[0] for u in units], ["circuit"] * 5)
        self.assertEqual(incomers, [])


class DrawingTest(unittest.TestCase):
    def test_the_group_hangs_over_its_circuits_with_its_own_busbar(self):
        page = plan(devices())[0]
        group = next(i for i in page.items if isinstance(i, domain.Place) and i.symbol == "g")
        children = [i.x for i in page.items if isinstance(i, domain.Place) and i.kind == "load"][1:4]
        self.assertAlmostEqual(group.x, (children[0] + children[-1]) / 2)
        sub = [i for i in page.items if isinstance(i, domain.Line) and i.y1 == i.y2 and i.x1 == children[0] and i.x2 == children[-1]]
        self.assertEqual(len(sub), 1)
        self.assertGreater(sub[0].y1, group.y)

    def test_the_incomer_is_above_the_busbar_in_the_first_slot(self):
        page = plan(devices())[0]
        incomer = next(i for i in page.items if isinstance(i, domain.Place) and i.symbol == "i")
        bus = max((i for i in page.items if isinstance(i, domain.Line) and i.y1 == i.y2), key=lambda l: l.x2 - l.x1)
        self.assertLess(incomer.y + 25, bus.y1 + 1e-9)
        self.assertLess(incomer.x, min(i.x for i in page.items if isinstance(i, domain.Place) and i.kind == "load"))

    def test_a_group_never_splits_across_sheets(self):
        narrow = {**ZONE, "width_mm": 330}  # four columns, one slot for the incomer: three for circuits
        pages = plan(devices(), zone=narrow)
        self.assertEqual([p.circuits for p in pages], [("C0",), ("C1", "C2", "C3"), ("C4",)])
        with self.assertRaises(DiagramError):
            plan(devices(), zone={**ZONE, "width_mm": 250})

    def test_the_table_writes_a_row_per_key_under_the_columns(self):
        table = domain.Table(("circuit", "ib_a"), {"circuit": "Circuit", "ib_a": "Ib"}, 6, lambda key, c, d, f: f"{key}:{c['id']}")
        page = plan(devices(False, False), table=table)[0]
        texts = [i.content for i in page.items if isinstance(i, domain.Text)]
        self.assertIn("Circuit", texts)
        self.assertEqual(len([t for t in texts if t.startswith("ib_a:")]), 5)


if __name__ == "__main__":
    unittest.main()
