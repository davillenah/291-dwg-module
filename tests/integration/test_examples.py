"""Invented example projects: what the harness can do for each is stated here (rule 19)."""
import shutil
import tempfile
import unittest
from pathlib import Path

from drawingharness.core.pipeline import Pipeline
from drawingharness.core.project import Project
from drawingharness.core.registry import Registry
from tests.support import EXAMPLES, MODULES

NUMERIC = ("drawing.sheet_format", "drawing.scale_denominator", "drawing.units", "drawing.disciplines", "drawing.free_zone")  # wording differs by language, numbers do not
EXPECTED = {"office-building": set(MODULES), "pv-plant": {"design-basis", "pv-single-line", "pv-ac-single-line", "pv-earthing", "pv-string-plan", "pv-structure"}}  # example: modules calculated


def copy_example(name, directory):
    target = Path(directory) / name
    shutil.copytree(EXAMPLES / name, target, ignore=shutil.ignore_patterns(".drawingharness", "simulations"))
    return target


def run(name, language, directory):
    pipeline = Pipeline(Project.load(copy_example(name, directory)), Registry.discover(), draw_figures=False, report_language=language)
    return pipeline, pipeline.run()


class ExampleTest(unittest.TestCase):
    def test_every_example_is_listed(self):
        self.assertEqual({p.name for p in EXAMPLES.iterdir() if p.is_dir()}, set(EXPECTED))

    def test_every_example_runs_the_whole_pipeline_in_both_languages(self):
        for name, modules in EXPECTED.items():
            for language in ("es", "en"):
                with self.subTest(example=name, language=language), tempfile.TemporaryDirectory() as temp:
                    _, reports = run(name, language, temp)
                    self.assertEqual({r.module_id for r in reports}, modules)

    def test_no_report_shows_an_unfilled_marker_or_a_raw_structure(self):
        for name in EXPECTED:
            for language in ("es", "en"):
                with self.subTest(example=name, language=language), tempfile.TemporaryDirectory() as temp:
                    pipeline, reports = run(name, language, temp)
                    for r in reports:
                        text = (pipeline.build / r.module_id / "report.md").read_text(encoding="utf-8")
                        self.assertNotIn("@@", text)
                        self.assertNotIn("{'", text)

    def test_an_example_with_invented_data_is_marked_in_its_report(self):
        with tempfile.TemporaryDirectory() as temp:
            pipeline, _ = run("office-building", "en", temp)
            self.assertIn("invented", (pipeline.build / "design-basis" / "report.md").read_text(encoding="utf-8").lower())

    def test_both_languages_publish_the_same_numbers(self):
        with tempfile.TemporaryDirectory() as temp:
            _, es = run("office-building", "es", temp + "/es")
            _, en = run("office-building", "en", temp + "/en")
            values = lambda reports: {o.name: o.value for r in reports for o in r.envelope.outputs if o.name in NUMERIC}  # noqa: E731
            self.assertEqual(values(es), values(en))

    def test_free_zone_of_an_a1_sheet_with_modifications_at_1_to_50(self):
        with tempfile.TemporaryDirectory() as temp:
            _, reports = run("office-building", "es", temp)
            zone = {o.name: o.value for o in reports[0].envelope.outputs}["drawing.free_zone"]
            # A1 841 x 594: margins 25 left, 10 others, strip 5 -> zone 796 x 564; band 51 + 21.5
            self.assertEqual((zone["width_mm"], zone["height_mm"]), (796, 491.5))
            self.assertEqual((zone["real_width_m"], zone["real_height_m"]), (39.8, 24.575))


if __name__ == "__main__":
    unittest.main()
