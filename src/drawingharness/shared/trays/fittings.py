"""The fittings of a tray seen from above, as lines in the local frame of the fitting (the caller moves and turns them).

Every fitting is drawn with the sizes of the straight tray (`plan`). The frame: the main run goes along +x through the
origin; a branch goes towards -y. `arm` is the length drawn on each side of the junction; by default it is four
widths, a presentation choice. Kinds: elbow90, elbow45, elbow_adjustable, tee, cross, reduction_central,
reduction_side, end, cover, vertical_bend (side view), and the supports bracket_wall and bracket_heavy.
"""
import math

from drawingharness.core.errors import ParameterError
from drawingharness.shared.trays import path as tray_path
from drawingharness.shared.trays.plan import tray_lines

ARM_WIDTHS = 4  # default arm, in widths: how much straight tray is shown on each side


def _arm(width, arm):
    return arm or ARM_WIDTHS * width


def _bend(width, sizes, degrees, arm, kind):
    """A bend of `degrees` to the left between two arms of length `arm`."""
    a = math.radians(degrees)
    end = (arm + arm * math.cos(a), arm * math.sin(a))
    return tray_lines([(0.0, 0.0), (arm, 0.0), end], kind, width, sizes)


def elbow90(width, sizes, arm=None, kind="ladder", **_):
    return _bend(width, sizes, 90.0, _arm(width, arm), kind)


def elbow45(width, sizes, arm=None, kind="ladder", **_):
    return _bend(width, sizes, 45.0, _arm(width, arm), kind)


def elbow_adjustable(width, sizes, degrees=None, arm=None, kind="ladder", **_):
    """The adjustable elbow: any angle above 0 and up to 90 degrees, given by the project."""
    if degrees is None or not 0 < degrees <= 90:
        raise ParameterError("elbow_adjustable needs degrees above 0 and up to 90")
    return _bend(width, sizes, degrees, _arm(width, arm), kind)


def _arc(centre, radius, first, turn, steps=8):
    pts = [(centre[0] + radius * math.cos(first + turn * k / steps), centre[1] + radius * math.sin(first + turn * k / steps))
           for k in range(steps + 1)]
    return list(zip(pts, pts[1:]))


def _junction(width, sizes, arm, branches, kind, branch=None):
    """A tee (one branch towards -y) or a cross (`branches` -1 and +1); `branch` is the width of the branches when it is
    narrower than the main run (CHG-069), the main width otherwise.

    The arms start where the arcs that join the rails of a branch to the rails of the main run end: the main arms at half
    the branch plus the radius, the branches at half the main run plus the radius.
    """
    half, r = width / 2, sizes.radius
    branch = branch if branch and 0 < branch < width else width
    reach_x, reach_y = branch / 2 + r, half + r
    far_x, far_y = max(arm, reach_x + sizes.joint_pitch / 4), max(arm, reach_y + sizes.joint_pitch / 4)
    lines = []
    for sx in (-1, 1):  # main run, each side
        lines += tray_lines([(sx * reach_x, 0.0), (sx * far_x, 0.0)], kind, width, sizes)
    for sy in branches:
        lines += tray_lines([(0.0, sy * reach_y), (0.0, sy * far_y)], kind, branch, sizes)
        for sx in (-1, 1):  # the arc from the branch rail to the main rail, centred on the corner of the two
            first = math.pi if sx == 1 else 0.0
            turn = (-sy * math.pi / 2 - first + math.pi) % (2 * math.pi) - math.pi
            lines += _arc((sx * reach_x, sy * reach_y), r, first, turn)
    if len(branches) == 1:  # the main rails on the side with no branch run through
        for d in (-branches[0] * half, -branches[0] * (half - sizes.lip)):
            lines.append(((-reach_x, d), (reach_x, d)))
    return lines


def tee(width, sizes, arm=None, kind="ladder", branch=None, **_):
    return _junction(width, sizes, _arm(width, arm), (-1,), kind, branch)


def cross(width, sizes, arm=None, kind="ladder", branch=None, **_):
    return _junction(width, sizes, _arm(width, arm), (-1, 1), kind, branch)


def _taper(big, small, sizes, length, offset, kind):
    """The wide tray, a taper of `length` and the narrow tray; `offset` moves the narrow axis to the side."""
    if small is None or not 0 < small < big:
        raise ParameterError("a reduction needs the narrow width (small) above 0 and below the tray width")
    length = length or 2 * big
    lines = tray_lines([(-length, 0.0), (0.0, 0.0)], kind, big, sizes)
    lines += tray_lines([(length, offset), (2 * length, offset)], kind, small, sizes)
    for s in (1, -1):
        lines.append(((0.0, s * big / 2), (length, offset + s * small / 2)))
    return lines


def reduction_central(width, sizes, small=None, length=None, kind="ladder", **_):
    return _taper(width, small, sizes, length, 0.0, kind)


def reduction_side(width, sizes, small=None, length=None, kind="ladder", **_):
    offset = (width - small) / 2 if small else 0.0
    return _taper(width, small, sizes, length, offset, kind)


def end(width, sizes, arm=None, kind="ladder", **_):
    """A blind end: a short tray closed by a plate across its end."""
    arm = arm or width
    plate = [((arm, -width / 2), (arm, width / 2)), ((arm + sizes.lip, -width / 2), (arm + sizes.lip, width / 2))]
    return tray_lines([(0.0, 0.0), (arm, 0.0)], kind, width, sizes) + plate


def cover(width, sizes, arm=None, **_):
    """The lid of a section seen from above: its outline with the two diagonals that mean a cover."""
    arm = arm or 3 * width
    c = [(0.0, -width / 2), (arm, -width / 2), (arm, width / 2), (0.0, width / 2)]
    return [(c[i], c[(i + 1) % 4]) for i in range(4)] + [(c[0], c[2]), (c[1], c[3])]


def bracket_wall(width, sizes, **_):
    """A wall bracket seen from above: the wall, the plate and the arm that carries the tray."""
    w = width + 2 * sizes.support_overhang
    d = sizes.support_channel
    return [((-d * 3, -d), (-d * 3, w - d)), ((-d * 4, -d), (-d * 4, w - d)), ((-d * 3, 0.0), (0.0, 0.0)),
            ((-d * 3, w - 2 * d), (0.0, w - 2 * d)), ((0.0, 0.0), (0.0, w - 2 * d))]


def bracket_heavy(width, sizes, **_):
    """The wall bracket with its diagonal brace."""
    d = sizes.support_channel
    return bracket_wall(width, sizes) + [((-d * 3, 0.0), (0.0, d * 4)), ((-d * 3, d * 4), (0.0, 0.0))]


def vertical_bend(width, sizes, depth=None, links=5, **_):
    """The vertical articulated bend in side view: x along the run, y up.

    The axis turns 90 degrees upwards in `links` straight chords; `depth` is the height of the sides.
    """
    if not depth or depth <= 0:
        raise ParameterError("vertical_bend needs the side height of the tray (depth)")
    r = sizes.radius + depth
    corner = r + depth * 4
    axis = tray_path.fillet_path([(0.0, 0.0), (corner, 0.0), (corner, corner)], r, steps=links)
    top, bottom = tray_path.offset_path(axis, depth / 2), tray_path.offset_path(axis, -depth / 2)
    return list(zip(top, top[1:])) + list(zip(bottom, bottom[1:])) + list(zip(top[1:-1], bottom[1:-1]))


FITTINGS = {f.__name__: f for f in (elbow90, elbow45, elbow_adjustable, tee, cross, reduction_central, reduction_side,
                                    end, cover, vertical_bend, bracket_wall, bracket_heavy)}


def fitting_lines(name, width, sizes, **options):
    """The lines of one fitting in its local frame; `options` are those of the fitting (`arm`, `degrees`, `small`,
    `length`, `depth`, `links`, `kind`)."""
    if name not in FITTINGS:
        raise ParameterError(f"tray fitting {name!r} is unknown; use one of: {', '.join(FITTINGS)}")
    return FITTINGS[name](width, sizes, **options)
