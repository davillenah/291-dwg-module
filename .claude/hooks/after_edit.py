"""PostToolUse hook: after an edit of code or templates, run the fast architecture and template tests."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FAST_TESTS = ("tests.unit.test_architecture", "tests.unit.test_templates")


def relevant(path, root=ROOT):
    try:
        relative = Path(path).resolve().relative_to(root).as_posix()
    except ValueError:
        return False
    return relative.startswith("src/") and relative.endswith((".py", ".md", ".json"))


def main():
    event = json.load(sys.stdin)
    if not relevant(event.get("tool_input", {}).get("file_path", "") or "."):
        return 0
    result = subprocess.run([sys.executable, "-B", "-m", "unittest", *FAST_TESTS], cwd=ROOT, capture_output=True,
                            text=True, timeout=60)
    if result.returncode:
        print(result.stderr[-4000:], file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
