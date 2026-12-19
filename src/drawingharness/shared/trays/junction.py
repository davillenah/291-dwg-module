"""The tee and the cross of a tray as one 3D piece: the arms leave rounded inside corners (arcs of the inside radius)
that join the rails of a branch to those of the main run; the main rail with no branch runs through and no rail
crosses the opening. Pure geometry in metres.

    junction_mesh(kind, width, depth, p, arm, radius, towards, branch=None, branch_arm=None) -> mesh, or None for
    wire-mesh and channel trays, which stay a crossing of two straights. `towards`: (1,) is a tee with its branch to +y,
    (-1, 1) a cross; `branch` the width of the branches when narrower than the main run (CHG-069).
"""
import math

from drawingharness.shared.trays.solid import frame, join, rail, tray_mesh

NO_JUNCTION = ("wire-mesh", "channel")


def _corner_arc(sx, sy, reach, steps=8, centre=None):
    """The axis of the arc that rounds the inside corner (sx, sy) and the side of its rail that stays; `reach` is the
    radius of the axis, `centre` the corner (|x|, |y|) when the main run and the branch differ in width."""
    cx, cy = (sx * centre[0], sy * centre[1]) if centre else (sx * reach, sy * reach)
    first, last = math.atan2(-sy, 0.0), math.atan2(0.0, -sx)
    turn = (last - first + math.pi) % (2 * math.pi) - math.pi
    points = [(cx + reach * math.cos(first + turn * k / steps), cy + reach * math.sin(first + turn * k / steps), 0.0)
              for k in range(steps + 1)]
    return points, (1 if turn > 0 else -1)


def _arm(kind, width, depth, p, reach, arm, direction):
    """One arm: the deck from the centre to the start of the rails, then the tray with both rails."""
    dx, dy = direction
    near = [(0.0, 0.0, 0.0), (dx * reach, dy * reach, 0.0)]
    far = [(dx * reach, dy * reach, 0.0), (dx * arm, dy * arm, 0.0)]
    return [tray_mesh(near, width, depth, p, kind, ()), tray_mesh(far, width, depth, p, kind)]


def _through(width, depth, p, reach, side):
    """The main rail on the side with no branch, from one rounded corner to the other."""
    vertices, faces = [], []
    a, b = (-reach, 0.0, 0.0), (reach, 0.0, 0.0)
    rail(vertices, faces, a, b, frame(a, b), side, width, depth, p)
    return {"vertices": vertices, "faces": faces}


def junction_mesh(kind, width, depth, p, arm, radius, towards, branch=None, branch_arm=None):
    """A tee or a cross; `arm` is the length of the main arms from the centre (and of the branches unless `branch_arm`
    is given), `radius` the inside radius, `branch` the width of the branches when narrower than the main run."""
    if kind in NO_JUNCTION:
        return None
    branch = branch if branch and 0 < branch < width else width
    reach_x, reach_y = branch / 2 + radius, width / 2 + radius
    meshes = []
    for direction in ((1, 0), (-1, 0)):
        meshes += _arm(kind, width, depth, p, reach_x, arm, direction)
    for s in towards:
        meshes += _arm(kind, branch, depth, p, reach_y, branch_arm or arm, (0, s))
    for sx in (-1, 1):
        for sy in towards:
            path, side = _corner_arc(sx, sy, branch / 2 + radius, centre=(reach_x, reach_y))
            meshes.append(tray_mesh(path, branch, depth, p, kind, (side,)))
    if len(towards) == 1:
        meshes.append(_through(width, depth, p, reach_x, -towards[0]))
    return join(*meshes)
