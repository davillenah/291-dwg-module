"""Presentation helpers shared by module presenters. Numbers follow the language of the run."""
from decimal import ROUND_HALF_UP, Decimal

from drawingharness.core import language

MISSING = "–"
PITCH_NOISE_DIGITS = 6  # a difference of two positions carries float noise far below a micrometre


def _localized(text):
    return text.replace(".", ",") if language.decimal_comma() else text


def latex(text):
    """A localized number safe inside a formula."""
    return text.replace(",", "{,}") if language.decimal_comma() else text


def join_and(items):
    """``a y b`` / ``a and b``."""
    return f" {language.word('and_')} ".join(items)


def number(value, decimals=2):
    """Fixed decimals with decimal comma; a missing value becomes a dash."""
    if value is None:
        return MISSING
    return _localized(f"{value:.{decimals}f}")


def row_pitch(value):
    """A row pitch in metres to two decimals, half up, so a value such as 3.265 prints the same in every report."""
    if value is None:
        return MISSING
    exact = Decimal(repr(round(value, PITCH_NOISE_DIGITS))).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return _localized(f"{exact:.2f}")


def grouped(value, decimals=0):
    """Decimal comma and, from one thousand, a point as thousands separator."""
    if abs(value) < 1000:
        return number(value, decimals)
    text = f"{value:,.{decimals}f}"
    return text.translate(str.maketrans(",.", ".,")) if language.decimal_comma() else text


def compact(value):
    """Number as typed, without trailing zeros, with decimal comma."""
    return _localized(f"{value:g}")


def bold(text):
    return "**" + text + "**"


def cells(values):
    """Markdown table cells without the outer pipes."""
    return " | ".join(values)


def table_row(*values):
    """Complete Markdown table row."""
    return "| " + " | ".join(str(v) for v in values) + " |"
