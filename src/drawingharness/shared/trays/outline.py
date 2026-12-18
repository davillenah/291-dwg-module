"""Solids from a measured outline: a closed polygon of a view, extruded. Pure geometry in any one unit.

    prism(points, height)           the outline in plan (x, y), from z = 0 up to `height`
    tub(points, height, wall)       a tray part: a floor and walls of thickness `wall` standing on every edge of the outline
                                    (`floor=False`: the walls only, as the rails of a ladder part)
    standing(points, depth)         the outline of a front view (x across, z up), from y = 0 to `depth`
    clip_x(points, limit)           the part of a polygon with x at most `limit` (a straight cut short)
    overlap(a, b, eps)              whether two plan polygons share area (touching along an edge is not overlap)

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


def clip_x(points, limit):
    """The part of a polygon with x at most `limit` (Sutherland-Hodgman against one half-plane)."""
    out = []
    for a, b in zip(points, points[1:] + points[:1]):
        a_in, b_in = a[0] <= limit, b[0] <= limit
        if a_in:
            out.append(tuple(a))
        if a_in != b_in:
            t = (limit - a[0]) / (b[0] - a[0])
            out.append((limit, a[1] + (b[1] - a[1]) * t))
    return out


def _cross(o, a, b):
    return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])


def _segment_distance(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    span = dx * dx + dy * dy
    t = 0.0 if span == 0 else max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / span))
    return ((p[0] - a[0] - t * dx) ** 2 + (p[1] - a[1] - t * dy) ** 2) ** 0.5


def strictly_inside(p, ring, eps):
    """Whether `p` lies inside the polygon and farther than `eps` from its boundary."""
    edges = list(zip(ring, ring[1:] + ring[:1]))
    if any(_segment_distance(p, a, b) <= eps for a, b in edges):
        return False
    inside = False
    for a, b in edges:
        if (a[1] > p[1]) != (b[1] > p[1]) and p[0] < a[0] + (p[1] - a[1]) * (b[0] - a[0]) / (b[1] - a[1]):
            inside = not inside
    return inside


def _crossing(a, b, c, d, eps):
    """Whether the segments a-b and c-d cross each other at a point inside both (not at an end, not along)."""
    d1, d2, d3, d4 = _cross(c, d, a), _cross(c, d, b), _cross(a, b, c), _cross(a, b, d)
    scale = eps * max(abs(b[0] - a[0]) + abs(b[1] - a[1]), abs(d[0] - c[0]) + abs(d[1] - c[1]), 1e-12)
    return ((d1 > scale and d2 < -scale) or (d1 < -scale and d2 > scale)) and \
        ((d3 > scale and d4 < -scale) or (d3 < -scale and d4 > scale))


def _samples(ring):
    """Points that show the area of a polygon: its corners, the middles of its edges and of its triangles."""
    pts = _clean(ring)
    found = list(pts) + [((a[0] + b[0]) / 2, (a[1] + b[1]) / 2) for a, b in zip(pts, pts[1:] + pts[:1])]
    found += [tuple(sum(pts[k][j] for k in tri) / 3 for j in (0, 1)) for tri in triangulate(pts)]
    return found


def overlap(a, b, eps=1e-6):
    """Whether two plan polygons share area: their edges cross, or a point of one lies inside the other farther than
    `eps` from its edge. Polygons that only touch do not overlap."""
    edges_a, edges_b = list(zip(a, a[1:] + a[:1])), list(zip(b, b[1:] + b[:1]))
    if any(_crossing(p, q, r, s, eps) for p, q in edges_a for r, s in edges_b):
        return True
    return any(strictly_inside(p, b, eps) for p in _samples(a)) or any(strictly_inside(p, a, eps) for p in _samples(b))
