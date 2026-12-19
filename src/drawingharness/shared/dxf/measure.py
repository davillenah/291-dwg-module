"""How much room a text takes on the drawing, measured with the widths of its font (CHG-067).

    text_extent(content, height, ...)          -> (width, height) of a TEXT or an MTEXT of any number of lines
    mtext_extent(content, height, width, ...)  -> (width, height) of an MTEXT, wrapped only when its width is set

The trap this guards: an MTEXT (the text of a leader among them) whose defining width is 0 does not wrap at all; a
measure that takes the 0 as the wrapping width breaks it after every word and finds it narrow and tall, so labels
placed with that measure overlap. The width comes from the advance widths of the font, not from the number of letters.
"""

# advance widths of Arial (the same metrics as Helvetica), thousandths of an em
_WIDTHS = {" ": 278, "!": 278, '"': 355, "#": 556, "$": 556, "%": 889, "&": 667, "'": 191, "(": 333, ")": 333, "*": 389,
           "+": 584, ",": 278, "-": 333, ".": 278, "/": 278, ":": 278, ";": 278, "<": 584, "=": 584, ">": 584, "?": 556,
           "@": 1015, "[": 278, "\\": 278, "]": 278, "^": 469, "_": 556, "`": 333, "{": 334, "|": 260, "}": 334, "~": 584,
           "A": 667, "B": 667, "C": 722, "D": 722, "E": 667, "F": 611, "G": 778, "H": 722, "I": 278, "J": 500, "K": 667,
           "L": 556, "M": 833, "N": 722, "O": 778, "P": 667, "Q": 778, "R": 722, "S": 667, "T": 611, "U": 722, "V": 667,
           "W": 944, "X": 667, "Y": 667, "Z": 611, "a": 556, "b": 556, "c": 500, "d": 556, "e": 556, "f": 278, "g": 556,
           "h": 556, "i": 222, "j": 222, "k": 500, "l": 222, "m": 833, "n": 556, "o": 556, "p": 556, "q": 556, "r": 333,
           "s": 500, "t": 278, "u": 556, "v": 500, "w": 722, "x": 500, "y": 500, "z": 500, "°": 400, "²": 333, "³": 333,
           "×": 584, "Ø": 778, "±": 584, "µ": 556}
DEFAULT_WIDTH = 556
CAP_HEIGHT = 0.716  # cap height of Arial over its em: a CAD text height is the cap height
BOLD = 1.06
NARROW = 0.82  # Arial Narrow over Arial
LINE_SPACING = 5.0 / 3.0  # MTEXT lines, "at least" 1.0, in text heights


def _line_width(line, height, width_factor, bold, narrow):
    em = height / CAP_HEIGHT
    scale = width_factor * (BOLD if bold else 1.0) * (NARROW if narrow else 1.0)
    return sum(_WIDTHS.get(ch, DEFAULT_WIDTH) for ch in line) / 1000.0 * em * scale


def text_extent(content, height, width_factor=1.0, bold=False, narrow=False):
    """Width and height of a text whose lines are split at ``\\n``, as written (no wrapping)."""
    lines = str(content).split("\n") or [""]
    width = max(_line_width(line, height, width_factor, bold, narrow) for line in lines)
    return width, height + (len(lines) - 1) * LINE_SPACING * height


def _wrapped(line, height, limit, options):
    """The line broken between words so no piece is wider than ``limit`` (a single long word stays whole)."""
    pieces, current = [], ""
    for word in line.split(" "):
        candidate = f"{current} {word}" if current else word
        if current and _line_width(candidate, height, *options) > limit:
            pieces.append(current)
            current = word
        else:
            current = candidate
    return pieces + [current]


def mtext_extent(content, height, width=0.0, width_factor=1.0, bold=False, narrow=False):
    """Width and height of an MTEXT: with ``width`` 0 (a leader's text, for one) it never wraps."""
    if width < 0:
        raise ValueError("the width of an MTEXT is 0 (no wrapping) or positive")
    options = (width_factor, bold, narrow)
    if not width:
        return text_extent(content, height, *options)
    lines = [piece for line in str(content).split("\n") for piece in _wrapped(line, height, width, options)]
    return text_extent("\n".join(lines), height, *options)
