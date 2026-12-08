"""What a module result depends on: with the same fingerprint its stored result is still the right one."""
import functools
import hashlib
import json
from pathlib import Path

PACKAGE = Path(__file__).resolve().parents[1]
FILE_NAME = "fingerprint.json"
RUN_NAME = "run.json"


@functools.lru_cache(maxsize=1)
def code_version():
    """Digest of every file of the harness: any change of code, template, wording or manifest recalculates all."""
    digest = hashlib.sha256()
    for path in sorted(p for p in PACKAGE.rglob("*") if p.is_file() and "__pycache__" not in p.parts):
        digest.update(path.relative_to(PACKAGE).as_posix().encode())
        digest.update(path.read_bytes())
    return digest.hexdigest()


def directory_digest(directory):
    """Digest of the files of a folder (``__pycache__`` ignored), empty when it does not exist."""
    digest = hashlib.sha256()
    if directory.is_dir():
        for path in sorted(p for p in directory.rglob("*") if p.is_file() and "__pycache__" not in p.parts):
            digest.update(path.relative_to(directory).as_posix().encode())
            digest.update(path.read_bytes())
    return digest.hexdigest()


def of(**parts):
    """Fingerprint of the given parts (anything JSON can show)."""
    text = json.dumps(parts, sort_keys=True, default=str, ensure_ascii=False)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()
