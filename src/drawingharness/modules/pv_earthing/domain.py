"""Pure layout of the earthing diagram of a photovoltaic installation. Paper millimetres, origin upper left, y down.

From the top: the earthing arrangement; one column per inverter with the frames of its part of the generator and the
inverter, each with its own conductor down to the equipotential bonding conductor; the board joins the same conductor,
and from the board the earthing conductor goes down to the earth electrode.
"""
from drawingharness.core.errors import DiagramError
from drawingharness.shared.diagrams.scene import Line, Page, Place, Text

FRAMES, INVERTER, ELECTRODE = "lv_pv_module", "lv_inverter", "lv_earth_pe"
SYMBOLS = (FRAMES, INVERTER, ELECTRODE)


def _bottom(symbols, symbol):
    port = symbols[symbol]["bottom"]
    return port[1] if port else symbols[symbol]["height"]


def page(inverters, symbols, zone, layout, header, labels):
    """The items of the one page. ``labels`` holds the wording of the bonding conductor, the earthing conductor and
    the board, already filled with the values of the design."""
    left, text, tap, pitch = zone["x_mm"] + layout.margin_mm, layout.text_height_mm, layout.tap_mm, layout.column_pitch_mm
    width = (inverters + 1) * pitch  # the board takes one more column
    if width > zone["width_mm"] - 2 * layout.margin_mm:
        raise DiagramError(f"{inverters} inverters and the board do not fit across the free zone")
    top = zone["y_mm"] + layout.margin_mm + 2 * text
    items = [Text(left + width / 2, top - text, text, header, "middle")]
    row = max(symbols[FRAMES]["height"], symbols[INVERTER]["height"])
    bus_y = top + row + 2 * tap
    drops = []
    for number in range(1, inverters + 1):
        base = left + (number - 1) * pitch
        for kind, symbol, x in (("frames", FRAMES, base + pitch / 4), ("inverter", INVERTER, base + 3 * pitch / 4)):
            items += [Place(kind, symbol, x, top, {"inverter": number}),
                      Line(x, top + _bottom(symbols, symbol), x, bus_y)]
            drops.append(x)
    board_x = left + inverters * pitch + pitch / 2
    items += [Text(board_x, top + row / 2, text, labels["board"], "middle"), Line(board_x, top + row / 2 + text, board_x, bus_y)]
    drops.append(board_x)
    electrode_y = bus_y + 3 * tap  # the electrode hangs from the board, where the main earthing terminal is
    items += [Line(min(drops), bus_y, max(drops), bus_y), Text(min(drops), bus_y + 1.5 * text, text, labels["bonding"], "start"),
              Line(board_x, bus_y, board_x, electrode_y), Text(board_x - text, bus_y + 2 * tap, text, labels["earthing"], "end"),
              Place("electrode", ELECTRODE, board_x, electrode_y, {})]
    bottom = electrode_y + symbols[ELECTRODE]["height"]
    if bottom + text > zone["y_mm"] + zone["height_mm"] - layout.margin_mm:
        raise DiagramError(f"the diagram needs {bottom + text:g} mm and the free zone ends earlier")
    return Page("PE", 1, 1, tuple(f"INV-{n}" for n in range(1, inverters + 1)), tuple(items))
