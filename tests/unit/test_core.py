import tempfile
import unittest
from pathlib import Path

from drawingharness.core import formatting, storage, templating
from drawingharness.core.errors import HarnessError, ParameterError, TemplateError
from drawingharness.core.parameters import ParameterReader


class FormattingTest(unittest.TestCase):
    def test_number_uses_decimal_comma(self):
        self.assertEqual(formatting.number(3.14159), "3,14")

    def test_missing_number_is_a_dash(self):
        self.assertEqual(formatting.number(None), formatting.MISSING)

    def test_a_row_pitch_prints_the_same_whatever_the_float_noise(self):
        self.assertEqual({formatting.row_pitch(v) for v in (3.265, 3.2649999999999997, 3.2650000000000006)}, {"3,27"})
        self.assertEqual(formatting.row_pitch(None), formatting.MISSING)

    def test_compact_drops_trailing_zeros(self):
        self.assertEqual(formatting.compact(134.0), "134")
        self.assertEqual(formatting.compact(1.5), "1,5")

    def test_table_row(self):
        self.assertEqual(formatting.table_row("a", 1), "| a | 1 |")


class TemplatingTest(unittest.TestCase):
    def test_replaces_markers_and_keeps_crlf(self):
        self.assertEqual(templating.render("a @@X@@\r\nb\r\n", {"X": "1"}), "a 1\r\nb\r\n")

    def test_missing_markers_are_all_reported(self):
        with self.assertRaisesRegex(TemplateError, "A, B"):
            templating.render("@@B@@ @@A@@", {})

    def test_unused_values_are_allowed(self):
        self.assertEqual(templating.render("text", {"X": "1"}), "text")

    def test_value_containing_backslash_is_literal(self):
        self.assertEqual(templating.render("@@X@@", {"X": r"\1 \alpha"}), r"\1 \alpha")


class ParameterReaderTest(unittest.TestCase):
    def setUp(self):
        self.reader = ParameterReader({"n": 5, "s": "x", "list": [1, 2], "inner": {"flag": True}}, "root")

    def test_reports_full_path(self):
        with self.assertRaisesRegex(ParameterError, "root.inner.absent"):
            self.reader.section("inner").number("absent")

    def test_range_is_enforced(self):
        for bounds in ({"minimum": 6}, {"maximum": 4}):
            with self.assertRaises(ParameterError):
                self.reader.number("n", **bounds)

    def test_boolean_is_not_a_number(self):
        with self.assertRaises(ParameterError):
            self.reader.section("inner").number("flag")

    def test_series_length(self):
        self.assertEqual(self.reader.series("list", 2), (1, 2))
        with self.assertRaises(ParameterError):
            self.reader.series("list", 12)


class StorageTest(unittest.TestCase):
    def test_round_trip_leaves_no_temporary_files(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "sub" / "data.json"
            storage.write_json(path, {"k": "ñ"})
            self.assertEqual(storage.read_json(path), {"k": "ñ"})
            self.assertEqual([p.name for p in path.parent.iterdir()], ["data.json"])

    def test_errors_are_explained(self):
        with self.assertRaisesRegex(HarnessError, "not found"):
            storage.read_json("does-not-exist.json")


if __name__ == "__main__":
    unittest.main()
