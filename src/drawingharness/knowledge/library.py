"""The private library: standards and documents the experts learn from.

``library/`` is never versioned. Its hidden folder records which document was studied, identified by content, so
that a document is read once and read again only if it changes. What is learnt goes to ``library/memory/``.
"""
import hashlib
import re
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

from drawingharness.core.errors import KnowledgeError
from drawingharness.core.hidden import INTERNAL, ensure_internal
from drawingharness.core.storage import read_json, write_json, write_text

FOLDER = "library"
MEMORY = "memory"
DOCUMENT_FOLDERS = ("standards", "documents")
GUIDE = "README.md"
BLOCKS = "blocks"
BLOCK_PAGES = 10
NEW, CHANGED, STUDIED = "new", "changed", "studied"
GUIDE_TEXT = """# Private library

Leave here what the experts must learn, in any language. Nothing in this folder is versioned or published.

- `standards/`: codes and standards.
- `documents/`: manuals, datasheets, specifications, reports and other documents.
- `memory/`: what the experts learnt. No need to touch it.

Best formats: PDF with a text layer, Markdown, text or CSV. Drawings and scanned images may be unreadable.
Studying a document sends its content to the language model.
"""


def extract_pages(path):
    """One text per page. PDF files need the ``pdftotext`` program; other files are a single page."""
    if path.suffix.lower() != ".pdf":
        return [path.read_text(encoding="utf-8", errors="replace")]
    program = shutil.which("pdftotext")
    if program is None:
        raise KnowledgeError("pdftotext is not installed: PDF documents cannot be split")
    done = subprocess.run([program, "-raw", "-enc", "UTF-8", str(path), "-"], capture_output=True)
    if done.returncode:
        raise KnowledgeError(f"{path.name}: pdftotext failed: {done.stderr.decode(errors='replace').strip()}")
    pages = done.stdout.decode("utf-8", errors="replace").split("\f")
    return pages[:-1] if len(pages) > 1 and not pages[-1].strip() else pages


@dataclass(frozen=True)
class Document:
    path: str  # relative to the library, with forward slashes
    digest: str
    status: str
    experts: tuple = ()


class Library:
    def __init__(self, root):
        self.root = Path(root)

    @property
    def index_path(self):
        return self.root / INTERNAL / "study.json"

    def prepare(self):
        """Create the folders and the guide; existing content is left alone."""
        for name in (*DOCUMENT_FOLDERS, MEMORY):
            (self.root / name).mkdir(parents=True, exist_ok=True)
        ensure_internal(self.root)
        if not (self.root / GUIDE).exists():
            write_text(self.root / GUIDE, GUIDE_TEXT)

    def _index(self):
        return read_json(self.index_path) if self.index_path.is_file() else {}

    def documents(self):
        index, found = self._index(), []
        for folder in DOCUMENT_FOLDERS:
            for path in sorted((self.root / folder).rglob("*")):
                if not path.is_file() or path.name.startswith("."):
                    continue
                name = path.relative_to(self.root).as_posix()
                digest = hashlib.sha256(path.read_bytes()).hexdigest()
                record = index.get(name)
                status = NEW if record is None else STUDIED if record["digest"] == digest else CHANGED
                experts = tuple(record["experts"]) if status == STUDIED else ()
                found.append(Document(name, digest, status, experts))
        return found

    def mark_studied(self, name, expert):
        document = next((d for d in self.documents() if d.path == name.replace("\\", "/")), None)
        if document is None:
            raise KnowledgeError(f"{name}: no such document in the library")
        index = self._index()
        index[document.path] = dict(digest=document.digest, experts=sorted({*document.experts, expert}))
        ensure_internal(self.root)
        write_json(self.index_path, index)

    def split(self, name, pages=BLOCK_PAGES, extract=None):
        """Text of a document in blocks of ``pages`` pages, kept in the hidden folder. Returns the block files."""
        document = next((d for d in self.documents() if d.path == name.replace("\\", "/")), None)
        if document is None:
            raise KnowledgeError(f"{name}: no such document in the library")
        texts = (extract or extract_pages)(self.root / document.path)
        target = ensure_internal(self.root) / BLOCKS / re.sub(r"\W+", "-", document.path)
        written = []
        for start in range(0, len(texts), pages):
            end = min(start + pages, len(texts))
            body = "".join(f"\n[page {n + 1}]\n{texts[n]}" for n in range(start, end))
            written.append(write_text(target / f"pages-{start + 1:04d}-{end:04d}.txt", body) or
                           target / f"pages-{start + 1:04d}-{end:04d}.txt")
        return written

    def memory_files(self):
        return sorted((self.root / MEMORY).glob("*.json"))
