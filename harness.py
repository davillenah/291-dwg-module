"""Run the harness without installing it: ``python harness.py <command>``."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from drawingharness.cli import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
