"""Repository over the research JSON file (one writer, atomic writes)."""
import re
from dataclasses import asdict, dataclass
from pathlib import Path

from drawingharness.core.errors import KnowledgeError
from drawingharness.core.storage import read_json, write_json

STATUSES = ("verified", "secondary", "not_found")


def _normalize(text):
    return " ".join(re.findall(r"\w+", text.lower()))


@dataclass(frozen=True)
class Entry:
    id: str
    date: str
    topic: str
    question: str
    finding: str
    status: str
    sources: tuple = ()

    def __post_init__(self):
        if not all((self.id, self.topic, self.question, self.finding)):
            raise KnowledgeError("id, topic, question and finding are required")
        if not re.match(r"^\d{4}-\d{2}-\d{2}$", self.date):
            raise KnowledgeError(f"{self.id}: date must be YYYY-MM-DD")
        if self.status not in STATUSES:
            raise KnowledgeError(f"{self.id}: status must be one of {STATUSES}")
        if self.status != "not_found" and not self.sources:
            raise KnowledgeError(f"{self.id}: a finding needs at least one source")


class KnowledgeBase:
    def __init__(self, path):
        self.path = Path(path)
        data = read_json(path) if self.path.is_file() else {"entries": []}  # created on the first record
        self.description = data.get("description", "")
        self.entries = [Entry(**dict(e, sources=tuple(e.get("sources", ())))) for e in data["entries"]]

    def search(self, query):
        """Entries containing every word of the query."""
        words = _normalize(query).split()
        return [e for e in self.entries
                if all(w in _normalize(f"{e.topic} {e.question} {e.finding}") for w in words)]

    def find_question(self, question):
        wanted = _normalize(question)
        return next((e for e in self.entries if _normalize(e.question) == wanted), None)

    def needs_research(self, question):
        """True unless the question already has a verified or secondary answer."""
        entry = self.find_question(question)
        return entry is None or entry.status == "not_found"

    def add_many(self, date, records, others=()):
        """Add research results. Returns the added entries and the (question, reason) of every rejected one."""
        added, rejected = [], []
        for record in records:
            try:
                for other in others:
                    if not other.needs_research(record["question"]):
                        raise KnowledgeError(f"question already answered in {other.path}")
                added.append(self.add(date, record["topic"], record["question"], record["finding"],
                                      record["status"], record.get("sources", ())))
            except (KnowledgeError, KeyError, TypeError) as error:
                question = record.get("question", "?") if isinstance(record, dict) else "?"
                rejected.append((question, str(error)))
        return added, rejected

    def next_id(self):
        numbers = [int(e.id.split("-")[1]) for e in self.entries]
        return f"R-{max(numbers, default=0) + 1:03d}"

    def add(self, date, topic, question, finding, status, sources=()):
        existing = self.find_question(question)
        if existing and existing.status != "not_found":
            raise KnowledgeError(f"question already answered in {existing.id}")
        entry = Entry(existing.id if existing else self.next_id(), date, topic, question, finding, status, tuple(sources))
        if existing:
            self.entries[self.entries.index(existing)] = entry
        else:
            self.entries.append(entry)
        self.save()
        return entry

    def save(self):
        write_json(self.path, {"description": self.description,
                               "entries": [dict(asdict(e), sources=list(e.sources)) for e in self.entries]})
