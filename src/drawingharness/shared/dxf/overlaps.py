"""Texts that overlap on a finished drawing, measured with the widths of their font (CHG-070).

    overlapping_texts(text)  -> [Overlap]: every pair of TEXT or MTEXT of one space (model, or one layout) whose boxes
                                cover each other by more than a share of the smaller one

The boxes come from `measure` (Arial widths, scaled by the width factor and the narrow font of the text style; an
MTEXT of width 0 never wraps) placed by the insertion point, the
justification and the rotation of each text; a text turned by an angle that is not a multiple of 90 degrees is taken by
the box around it. Texts that only touch are not reported: a share of the smaller box must be covered.
"""
import math
import re
from dataclasses import dataclass

from drawingharness.shared.dxf.measure import mtext_extent, text_extent
from drawingharness.shared.dxf.reader import _first, _sections

SHARE = 0.15  # of the smaller box, covered by the other, from which two texts overlap
_CODES = re.compile(r"\\[A-Za-z][^;\\{}]*;|\\[LlOoKk]|[{}]")


@dataclass(frozen=True)
class Overlap:
    space: str
    first: str
    second: str
    at: tuple  # the centre of the covered part


def _plain(value):
    """The text of an MTEXT without its format codes, its paragraph breaks as line breaks."""
    return _CODES.sub("", value.replace("\\P", "\n").replace("\\~", " "))


def _number(fields, code, default=0.0):
    return float(_first(fields, code, default) or default)


def _styles(tables):
    """{style name: (width factor, narrow font)} of the STYLE table."""
    return {_first(f, "2", "").upper(): (float(_first(f, "41", 1.0) or 1.0), "narrow" in (_first(f, "3", "") or "").lower())
            for kind, f in tables if kind == "STYLE"}


def _style(fields, styles):
    return styles.get((_first(fields, "7") or "STANDARD").upper(), (1.0, False))


def _text_box(fields, styles):
    height = _number(fields, "40", 1.0)
    content = _first(fields, "1", "")
    factor, narrow = _style(fields, styles)
    width, tall = text_extent(content, height, _number(fields, "41", factor) or factor, narrow=narrow)
    h, v = int(_number(fields, "72")), int(_number(fields, "73"))
    anchor = ("11", "21") if h or v else ("10", "20")
    dx = {0: 0.0, 1: -width / 2, 2: -width, 4: -width / 2}.get(h, 0.0)
    dy = {0: 0.0, 1: 0.0, 2: -tall / 2, 3: -tall}.get(v, -tall / 2 if h == 4 else 0.0)
    return content, (_number(fields, anchor[0]), _number(fields, anchor[1])), (dx, dy, dx + width, dy + tall), _number(fields, "50")


def _mtext_box(fields, styles):
    height = _number(fields, "40", 1.0)
    content = _plain("".join(v for c, v in fields if c == "3") + _first(fields, "1", ""))
    factor, narrow = _style(fields, styles)
    width, tall = mtext_extent(content, height, max(_number(fields, "41"), 0.0), factor, narrow=narrow)
    attach = int(_number(fields, "71", 1.0)) or 1
    dx = -width * ((attach - 1) % 3) / 2
    dy = -tall * (1 - ((attach - 1) // 3) / 2)
    angle = _number(fields, "50")
    if _first(fields, "11") is not None:  # a direction vector stands for the rotation
        angle = math.degrees(math.atan2(_number(fields, "21"), _number(fields, "11")))
    return content, (_number(fields, "10"), _number(fields, "20")), (dx, dy, dx + width, dy + tall), angle


def _placed(origin, box, angle):
    a = math.radians(angle)
    corners = [(x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a))
               for x, y in ((box[0], box[1]), (box[2], box[1]), (box[2], box[3]), (box[0], box[3]))]
    xs, ys = [origin[0] + x for x, _ in corners], [origin[1] + y for _, y in corners]
    return min(xs), min(ys), max(xs), max(ys)


def _texts(text):
    """(space, content, box) of every text drawn in the model or a layout, outside blocks."""
    found, sections = [], _sections(text)
    styles = _styles(sections.get("TABLES", ()))
    for kind, fields in sections.get("ENTITIES", ()):
        if kind in ("TEXT", "MTEXT"):
            content, origin, box, angle = (_text_box if kind == "TEXT" else _mtext_box)(fields, styles)
            if content.strip():
                space = _first(fields, "410") or ("paper" if _first(fields, "67") == "1" else "Model")
                found.append((space, content.strip(), _placed(origin, box, angle)))
    return found


def _covered(a, b):
    w, h = min(a[2], b[2]) - max(a[0], b[0]), min(a[3], b[3]) - max(a[1], b[1])
    if w <= 0 or h <= 0:
        return 0.0, None
    smaller = min((a[2] - a[0]) * (a[3] - a[1]), (b[2] - b[0]) * (b[3] - b[1])) or 1e-12
    return w * h / smaller, (max(a[0], b[0]) + w / 2, max(a[1], b[1]) + h / 2)


def overlapping_texts(text, share=SHARE):
    """The pairs of texts that cover each other, swept along x, in the order they are met."""
    found = []
    items = sorted(_texts(text), key=lambda item: item[2][0])
    for i, (space, content, box) in enumerate(items):
        for other_space, other, other_box in items[i + 1:]:
            if other_box[0] > box[2]:
                break
            part, at = _covered(box, other_box)
            if other_space == space and part > share:
                found.append(Overlap(space, content, other, (round(at[0], 3), round(at[1], 3))))
    return found
