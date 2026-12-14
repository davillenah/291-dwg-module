"""Texts of the diagram labels: the values of each circuit as the label slots of the symbols show them, in the language of the run."""
from drawingharness.core.formatting import compact


def _a(value):
    return f"{compact(value)} A"


def protection_slots(v):
    """Label slots of a protection device: tag, poles, curve and rating, breaking capacity, residual current."""
    slots = {"tag": v["id"], "poles": f"{v['phases']}P", "rated_current": _a(v["in_a"]), "breaking_capacity": f"{compact(v['icu_ka'])} kA"}
    if v.get("curve"):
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


def slots_for(kind, values):
    """Slot texts for a placed symbol; ``kind`` is ``protection``, ``cable`` or ``load``."""
    if kind == "protection":
        return protection_slots(values)
    return cable_slots(values) if kind == "cable" else load_slots(values)
