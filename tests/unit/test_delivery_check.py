"""CHG-070: the drawing part of the delivery check: texts that overlap, fills of colour 7, in every DXF of a job."""
import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from drawingharness import cli
from drawingharness.shared.dxf.overlaps import overlapping_texts


def entities(*items):
    body = "".join("".join(f"{c}\n{v}\n" for c, v in item) for item in items)
    return f"0\nSECTION\n2\nENTITIES\n{body}0\nENDSEC\n0\nEOF\n"


def text(x, y, content, height=2.5, **extra):
    return [("0", "TEXT"), ("8", "0"), ("10", x), ("20", y), ("40", height), ("1", content)] + list(extra.items())


def mtext(x, y, content, attach=1, height=2.5):
    return [("0", "MTEXT"), ("8", "0"), ("10", x), ("20", y), ("40", height), ("41", 0), ("71", attach), ("1", content)]


class OverlapTest(unittest.TestCase):
    def test_two_texts_on_the_same_spot_overlap(self):
        found = overlapping_texts(entities(text(0, 0, "BOARD 1"), text(3, 0.5, "BOARD 2")))
        self.assertEqual([(o.first, o.second) for o in found], [("BOARD 1", "BOARD 2")])

    def test_texts_apart_or_in_other_layouts_do_not(self):
        self.assertEqual(overlapping_texts(entities(text(0, 0, "BOARD 1"), text(0, 4, "BOARD 2"))), [])
        on_sheet = text(3, 0.5, "BOARD 2") + [("67", 1), ("410", "A1")]
        self.assertEqual(overlapping_texts(entities(text(0, 0, "BOARD 1"), on_sheet)), [])

    def test_the_attachment_of_an_mtext_places_its_box(self):
        # top left at (0, 0) hangs below; bottom left at (0, 0) stands above: they do not meet
        self.assertEqual(overlapping_texts(entities(mtext(0, 0, "CABLE A", 1), mtext(0, 0.2, "CABLE B", 7))), [])
        self.assertEqual(len(overlapping_texts(entities(mtext(0, 0, "CABLE A", 1), mtext(0, -1, "CABLE B", 1)))), 1)

    def test_the_command_checks_every_drawing_of_the_job(self):
        with tempfile.TemporaryDirectory() as temp:
            job = Path(temp)
            (job / "plans").mkdir()
            (job / "plans" / "ok.dxf").write_text(entities(text(0, 0, "A")), encoding="cp1252")
            (job / "plans" / "bad.dxf").write_text(entities(text(0, 0, "BOARD 1"), text(3, 0.5, "BOARD 2")), encoding="cp1252")
            out, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                code = cli.main(["delivery-check", temp, "--job", temp])
        self.assertEqual(code, 1)
        self.assertIn("bad.dxf: texts overlap", out.getvalue())
        self.assertIn("2 drawing(s), 1 to fix", err.getvalue())


if __name__ == "__main__":
    unittest.main()
