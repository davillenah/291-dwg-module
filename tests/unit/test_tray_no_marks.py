"""CHG-071: the solids carry no stamped marks: no row of lettering cut through a part or standing on it."""
import json
import unittest
from pathlib import Path

DATA = Path(__file__).resolve().parents[2] / "src/drawingharness/shared/trays/data/solids.json"


def _area(pts):
    return abs(sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]))) / 2


def _hull(pts):
    pts = sorted(set(pts))
    if len(pts) < 3:
        return pts

    def half(points):
        out = []
        for p in points:
            while len(out) >= 2 and (out[-1][0] - out[-2][0]) * (p[1] - out[-2][1]) - (out[-1][1] - out[-2][1]) * (p[0] - out[-2][0]) <= 0:
                out.pop()
            out.append(p)
        return out[:-1]
    return half(pts) + half(list(reversed(pts)))


def glyphs(rings):
    """Boxes of the small rings drawn with many points that fill little of their hull: the shape of a letter."""
    out = []
    for r in rings:
        pts = list(zip(r[0::2], r[1::2]))
        xs, ys = r[0::2], r[1::2]
        w, h = max(xs) - min(xs), max(ys) - min(ys)
        hull = _area(_hull(pts))
        if len(pts) >= 14 and max(w, h) < 40 and min(w, h) > 0.8 and hull and _area(pts) / hull < 0.8:
            out.append((min(xs), min(ys), max(xs), max(ys)))
    return out


def rows(boxes):
    """The longest chain of letter boxes side by side on one line: centres within a letter's height, each starting a
    third of a letter's height past the one before (pieces stacked over one another are one shape, not a word)."""
    best = 0
    for b in boxes:
        h = b[3] - b[1]
        line = sorted(c for c in boxes if abs((c[1] + c[3]) / 2 - (b[1] + b[3]) / 2) < h / 2)
        chain, start, end = 0, None, None
        for c in line:
            if start is None or (c[0] >= start + h / 3 and c[0] - end < 3 * h):
                chain, start, end = chain + 1, c[0], c[2]
        best = max(best, chain)
    return best


class NoMarksTest(unittest.TestCase):
    def test_no_lettering_in_any_solid(self):
        models = json.loads(DATA.read_text(encoding="utf-8"))["models"]
        found = {}
        for code, model in models.items():
            rings = [r for p in model["pieces"] for r in p.get("r", [])[1:]]
            rings += [p["r"][0] for p in model["pieces"] if "r" in p]
            if rows(glyphs(rings)) >= 3:
                found[code] = rows(glyphs(rings))
        self.assertEqual(found, {})

    def test_a_word_is_found(self):
        letter = [0, 0, 4, 0, 4, 1, 1, 1, 1, 4, 4, 4, 4, 5, 0, 5, 0, 4.5, 0.5, 4.5, 0.5, 3, 0.2, 2, 0.1, 1.5, 0, 1]
        word = [[x + 6 * k if i % 2 == 0 else x for i, x in enumerate(letter)] for k in range(4)]
        self.assertEqual(rows(glyphs(word)), 4)


if __name__ == "__main__":
    unittest.main()
