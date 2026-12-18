"""Pure layout of multi-line diagrams: each circuit is a column of conductors under a busbar made of one line per conductor.

Coordinates are paper millimetres, origin upper left, y down. A symbol is placed by its first upper port.
"""
from drawingharness.core.errors import DiagramError
from drawingharness.shared.diagrams import terminals
from drawingharness.shared.diagrams.devices import by_circuit
from drawingharness.shared.diagrams.scene import Line, Page, Place, Text


def columns_per_page(zone_width_mm, layout):
    """How many circuit columns fit across the free zone."""
    return max(1, int((zone_width_mm - 2 * layout.margin_mm) // layout.circuit_pitch_mm))


def pole_count(circuit, single_phase, three_phase):
    return three_phase if circuit["phases"] == 3 else single_phase


def _symbol(mapping_value, poles, available):
    """The symbol id for a pole count, or None when the library has none for it."""
    found = mapping_value.format(poles=poles)
    return found if found in available else None


def _check_pitch(symbol_id, data, layout):
    """The top ports of a symbol are spaced like the busbar lines: otherwise the conductors would not meet them."""
    xs = sorted(x for name, (x, _) in data[symbol_id]["ports"].items() if name.startswith("top_"))
    gaps = {round(b - a, 3) for a, b in zip(xs, xs[1:])}
    if gaps and gaps != {round(layout.conductor_pitch_mm, 3)}:
        raise DiagramError(f"{symbol_id}: its ports are {sorted(gaps)} mm apart and the conductor pitch is {layout.conductor_pitch_mm} mm")


def bus_lines(circuit, poles, bus_count):
    """Index of the busbar line each conductor of a circuit taps: the phases of a three-phase circuit, or its phase and the neutral."""
    if circuit["phases"] == 3:
        return list(range(poles))
    if bus_count < 4:
        raise DiagramError(f"circuit {circuit['id']}: a single-phase circuit needs a neutral line and the board has {bus_count} lines")
    phase = str(circuit.get("phase", ""))
    if len(phase) != 2 or phase[0] != "L" or phase[1] not in "123":
        raise DiagramError(f"circuit {circuit['id']}: phase {phase!r} is not L1, L2 or L3")
    return [int(phase[1]) - 1, bus_count - 1]


def _protection(circuit, device, poles, data, mapping, available, layout):
    """Symbols of the protection, in order: with a residual-current function an RCBO or the device and an RCCB, when the
    library draws them for these poles; otherwise the device alone."""
    residual = [_symbol(t, poles, available) for t in mapping["with_residual_current"][device["type"]]] if device.get("rcd_ma") else []
    symbols = residual if residual and None not in residual else [_symbol(mapping["protection"][device["type"]], poles, available)]
    if None in symbols:
        raise DiagramError(f"circuit {circuit['id']}: no multi-line symbol for {device['type']} with {poles} poles")
    for symbol in symbols:
        _check_pitch(symbol, data, layout)
    return symbols


def _column(circuit, x0, bus_y, taps, device, cable, data, mapping, available, layout, limit_y):
    """Items of one circuit: taps from the busbar lines, protection, conductors, load and label."""
    pitch, poles, bus_count = layout.conductor_pitch_mm, len(taps), taps[-1] + 1
    top = bus_y + max(bus_count, poles) * pitch + layout.tap_mm
    items = [Line(x0 + j * pitch, bus_y + k * pitch, x0 + j * pitch, top) for j, k in enumerate(taps)]
    y = top
    if device:
        for symbol in _protection(circuit, device, poles, data, mapping, available, layout):
            items.append(Place("protection", symbol, x0, y, {**device, "phases": circuit["phases"]}))
            y += next(p[1] for n, p in data[symbol]["ports"].items() if n.startswith("bottom_"))
    end = y + layout.conductor_length_mm
    items += [Line(x0 + j * pitch, y, x0 + j * pitch, end) for j in range(poles)]
    load = _symbol(mapping["load"][circuit["kind"]], poles, available) if circuit["kind"] in mapping["load"] else None
    if load:
        items.append(Place("load", load, x0, end, circuit))
        end += data[load]["height"]
    label_y = end + layout.label_gap_mm
    if label_y > limit_y:
        raise DiagramError(f"circuit {circuit['id']}: its column needs {label_y:g} mm and the free zone ends at {limit_y:g} mm")
    label = f"{circuit['description']} ({cable})" if cable else circuit["description"]
    items.append(Text(x0 + (poles - 1) * pitch / 2, label_y, layout.text_height_mm, label))
    return items


def plan_board(board, circuits, devices, feeders, data, available, mapping, zone, layout, poles_of, bus_count):
    """Pages of one board. ``poles_of`` maps a circuit to its pole count; ``data`` maps symbol ids to ``{"ports", "height"}``."""
    by_device = by_circuit(devices)[0]  # the device fed from outside the circuit, not one at the foot of the machine
    cables = {f["circuit"]: f"{f['section_mm2']:g} mm² {f['material']}" for f in feeders}
    per_page = columns_per_page(zone["width_mm"], layout)
    groups = [circuits[i:i + per_page] for i in range(0, len(circuits), per_page)] or [[]]
    top = zone["y_mm"] + layout.margin_mm + 2 * layout.text_height_mm
    limit = zone["y_mm"] + zone["height_mm"] - layout.margin_mm
    return [_page(board, n, len(groups), g, (by_device, cables, data, available, mapping), zone, layout, (poles_of, bus_count), top, limit)
            for n, g in enumerate(groups, start=1)]


def _page(board, number, total, group, context, zone, layout, poles, top, limit):
    by_device, cables, data, available, mapping = context
    poles_of, bus_count = poles
    left = zone["x_mm"] + layout.margin_mm
    items = [Text(left, top - layout.text_height_mm, layout.text_height_mm, board["name"], "start")]
    if group:
        for k in range(bus_count):
            y = top + k * layout.conductor_pitch_mm
            items.append(Line(left - layout.margin_mm / 2, y, left + len(group) * layout.circuit_pitch_mm - layout.margin_mm / 2, y))
    for i, c in enumerate(group):
        taps = bus_lines(c, poles_of(c), bus_count)
        items += _column(c, left + i * layout.circuit_pitch_mm, top, taps, by_device.get(c["id"]), cables.get(c["id"]), data, mapping, available, layout, limit)
    return Page(board["id"], number, total, tuple(c["id"] for c in group), terminals.cut_at_terminals(items, terminals.spans(data)))
