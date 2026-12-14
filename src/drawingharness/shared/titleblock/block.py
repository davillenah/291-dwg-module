"""The IRAM 4508 title block (fig. 2, 175 x 51 mm) and the list of modifications (fig. 3) that sits on top of it.

Coordinates are in mm from the upper left corner of each block. The rows and text heights come from the
``title-block-fig-2-layout`` table of the standard, the columns from ``title-block-columns``.
"""


def _iso_symbol(canvas, x, y, pen):
    """Projection method symbol (IRAM 4501): truncated cone and two circles on an axis."""
    canvas.polygon("block", [(x, y - 1.3), (x + 5, y - 2.6), (x + 5, y + 2.6), (x, y + 1.3)], pen)
    for radius in (2.6, 1.3):
        canvas.circle("block", x + 10.5, y, radius, pen)
    canvas.line("block", x - 1, y, x + 14.5, y, pen)


def _signatures(canvas, spec, labels, c):
    """Date / name and drawn / checked / approved rows (cell 5)."""
    height, rows, legend = spec.layout["signature_height"], spec.layout["signature_rows"], spec.legend_height_mm
    step, sizes, pens = height / rows, spec.layout["text_heights"], spec.pens
    for k in range(1, rows):
        canvas.line("block", c[1], k * step, c[4], k * step, pens["fine"])
    for x in (c[2], c[3]):
        canvas.line("block", x, 0, x, height, pens["fine"])
    canvas.text("block_text", c[2] + 0.5, step - 1.1, labels["date"], legend)
    canvas.text("block_text", c[3] + 0.6, step - 1.1, labels["name"], legend)
    for k, (role, label) in enumerate((("drawn", "drawn_by"), ("checked", "checked_by"), ("approved", "approved_by")), start=2):
        canvas.text("block_text", c[1] + 0.8, k * step - 1.1, labels[label], legend)
        canvas.text("block_var", c[2] + 0.5, k * step - 1.1, "", sizes["date_name"], key=f"{role}_date")
        canvas.text("block_var", c[3] + 0.6, k * step - 1.1, "", sizes["date_name"], key=f"{role}_name")


def _client(canvas, spec, c):
    height = spec.layout["signature_height"]
    canvas.line("block", c[4], 0, c[4], height, spec.pens["cell"])
    canvas.text("block_var", (c[4] + c[5]) / 2, 10, "", spec.layout["text_heights"]["client"], "middle", key="client")
    canvas.line("block", c[1], height, c[5], height, spec.pens["cell"])


def _scale_and_tolerance(canvas, spec, labels, c, total):
    lay, pens, legend, sizes = spec.layout, spec.pens, spec.legend_height_mm, spec.layout["text_heights"]
    canvas.line("block", c[2], lay["signature_height"], c[2], total, pens["fine"])
    for y in (lay["scale_bottom"], lay["tolerance_top"]):
        canvas.line("block", c[1], y, c[2], y, pens["fine"])
    middle = (c[1] + c[2]) / 2
    canvas.text("block_text", c[1] + 0.8, 19.6, labels["scale"], legend)
    canvas.text("block_var", middle, 25.8, "", sizes["scale"], "middle", key="scale")
    _iso_symbol(canvas, c[1] + 3.5, 32.5, pens["fine"])
    canvas.text("block_text", c[1] + 0.8, lay["tolerance_top"] + 3.2, labels["tolerance"], legend)
    canvas.text("block_text", c[1] + 0.8, total - 1.5, labels["roughness"], legend)
    canvas.text("block_var", middle, 45.2, "", sizes["tolerance"], "middle", key="tolerance")
    canvas.text("block_var", c[1] + 9, total - 1.5, "", sizes["roughness"], key="roughness")


def _title_and_right_column(canvas, spec, c, total):
    sizes, pens = spec.layout["text_heights"], spec.pens
    rows = spec.layout["right_column_rows"]
    first = spec.layout["signature_height"]
    canvas.text("block_var", (c[2] + c[5]) / 2, first + 15, "", sizes["title"], "middle", key="title")
    canvas.text("block_var", (c[2] + c[5]) / 2, first + 24, "", sizes["title_2"], "middle", key="title_2")
    canvas.line("block", c[5], 0, c[5], total, pens["cell"])
    for y in rows:
        canvas.line("block", c[5], y, c[6], y, pens["cell"])
    middle = (c[5] + c[6]) / 2
    canvas.text("block_var", middle, 10.5, "", sizes["company"], "middle", key="company")
    canvas.text("block_var", middle, rows[0] + 11, "", sizes["drawing_number"], "middle", key="drawing_number")
    canvas.text("block_var", middle, rows[1] + 5.5, "", sizes["issue"], "middle", key="issue")
    canvas.text("block_var", middle, rows[2] + 5.5, "", sizes["replaces"], "middle", key="replaces")


def draw_title_block(canvas, spec, labels):
    """Fig. 2: outline 0.8, cell limits 0.4, subdivisions 0.2."""
    c, width, total = spec.columns, spec.block["width"], spec.block["height"]
    canvas.rect("block", 0, 0, width, total, spec.pens["outline"])
    canvas.line("block", c[1], 0, c[1], total, spec.pens["cell"])
    canvas.text("block_var", 1.5, 5, "", spec.layout["text_heights"]["notes"], key="notes")
    _signatures(canvas, spec, labels, c)
    _client(canvas, spec, c)
    _scale_and_tolerance(canvas, spec, labels, c, total)
    _title_and_right_column(canvas, spec, c, total)


def draw_modifications(canvas, spec):
    """Fig. 3: a strip of 175 x 21.5 on top of the title block; the right part holds the own drawing number."""
    c, width, height, pens = spec.columns, spec.block["width"], spec.block["modifications_height"], spec.pens
    split = c[spec.layout["modifications_split_column"]]
    canvas.line("mods", 0, 0, width, 0, pens["cell"])
    for x in (0, width):
        canvas.line("mods", x, 0, x, height, pens["outline"])
    canvas.line("mods", 0, height, width, height, pens["outline"])
    canvas.line("mods", split, 0, split, height, pens["cell"])
    canvas.text("mods_var", (split + width) / 2, 13, "", spec.layout["text_heights"]["own_number"], "middle", key="own_number")
