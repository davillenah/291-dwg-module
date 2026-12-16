"""Authors the DXF blocks of the NFPA 170 fire alarm symbols (tables 8.2 to 8.5) that the library does not have yet.

The standard prints its symbols as pictures; each one is redrawn here from basic shapes (rectangle, hexagon, circle,
triangle) and its letters. The tool only creates a DXF that is missing and adds its catalogue record: once written, the
DXF is the master (ADR 0008) and whoever changes a symbol edits the DXF and runs ``python harness.py symbols sync``,
which writes the SVG. Run:  python tools/author_nfpa170_symbols.py   then   python harness.py symbols sync
"""
import json
import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / "src" / "drawingharness" / "shared" / "symbols" / "library" / "plan-fire-symbol"
PREFIX = "291_F_PLAN_NFPA170_"
SOURCE = "NFPA 170 (2024), redrawn from the picture of the table"
WHITE = 16777215
BLACK = 0
H, SUB = 2.5, 1.8  # text heights of the letters inside a shape and of a subscript beside it
R = 3.2  # circumradius of the hexagon of detectors and modules
BOX_H = 5.0
DASH = "SVG_0p6_0p4"
WEIGHT = 18  # lineweight in hundredths of a millimetre, thin enough for symbols a few millimetres wide
MARGIN = 0.3


# ---------------------------------------------------------------- primitives (DXF axes: y up, origin at the centre)
def line(x1, y1, x2, y2, dashed=False):
    return ("LINE", dict(x1=x1, y1=y1, x2=x2, y2=y2, dashed=dashed))


def poly(points, closed=True):
    return ("LWPOLYLINE", dict(points=points, closed=closed))


def circle(cx, cy, r):
    return ("CIRCLE", dict(cx=cx, cy=cy, r=r))


def arc(cx, cy, r, a0, a1):
    return ("ARC", dict(cx=cx, cy=cy, r=r, a0=a0, a1=a1))


def fill(points, colour=BLACK):
    return ("HATCH", dict(points=points, colour=colour))


def text(x, y, content, height=H, anchor="middle"):
    return ("TEXT", dict(x=x, y=y, content=content, height=height, anchor=anchor))


def slot(key, x, y, default, height=SUB, anchor="start"):
    return ("ATTDEF", dict(key=key, x=x, y=y, default=default, height=height, anchor=anchor))


def ring(cx, cy, r, n=32):
    return [(cx + r * math.cos(2 * math.pi * k / n), cy + r * math.sin(2 * math.pi * k / n)) for k in range(n)]


def disc(cx, cy, r):
    return fill(ring(cx, cy, r))


def centred(x, y, content, height=H):
    """Letters centred on (x, y): the baseline sits 0.35 of the height below."""
    return text(x, y - 0.35 * height, content, height)


def hexagon_points(cx=0.0, cy=0.0, r=R):
    return [(cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a))) for a in range(0, 360, 60)]


def box_width(code, height=H):
    return max(BOX_H, 0.68 * height * len(code) + 1.6)


# ---------------------------------------------------------------- families
def sub_at(x, y, label):
    return [text(x, y, label, SUB, "start")] if label else []


def box(code="", sub="", width=None, height=BOX_H):
    w = width or box_width(code)
    out = [poly([(-w / 2, -height / 2), (w / 2, -height / 2), (w / 2, height / 2), (-w / 2, height / 2)])]
    if code:
        out.append(centred(0, 0, code))
    return out + sub_at(w / 2 + 0.4, -height / 2 - 1.6, sub)


def hexagon(code="", sub="", cx=0.0, filled=False):
    out = [fill(hexagon_points(cx)) if filled else poly(hexagon_points(cx))]
    if code:
        out.append(centred(cx, 0, code, H if len(code) < 3 else 2.0))
    return out + sub_at(cx + R * 0.55, -R * 0.866 - 1.3, sub)


def flame(sub=""):
    return hexagon(sub=sub) + [poly([(-1.3, -1.0), (0, 1.4), (1.3, -1.0)], closed=False)]


def gas(sub="", stipple=False, cx=0.0):
    triangle = [(cx - 1.4, -1.1), (cx + 1.4, -1.1), (cx, 1.5)]
    out = hexagon(sub=sub, cx=cx, filled=True) + [fill(triangle, WHITE)]
    if stipple:
        out += [disc(cx + dx, dy, 0.16) for dx, dy in ((0, 0.7), (-0.4, 0), (0.4, 0), (-0.8, -0.7), (0, -0.7), (0.8, -0.7))]
    return out


def abort_box(code=""):
    """Abort and releasing stations: a square with a hood (an arc on a stem) above it."""
    return box(code) + [line(0, BOX_H / 2, 0, BOX_H / 2 + 1.2), arc(0, BOX_H / 2 + 1.2 - 3.0, 3.0, 55, 125)]


def station(code="", sub=""):
    return box(code, sub)


def open_triangle(y_apex):
    return poly([(-1.3, y_apex + 2.2), (1.3, y_apex + 2.2), (0, y_apex)])


def solid_triangle(y_apex):
    return fill([(-1.3, y_apex + 2.2), (1.3, y_apex + 2.2), (0, y_apex)])


def bell(sub, top="circle"):
    out = box("F")
    if top == "circle":
        out.append(circle(0, BOX_H / 2 + 0.9, 0.9))
    else:
        out.append(open_triangle(BOX_H / 2))
    return out + sub_at(BOX_H / 2 + 0.4, -BOX_H / 2 - 1.6, sub)


def rays(cx, cy, r0, r1):
    return [line(cx + r0 * math.cos(math.radians(a)), cy + r0 * math.sin(math.radians(a)),
                 cx + r1 * math.cos(math.radians(a)), cy + r1 * math.sin(math.radians(a))) for a in (45, 135, 225, 315)]


def wall_stem(y_top):
    return [line(0, y_top, 0, y_top - 2.6), line(-1.2, y_top - 2.6, 1.2, y_top - 2.6)]


def strobe(wall=False, letter="", candela=True):
    out = [circle(0, 0, 1.3)] + rays(0, 0, 1.3, 3.2)
    if letter:
        out.append(centred(0, 0, letter, 1.6))
    if wall:
        out += wall_stem(-1.3)
    return out + ([slot("candela", 2.4, 1.8, "CD")] if candela else [])


def crossed_box(centre_disc=False, letter=""):
    h = BOX_H / 2
    out = [poly([(-h, -h), (h, -h), (h, h), (-h, h)])]
    r = 1.0 if letter else 0.8
    for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1)):
        k = r / math.sqrt(2)
        out.append(line(sx * k, sy * k, sx * h, sy * h))
    if centre_disc:
        out.append(disc(0, 0, r))
    else:
        out.append(circle(0, 0, r))
    if letter:
        out.append(centred(0, 0, letter, 1.4))
    return out


def phone(sub=""):
    handset = [(-0.9, 1.6), (0.3, 1.6), (0.3, 0.9), (-0.2, 0.9), (-0.2, -0.9), (0.3, -0.9), (0.3, -1.6), (-0.9, -1.6)]
    return box(width=BOX_H) + [fill(handset)] + sub_at(BOX_H / 2 + 0.4, -BOX_H / 2 - 1.6, sub)


def valve(y=0.0):
    return [poly([(-3, y + 1.5), (3, y - 1.5), (3, y + 1.5), (-3, y - 1.5)])]


def handle(x, y):
    return [poly([(x, y), (x + 1.0, y), (x + 1.0, y + 1.0)], closed=False)]


def zigzag():
    pts = [(-4.0, 0.0), (-3.0, 0.0)] + [(-3.0 + 0.5 + k, 0.8 if k % 2 == 0 else -0.8) for k in range(6)] + [(3.0, 0.0), (4.0, 0.0)]
    return [poly(pts, closed=False)]


def arrow_head(x, y, direction):
    a = math.radians(direction)
    back = [(x - 1.0 * math.cos(a) + 0.4 * math.sin(a), y - 1.0 * math.sin(a) - 0.4 * math.cos(a)),
            (x - 1.0 * math.cos(a) - 0.4 * math.sin(a), y - 1.0 * math.sin(a) + 0.4 * math.cos(a))]
    return fill([(x, y)] + back)


# ---------------------------------------------------------------- the symbols: (id, drawing, english, spanish)
AGENTS = [("aerosol", "A", "Aerosol", "Aerosol"), ("co2", "CO₂", "Carbon dioxide", "Dióxido de carbono"),
          ("clean_agent", "CA", "Clean agent", "Agente limpio"), ("deluge", "DL", "Deluge fire sprinkler", "Rociadores de diluvio"),
          ("dry_chemical", "DC", "Dry chemical", "Polvo químico seco"), ("foam", "FO", "Foam", "Espuma"),
          ("halon", "HL", "Halon", "Halón"), ("hybrid", "HY", "Hybrid (water and inert gas) fire-extinguishing systems",
                                             "Sistemas híbridos de extinción (agua y gas inerte)"),
          ("preaction", "PRE", "Preaction", "Preacción"), ("water_mist", "WM", "Water mist", "Agua nebulizada"),
          ("wet_chemical", "WC", "Wet chemical", "Químico húmedo")]


def control_units():
    rows = [("basic_shape", box(width=8), "Control unit, basic shape", "Unidad de control, forma básica")]
    codes = [("ASDP", "Air sampling detection panel", "Panel de detección por aspiración"),
             ("AMP", "Amplifier rack", "Rack de amplificadores"),
             ("ARCM", "Area of refuge emergency communication system, master unit", "Comunicación de emergencia del área de refugio, unidad maestra"),
             ("ARCR", "Area of refuge emergency communication system, remote unit", "Comunicación de emergencia del área de refugio, unidad remota"),
             ("ACU", "Autonomous control unit", "Unidad de control autónoma"),
             ("AUX", "Auxiliary equipment panel", "Panel de equipos auxiliares"),
             ("BATT", "Battery cabinet", "Gabinete de baterías"),
             ("CRT", "Cathode ray tube", "Monitor de tubo de rayos catódicos"),
             ("HVAC", "Control panel for heating, ventilation, air conditioning, exhaust and stairwell pressurization",
              "Panel de control de calefacción, ventilación, aire acondicionado, extracción y presurización de escaleras"),
             ("DACR", "Digital alarm communicator receiver", "Receptor comunicador digital de alarmas"),
             ("DACT", "Digital alarm communicator transmitter", "Transmisor comunicador digital de alarmas"),
             ("ESR", "Elevator status/recall", "Estado y llamada de ascensores"),
             ("ECCU", "Emergency communications control unit", "Unidad de control de comunicaciones de emergencia"),
             ("FAA", "Fire alarm annunciator", "Anunciador de alarma de incendio"),
             ("FAC", "Fire alarm communicator", "Comunicador de alarma de incendio"),
             ("FACP", "Fire alarm control panel (legacy symbol for FACU)", "Panel de control de alarma de incendio (símbolo anterior de FACU)"),
             ("FACU", "Fire alarm control unit; a D subscript marks a dedicated unit", "Central de alarma de incendio; subíndice D si es dedicada"),
             ("FADC", "Fire alarm documentation cabinet", "Gabinete de documentación de alarma de incendio"),
             ("WKST", "Fire alarm system workstation", "Estación de trabajo del sistema de alarma"),
             ("FATC", "Fire alarm terminal cabinet", "Gabinete de borneras de alarma de incendio")]
    rows += [(c.lower(), box(c), en, es) for c, en, es in codes]
    rows.append(("tpr", box("TPR n"), "Fire alarm transponder; n = transponder number", "Transpondedor de alarma; n = número"))
    rows.append(("ffi", box("FFI"), "Firefighter interface", "Interfaz para bomberos"))
    rows.append(("fscp", box("FSCP", "xx"), "Fire suppression control panel (legacy symbol for FSCU); xx = suppression type",
                 "Panel de control de extinción (símbolo anterior de FSCU); xx = tipo de extinción"))
    rows.append(("fscu", box("FSCU", "xx"), "Fire suppression control unit; xx = suppression type",
                 "Unidad de control de extinción; xx = tipo de extinción"))
    more = [("GAP", "Graphic annunciator panel", "Panel anunciador gráfico"),
            ("LCD", "LCD annunciator/display", "Anunciador o pantalla LCD"),
            ("MFACU", "Master fire alarm control unit", "Central maestra de alarma de incendio")]
    rows += [(c.lower(), box(c), en, es) for c, en, es in more]
    rows.append(("nac", box("NAC n"), "Notification circuit power booster, extender panel; n = unit number",
                 "Fuente de refuerzo de circuitos de notificación; n = número de unidad"))
    w = 8.0
    hatch = [line(-w / 2 + k, -2.5, -w / 2 + k + 2.5, 2.5) for k in (0.0, 1.1, 2.2, 3.3, 4.4)]
    rows.append(("power_panel", box(width=w) + [line(-w / 2 + 0.0, -1.4, -w / 2 + 1.1, 2.5)] + hatch[1:],
                 "Power panel", "Tablero de alimentación"))
    more = [("PRE", "Preaction system/control unit", "Unidad de control de preacción"), ("PRN", "Printer", "Impresora"),
            ("PPCU", "Protected premises control unit (local)", "Unidad de control del local protegido"),
            ("PP", "Purge panel", "Panel de purga"), ("RP", "Relay panel", "Panel de relés"),
            ("RSFACU", "Releasing service fire alarm control unit", "Central de alarma con servicio de disparo"),
            ("MIC", "Remote voice evacuation microphone", "Micrófono remoto de evacuación por voz")]
    rows += [(c.lower(), box(c), en, es) for c, en, es in more]
    rows.append(("evac_amplifier", box("EVAC n"), "Remotely located evacuation amplifier cabinet",
                 "Gabinete remoto de amplificadores de evacuación"))
    more = [("SCP", "Smoke control panel", "Panel de control de humo"), ("SAP", "Sprinkler alarm panel", "Panel de alarma de rociadores"),
            ("UPS", "Uninterruptible power supply", "Fuente de alimentación ininterrumpida"),
            ("EVAC", "Voice evacuation control unit", "Unidad de control de evacuación por voz"),
            ("WCU", "Wireless control unit", "Unidad de control inalámbrica")]
    rows += [(c.lower(), box(c), en, es) for c, en, es in more]
    for key, sub, en, es in AGENTS:
        if key != "preaction":
            rows.append((f"rsfacu_{key}", box("RSFACU", sub), f"Releasing service control unit, {en.lower()}",
                         f"Central con servicio de disparo, {es.lower()}"))
    rows += [("faci", box("FACI"), "Fire alarm control interface", "Interfaz de control de alarma de incendio"),
             ("fpc", box("FPC"), "Fire pump controller", "Tablero de control de la bomba de incendio"),
             ("mns", box("MNS"), "Mass notification system interface", "Interfaz del sistema de notificación masiva"),
             ("ocu", box("OCU"), "Operating control unit", "Unidad de control de operación")]
    return [("control_unit_" + i, d, en, es) for i, d, en, es in rows]


def initiating():
    rows = [("abort_basic_shape", abort_box(), "Abort switch, basic shape", "Pulsador de aborto, forma básica"),
            ("abort_switch", abort_box("A"), "Abort switch", "Pulsador de aborto"),
            ("abort_aerosol", abort_box("AR"), "Aerosol release abort station", "Estación de aborto de descarga de aerosol")]
    for key, code, en, es in AGENTS:
        if key not in ("aerosol", "co2"):
            rows.append((f"release_{key}", abort_box(code), f"Releasing station, {en.lower()}", f"Estación de disparo, {es.lower()}"))
    rows.append(("manual_releasing_station", abort_box("M"), "Manual releasing station", "Estación de disparo manual"))
    rows += [("addressable_input_module", hexagon("AIM"), "Addressable input monitor module", "Módulo direccionable de entrada"),
             ("addressable_io_module", hexagon("AIO", "#"), "Addressable input/output module; # = number of inputs and outputs",
              "Módulo direccionable de entradas y salidas; # = cantidad"),
             ("addressable_output_module", hexagon("AOM"), "Addressable output control module", "Módulo direccionable de salida"),
             ("isolation_module", hexagon("IM"), "Isolation module", "Módulo aislador"),
             ("detector_basic_shape", hexagon(), "Automatic detection and supervisory devices, basic shape",
              "Dispositivos de detección automática y supervisión, forma básica"),
             ("flame_detector", flame("xx"), "Flame detector, basic shape; xx = detection type", "Detector de llama, forma básica; xx = tipo"),
             ("flame_uv_ir", flame("UV/IR"), "Combination ultraviolet/infrared flame detector", "Detector de llama combinado UV/IR"),
             ("flame_ir", flame("IR"), "Infrared flame detector", "Detector de llama infrarrojo"),
             ("flame_uv", flame("UV"), "Ultraviolet flame detector", "Detector de llama ultravioleta"),
             ("flame_visible", flame("VR"), "Visible radiation detector", "Detector de radiación visible"),
             ("gas_detector", gas("xx"), "Gas detector/sensor, basic shape; xx = gas type", "Detector de gas, forma básica; xx = gas"),
             ("gas_co2", gas("CO₂"), "Carbon dioxide detector", "Detector de dióxido de carbono"),
             ("gas_co", gas("CO"), "Carbon monoxide detector", "Detector de monóxido de carbono"),
             ("gas_fuel", gas("FG"), "Fuel gas detector", "Detector de gas combustible"),
             ("gas_hcl", gas("HCL"), "Hydrogen chloride detector", "Detector de cloruro de hidrógeno"),
             ("gas_methane", gas("CH₄"), "Methane detector", "Detector de metano"),
             ("gas_oxygen", gas("O₂", stipple=True), "Oxygen detector", "Detector de oxígeno"),
             ("heat_detector", hexagon("H", "xx"), "Heat detector/sensor, basic shape; xx = type", "Detector de temperatura, forma básica; xx = tipo"),
             ("heat_rate_fixed", hexagon("H", "R/F"), "Combination rate of rise/fixed temperature heat detector", "Detector termovelocimétrico y de temperatura fija"),
             ("heat_fixed", hexagon("H", "F"), "Fixed temperature heat detector", "Detector de temperatura fija"),
             ("heat_line", hexagon("H") + [line(R, 0, R + 4.0, 0), arrow_head(R + 4.0, 0, 0)], "Line type heat detector", "Detector de temperatura lineal"),
             ("heat_thermal", hexagon("H"), "Heat detector/sensor (thermal detection)", "Detector de temperatura (detección térmica)"),
             ("heat_rate_compensation", hexagon("H", "R/C"), "Rate compensation heat detector", "Detector de temperatura compensado"),
             ("heat_rate_of_rise", hexagon("H", "R"), "Rate of rise heat detector", "Detector termovelocimétrico"),
             ("end_of_line_capacitor", box("EOL", "C"), "End of line device, capacitor", "Fin de línea, capacitor"),
             ("end_of_line_diode", box("EOL", "D"), "End of line device, diode", "Fin de línea, diodo"),
             ("end_of_line_relay", box("EOL", "Rl"), "End of line device, relay", "Fin de línea, relé"),
             ("end_of_line_resistor", box("EOL", "Re"), "End of line device, resistor", "Fin de línea, resistencia")]
    switches = [("flow_switch", "WF", "Flow detector/switch", "Detector o interruptor de flujo"),
                ("high_temperature_switch", "HT", "High temperature switch", "Interruptor de alta temperatura"),
                ("level_switch", "LS", "Level detector/switch", "Detector o interruptor de nivel"),
                ("low_temperature_switch", "LT", "Low temperature switch", "Interruptor de baja temperatura"),
                ("main_reserve", "MR", "Main/reserve", "Principal y reserva"),
                ("maintenance_switch", "MD", "Maintenance/disconnect switch", "Interruptor de mantenimiento o desconexión"),
                ("output_relay", "RL", "Non-addressable output relay", "Relé de salida no direccionable"),
                ("pressure_switch", "PS", "Pressure detector/switch", "Detector o interruptor de presión")]
    rows += [(i, box(c), en, es) for i, c, en, es in switches]
    ellipse = [(2.6 * math.cos(2 * math.pi * k / 32), 3.6 + 1.3 * math.sin(2 * math.pi * k / 32)) for k in range(32)]
    rows.append(("solenoid_valve", valve() + [line(0, 0, 0, 2.3), poly(ellipse), centred(0, 3.6, "SOV", 1.8)],
                 "Solenoid valve", "Válvula solenoide"))
    rows.append(("supervised_solenoid_valve", valve() + [line(0, 0, 0, 2.0)]
                 + [poly(hexagon_points(0, 2.0 + R * 0.866)), centred(0, 2.0 + R * 0.866, "SOV", 1.8)],
                 "Supervised solenoid valve", "Válvula solenoide supervisada"))
    rows.append(("surge_suppressor", box("SS"), "Surge suppressor", "Supresor de sobretensiones"))
    rows.append(("temperature_supervisory_switch", box("TSS"), "Temperature supervisory switch", "Interruptor de supervisión de temperatura"))
    rows.append(("transfer_switch_automatic", [fill(hexagon_points())] + handle(R * 0.5, R * 0.866 - 0.6) + sub_at(R * 0.55, -R * 0.866 - 1.3, "ATS"),
                 "Automatic transfer switch with handle", "Conmutador de transferencia automática con manija"))
    rows.append(("transfer_switch_manual", box(width=BOX_H) + handle(BOX_H / 2, 1.0) + sub_at(BOX_H / 2 + 0.4, -BOX_H / 2 - 1.6, "MTS"),
                 "Manual transfer switch with handle", "Conmutador de transferencia manual con manija"))
    rows.append(("valve_supervisory_switch", box("VS"), "Valve supervisory switch", "Interruptor de supervisión de válvula"))
    body = [poly([(-3, -3.5), (3, -3.5), (3, -0.5), (-3, -0.5)]), line(-3, -3.5, 3, -0.5), line(-3, -0.5, 3, -3.5),
            line(0, -2.0, 0, -0.5)]
    rows.append(("valve_integral_supervisory_switch", body + [poly([(-1.9, -0.5), (1.9, -0.5), (1.9, 2.5), (-1.9, 2.5)]),
                                                             centred(0, 1.0, "VS", 2.0)],
                 "Valve with integral supervisory switch", "Válvula con interruptor de supervisión incorporado"))
    rows.append(("water_detector", hexagon("W"), "Water detector", "Detector de agua"))
    rows.append(("manual_station_basic_shape", box(width=BOX_H), "Manual station, basic shape", "Estación manual, forma básica"))
    for key, code, en, es in AGENTS:
        rows.append((f"manual_station_{key}", station(code), f"Manual station, {en.lower()}", f"Estación manual, {es.lower()}"))
        if key == "deluge":
            rows.append(("manual_station_drill_key", station("DK"), "Manual station, drill key", "Estación manual, llave de simulacro"))
        if key == "dry_chemical":
            rows.append(("manual_station_master_box", station("MB"), "Fire alarm master box", "Caja maestra de alarma de incendio"))
        if key == "preaction":
            rows.append(("pull_station", station("F"), "Pull station/fire alarm box", "Pulsador manual de alarma de incendio"))
    smoke = [("smoke_detector", "", "Smoke detector/sensor, basic shape (orientation not to be changed)",
              "Detector de humo, forma básica (no cambiar la orientación)"),
             ("smoke_air_sampling", "AS", "Air sampling smoke detector", "Detector de humo por aspiración"),
             ("smoke_in_duct", "ID", "In duct smoke detector", "Detector de humo en conducto"),
             ("smoke_ionization", "I", "Ionization smoke detector", "Detector de humo iónico"),
             ("smoke_photoelectric", "P", "Photoelectric smoke detector", "Detector de humo fotoeléctrico"),
             ("smoke_relay_base", "R", "Smoke detector with relay base", "Detector de humo con base con relé")]
    rows += [(i, hexagon("S", s), en, es) for i, s, en, es in smoke]
    pair = hexagon("S") + hexagon("H", "R", cx=2 * R)
    rows.append(("smoke_heat_co", pair + gas("CO", cx=4 * R), "Smoke/heat/carbon monoxide detector",
                 "Detector combinado de humo, temperatura y monóxido de carbono"))
    rows.append(("smoke_heat", pair, "Smoke/heat detector/sensor combination", "Detector combinado de humo y temperatura"))
    rows.append(("smoke_alarm", hexagon("SS"), "Smoke alarm (single station)", "Alarma de humo autónoma"))
    rows += [("smoke_beam_receiver", hexagon("S", "BR"), "Beam smoke detector, receiver", "Detector de humo por haz, receptor"),
             ("smoke_beam_transmitter", hexagon("S", "BT"), "Beam smoke detector, transmitter", "Detector de humo por haz, emisor"),
             ("smoke_typed", hexagon("S", "xx"), "Smoke detector/sensor; xx = type", "Detector de humo; xx = tipo")]
    top = R * 0.866
    rows.append(("smoke_duct", hexagon("S") + [line(-0.4, top, -0.4, top + 2.4, dashed=True), line(0.4, top, 0.4, top + 1.0)],
                 "Smoke detector/sensor for duct", "Detector de humo para conducto"))
    rows.append(("smoke_sounder_base", hexagon("S", "SB"), "Smoke detector with sounder base", "Detector de humo con base sonora"))
    return rows


def notification():
    top = BOX_H / 2
    rows = [("audible_basic_shape", box(width=BOX_H) + [open_triangle(top)], "Audible appliance, basic shape", "Aparato audible, forma básica"),
            ("bell_single_stroke", bell("SS"), "Bell, single stroke", "Campana de golpe único"),
            ("bell_trouble", bell("T"), "Bell, trouble", "Campana de avería"),
            ("bell_vibrating", bell("V"), "Bell, vibrating", "Campana vibrante"),
            ("ceiling_mount_indicator", [disc(0, 0, 0.9)] + rays(0, 0, 1.3, 3.0) + [text(2.4, 1.8, "RI", SUB, "start")],
             "Ceiling mount indicator", "Indicador para techo"),
            ("chime", bell("C"), "Chime", "Carillón"),
            ("chime_electronic", bell("C", top="triangle"), "Chime, electronic", "Carillón electrónico"),
            ("horn_visible", crossed_box() + [open_triangle(top), slot("candela", -BOX_H / 2, top + 0.6, "CD", anchor="end")],
             "Combination horn/visible; CD = candela rating", "Combinación bocina y luz; CD = candelas"),
            ("speaker_visible", crossed_box() + [solid_triangle(top), slot("candela", -1.8, top + 0.6, "CD", anchor="end"),
                                                 slot("wattage", 1.8, top + 0.6, "1W")],
             "Combination speaker/visible; W = wattage, CD = candela rating", "Combinación altavoz y luz; W = vatios, CD = candelas"),
            ("gong", bell("G"), "Gong", "Gong"),
            ("horn", bell("H", top="triangle"), "Horn only", "Bocina"),
            ("mini_horn", bell("M", top="triangle"), "Mini-horn", "Minibocina"),
            ("remote_alarm_test_switch", crossed_box(centre_disc=True) + [text(top + 0.8, -0.9, "RTS", H, "start")],
             "Remote alarm indicating and test switch", "Indicador remoto de alarma con pulsador de prueba"),
            ("remote_indicator", [disc(0, 0, 1.1)] + rays(0, 0, 1.5, 3.2) + wall_stem(-1.1) + [text(2.4, 1.8, "RI", SUB, "start")],
             "Remote indicator", "Indicador remoto"),
            ("rotating_beacon", [circle(0, 0, 0.8)] + rays(0, 0, 1.2, 2.4) + [arc(0, 0, 3.4, 110, 170), arc(0, 0, 3.4, 290, 350),
                                                                               arrow_head(3.4 * math.cos(math.radians(110)), 3.4 * math.sin(math.radians(110)), 200),
                                                                               arrow_head(3.4 * math.cos(math.radians(350)), 3.4 * math.sin(math.radians(350)), 20)],
             "Rotating beacon", "Baliza giratoria"),
            ("speaker_ceiling", box("S", "C") + [solid_triangle(top), slot("wattage", 1.6, top + 0.6, ".5W")],
             "Speaker only, ceiling mount; denote wattage tap", "Altavoz para techo; indicar la derivación en vatios"),
            ("speaker_wall", box("S") + [solid_triangle(top), slot("wattage", 1.6, top + 0.6, ".5W")],
             "Speaker only, wall mount; denote wattage tap", "Altavoz para pared; indicar la derivación en vatios"),
            ("strobe_ceiling", strobe(), "Visible only (strobe), ceiling mount; CD = candela rating", "Luz estroboscópica para techo; CD = candelas"),
            ("strobe_wall", strobe(wall=True), "Visible only (strobe), wall mount; CD = candela rating", "Luz estroboscópica para pared; CD = candelas")]
    mass = crossed_box(letter="M") + [solid_triangle(top), slot("candela", 1.8, top + 0.6, "CD"),
                                      slot("wattage", -top - 0.4, -top, "W", anchor="end")]
    rows += [("ecs_speaker_visible_ceiling", mass + sub_at(top + 0.4, -top, "C"),
              "Emergency communication speaker/visible, ceiling mount", "Comunicación de emergencia, altavoz y luz para techo"),
             ("ecs_speaker_visible_wall", list(mass), "Emergency communication speaker/visible, wall mount",
              "Comunicación de emergencia, altavoz y luz para pared"),
             ("ecs_textual", [poly([(-4, -1.8), (4, -1.8), (4, 1.8), (-4, 1.8)]), fill([(-4, -1.8), (4, -1.8), (4, 1.8)]),
                              text(-3.7, 0.2, "ET", 1.5, "start")],
              "Emergency textual visible appliance", "Aparato visual de texto de emergencia"),
             ("ecs_strobe_ceiling", strobe(letter="M"), "Emergency communication strobe, ceiling mount", "Comunicación de emergencia, luz para techo"),
             ("ecs_strobe_wall", strobe(wall=True, letter="M"), "Emergency communication strobe, wall mount", "Comunicación de emergencia, luz para pared")]
    return rows


def related():
    return [("air_sampling_piping", [line(-4, 0, 4, 0), disc(0, 0, 0.45)], "Air sampling detector piping", "Cañería de detección por aspiración"),
            ("door_closer", box("DCL"), "Door closer", "Cierrapuertas"),
            ("door_holder", box("DH"), "Door holder", "Retenedor de puerta"),
            ("end_of_line_resistor_zigzag", zigzag(), "End of line resistor", "Resistencia de fin de línea"),
            ("phone_accessible", phone("A"), "Fire service or emergency phone station, accessible", "Teléfono de bomberos o de emergencia, accesible"),
            ("phone_basic_shape", phone(), "Fire service or emergency phone station, basic shape", "Teléfono de bomberos o de emergencia, forma básica"),
            ("phone_handset", phone("H"), "Fire service or emergency phone station, handset", "Teléfono de bomberos o de emergencia, auricular"),
            ("phone_jack", phone("J"), "Fire service or emergency phone station, jack", "Teléfono de bomberos o de emergencia, conector"),
            ("floor_warden_station", phone("FWS"), "Floor warden station", "Estación del responsable de piso"),
            ("smoke_door_closer", hexagon("S", cx=-R - 0.2) + [poly([(0.2, -2.2), (7.0, -2.2), (7.0, 2.2), (0.2, 2.2)]), centred(3.6, 0, "DCL")],
             "Integrated smoke sensor and door closer", "Detector de humo integrado con cierrapuertas"),
            ("junction_box", box("JB"), "Junction box", "Caja de conexión"),
            ("sync_module", box("SA"), "Sync adapter module (strobe synchronization)", "Módulo de sincronización de luces"),
            ("watchman_station", box("WT"), "Watchman's tour station", "Estación de ronda de vigilancia")]


GROUPS = [("8.2", "control units", control_units), ("8.3", "initiating devices", initiating),
          ("8.4.2", "notification appliances", lambda: notification()[:19]),
          ("8.4.3", "emergency communications notification", lambda: notification()[19:]),
          ("8.5", "related equipment", related)]


# ---------------------------------------------------------------- DXF writing
def _num(v):
    text_ = f"{v:.4f}".rstrip("0").rstrip(".")
    return "0" if text_ in ("-0", "") else text_


def _escape(value):
    return "".join(c if ord(c) < 128 or c in "áéíóúñÁÉÍÓÚÑ" else f"\\U+{ord(c):04X}" for c in value)


def _entity(kind, d):
    head = [("0", kind), ("8", "0"), ("100", "AcDbEntity")]
    if kind == "LINE":
        out = head + [("420", d.get("colour", BLACK)), ("370", WEIGHT)]
        if d["dashed"]:
            out.append(("6", DASH))
        return out + [("100", "AcDbLine"), ("10", d["x1"]), ("20", d["y1"]), ("30", 0), ("11", d["x2"]), ("21", d["y2"]), ("31", 0)]
    if kind == "LWPOLYLINE":
        out = head + [("420", BLACK), ("370", WEIGHT), ("100", "AcDbPolyline"), ("90", len(d["points"])), ("70", 1 if d["closed"] else 0)]
        for x, y in d["points"]:
            out += [("10", x), ("20", y)]
        return out
    if kind == "CIRCLE":
        return head + [("420", BLACK), ("370", WEIGHT), ("100", "AcDbCircle"), ("10", d["cx"]), ("20", d["cy"]), ("30", 0), ("40", d["r"])]
    if kind == "ARC":
        return head + [("420", BLACK), ("370", WEIGHT), ("100", "AcDbCircle"), ("10", d["cx"]), ("20", d["cy"]), ("30", 0), ("40", d["r"]),
                       ("100", "AcDbArc"), ("50", d["a0"]), ("51", d["a1"])]
    if kind == "HATCH":
        out = head + [("420", d["colour"]), ("100", "AcDbHatch"), ("10", 0), ("20", 0), ("30", 0), ("210", 0), ("220", 0), ("230", 1),
                      ("2", "SOLID"), ("70", 1), ("71", 0), ("91", 1), ("92", 3), ("72", 0), ("73", 1), ("93", len(d["points"]))]
        for x, y in d["points"]:
            out += [("10", x), ("20", y)]
        return out + [("97", 0), ("75", 0), ("76", 1), ("98", 0)]
    align = {"start": 0, "middle": 1, "end": 2}[d["anchor"]]
    out = head + [("420", BLACK), ("100", "AcDbText"), ("10", d["x"]), ("20", d["y"]), ("30", 0), ("40", d["height"])]
    content = d["default"] if kind == "ATTDEF" else d["content"]
    out.append(("1", _escape(content)))
    if align:
        out += [("72", align), ("11", d["x"]), ("21", d["y"]), ("31", 0)]
    out += [("50", "0.0"), ("7", "ARIAL")]
    if kind == "ATTDEF":
        out += [("100", "AcDbAttributeDefinition"), ("280", 0), ("3", d["key"].capitalize()), ("2", d["key"].upper()), ("70", 0)]
    return out


def dxf_text(name, entities):
    pairs = [("0", "SECTION"), ("2", "HEADER"), ("9", "$ACADVER"), ("1", "AC1015"), ("9", "$DWGCODEPAGE"), ("3", "ANSI_1252"),
             ("9", "$INSUNITS"), ("70", 4), ("9", "$MEASUREMENT"), ("70", 1), ("0", "ENDSEC"),
             ("0", "SECTION"), ("2", "TABLES"),
             ("0", "TABLE"), ("2", "LTYPE"), ("70", 2),
             ("0", "LTYPE"), ("2", "CONTINUOUS"), ("70", 0), ("3", "Solid line"), ("72", 65), ("73", 0), ("40", "0.0"),
             ("0", "LTYPE"), ("2", DASH), ("70", 0), ("3", "SVG dash"), ("72", 65), ("73", 2), ("40", "1.0"), ("49", "0.6"), ("49", "-0.4"),
             ("0", "ENDTAB"),
             ("0", "TABLE"), ("2", "LAYER"), ("70", 1), ("0", "LAYER"), ("2", "0"), ("70", 0), ("62", 7), ("6", "CONTINUOUS"), ("0", "ENDTAB"),
             ("0", "TABLE"), ("2", "STYLE"), ("70", 1), ("0", "STYLE"), ("2", "ARIAL"), ("70", 0), ("40", "0.0"), ("41", "1.0"), ("50", "0.0"),
             ("71", 0), ("42", "2.5"), ("3", "arial.ttf"), ("0", "ENDTAB"), ("0", "ENDSEC"),
             ("0", "SECTION"), ("2", "BLOCKS"), ("0", "BLOCK"), ("8", "0"), ("2", name), ("70", 0), ("10", 0), ("20", 0), ("30", 0), ("3", name)]
    for kind, d in entities:
        pairs += _entity(kind, d)
    pairs += [("0", "ENDBLK"), ("8", "0"), ("0", "ENDSEC"), ("0", "SECTION"), ("2", "ENTITIES"), ("0", "INSERT"), ("8", "0"), ("2", name),
              ("10", 0), ("20", 0), ("30", 0), ("0", "ENDSEC"), ("0", "EOF")]
    return "".join(f"{c}\n{_num(v) if isinstance(v, float) else v}\n" for c, v in pairs)


def extent(entities):
    """The box that holds the drawing, its letters included (Arial letters are taken as 0.72 of their height wide)."""
    xs, ys = [], []
    for kind, d in entities:
        if kind == "LINE":
            xs += [d["x1"], d["x2"]]; ys += [d["y1"], d["y2"]]
        elif kind in ("LWPOLYLINE", "HATCH"):
            xs += [x for x, _ in d["points"]]; ys += [y for _, y in d["points"]]
        elif kind in ("CIRCLE", "ARC"):
            xs += [d["cx"] - d["r"], d["cx"] + d["r"]]; ys += [d["cy"] - d["r"], d["cy"] + d["r"]]
        else:
            content = d["default"] if kind == "ATTDEF" else d["content"]
            shown = "{" + d["key"] + "}" if kind == "ATTDEF" else content  # a slot is drawn as its placeholder
            width = 0.72 * d["height"] * len(shown)
            left = {"start": d["x"], "middle": d["x"] - width / 2, "end": d["x"] - width}[d["anchor"]]
            xs += [left, left + width]; ys += [d["y"] - 0.25 * d["height"], d["y"] + d["height"]]
    x0, x1, y0, y1 = min(xs) - MARGIN, max(xs) + MARGIN, min(ys) - MARGIN, max(ys) + MARGIN
    return {"x": round(x0, 3), "y": round(-y1, 3), "w": round(x1 - x0, 3), "h": round(y1 - y0, 3)}


def main():
    FOLDER.mkdir(parents=True, exist_ok=True)
    path = FOLDER / "catalog.json"
    catalogue = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {
        "library": "PLAN_FIRE", "category": "FIRE", "domain": "fire-protection", "diagram_type": "PLAN", "version": "1.0.0",
        "units": "mm", "source": "NFPA 170 (2024), Standard for Fire Safety and Emergency Symbols",
        "status": "pending review: redrawn from the pictures of the standard, sizes are drafting choices", "symbols": []}
    known = {r["id"] for r in catalogue["symbols"]}
    created = 0
    for table, group, build in GROUPS:
        for key, drawing, en, es in build():
            if not re.fullmatch(r"[a-z0-9_]+", key):
                sys.exit(f"bad id {key}")
            stem = PREFIX + key
            dxf = FOLDER / f"{stem}.dxf"
            if not dxf.is_file():
                dxf.write_bytes(dxf_text(stem, drawing).encode("cp1252"))
                created += 1
            if f"fire_{key}" not in known:
                catalogue["symbols"].append({"id": f"fire_{key}", "file": f"{stem}.svg", "origin": SOURCE, "group": group,
                                             "standard_table": table, "viewBox": extent(drawing),
                                             "size": {"w": 0, "h": 0}, "ports": [], "label_slots": [],
                                             "title": {"en": en, "es": es}})
                known.add(f"fire_{key}")
    path.write_bytes((json.dumps(catalogue, ensure_ascii=False, indent=1) + "\n").encode("utf-8"))
    print(f"{created} DXF blocks written; {len(catalogue['symbols'])} symbols in the catalogue")


if __name__ == "__main__":
    main()
