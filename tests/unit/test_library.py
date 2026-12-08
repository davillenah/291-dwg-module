import tempfile
import unittest
from pathlib import Path

from drawingharness.core.errors import KnowledgeError
from drawingharness.knowledge.library import CHANGED, NEW, STUDIED, Library
from drawingharness.knowledge.repository import KnowledgeBase
from tests.support import ROOT
from tests.unit.test_governance import load_privacy_tool


class LibraryTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.library = Library(Path(directory.name) / "library")
        self.library.prepare()
        self.document = self.library.root / "standards" / "code.txt"
        self.document.write_text("first", encoding="utf-8")

    def status(self):
        return [(d.path, d.status) for d in self.library.documents()]

    def test_a_document_is_studied_once_and_again_only_if_it_changes(self):
        self.assertEqual(self.status(), [("standards/code.txt", NEW)])
        self.library.mark_studied("standards/code.txt", "expert")
        self.assertEqual(self.status(), [("standards/code.txt", STUDIED)])
        self.document.write_text("second", encoding="utf-8")
        self.assertEqual(self.status(), [("standards/code.txt", CHANGED)])
        with self.assertRaises(KnowledgeError):
            self.library.mark_studied("standards/absent.txt", "expert")

    def test_a_document_is_split_in_blocks_of_pages(self):
        blocks = self.library.split("standards/code.txt", 10, extract=lambda path: [f"t{n}" for n in range(23)])
        self.assertEqual([p.name for p in blocks],
                         ["pages-0001-0010.txt", "pages-0011-0020.txt", "pages-0021-0023.txt"])
        self.assertIn("[page 23]", blocks[-1].read_text(encoding="utf-8"))

    def test_private_memory_is_created_on_the_first_record(self):
        path = self.library.root / "memory" / "expert.json"
        KnowledgeBase(path).add_many("2026-01-01", [dict(topic="t", question="q?", finding="f", status="verified",
                                                         sources=["standards/code.txt p. 1"])])
        self.assertEqual(self.library.memory_files(), [path])

    def test_nothing_in_the_library_can_be_published(self):
        self.assertIn("/library/", (ROOT / ".gitignore").read_text(encoding="utf-8").split())
        self.assertTrue(load_privacy_tool().forbidden_path("library/memory/expert.json"))


if __name__ == "__main__":
    unittest.main()
