"""Conductor lines stop at the terminals of a symbol: a line never runs on inside a symbol (CHG-056). Pure.

    spans(data)                     -> {symbol: [(x, y_top, y_bottom)]}: where each conductor goes through each symbol
    cut_at_terminals(items, spans)  -> the items with every line cut where it would run inside a placed symbol
    lines_inside(items, spans)      -> [(line index, symbol)]: the lines that still run inside one (none after the cut)

`data` maps a symbol to {"ports": {id: (x, y)}, "height"}: a port `top` or `top_<n>` pairs with `bottom` or
`bottom_<n>`; a top port without a bottom one (a load) is inside the symbol down to its height. Coordinates are paper
millimetres in the symbol's frame (its first upper port at the origin, y down), as `scene.Place` uses them.
"""
from drawingharness.shared.diagrams.scene import Line, Place

EPS = 1e-6


def spans(data):
    """Where each conductor goes through each symbol: (x, top y, bottom y) in the symbol's frame."""
    found = {}
    for symbol, d in data.items():
        ports = d.get("ports") or {}
        found[symbol] = []
        for name, (x, y) in ports.items():
            if not name.startswith("top"):
                continue
            bottom = ports.get("bottom" + name[3:])
            found[symbol].append((x, y, bottom[1] if bottom else d["height"]))
    return found


def _boxes(items, spans_):
    """(x, y_top, y_bottom, symbol) of every conductor through every placed symbol, on the page."""
    return [(p.x + x, p.y + top, p.y + bottom, p.symbol) for p in items if isinstance(p, Place) for x, top, bottom in spans_.get(p.symbol, ())]


def _inside(line, box):
    """The part (from, to) of a line that runs inside a conductor span of a symbol, or None."""
    x, top, bottom, _ = box
    if abs(line.x1 - x) < EPS and abs(line.x2 - x) < EPS:
        lo, hi = max(min(line.y1, line.y2), top), min(max(line.y1, line.y2), bottom)
        return (lo, hi) if hi - lo > EPS else None
    if abs(line.y1 - line.y2) < EPS and top + EPS < line.y1 < bottom - EPS and min(line.x1, line.x2) - EPS <= x <= max(line.x1, line.x2) + EPS:
        return "across"
    return None


def _cut(line, lo, hi):
    """A vertical line without its part from lo to hi."""
    y0, y1 = sorted((line.y1, line.y2))
    kept = [(y0, lo), (hi, y1)]
    return [Line(line.x1, a, line.x2, b, line.role) for a, b in kept if b - a > EPS]


def cut_at_terminals(items, spans_):
    """The items with every vertical line stopped at the upper terminal of a symbol it would enter and resumed at the
    lower one. A line across a symbol is left (`lines_inside` reports it): it is a layout error, not a cut."""
    boxes = _boxes(items, spans_)
    out = []
    for item in items:
        pieces = [item]
        if isinstance(item, Line):
            for box in boxes:
                nxt = []
                for piece in pieces:
                    part = _inside(piece, box)
                    nxt += _cut(piece, *part) if isinstance(part, tuple) else [piece]
                pieces = nxt
        out += pieces
    return tuple(out)


def lines_inside(items, spans_):
    """(index of the line, symbol) of every line that runs inside a placed symbol."""
    boxes = _boxes(items, spans_)
    return [(i, box[3]) for i, item in enumerate(items) if isinstance(item, Line) for box in boxes if _inside(item, box)]
