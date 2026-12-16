"""Refuses to publish anything that is not harness material.

Checks the files tracked by git: their type, and whether they mention the identity of a private project.
The identity is read from the unversioned ``projects/`` folder: client, site, locality and latitude of each
project (in `inputs/design-basis.json`), plus the terms listed in an optional ``projects/<project>/private-terms.json``.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FORBIDDEN_FOLDERS = ("projects/", "simulations/", "library/")
ALLOWED_FILES = ()
# the DXF blocks of the symbol library are harness material: the master drawing of each symbol
ALLOWED_DRAWINGS = ("src/drawingharness/shared/symbols/library/",)
ALLOWED_DRAWING_SUFFIX = ".dxf"
FORBIDDEN_SUFFIXES = (".pdf", ".doc", ".docx", ".xls", ".xlsx", ".dxf", ".dwg", ".png", ".jpg", ".jpeg", ".zip",
                      ".env")


def private_terms(root):
    terms = set()
    for project in sorted((root / "projects").glob("*")):
        inputs = project / "inputs" / "design-basis.json"
        if inputs.is_file():
            data = json.loads(inputs.read_text(encoding="utf-8"))
            terms.update(data.get("project", {}).get(key, "") for key in ("client", "site", "locality"))
            latitude = data.get("location", {}).get("latitude")
            if latitude is not None:
                terms.update((str(latitude), str(latitude).replace(".", ",")))
        extra = project / "private-terms.json"
        if extra.is_file():
            terms.update(json.loads(extra.read_text(encoding="utf-8")))
    return sorted(t for t in terms if len(t) >= 3)


def forbidden_path(name):
    if name in ALLOWED_FILES:
        return False
    if name.startswith(ALLOWED_DRAWINGS) and name.lower().endswith(ALLOWED_DRAWING_SUFFIX):
        return False
    return name.startswith(FORBIDDEN_FOLDERS) or name.lower().endswith(FORBIDDEN_SUFFIXES)


def violations(files, terms):
    """``files`` maps a repository path to its text."""
    patterns = [(term, re.compile(rf"(?<!\w){re.escape(term)}(?!\w)", re.I)) for term in terms]
    found = []
    for name, text in sorted(files.items()):
        if forbidden_path(name):
            found.append(f"{name}: this kind of file is never published")
        found += [f"{name}: mentions the private term {term!r}"
                  for term, pattern in patterns if pattern.search(text) or pattern.search(name)]
    return found


def tracked_files(root):
    listing = subprocess.run(["git", "ls-files", "-z"], cwd=root, capture_output=True, check=True).stdout
    names = [n for n in listing.decode("utf-8").split("\0") if n]
    return {n: (root / n).read_text(encoding="utf-8", errors="ignore") for n in names if (root / n).is_file()}


def main(root=ROOT):
    terms = private_terms(root)
    found = violations(tracked_files(root), terms)
    for line in found:
        print(line, file=sys.stderr)
    note = "" if terms else " (no private project here: only file types were checked)"
    print(f"{'refused' if found else 'clean'}: {len(found)} problem(s){note}")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
