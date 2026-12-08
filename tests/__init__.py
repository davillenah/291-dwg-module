"""Test suite. Makes the sources importable without installing the package."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

# Tests never write into the real simulations folder of the user.
import atexit
import os
import shutil
import tempfile

_SIMULATIONS = tempfile.mkdtemp(prefix="drawingharness-simulations-")
os.environ.setdefault("DRAWINGHARNESS_SIMULATIONS", _SIMULATIONS)
atexit.register(shutil.rmtree, _SIMULATIONS, ignore_errors=True)
