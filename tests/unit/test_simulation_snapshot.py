"""A simulation keeps a copy of the inputs and of the project file it used, in its own folder and never in the project.

Runs the whole command on a project with no modules, in each layout this harness supports. Before this file the suite did not
execute this part of ``simulate`` (measured with line coverage); it is what ``Project.copy_inputs`` and ``read_document`` serve.
"""
import contextlib
import io
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from drawingharness.cli import main
from drawingharness.core.hidden import INTERNAL
from drawingharness.core import simulation
from drawingharness.core.project import Project
from drawingharness.core.storage import read_json


class Snapshot:
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        self.directory = self.root / "project"
        self.directory.mkdir()
        self.lay_out()
        Project.write_document(self.directory, {"id": "p", "discipline": "drawing", "modules": [], "publish": {}})
        Project.write_inputs(self.directory, "x", {"a": 1})
        Project.write_translation(self.directory, "en", "x", {"output_text": {"t": "hi"}})

    def simulate(self):
        out = io.StringIO()
        with mock.patch.dict(os.environ, {simulation.SIMULATIONS_VARIABLE: str(self.root / "sims")}), contextlib.redirect_stdout(out):
            code = main(["simulate", str(self.directory), "--offline", "--no-figures"])
        return code, out.getvalue()

    def test_the_folder_of_the_simulation_holds_the_inputs_and_the_project_file_that_were_used(self):
        code, _ = self.simulate()
        self.assertEqual(0, code)
        kept = self.root / "sims" / "sim-001" / INTERNAL
        self.assertEqual({"a": 1}, read_json(kept / "inputs" / "x.json"))
        self.assertEqual({"output_text": {"t": "hi"}}, read_json(kept / "inputs" / "i18n" / "en" / "x.json"))
        self.assertEqual(Project.read_document(self.directory), read_json(kept / "project.json"))

    def test_the_project_itself_receives_no_simulation_folder(self):
        self.simulate()
        self.assertFalse(any(p.name.startswith("sim-") for p in self.directory.rglob("*")))

    def test_a_second_simulation_is_numbered_after_the_first(self):
        self.simulate()
        self.simulate()
        self.assertEqual(["sim-001", "sim-002"], sorted(p.name for p in (self.root / "sims").glob("sim-*")))


class ViewSnapshot(Snapshot, unittest.TestCase):
    def lay_out(self):
        pass


if __name__ == "__main__":
    unittest.main()
