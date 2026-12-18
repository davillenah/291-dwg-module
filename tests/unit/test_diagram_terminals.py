"""CHG-056: a conductor line stops at the upper terminal of a symbol and resumes at the lower one."""
import unittest

from drawingharness.shared.diagrams import terminals as T
from drawingharness.shared.diagrams.scene import Line, Place

DATA = {"switch": {"ports": {"top": (0, 0), "bottom": (0, 10)}, "height": 12},
        "load": {"ports": {"top": (0, 0)}, "height": 8},
        "breaker3": {"ports": {"top_1": (0, 0), "top_2": (5, 0), "bottom_1": (0, 10), "bottom_2": (5, 10)}, "height": 12}}


class TerminalsTest(unittest.TestCase):
    def setUp(self):
        self.spans = T.spans(DATA)

    def test_a_line_through_a_switch_is_cut_at_its_terminals(self):
        items = (Line(0, 0, 0, 40), Place("protection", "switch", 0, 20))
        self.assertEqual(T.lines_inside(items, self.spans), [(0, "switch")])
        cut = T.cut_at_terminals(items, self.spans)
        self.assertEqual([i for i in cut if isinstance(i, Line)], [Line(0, 0, 0, 20), Line(0, 30, 0, 40)])
        self.assertEqual(T.lines_inside(cut, self.spans), [])

    def test_every_pole_of_a_multi_pole_symbol_is_cut(self):
        items = (Line(0, 0, 0, 30), Line(5, 0, 5, 30), Place("protection", "breaker3", 0, 10))
        cut = T.cut_at_terminals(items, self.spans)
        self.assertEqual(len([i for i in cut if isinstance(i, Line)]), 4)
        self.assertEqual(T.lines_inside(cut, self.spans), [])

    def test_a_line_ending_at_a_terminal_is_left_alone(self):
        items = (Line(0, 0, 0, 20), Place("protection", "switch", 0, 20), Line(0, 30, 0, 40), Place("load", "load", 0, 40))
        self.assertEqual(T.cut_at_terminals(items, self.spans), items)

    def test_a_line_across_a_symbol_is_reported(self):
        items = (Line(-10, 25, 10, 25), Place("protection", "switch", 0, 20))
        self.assertEqual(T.lines_inside(items, self.spans), [(0, "switch")])


if __name__ == "__main__":
    unittest.main()
