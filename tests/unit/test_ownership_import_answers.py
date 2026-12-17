"""Ownership, step 1: whoever delivers an envelope or answers asks the harness to record them (it writes its own files)."""
import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from drawingharness.cli import main
from drawingharness.core.errors import ProjectError
from drawingharness.core.project import PROJECT_FILE, add_import


class ImportTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = Path(self.tmp.name)
        self.project = root / "es" / "discipline"
        self.project.mkdir(parents=True)
        (self.project / PROJECT_FILE).write_text(json.dumps({"id": "p", "keep": [1]}, indent=1), encoding="utf-8")
        self.envelope = root / "es" / "exchange" / "a-to-b" / "p.json"
        self.envelope.parent.mkdir(parents=True)
        self.envelope.write_text("{}", encoding="utf-8")

    def listed(self):
        return json.loads((self.project / PROJECT_FILE).read_text(encoding="utf-8"))

    def test_the_envelope_is_listed_once_and_the_rest_of_the_file_is_kept(self):
        self.assertTrue(add_import(self.project, self.envelope))
        self.assertFalse(add_import(self.project, self.envelope))
        self.assertEqual({"id": "p", "keep": [1], "imports": ["../exchange/a-to-b/p.json"]}, self.listed())

    def test_a_folder_without_a_project_file_is_refused(self):
        with self.assertRaises(ProjectError):
            add_import(self.project.parent, self.envelope)

    def test_the_command_line_does_the_same(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            main(["import", str(self.project), str(self.envelope)])
            main(["import", str(self.project), str(self.envelope)])
        self.assertEqual(["imported", "already imported"], out.getvalue().split("\n")[:2])
        self.assertEqual(["../exchange/a-to-b/p.json"], self.listed()["imports"])


class ApplyGivenAnswersTest(unittest.TestCase):
    def setUp(self):
        from drawingharness.core import questionnaire
        self.q = questionnaire
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.project = Path(self.tmp.name)
        self.home = self.project
        (self.home / "inputs").mkdir(parents=True)
        (self.home / "inputs" / "ac-design.json").write_text(json.dumps({"feeder": {"length_m": None}}), encoding="utf-8")
        self.q.add(self.project, [{"id": "feeder-length", "label": {"es": "Largo", "en": "Length"}, "type": "number",
                                   "expert": "ongrid", "path": "ac-design.feeder.length_m", "unit": "m", "min": 1, "max": 500}])

    def test_given_answers_are_saved_as_the_projects_own_and_applied(self):
        self.assertEqual(["feeder-length"], self.q.apply(self.project, {"feeder-length": 25}))
        saved = json.loads((self.home / self.q.FOLDER / self.q.ANSWERS).read_text(encoding="utf-8"))
        data = json.loads((self.home / "inputs" / "ac-design.json").read_text(encoding="utf-8"))
        self.assertEqual({"feeder-length": 25}, saved)
        self.assertEqual(25, data["feeder"]["length_m"])

    def test_wrong_given_answers_change_no_input(self):
        with self.assertRaises(Exception):
            self.q.apply(self.project, {"feeder-length": 9999})
        data = json.loads((self.home / "inputs" / "ac-design.json").read_text(encoding="utf-8"))
        self.assertIsNone(data["feeder"]["length_m"])

    def test_answers_that_are_not_an_object_are_refused(self):
        with self.assertRaises(self.q.QuestionnaireError):
            self.q.apply(self.project, ["feeder-length"])
