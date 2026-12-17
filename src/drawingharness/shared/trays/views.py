"""The exact line work of the views of our models, kept in the private library (never versioned).

    folder()                    -> where the views are: `DRAWINGHARNESS_TRAY_VIEWS`, else library/trays of the harness
    lines(code, view)           -> [[x0, y0, x1, y1, ...]] mm, the lowest corner at the origin; None when not there
    cut(polylines, length_mm)   -> the line work of a straight cut to `length_mm` along x, closed at the cut

The library is built from the user's own drawings by a local tool and may hold another maker's line work, so it is
never versioned or published. A drawing that has no view there draws the measured outline instead.
"""
import json
import os
from functools import lru_cache
from pathlib import Path

ENVIRONMENT = "DRAWINGHARNESS_TRAY_VIEWS"


def folder():
    """The folder of the views: the environment variable, else `library/trays` at the root of the harness."""
    given = os.environ.get(ENVIRONMENT)
    return Path(given) if given else Path(__file__).resolve().parents[4] / "library" / "trays"


@lru_cache(maxsize=None)
def _views(where, code):
    path = Path(where) / f"{code}.json"
    if not path.is_file():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def lines(code, view="plan"):
    """The polylines of one view of a model, or None when the library does not have it."""
    found = _views(str(folder()), code).get(view)
    return found or None


def _clip(a, b, length):
    """The part of the segment a-b with x at most `length`, or None."""
    (x0, y0), (x1, y1) = a, b
    if x0 > length and x1 > length:
        return None
    if x0 <= length and x1 <= length:
        return a, b
    t = (length - x0) / (x1 - x0)
    at = (length, y0 + (y1 - y0) * t)
    return (a, at) if x0 <= length else (at, b)


def cut(polylines, length_mm):
    """The line work of a straight cut to `length_mm`: every segment kept up to the cut, and the cut drawn across."""
    out = []
    for poly in polylines:
        points = list(zip(poly[0::2], poly[1::2]))
        current = []
        for a, b in zip(points, points[1:]):
            kept = _clip(a, b, length_mm)
            if kept is None:
                if len(current) > 1:
                    out.append([v for p in current for v in p])
                current = []
                continue
            if not current or current[-1] != kept[0]:
                if len(current) > 1:
                    out.append([v for p in current for v in p])
                current = [kept[0]]
            current.append(kept[1])
        if len(current) > 1:
            out.append([v for p in current for v in p])
    ys = [v for poly in out for v in poly[1::2]]
    if ys:
        out.append([length_mm, min(ys), length_mm, max(ys)])
    return out
