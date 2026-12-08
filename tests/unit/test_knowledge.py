import tempfile
import unittest
from pathlib import Path

from drawingharness.core.errors import KnowledgeError
from drawingharness.core.storage import write_json
from drawingharness.knowledge.repository import KnowledgeBase


class KnowledgeBaseTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "kb.json"
        write_json(self.path, {"description": "d", "entries": []})
        self.base = KnowledgeBase(self.path)

    def add(self, question="What is X?", status="secondary", sources=("https://example.org",)):
        return self.base.add("2026-12-04", "topic", question, "answer", status, sources)

    def test_saved_entries_survive_reload(self):
        self.add()
        self.assertEqual(KnowledgeBase(self.path).entries[0].id, "R-001")

    def test_answered_question_needs_no_research(self):
        self.add()
        self.assertFalse(self.base.needs_research("what is x"))

    def test_failed_search_still_needs_research_and_can_be_completed(self):
        self.add(status="not_found", sources=())
        self.assertTrue(self.base.needs_research("What is X?"))
        self.assertEqual(self.add().id, "R-001")
        self.assertEqual(len(self.base.entries), 1)

    def test_duplicates_are_rejected(self):
        self.add()
        with self.assertRaisesRegex(KnowledgeError, "already answered"):
            self.add()

    def test_finding_requires_a_source(self):
        with self.assertRaisesRegex(KnowledgeError, "source"):
            self.add(sources=())

    def test_search_requires_every_word(self):
        self.add()
        self.assertEqual(len(self.base.search("topic answer")), 1)
        self.assertEqual(self.base.search("topic absent"), [])


if __name__ == "__main__":
    unittest.main()
