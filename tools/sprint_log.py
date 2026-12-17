"""Print the whole sprint log: the entries kept in SPRINT_LOG.md, then one file per entry from sprint-log/, oldest first.

Every session writes its entry as its own file, so two sessions never edit the same file."""
import sys
from pathlib import Path

AGILE = Path(__file__).resolve().parents[1] / "docs" / "agile"


def log_text(agile=AGILE):
    parts = [(agile / "SPRINT_LOG.md").read_text(encoding="utf-8").rstrip()]
    parts += [p.read_text(encoding="utf-8").strip() for p in sorted((agile / "sprint-log").glob("*.md"))]
    return "\n\n".join(parts) + "\n"


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    print(log_text(), end="")
