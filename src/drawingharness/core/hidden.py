"""Folders for the internal files of the harness, hidden on every operating system."""
import os
from pathlib import Path

INTERNAL = ".drawingharness"  # the leading dot hides it on Linux and macOS
_HIDDEN_ATTRIBUTE = 0x02


def ensure_internal(parent):
    """Create the internal folder of ``parent``; on Windows also set its hidden attribute."""
    path = Path(parent) / INTERNAL
    path.mkdir(parents=True, exist_ok=True)
    if os.name == "nt":
        import ctypes

        ctypes.windll.kernel32.SetFileAttributesW(str(path), _HIDDEN_ATTRIBUTE)
    return path
