"""Pure layout of single-line diagrams: one column per circuit hanging from a busbar, paginated to fit the free zone.

Coordinates are paper millimetres, origin upper left, y down. A symbol is placed by its upper port.
"""
from drawingharness.core.errors import DiagramError
from drawingharness.shared.diagrams import terminals
from drawingharness.shared.diagrams.scene import Line, Page, Place, Text


def columns_per_page(zone_width_mm, layout):
    """How many circuit columns fit across the free zone."""
    return max(1, int((zone_width_mm - 2 * layout.margin_mm) // layout.circuit_pitch_mm))


def _chain(circuit, device, feeder, mapping):
    """Symbols hanging from the busbar, in order, each with the values its labels need. Missing mapping is an error."""
    try:
        chain = []
        if device:
            values = {**device, "phases": circuit["phases"]}
            residual = device.get("rcd_ma") and mapping["with_residual_current"][device["type"]]
            chain += [("protection", symbol, values) for symbol in residual or [mapping["protection"][device["type"]]]]
        if feeder:
            chain.append(("cable", mapping["cable"], feeder))
        chain.append(("load", mapping["load"][circuit["kind"]], circuit))
    except KeyError as error:
        raise DiagramError(f"circuit {circuit['id']}: no symbol is mapped for {error.args[0]!r}") from None
    return chain


def _column(circuit, chain, x, top_y, symbols, layout, limit_y):
    """Items of one circuit: the tap from the busbar, the chain of symbols joined port to port and the description."""
    items, y = [Line(x, top_y, x, top_y + layout.tap_mm)], top_y + layout.tap_mm
    for kind, symbol, values in chain:
        items.append(Place(kind, symbol, x, y, values))
        bottom = symbols[symbol].get("bottom")
        y += bottom[1] if bottom else symbols[symbol]["height"]
    label_y = y + layout.label_gap_mm
    if label_y > limit_y:
        raise DiagramError(f"circuit {circuit['id']}: its column needs {label_y:g} mm and the free zone ends at {limit_y:g} mm")
    items.append(Text(x, label_y, layout.text_height_mm, circuit["description"]))
    return items


def plan_board(board, circuits, devices, feeders, symbols, mapping, zone, layout):
    """Pages of one board. ``zone`` is ``{"x_mm", "y_mm", "width_mm", "height_mm"}``; ``symbols`` maps ids to port data."""
    by_device = {d["circuit"]: d for d in devices if d.get("circuit")}
    by_feeder = {f["circuit"]: f for f in feeders}
    per_page = columns_per_page(zone["width_mm"], layout)
    groups = [circuits[i:i + per_page] for i in range(0, len(circuits), per_page)] or [[]]
    bus_y = zone["y_mm"] + layout.margin_mm + 2 * layout.text_height_mm
    limit_y = zone["y_mm"] + zone["height_mm"] - layout.margin_mm
    return [_page(board, n, len(groups), group, by_device, by_feeder, symbols, mapping, zone, layout, bus_y, limit_y)
            for n, group in enumerate(groups, start=1)]


def _page(board, number, total, group, by_device, by_feeder, symbols, mapping, zone, layout, bus_y, limit_y):
    left = zone["x_mm"] + layout.margin_mm
    items = [Text(left, bus_y - layout.text_height_mm, layout.text_height_mm, board["name"], "start")]
    if group:
        right = left + len(group) * layout.circuit_pitch_mm
        items.append(Line(left, bus_y, right, bus_y))
    for i, circuit in enumerate(group):
        chain = _chain(circuit, by_device.get(circuit["id"]), by_feeder.get(circuit["id"]), mapping)
        items += _column(circuit, chain, left + (i + 0.5) * layout.circuit_pitch_mm, bus_y, symbols, layout, limit_y)
    return Page(board["id"], number, total, tuple(c["id"] for c in group), terminals.cut_at_terminals(items, terminals.spans(symbols)))


def unprotected(circuits, devices):
    """Ids of the circuits that have no protection device in the data."""
    covered = {d.get("circuit") for d in devices}
    return sorted(c["id"] for c in circuits if c["id"] not in covered)
