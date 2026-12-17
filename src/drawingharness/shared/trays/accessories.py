"""More parts of the tray system as 3D meshes: carriage bolt, cover retainer bolt, clamps (suspension, fixing,
grounding), universal mounting plate, adjustable wall bracket, lateral splice plate and articulated union.
Pure geometry in metres like `hardware`: every part lies along +x from the origin (plates in the y-z plane).
"""
from drawingharness.shared.trays.hardware import block, bolt, moved, prism, shank
from drawingharness.shared.trays.solid import hole_cell, join


def _standing(mesh):
    """A part made along x, turned to stand along z (a pin or a stud)."""
    return {"vertices": [[v[2], v[1], v[0]] for v in mesh["vertices"]], "faces": mesh["faces"]}


def carriage_bolt(q, diameter, pitch=0.0):
    """A carriage bolt: a low round head, a square neck under it and the shank."""
    head = prism(q["carriage_head_m"] / 2, q["carriage_head_h_m"], int(q["sides"]))
    neck = block((q["carriage_head_h_m"] + diameter / 4, 0.0, 0.0), (diameter / 2, diameter, diameter))
    return join(head, neck, shank(q, diameter / 2, q["carriage_head_h_m"] + diameter / 2, pitch))


def retainer_bolt(q, pitch=0.0):
    """The bolt that holds a cover: a wide flat head and the shank."""
    x0 = q["washer_t_m"] * 2
    head = prism(q["retainer_head_m"] / 2, x0, int(q["sides"]))
    return join(head, shank(q, q["bolt_m"] / 2, x0, pitch))


def _plate(q, width, height, holes):
    """A flat plate in the y-z plane with `holes` round holes in a row, solid between them."""
    vertices, faces = [], []
    size = width / max(holes, 1)
    axes = ((0.0, 1.0, 0.0), (0.0, 0.0, 1.0), (1.0, 0.0, 0.0))
    for k in range(max(holes, 1)):
        hole_cell(vertices, faces, (0.0, -width / 2 + (k + 0.5) * size, 0.0), axes, (size, height), q["mount_hole_m"])
    return {"vertices": vertices, "faces": faces}


def mounting_plate(q):
    return _plate(q, q["plate_m"], q["plate_m"], 2)


def lateral_splice(q, depth):
    return _plate(q, q["splice_len_m"], depth * 0.7, 4)


def suspension_clamp(q):
    """A U strap that hooks over the flange, and the stud that goes up to the rod."""
    t, w = q["clamp_t_m"], q["clamp_w_m"]
    strap = join(block((0.0, 0.0, 0.0), (w, w, t)), block((0.0, -w / 2 + t / 2, w / 2), (w, t, w)),
                 block((0.0, w / 2 - t / 2, w / 2), (w, t, w)))
    return join(strap, moved(_standing(prism(q["rod_m"] / 2, q["washer_d_m"], int(q["sides"]))), 0.0, 0.0, t / 2))


def fixing_clamp(q):
    """An L strap with the bolt that holds it down."""
    t, w = q["clamp_t_m"], q["clamp_w_m"]
    return join(block((0.0, 0.0, 0.0), (w * 2, w, t)), block((-w + t / 2, 0.0, w / 2), (t, w, w)),
                moved(_standing(bolt(q)), w / 2, 0.0, t / 2))


def grounding_clamp(q):
    """The block with its clamping bolt."""
    b = q["ground_block_m"]
    return join(block((0.0, 0.0, 0.0), (b, b, b)), moved(_standing(bolt(q)), 0.0, 0.0, b / 2))


def adjustable_bracket(q, width, reach, arm=0.04):
    """A wall bracket whose arm slides on a slotted backplate (two halves with a gap) so its height can be set."""
    length = reach + width / 2
    gap, slot, plate = q["adj_slot_m"], q["adj_slot_len_m"], q["plate_m"]
    halves = [block((reach - q["plate_thick_m"] / 2, s * (gap / 2 + (plate - gap) / 4), -slot / 2),
                    (q["plate_thick_m"], (plate - gap) / 2, slot + 0.1)) for s in (-1, 1)]
    return join(block((reach - length / 2, 0.0, -arm / 2), (length, arm, arm)), *halves)


def articulated_union(q, depth):
    """Two stretches joined by a plate at each side and the pin they turn on."""
    w, gap = q["union_plate_m"], q["union_gap_m"]
    plates = [block((s * (w / 2 + gap / 2), 0.0, 0.0), (w, q["splice_thick_m"], depth * 0.7)) for s in (-1, 1)]
    pin = _standing(prism(q["union_pin_m"] / 2, depth * 0.7, int(q["sides"])))
    return join(*plates, moved(pin, 0.0, 0.0, -depth * 0.35))
