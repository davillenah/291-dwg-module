"""Solids from a measured outline: a closed polygon of a view, extruded. Pure geometry in any one unit.

    prism(points, height)           the outline in plan (x, y), from z = 0 up to `height`
    tub(points, height, wall)       a tray part: a floor and walls of thickness `wall` standing on every edge of the outline
                                    (`floor=False`: the walls only, as the rails of a ladder part)
    standing(points, depth)         the outline of a front view (x across, z up), from y = 0 to `depth`

The caps are cut into triangles (ear clipping), so every face has three or four corners, as the other meshes.
"""


def area(points):
    """Signed area: positive when the points turn counter-clockwise."""
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(points, points[1:] + points[:1])) / 2


def _clean(points):
    """The polygon counter-clockwise, without repeated points or points on a straight line."""
    pts = [tuple(p) for i, p in enumerate(points) if i == 0 or tuple(p) != tuple(points[i - 1])]
    if pts and pts[0] == pts[-1]:
        pts.pop()
    if area(pts) < 0:
        pts.reverse()
    changed = True
    while changed and len(pts) > 3:
        changed = False
        for i in range(len(pts)):
            a, b, c = pts[i - 1], pts[i], pts[(i + 1) % len(pts)]
            if abs((b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])) < 1e-12:
                pts.pop(i)
                changed = True
                break
    return pts


def _inside(p, a, b, c):
    def side(u, v, w):
        return (v[0] - u[0]) * (w[1] - u[1]) - (w[0] - u[0]) * (v[1] - u[1])
    return side(a, b, p) >= 0 and side(b, c, p) >= 0 and side(c, a, p) >= 0


def triangulate(points):
    """Triangles (index triples) covering a simple counter-clockwise polygon, by ear clipping."""
    left, triangles = list(range(len(points))), []
    while len(left) > 3:
        for k in range(len(left)):
            i, j, n = left[k - 1], left[k], left[(k + 1) % len(left)]
            a, b, c = points[i], points[j], points[n]
            convex = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1]) > 0
            if convex and not any(_inside(points[m], a, b, c) for m in left if m not in (i, j, n)):
                triangles.append((i, j, n))
                left.pop(k)
                break
        else:  # nothing clipped: the rest is degenerate, closed as a fan
            triangles += [(left[0], left[m], left[m + 1]) for m in range(1, len(left) - 1)]
            return triangles
    return triangles + [tuple(left)]


def prism(points, height, z0=0.0):
    """The outline extruded up by `height` from `z0`, as a closed mesh."""
    pts = _clean(points)
    n = len(pts)
    vertices = [[x, y, z0] for x, y in pts] + [[x, y, z0 + height] for x, y in pts]
    faces = [[c, b, a] for a, b, c in triangulate(pts)] + [[a + n, b + n, c + n] for a, b, c in triangulate(pts)]
    faces += [[i, (i + 1) % n, (i + 1) % n + n, i + n] for i in range(n)]
    return {"vertices": vertices, "faces": faces}


def _wall(a, b, height, wall):
    """A plate standing on the edge a-b, `wall` thick towards the inside of a counter-clockwise outline."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    length = (dx * dx + dy * dy) ** 0.5
    nx, ny = -dy / length * wall, dx / length * wall
    ring = [(a[0], a[1]), (b[0], b[1]), (b[0] + nx, b[1] + ny), (a[0] + nx, a[1] + ny)]
    return prism(ring, height)


def tub(points, height, wall, floor=True):
    """A tray part from its plan outline: a floor `wall` thick (unless `floor` is False) and walls of `height` on every edge."""
    pts = _clean(points)
    parts = [prism(pts, wall)] if floor else []
    parts += [_wall(a, b, height, wall) for a, b in zip(pts, pts[1:] + pts[:1]) if a != b]
    vertices, faces = [], []
    for m in parts:
        shift = len(vertices)
        vertices.extend(m["vertices"])
        faces.extend([[i + shift for i in f] for f in m["faces"]])
    return {"vertices": vertices, "faces": faces}


def standing(points, depth):
    """The outline of a front view (x across, second coordinate up) extruded along y by `depth`."""
    flat = prism(points, depth)
    return {"vertices": [[x, z, y] for x, y, z in flat["vertices"]], "faces": [list(reversed(f)) for f in flat["faces"]]}


def pairs(flat):
    """[x0, y0, x1, y1, ...] as [(x0, y0), (x1, y1), ...]."""
    return list(zip(flat[0::2], flat[1::2]))
