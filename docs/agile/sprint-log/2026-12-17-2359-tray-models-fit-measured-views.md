## 2026-12-17: every tray model fits its measured views (CHG-048)
The 507 own tray models are all solids that fit the views measured from the CAD library: plan, both ways round, and
height within 3 mm or 2 %, checked by a test over every model. 37 keep our parametric builders (straights of every
line, strut, the brackets that fit); 470 are built from the measured outline of their views, kept by our own codes in
`shared/trays/data/outlines.json` (no maker name or code): the mitred, short perforated bends, tees and crosses, the
branches, funnels, board entries, end reductions, ladder fittings as rails on their outline, covers and plates as
slabs, supports and fasteners as their side or front view standing. No part is left as a box. Found and fixed on
the way: fronts drawn turned gave a ladder tee 1039 mm high (now the height of the rail, 115 mm), the wire-mesh
builder added the wire outside the measured size, and outlines cut at a thin joint lost part of a branch.
