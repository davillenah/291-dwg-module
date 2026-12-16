"""Publishing the drawing sheets in the job folder that the coordinator gives."""
import tempfile
import unittest
from pathlib import Path

from drawingharness.core import job


class JobTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = Path(self.tmp.name)
        self.build, self.job = root / "build", root / "job"
        for module, name in (("pv-structure", "C-PL-01.dxf"), ("pv-single-line", "FV-DU-01.dxf")):
            (self.build / module / "assets").mkdir(parents=True)
            (self.build / module / "assets" / name).write_text("0\nEOF\n", encoding="utf-8")
        (self.build / "pv-structure" / "assets" / "preview.png").write_bytes(b"png")
        self.job.mkdir()

    def test_every_sheet_goes_to_the_drawings_folder_of_the_language(self):
        written, warnings = job.publish(self.build, self.job, "es", plot=lambda path: [], save_dwg=lambda path: path.with_suffix(".dwg"))
        self.assertEqual(["C-PL-01.dxf", "FV-DU-01.dxf", "C-PL-01.dwg", "FV-DU-01.dwg"], [p.name for p in written])
        self.assertTrue((self.job / "02_Editables" / "02_Planos" / "C-PL-01.dxf").is_file())
        self.assertEqual([], warnings)
        job.publish(self.build, self.job, "en", plot=lambda path: [], save_dwg=lambda path: path.with_suffix(".dwg"))
        self.assertTrue((self.job / "02_Editables" / "02_Drawings" / "FV-DU-01.dxf").is_file())

    def test_a_sheet_that_cannot_be_plotted_keeps_its_dxf_and_is_reported(self):
        def broken(path):
            raise ValueError("unreadable")
        written, warnings = job.publish(self.build, self.job, "es", plot=broken, save_dwg=lambda path: path.with_suffix(".dwg"))
        self.assertEqual(4, len(written))
        self.assertEqual(2, len(warnings))

    def test_a_missing_job_folder_is_refused(self):
        with self.assertRaises(FileNotFoundError):
            job.publish(self.build, self.job / "nowhere", "es", plot=lambda path: [], save_dwg=lambda path: path.with_suffix(".dwg"))

    def test_the_project_may_name_each_sheet(self):
        written, _ = job.publish(self.build, self.job, "es", plot=lambda path: [], save_dwg=lambda path: path.with_suffix(".dwg"),
                                 names={"C-PL-01": "C-PL-01_Planta_General"})
        self.assertIn("C-PL-01_Planta_General.dxf", [p.name for p in written])
        self.assertIn("FV-DU-01.dxf", [p.name for p in written])
