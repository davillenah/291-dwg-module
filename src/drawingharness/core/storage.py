"""File access. Keeping it here lets the domain code stay free of input/output."""
import json
import os
import tempfile
from pathlib import Path

from drawingharness.core.errors import HarnessError


def read_json(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise HarnessError(f"file not found: {path}") from error
    except json.JSONDecodeError as error:
        raise HarnessError(f"invalid JSON in {path}: {error}") from error


def read_text(path):
    """Text with its original line endings."""
    return Path(path).read_bytes().decode("utf-8")


def write_text(path, text):
    """Atomic write: readers never see a half-written file."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    handle, temporary = tempfile.mkstemp(dir=target.parent, suffix=".tmp")
    with os.fdopen(handle, "wb") as stream:
        stream.write(text.encode("utf-8"))
    os.replace(temporary, target)
    return target


def write_json(path, data):
    return write_text(path, json.dumps(data, indent=1, ensure_ascii=False) + "\n")
