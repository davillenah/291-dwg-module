"""Golden tests: the outputs of the reference project must not change unnoticed.

They run offline from the recorded cache. Update them only on purpose, with
``python -m tests.golden.update``, and review the diff.
"""
import json
import math
import tempfile
import unittest

from drawingharness.core.pipeline import Pipeline
from drawingharness.core.project import Project
from drawingharness.core.registry import Registry
from drawingharness.core.services import OfflineTransport
from tests.support import GOLDEN, GOLDEN_EN, MODULES, copy_project

def text(path):
    return path.read_bytes().decode("utf-8").replace("\r\n", "\n")


def data(path):
    return json.loads(path.read_text(encoding="utf-8"))


class GoldenTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        directory = tempfile.TemporaryDirectory()
        cls.addClassCleanup(directory.cleanup)
        project = Project.load(copy_project(directory.name))
        for language in ("es", "en"):
            Pipeline(project, Registry.discover(), draw_figures=False, transport=OfflineTransport(),
                     report_language=language).run()
        cls.build = project.build_path

    def assert_close(self, expected, actual, path="$"):
        if isinstance(expected, dict):
            self.assertEqual(sorted(expected), sorted(actual), path)
            for key in expected:
                self.assert_close(expected[key], actual[key], f"{path}.{key}")
        elif isinstance(expected, list):
            self.assertEqual(len(expected), len(actual), path)
            for index, (a, b) in enumerate(zip(expected, actual)):
                self.assert_close(a, b, f"{path}[{index}]")
        elif isinstance(expected, float):
            self.assertTrue(math.isclose(expected, actual, rel_tol=1e-9, abs_tol=1e-9), f"{path}: {actual}")
        else:
            self.assertEqual(expected, actual, path)

    def test_reports(self):
        for module in MODULES:
            with self.subTest(module=module):
                self.assertMultiLineEqual(text(GOLDEN / module / "report.md"), text(self.build / module / "report.md"))

    def test_english_reports(self):
        for module in MODULES:
            with self.subTest(module=module):
                self.assertMultiLineEqual(text(GOLDEN_EN / module / "report.md"),
                                          text(self.build / "en" / module / "report.md"))

    def test_translation_never_changes_a_calculated_value(self):
        for module in MODULES:
            with self.subTest(module=module):
                values = [{o["name"]: o["value"] for o in data(base / module / "outputs.json")["outputs"]
                           if isinstance(o["value"], (int, float))} for base in (self.build, self.build / "en")]
                self.assertEqual(values[0], values[1])

    def test_calculation_records(self):
        for module in MODULES:
            with self.subTest(module=module):
                self.assert_close(data(GOLDEN / module / "results.json"), data(self.build / module / "results.json"))

    def test_published_contracts(self):
        for module in MODULES:
            with self.subTest(module=module):
                expected, actual = (data(base / module / "outputs.json") for base in (GOLDEN, self.build))
                expected.pop("revision"), actual.pop("revision")
                self.assert_close(expected, actual)


if __name__ == "__main__":
    unittest.main()
