"""H-04: ``Project`` is the only place that builds the paths of project.json, inputs, provenance, i18n and assets.

The scan below lists every line outside ``core/project.py`` that builds one of those paths. Each line that remains is written
down with the reason it is not a read of project data. A new line fails the test until someone decides what it is.
"""
import json
import re
import tempfile
import unittest
from pathlib import Path

import drawingharness
from drawingharness.core.project import Project

SOURCE = Path(drawingharness.__file__).resolve().parent
BUILDS_A_PROJECT_PATH = re.compile('/\\s*"inputs"|"inputs"\\s*/|glob\\(\\s*f?"inputs|"i18n"|/\\s*"provenance"|"provenance"\\s*/|/\\s*"assets"|\\bPROJECT_FILE\\b|"project\\.json"|\\bhome\\(')
IMPORT_OR_COMMENT = re.compile(r"^\s*(from|import)\s|^\s*#")

ALLOWED = {
    ('cli.py', 'INPUT_SCHEMAS = ROOT / "schemas" / "inputs"'):
        'the schemas shipped with the harness, not data of a project',
    ('core/input_check.py', 'SCHEMAS = Path(__file__).resolve().parents[3] / "schemas" / "inputs"'):
        'the schemas shipped with the harness, not data of a project',
    ('core/pipeline.py', 'self._write_assets(manifest, module, parameters, results, target / "assets")'):
        'assets of a build or of a delivery: written output, not assets read from the project',
    ('core/publishing.py', 'source = build_directory / "assets"'):
        'assets of a build or of a delivery: written output, not assets read from the project',
    ('core/scaffold.py', 'return [f"Describe the installation in `{PROJECT_FILE}`, section `installation`.", "", *choices,'):
        'creates a new project: it writes, it does not read',
    ('core/simulation.py', 'assets = build / manifest.id / "assets"'):
        'assets of a build or of a delivery: written output, not assets read from the project',
    ('core/simulation.py', 'for name in ("build", "inputs", "project.json", RECORD):'):
        'the folder of the simulation itself (snapshot of the inputs it used): written output',
    ('core/simulation.py', 'project.copy_inputs(internal / "inputs")'):
        'the folder of the simulation itself (snapshot of the inputs it used): written output',
    ('core/simulation.py', 'shutil.copytree(assets, destination / "assets", dirs_exist_ok=True)'):
        'assets of a build or of a delivery: written output, not assets read from the project',
    ('core/simulation.py', 'shutil.rmtree(internal / "inputs", ignore_errors=True)'):
        'the folder of the simulation itself (snapshot of the inputs it used): written output',
    ('core/simulation.py', 'write_json(internal / "project.json", project.read_document(project.directory))'):
        'the folder of the simulation itself (snapshot of the inputs it used): written output',
}


def lines_that_build_a_path():
    found = set()
    for file in sorted(SOURCE.rglob("*.py")):
        relative = file.relative_to(SOURCE).as_posix()
        if relative == "core/project.py":
            continue
        for line in file.read_text(encoding="utf-8").splitlines():
            if not IMPORT_OR_COMMENT.match(line) and BUILDS_A_PROJECT_PATH.search(line):
                found.add((relative, line.strip()))
    return found


class OnlyProjectBuildsThePaths(unittest.TestCase):
    def test_no_module_outside_project_builds_a_path_to_read_project_data(self):
        self.assertEqual([], sorted(lines_that_build_a_path() - set(ALLOWED)))

    def test_every_entry_of_the_list_is_still_needed(self):
        self.assertEqual([], sorted(set(ALLOWED) - lines_that_build_a_path()))


class ProjectPaths:
    def home(self):
        raise NotImplementedError

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.directory = Path(folder.name).resolve()
        home = self.home()
        (home / "inputs" / "i18n" / "en").mkdir(parents=True)
        self.document = {"id": "p", "discipline": "d", "modules": ["m"]}
        (home / "project.json").write_text(json.dumps(self.document), encoding="utf-8")
        (home / "inputs" / "m.json").write_text(json.dumps({"a": 1}), encoding="utf-8")
        (home / "inputs" / "i18n" / "en" / "m.json").write_text(json.dumps({"output_text": "x"}), encoding="utf-8")

    def test_the_project_file_is_found_and_read_without_validating_it(self):
        self.assertEqual(self.home() / "project.json", Project.document_file(self.directory))
        self.assertEqual(self.document, Project.read_document(self.directory))
        (self.home() / "project.json").write_text(json.dumps({"modules": "not even a list"}), encoding="utf-8")
        self.assertEqual({"modules": "not even a list"}, Project.read_document(self.directory))

    def test_the_input_file_of_a_module_is_the_same_for_the_class_and_for_a_loaded_project(self):
        project = Project.load(self.directory)
        expected = self.home() / "inputs" / "m.json"
        self.assertEqual(expected, Project.inputs_file(self.directory, "m"))
        self.assertEqual(expected, project.inputs_path("m"))

    def test_the_translation_files_are_the_ones_under_inputs_i18n(self):
        self.assertEqual([self.home() / "inputs" / "i18n" / "en" / "m.json"], list(Project.translation_files(self.directory)))

    def test_inputs_are_copied_once_and_never_over_an_existing_folder(self):
        project, destination = Project.load(self.directory), self.directory / "copy"
        project.copy_inputs(destination)
        self.assertEqual({"a": 1}, json.loads((destination / "m.json").read_text(encoding="utf-8")))
        self.assertTrue((destination / "i18n" / "en" / "m.json").is_file())
        with self.assertRaises(FileExistsError):
            project.copy_inputs(destination)

class ViewLayoutTest(ProjectPaths, unittest.TestCase):
    """The project file and the inputs in view."""

    def home(self):
        return self.directory


if __name__ == "__main__":
    unittest.main()
