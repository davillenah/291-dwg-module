"""Data extracted from published standards: English JSON tables that keep the file and page they come from.

The standard itself stays in the private library; only the extracted data is part of the knowledge base.
"""
from pathlib import Path

from drawingharness.core.errors import KnowledgeError
from drawingharness.core.storage import read_json

DEFAULT_ROOT = Path(__file__).resolve().parents[3] / "knowledge" / "standards"


class Standards:
    def __init__(self, root):
        self.root = Path(root)

    def names(self):
        return sorted(p.parent.name for p in self.root.glob("*/standard.json"))

    def info(self, name):
        path = self.root / name / "standard.json"
        if not path.is_file():
            raise KnowledgeError(f"unknown standard: {name}")
        return read_json(path)

    def tables(self, name):
        self.info(name)
        return [read_json(p) for p in sorted((self.root / name / "tables").glob("*.json"))]

    def table(self, name, ident):
        found = next((t for t in self.tables(name) if t["id"] == ident), None)
        if found is None:
            raise KnowledgeError(f"{name}: no table {ident}")
        return found

    def search(self, words):
        """``(standard, table)`` pairs whose title or keywords contain every word."""
        wanted = [w.lower() for w in words]
        found = []
        for name in self.names():
            for table in self.tables(name):
                text = " ".join([table["id"], table["title"], *table["keywords"]]).lower()
                if all(w in text for w in wanted):
                    found.append((name, table))
        return found


def default_standards():
    """The standards data shipped with the harness."""
    return Standards(DEFAULT_ROOT)
