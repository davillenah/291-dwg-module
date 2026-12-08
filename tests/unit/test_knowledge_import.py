import tempfile
import unittest
from pathlib import Path

from drawingharness.core.storage import write_json
from drawingharness.knowledge.repository import KnowledgeBase


class ImportTest(unittest.TestCase):
    def test_stored_questions_and_unsourced_findings_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "k.json"
            write_json(path, dict(description="d", entries=[]))
            record = dict(topic="t", question="What is it?", finding="f", status="secondary", sources=["u"])
            added, rejected = KnowledgeBase(path).add_many("2026-01-01", [
                record, dict(record, question="what is  it"), dict(record, question="Other?", sources=[]),
                dict(record, question="Third?", status="not_found", sources=[]), {"question": "Broken?"}])
            self.assertEqual([e.question for e in added], ["What is it?", "Third?"])
            self.assertEqual(len(rejected), 3)
            self.assertEqual(len(KnowledgeBase(path).entries), 2)
            second = Path(directory) / "other.json"
            write_json(second, dict(description="d", entries=[]))
            added, rejected = KnowledgeBase(second).add_many("2026-01-01", [record], [KnowledgeBase(path)])
            self.assertEqual((added, len(rejected)), ([], 1))


if __name__ == "__main__":
    unittest.main()
