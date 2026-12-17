"""The read-only ``show`` command that the coordinator uses to ask about a project."""
import json
import tempfile
import unittest
from pathlib import Path

from drawingharness.core import show
from drawingharness.core.errors import ProjectError


class ShowTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.project = Path(self.tmp.name)

    def write_project(self):
        (self.project / "project.json").write_text(json.dumps({"id": "p", "discipline": "drawing", "modules": []}), encoding="utf-8")

    def test_the_project_is_named_and_a_folder_without_it_is_refused(self):
        with self.assertRaises(ProjectError):
            show.read("project", self.project)
        self.write_project()
        self.assertEqual({"id": "p", "discipline": "drawing"}, show.read("project", self.project))

    def test_nothing_recorded_answers_none(self):
        self.write_project()
        for subject in ("questions", "requests"):
            with self.subTest(subject=subject):
                self.assertIsNone(show.read(subject, self.project))
        self.assertEqual({}, show.read("answers", self.project))  # no answers saved: an empty object, as in every harness
