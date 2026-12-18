"""Texts of the diagram labels: the values of each circuit as the label slots of the symbols show them, in the language of the run."""
from drawingharness.core.formatting import compact


def _a(value):
    return f"{compact(value)} A"


def protection_slots(v):
    """Label slots of a protection device: tag, poles, curve and rating, breaking capacity, residual current."""
    slots = {"tag": v["id"], "poles": f"{v['phases']}P"}
    if v.get("in_a"):
        slots["rated_current"] = _a(v["in_a"])
    if v.get("icu_ka"):
        slots["breaking_capacity"] = f"{compact(v['icu_ka'])} kA"
    if v.get("curve") and v.get("in_a"):
        slots["curve_rating"] = f"{v['curve']}{compact(v['in_a'])}"
    if v.get("rcd_ma"):
        slots["sensitivity"] = f"{compact(v['rcd_ma'])} mA"
    return slots


def cable_slots(v):
    """Label slots of the cable run: size and material, insulation."""
    parallel = f"{v['parallel']} × " if v.get("parallel", 1) > 1 else ""
    return {"tag": v["circuit"], "cable_spec": f"{parallel}{compact(v['section_mm2'])} mm² {v['material']}", "cable_insulation": v["insulation"]}


def load_slots(v):
    """Label slots of a load: tag, power, voltage and design current."""
    return {"tag": v["id"], "power_w": f"{compact(v['power_w'])} W", "power_kw": f"{compact(round(v['power_w'] / 1000, 3))} kW",
            "power_kva": f"{compact(round(v['power_w'] / 1000, 3))} kVA", "voltage": f"{compact(v['voltage_v'])} V",
            "current": _a(round(v["ib_a"], 2)), "rating": _a(round(v["ib_a"], 2)), "rated_current": _a(round(v["ib_a"], 2)),
            "power": f"{compact(round(v['power_w'] / 1000, 3))} kW"}


def table_cell(key, circuit, device, feeder):
    """The text of one cell of the table of circuits under a single-line diagram (CHG-014); empty when not known."""
    if key == "circuit":
        return circuit["id"]
    if key == "description":
        return circuit["description"]
    if key == "power_kw":
        return compact(round(circuit["power_w"] / 1000, 2))
    if key == "ib_a":
        return compact(round(circuit["ib_a"], 1))
    if key == "phases":
        return str(circuit["phases"])
    if key == "cable":
        return cable_slots(feeder)["cable_spec"] if feeder else ""
    if key == "length_m":
        return compact(feeder["length_m"]) if feeder and "length_m" in feeder else ""
    return f"{device['id']} {_a(device['in_a'])}" if device else ""


def slots_for(kind, values):
    """Slot texts for a placed symbol; ``kind`` is ``protection``, ``cable`` or ``load``."""
    if kind == "protection":
        return protection_slots(values)
    return cable_slots(values) if kind == "cable" else load_slots(values)
