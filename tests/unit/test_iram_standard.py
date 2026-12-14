"""IRAM sheet data in knowledge/standards: complete, sourced and never approved by code."""
import unittest

from drawingharness.knowledge.standards import Standards
from tests.support import ROOT


class IramSheetStandardTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.standards = Standards(ROOT / "knowledge" / "standards")

    def test_standard_is_listed_and_pending_review(self):
        self.assertIn("iram-sheet", self.standards.names())
        self.assertEqual(self.standards.info("iram-sheet")["status"], "pending review")

    def test_every_table_is_pending_review_with_its_source(self):
        tables = self.standards.tables("iram-sheet")
        self.assertEqual(len(tables), 15)
        for table in tables:
            with self.subTest(table=table["id"]):
                self.assertEqual(table["status"], "pending review")
                self.assertIn("standard", table["source"])

    def test_sheet_formats_are_searchable_and_keep_their_values(self):
        found = [t["id"] for _, t in self.standards.search(["sheet", "formats"])]
        self.assertEqual(found, ["sheet-formats"])
        a4 = self.standards.table("iram-sheet", "sheet-formats")["value"]["A4"]
        self.assertEqual((a4["width_mm"], a4["height_mm"], a4["columns"]), (210, 297, 0))


if __name__ == "__main__":
    unittest.main()
