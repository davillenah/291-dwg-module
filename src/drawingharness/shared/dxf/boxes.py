"""Boxes for filtering and collision, safe for horizontal and vertical lines (CHG-067).

    segment_box(a, b, pad)  -> (x0, y0, x1, y1) of a segment, never of zero width or height
    overlap(box, other)     -> True when two boxes touch or overlap, edges included
    crosses(a, b, box)      -> True when the segment a-b has a point inside the box, edges included

The trap this guards: the box of a horizontal or vertical line has zero height or width, and a filter that asks for a
strictly positive overlap, or that builds its window as min < x < max, drops exactly those lines.
"""

EPSILON = 1e-9


def segment_box(a, b, pad=0.0):
    """The box of a segment grown by ``pad`` on every side, and by a hair where it would be flat."""
    grow = max(pad, EPSILON)
    return (min(a[0], b[0]) - grow, min(a[1], b[1]) - grow, max(a[0], b[0]) + grow, max(a[1], b[1]) + grow)


def overlap(box, other):
    """Edges included: two boxes that only touch overlap."""
    return box[0] <= other[2] + EPSILON and other[0] <= box[2] + EPSILON and box[1] <= other[3] + EPSILON and other[1] <= box[3] + EPSILON


def _clip(p, q, lo, hi, t0, t1):
    """One step of Liang-Barsky clipping on one axis; None when the segment misses the slab."""
    if abs(q) < EPSILON:
        return (t0, t1) if lo - EPSILON <= p <= hi + EPSILON else None
    a, b = (lo - p) / q, (hi - p) / q
    a, b = min(a, b), max(a, b)
    t0, t1 = max(t0, a), min(t1, b)
    return (t0, t1) if t0 <= t1 + EPSILON else None


def crosses(a, b, box):
    """True when some point of the segment a-b lies in the box, edges included (a point segment as well)."""
    span = (0.0, 1.0)
    for axis in (0, 1):
        span = _clip(a[axis], b[axis] - a[axis], box[axis], box[axis + 2], *span)
        if span is None:
            return False
    return True
