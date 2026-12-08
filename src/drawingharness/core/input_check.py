"""Structure of the inputs of a module against its schema. A mismatch is reported, never silently accepted.

The parameter classes remain the authority on what a module needs: a schema only tells early, and by name, that a key
is unknown, missing or of another type. Projects and plugins without a schema are not checked.
"""
from pathlib import Path

from drawingharness.core.schema import validate
from drawingharness.core.storage import read_json

SCHEMAS = Path(__file__).resolve().parents[3] / "schemas" / "inputs"


def mismatches(module_id, raw, directory=SCHEMAS):
    path = Path(directory) / f"{module_id}.schema.json"
    if not path.is_file():
        return []
    return [f"input structure {error}" for error in validate(raw, read_json(path))]
