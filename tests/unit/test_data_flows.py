"""The design loop and the creation of a project, run on real projects in each layout this harness supports.

Before this file the suite of this repository did not execute ``DesignLedger.pending/apply`` or ``scaffold.create/from_project``
(measured with line coverage), so the writes that go through ``Project`` had no permanent test of their own.
"""
import tempfile
import unittest
from pathlib import Path

from drawingharness.core import scaffold
from drawingharness.core.errors import FeedbackError, ProjectError
from drawingharness.core.feedback import DesignLedger, Proposal, assign, current_value
from drawingharness.core.project import Project
from drawingharness.core.storage import read_json


class Flows:
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.directory = Path(folder.name).resolve()
        self.lay_out()
        Project.write_document(self.directory, {"id": "p", "discipline": "d", "modules": ["m", "n"]})
        Project.write_inputs(self.directory, "m", {"a": {"b": 1, "c": [1, 2]}})
        Project.write_inputs(self.directory, "n", {"a": {"b": 10}})
        self.ledger = DesignLedger(Project.load(self.directory))

    def test_values_are_read_and_assigned_by_dotted_path(self):
        data = {"a": {"b": 1}}
        self.assertEqual(1, current_value(data, "a.b"))
        assign(data, "a.b", 2)
        self.assertEqual(2, data["a"]["b"])
        with self.assertRaisesRegex(FeedbackError, "unknown parameter"):
            current_value(data, "a.x")

    def test_a_proposal_that_changes_nothing_is_not_pending(self):
        self.assertEqual([], self.ledger.pending([("r", Proposal("m", "a.b", 1, "same"))]))

    def test_conflicting_requests_are_rejected(self):
        with self.assertRaisesRegex(FeedbackError, "ask different values"):
            self.ledger.pending([("r1", Proposal("m", "a.b", 2, "x")), ("r2", Proposal("m", "a.b", 3, "y"))])

    def test_a_change_is_written_to_the_inputs_and_recorded_with_the_previous_value(self):
        changes = self.ledger.pending([("r", Proposal("m", "a.b", 5, "need more"))])
        self.ledger.apply(changes, "2026-12-08")
        self.assertEqual({"a": {"b": 5, "c": [1, 2]}}, read_json(Project.inputs_file(self.directory, "m")))
        history = read_json(self.directory / "decisions.json")
        self.assertEqual([(1, 5, "r", "2026-12-08")], [(e["previous"], e["value"], e["requested_by"], e["date"]) for e in history])

    def test_a_change_goes_to_the_module_that_asks_for_it_and_to_no_other(self):
        self.ledger.apply(self.ledger.pending([("r", Proposal("n", "a.b", 11, "x"))]), "d")
        self.assertEqual({"a": {"b": 11}}, read_json(Project.inputs_file(self.directory, "n")))
        self.assertEqual({"a": {"b": 1, "c": [1, 2]}}, read_json(Project.inputs_file(self.directory, "m")))

    def test_each_change_adds_one_entry_in_order(self):
        for value in (5, 7):
            self.ledger.apply(self.ledger.pending([("r", Proposal("m", "a.b", value, "x"))]), "d")
        self.assertEqual([(1, 5), (5, 7)], [(e["previous"], e["value"]) for e in read_json(self.directory / "decisions.json")])

    def test_the_same_change_asked_twice_does_not_converge(self):
        change = [("r", Proposal("m", "a.b", 5, "x"))]
        self.ledger.apply(change, "d")
        with self.assertRaisesRegex(FeedbackError, "does not converge"):
            self.ledger.apply(change, "d")


class Creation(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()

    def test_create_writes_the_project_and_lists_what_is_missing(self):
        target = self.root / "new"
        count = scaffold.create(target, "p", ["m"], {"m": {"a": {"b": None, "c": 3}, "output_text": {"t": ""}}},
                                translations={("en", "m"): {"output_text": {"t": "x"}}})
        project = Project.load(target)
        self.assertEqual(("m",), project.modules)
        self.assertEqual({"a": {"b": None, "c": 3}, "output_text": {"t": ""}}, read_json(Project.inputs_file(target, "m")))
        self.assertEqual({"output_text": {"t": "x"}}, read_json(Project.translation_file(target, "en", "m")))
        pending = Project.pending_file(target).read_text(encoding="utf-8")
        self.assertIn("- [ ] `m.a.b`", pending)
        self.assertIn("- [ ] `m.output_text.t`", pending)
        self.assertEqual(2, count)

    def test_a_directory_that_is_not_empty_is_refused(self):
        (self.root / "x.txt").write_text("x", encoding="utf-8")
        with self.assertRaises(ProjectError):
            scaffold.create(self.root, "p", ["m"], {"m": {}})

    def test_a_blank_copy_keeps_the_modules_and_the_wording_but_not_the_values(self):
        source = self.root / "source"
        scaffold.create(source, "s", ["m"], {"m": {"a": {"b": 7}, "output_text": {"t": "hello"}}},
                        translations={("en", "m"): {"output_text": {"t": "hi"}}})
        copy = self.root / "copy"
        scaffold.from_project(copy, source)
        self.assertEqual(("m",), Project.load(copy).modules)
        self.assertEqual({"a": {"b": None}, "output_text": {"t": "hello"}}, read_json(Project.inputs_file(copy, "m")))
        self.assertEqual({"output_text": {"t": "hi"}}, read_json(Project.translation_file(copy, "en", "m")))


class ViewFlows(Flows, unittest.TestCase):
    def lay_out(self):
        pass


if __name__ == "__main__":
    unittest.main()
