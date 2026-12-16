"""Authors the DXF blocks of the NFPA 170 symbols that the library does not have yet: fire alarm (tables 8.2 to 8.5),
sprinklers, piping and valves, extinguishers and firefighting equipment (7.6.2 to 7.8), water supply (7.2),
extinguishing systems and fire pumps (7.6.1.x) and smoke control (8.6).

The standard prints its symbols as pictures; each one is redrawn here from basic shapes (rectangle, hexagon, circle,
triangle) and its letters. The tool only creates a DXF that is missing and adds its catalogue record: once written, the
DXF is the master (ADR 0008) and whoever changes a symbol edits the DXF and runs ``python harness.py symbols sync``,
which writes the SVG. Run:  python tools/author_nfpa170_symbols.py   then   python harness.py symbols sync
``--refresh`` writes every block and record again from this file: only while nobody has edited those DXF files by hand.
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
LONG_DASH = "SVG_2_1"
PIPE = 50  # lineweight of a pipe run
WEIGHT = 18  # lineweight in hundredths of a millimetre, thin enough for symbols a few millimetres wide
MARGIN = 0.3


# ---------------------------------------------------------------- primitives (DXF axes: y up, origin at the centre)
def line(x1, y1, x2, y2, dashed=False, weight=None):
    return ("LINE", dict(x1=x1, y1=y1, x2=x2, y2=y2, dashed=dashed, weight=weight))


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


# ---------------------------------------------------------------- sprinklers (7.6.2)
S_R = 1.5  # radius of a sprinkler head


def head(kind):
    """open (upright), solid (pendent), sprig (upright on sprig: two circles), drop (pendent on drop: circle and dot),
    ring (dry pendent drop: a thick ring)."""
    if kind == "open":
        return [circle(0, 0, S_R)]
    if kind == "solid":
        return [disc(0, 0, S_R)]
    if kind == "sprig":
        return [circle(0, 0, S_R), circle(0, 0, 0.8)]
    if kind == "drop":
        return [circle(0, 0, S_R), disc(0, 0, 0.7)]
    return [disc(0, 0, S_R), fill(ring(0, 0, 0.8), WHITE)]


def cross_behind():
    return rays(0, 0, S_R, 2.4)


def letter(x, content):
    return [text(x, -0.75, content, 2.2, "start")]


def wing(direction, solid, inward=True, hip=False):
    """A triangle beside a head; inward wings point at the head, outward ones away from it."""
    a = math.radians(direction)
    ux, uy, vx, vy = math.cos(a), math.sin(a), -math.sin(a), math.cos(a)
    near, far = (0.6, 2.6) if hip else (S_R, 3.0)
    if inward:
        apex, base = near, far
    else:
        apex, base = far, S_R
    points = [(ux * apex, uy * apex), (ux * base + vx * 1.2, uy * base + vy * 1.2), (ux * base - vx * 1.2, uy * base - vy * 1.2)]
    return fill(points) if solid else poly(points)


def side_triangle(solid, apex_x=-S_R, base_x=S_R):
    points = [(apex_x, 0), (base_x, S_R), (base_x, -S_R)]
    return fill(points) if solid else poly(points)


def notch(solid_disc):
    """Vertical sidewall: a head with a triangle cut from its centre to the right."""
    triangle = [(0, 0), (1.9, 1.5), (1.9, -1.5)]
    if solid_disc:
        return [disc(0, 0, S_R), fill(triangle, WHITE), poly(triangle)]
    return [circle(0, 0, S_R), fill(triangle)]


def diamond(cx=0.0, cy=0.0, half=2.2, solid=False, inner=None):
    points = [(cx - half, cy), (cx, cy + half), (cx + half, cy), (cx, cy - half)]
    out = [fill(points) if solid else poly(points)]
    if inner == "circle":
        out.append(circle(cx, cy, half * 0.45))
    if inner == "white":
        out.append(fill(ring(cx, cy, half * 0.45), WHITE))
    return out


def nozzle(below=None):
    out = [poly([(-1.5, 0), (1.5, 0), (0, 3.0)]), line(0, 0, 0, -1.5 if below is None else -0.6)]
    if below == "sprig":
        out += [circle(0, -1.6, 1.0), line(0, -0.6, 0, -1.6)]
    if below == "drop":
        out.append(disc(0, -1.6, 1.0))
    return out


def sprinklers():
    rows = [("upright", head("open"), "Upright sprinkler", "Rociador montante"),
            ("pendent", head("solid"), "Pendent sprinkler (note DP where dry pendent sprinklers are used)", "Rociador colgante (indicar DP si es colgante seco)"),
            ("upright_sprig", head("sprig"), "Upright sprinkler on sprig", "Rociador montante sobre derivación vertical"),
            ("upright_riser_nipple", head("open") + [line(0, -3.5, 0, 3.5), arc(0, 0, 2.2, 100, 260), line(S_R, 0, 9.0, 0)],
             "Upright sprinkler on top of riser nipple", "Rociador montante sobre niple de subida"),
            ("upright_sprig_riser_nipple", head("sprig") + [line(0, -3.5, 0, 3.5), arc(0, 0, 2.2, 100, 260), line(S_R, 0, 9.0, 0)],
             "Upright sprinkler on sprig on top of riser nipple", "Rociador montante sobre derivación en niple de subida"),
            ("pendent_drop", head("drop"), "Pendent sprinkler on drop nipple", "Rociador colgante sobre bajada"),
            ("sidewall", [poly([(-1.5, 1.3), (1.5, 1.3), (0, -1.3)])], "Sidewall sprinkler", "Rociador de pared"),
            ("upright_sprig_extended", head("sprig") + cross_behind(), "Upright on sprig, extended coverage", "Montante sobre derivación, cobertura extendida"),
            ("pendent_drop_extended", head("solid") + cross_behind(), "Pendent drop, extended coverage", "Colgante en bajada, cobertura extendida"),
            ("upright_sprig_extended_guard", head("sprig") + cross_behind() + letter(2.4, "G"),
             "Upright on sprig, extended coverage with guard", "Montante sobre derivación, cobertura extendida con protector"),
            ("pendent_drop_extended_guard", head("solid") + cross_behind() + letter(2.4, "G"),
             "Pendent drop, extended coverage with guard", "Colgante en bajada, cobertura extendida con protector"),
            ("dry_upright_sprig", head("sprig") + letter(2.0, "D"), "Dry upright on sprig", "Montante seco sobre derivación"),
            ("dry_pendent_drop", head("ring") + letter(2.0, "D"), "Dry pendent drop", "Colgante seco en bajada"),
            ("dry_upright_sprig_extended", head("sprig") + cross_behind() + letter(2.4, "D"),
             "Dry upright on sprig, extended coverage", "Montante seco sobre derivación, cobertura extendida"),
            ("dry_pendent_drop_extended", head("ring") + cross_behind() + letter(2.4, "D"),
             "Dry pendent drop, extended coverage", "Colgante seco en bajada, cobertura extendida"),
            ("dry_horizontal_sidewall", [side_triangle(False)] + letter(2.0, "D"), "Dry horizontal sidewall", "Rociador seco de pared horizontal"),
            ("dry_horizontal_sidewall_alt", [side_triangle(True)] + letter(2.0, "D"), "Dry horizontal sidewall, alternate symbol",
             "Rociador seco de pared horizontal, símbolo alternativo"),
            ("dry_horizontal_sidewall_extended", [side_triangle(False), line(1.9, 0.6, 3.1, -0.6), line(1.9, -0.6, 3.1, 0.6)] + letter(3.6, "D"),
             "Dry horizontal sidewall, extended coverage", "Rociador seco de pared horizontal, cobertura extendida"),
            ("dry_horizontal_sidewall_extended_alt", [side_triangle(True), line(1.9, 0.6, 3.1, -0.6), line(1.9, -0.6, 3.1, 0.6)] + letter(3.6, "D"),
             "Dry horizontal sidewall, extended coverage, alternate symbol", "Rociador seco de pared horizontal, cobertura extendida, alternativo"),
            ("dry_vertical_sidewall", notch(False) + letter(2.4, "D"), "Dry vertical sidewall sprinkler", "Rociador seco de pared vertical"),
            ("dry_vertical_sidewall_alt", notch(True) + letter(2.4, "D"), "Dry vertical sidewall sprinkler, alternate symbol",
             "Rociador seco de pared vertical, símbolo alternativo")]
    four = (0, 90, 180, 270)
    attic = [("attic_upright", "solid", four, False, False, "Attic upright sprinkler", "Rociador de ático montante"),
             ("attic_upright_alt", "open", four, True, False, "Attic upright sprinkler, alternate symbol", "Rociador de ático montante, alternativo"),
             ("attic_upright_sprig", "ring", four, False, False, "Attic upright sprinkler on sprig", "Rociador de ático montante sobre derivación"),
             ("attic_upright_sprig_alt", "sprig", four, True, False, "Attic upright sprinkler on sprig, alternate symbol",
              "Rociador de ático montante sobre derivación, alternativo"),
             ("attic_back_to_back", "open", (0, 180), True, False, "Attic back to back", "Rociador de ático doble opuesto"),
             ("attic_back_to_back_alt", "solid", (0, 180), False, False, "Attic back to back, alternate symbol", "Rociador de ático doble opuesto, alternativo"),
             ("attic_single", "open", (0,), True, False, "Attic single directional", "Rociador de ático direccional"),
             ("attic_single_alt", "solid", (0,), False, False, "Attic single directional, alternate symbol", "Rociador de ático direccional, alternativo"),
             ("attic_hip_single", "open", (0,), False, True, "Attic hip single directional", "Rociador de ático de limatesa direccional"),
             ("attic_hip_single_alt", "solid", (0,), True, True, "Attic hip single directional, alternate symbol",
              "Rociador de ático de limatesa direccional, alternativo"),
             ("attic_back_to_back_sprig", "drop", (0, 180), True, False, "Attic back to back on sprig", "Rociador de ático doble opuesto sobre derivación"),
             ("attic_back_to_back_sprig_alt", "ring", (0, 180), False, False, "Attic back to back on sprig, alternate symbol",
              "Rociador de ático doble opuesto sobre derivación, alternativo"),
             ("attic_single_sprig", "drop", (0,), True, False, "Attic single directional on sprig", "Rociador de ático direccional sobre derivación"),
             ("attic_single_sprig_alt", "ring", (0,), False, False, "Attic single directional on sprig, alternate symbol",
              "Rociador de ático direccional sobre derivación, alternativo"),
             ("attic_hip_single_sprig", "drop", (0,), False, True, "Attic hip single directional on sprig",
              "Rociador de ático de limatesa direccional sobre derivación"),
             ("attic_hip_single_sprig_alt", "ring", (0,), True, True, "Attic hip single directional on sprig, alternate symbol",
              "Rociador de ático de limatesa direccional sobre derivación, alternativo")]
    for key, kind, sides, solid, hip, en, es in attic:
        wings = [wing(a, solid, hip=hip) for a in sides]
        rows.append((key, (head(kind) + wings) if not hip else (wings + head(kind) if not solid else head(kind) + wings), en, es))
    rows += [("vertical_sidewall", notch(False), "Vertical sidewall sprinkler", "Rociador de pared vertical"),
             ("vertical_sidewall_alt", notch(True), "Vertical sidewall sprinkler, alternate symbol", "Rociador de pared vertical, alternativo")]
    concealed = [("concealed", "open", True, "Concealed space sprinkler", "Rociador para espacio oculto"),
                 ("concealed_alt", "solid", False, "Concealed space sprinkler, alternate symbol", "Rociador para espacio oculto, alternativo"),
                 ("concealed_sprig", "sprig", True, "Concealed space sprinkler on sprig", "Rociador para espacio oculto sobre derivación"),
                 ("concealed_sprig_alt", "ring", False, "Concealed space sprinkler on sprig, alternate symbol",
                  "Rociador para espacio oculto sobre derivación, alternativo")]
    for key, kind, solid, en, es in concealed:
        rows.append((key, head(kind) + [wing(a, solid, inward=False) for a in four], en, es))
    rows += [("outside", [arc(0, 0, S_R, 180, 360), line(-S_R, 0, S_R, 0)], "Outside sprinkler (specify type and orifice size)",
              "Rociador exterior (indicar tipo y orificio)"),
             ("open_branch_line", [line(-7, 0, 5.8, 0)] + diamond(-4, 0, 1.2) + diamond(7, 0, 1.2), "Open sprinkler on branch line",
              "Rociador abierto en ramal"),
             ("open_branch_line_sprig", [line(-7, 0, 5.8, 0)] + diamond(-4, 0, 1.2, inner="circle") + diamond(7, 0, 1.2, inner="circle"),
              "Open sprinkler on branch line with sprig", "Rociador abierto en ramal con derivación"),
             ("open_upright", diamond(), "Open upright sprinkler", "Rociador abierto montante"),
             ("open_pendent", diamond(solid=True), "Open pendent sprinkler", "Rociador abierto colgante"),
             ("open_upright_sprig", diamond(inner="circle"), "Open upright sprinkler on sprig", "Rociador abierto montante sobre derivación"),
             ("open_pendent_drop", diamond(solid=True, inner="white"), "Open pendent sprinkler on drop", "Rociador abierto colgante en bajada"),
             ("spray_nozzle", nozzle(), "Open directional spray nozzle", "Boquilla pulverizadora direccional abierta"),
             ("spray_nozzle_sprig", nozzle("sprig"), "Open directional spray nozzle on sprig", "Boquilla pulverizadora direccional sobre derivación"),
             ("spray_nozzle_drop", nozzle("drop"), "Open directional spray nozzle on drop", "Boquilla pulverizadora direccional en bajada"),
             ("water_spray_nozzle", [line(-6, 0, 6, 0), line(0, 0, 0, 0.8), poly([(-1.2, 0.8), (1.2, 0.8), (0, 2.8)])],
              "Water spray nozzle", "Boquilla de agua pulverizada"),
             ("window", [line(-7, 0, 5.7, 0), circle(-4, 0, 1.3), circle(7, 0, 1.3), line(-4.8, 0.9, -4, 0), line(-4, 0, -3.2, 0.9),
                         line(6.2, 0.9, 7, 0), line(7, 0, 7.8, 0.9)], "Window sprinklers", "Rociadores de ventana")]
    return rows


def check_valve(y=0.0):
    return [poly([(-1.5, y - 1.5), (-1.5, y + 1.5), (1.5, y - 1.5), (1.5, y + 1.5)], closed=False),
            line(-1.0, y - 2.3, 0.6, y - 2.3), arrow_head(1.2, y - 2.3, 0)]


def bowtie(solid=False):
    left, right = [(-2.5, 1.5), (-2.5, -1.5), (0, 0)], [(2.5, 1.5), (2.5, -1.5), (0, 0)]
    if solid:
        return [fill(left), fill(right)]
    return [poly([(-2.5, 1.5), (2.5, -1.5), (2.5, 1.5), (-2.5, -1.5)])]


def dry_pipe_valve(quick=False, nitrogen=False):
    out = bowtie() + [line(0, 0, 0, 2.0), circle(0, 2.8, 0.8)]
    if quick:
        out.append(line(-1.1, 3.9, 1.1, 1.7))
    if nitrogen:
        out.append(centred(0, -2.9, "N", 2.2))
    return out


def piping():
    hooks = lambda x0, x1: [line(x0, 0, x1, 0), line(x0, -0.5, x0, 0.5), line(x1, -0.5, x1, 0.5)]
    marked = lambda mark: [line(-7, 0, -5.4, 0), centred(-4.4, 0, mark, 2.2), line(-3.4, 0, -1.6, 0), centred(-0.6, 0, mark, 2.2),
                           line(0.4, 0, 2.2, 0), centred(3.2, 0, mark, 2.2)]
    rows = [("pipe", [line(-6, 0, 6, 0, weight=PIPE)], "Sprinkler piping and branch line (indicate pipe size)", "Cañería y ramal de rociadores (indicar diámetro)"),
            ("pipe_existing", [line(-6, 0, 6, 0, dashed="long", weight=PIPE)], "Existing sprinkler piping and branch line",
             "Cañería y ramal de rociadores existentes"),
            ("pipe_demolished", marked("X"), "Demolished sprinkler piping and branch line", "Cañería y ramal de rociadores a demoler"),
            ("pipe_underground", marked("F"), "Underground sprinkler supply piping", "Cañería enterrada de alimentación de rociadores"),
            ("pipe_trace_heater", [poly([(-4 + 0.5 * k, 0.6 if k % 2 else -0.6) for k in range(17)], closed=False)],
             "Pipe trace heater", "Calefactor de traza de cañería"),
            ("mechanical_coupling", [line(-6, 0, -0.4, 0), line(0.4, 0, 6, 0), poly([(-0.4, -0.8), (0.4, -0.8), (0.4, 0.8), (-0.4, 0.8)])],
             "Mechanical coupling", "Acople mecánico"),
            ("pipe_cap", [line(-6, 0, 0, 0), line(0, -1.5, 0, 1.5), line(-0.6, 1.5, 0, 1.5), line(-0.6, -1.5, 0, -1.5)],
             "Pipe cap (specify size)", "Tapa de cañería (indicar diámetro)"),
            ("pipe_hanger", [line(-1.0, 1.2, 1.0, -1.2)], "Pipe hanger (diagonal stroke on the pipe it supports)",
             "Soporte de cañería (trazo diagonal sobre la cañería que sostiene)"),
            ("lateral_brace", hooks(-5, 5) + [poly([(0.2, 0.8), (-0.2, 1.8), (0.3, 1.6), (0, 2.8)], closed=False)],
             "Lateral brace", "Arriostramiento lateral"),
            ("longitudinal_brace", hooks(-5, 5) + [poly([(-1.2, 1.6), (1.2, 1.6), (0.6, 2.1)], closed=False),
                                                    poly([(1.2, 1.1), (-1.2, 1.1), (-0.6, 0.6)], closed=False)],
             "Longitudinal brace", "Arriostramiento longitudinal"),
            ("four_way_brace", [line(-1.8, 0, 1.8, 0), line(0, -1.8, 0, 1.8), line(1.8, 0, 1.4, 0.4), line(-1.8, 0, -1.4, -0.4),
                                line(0, 1.8, -0.4, 1.4), line(0, -1.8, 0.4, -1.4)], "Four-way brace (risers only)", "Arriostramiento en cuatro direcciones (solo montantes)"),
            ("riser_brace", [poly([(-3.8, -1), (-3, -1), (0, 1.5), (3, -1), (3.8, -1)], closed=False), circle(0, 0.6, 0.5)],
             "Vertical rise brace", "Arriostramiento de montante"),
            ("cable_restraint", [arc(0, 0.6, 0.6, 0, 180), line(-0.6, 0.6, -1.2, -0.5), line(0.6, 0.6, 1.2, -0.5)],
             "Branch line cable restraint", "Sujeción de ramal con cable"),
            ("angle_valve", [poly([(-2.4, 1.6), (-2.4, -1.6), (0, 0)]), poly([(-1.4, -2.6), (1.4, -2.6), (0, 0)]), line(0, 0, 2.4, 0),
                             line(2.4, -0.9, 2.4, 0.9)], "Angle valve (angle hose valve)", "Válvula angular (válvula de manguera)"),
            ("angle_valve_cabinet", [poly([(-2.4, 1.6), (-2.4, -1.6), (0, 0)]), poly([(-1.4, -2.6), (1.4, -2.6), (0, 0)]), line(0, 0, 2.4, 0),
                                     line(2.4, -0.9, 2.4, 0.9), poly([(-3.3, -3.4), (3.3, -3.4), (3.3, 2.4), (-3.3, 2.4)])],
             "Angle valve (angle hose valve) within cabinet", "Válvula angular dentro de gabinete"),
            ("zone_control_valve", [line(-2, 0, 2, 0), line(-2, -0.7, -2, 0.7), line(2, -0.7, 2, 0.7), disc(0, 0, 0.8), centred(0, 2.2, "F/Z", 2.2)],
             "Floor/zone control valve assembly", "Válvula de control de piso o zona"),
            ("check_valve", check_valve(), "Check valve (general)", "Válvula de retención"),
            ("riser_check_valve", check_valve() + [disc(-0.7, 2.6, 0.9), text(0.5, 1.8, "R", 2.2, "start")],
             "Riser check valve (general)", "Válvula de retención de montante"),
            ("alarm_check_valve", check_valve() + [disc(-0.7, 2.6, 0.9), text(0.5, 1.8, "A", 2.2, "start")],
             "Alarm check valve", "Válvula de alarma"),
            ("water_flow_indicator", [circle(0, 2.4, 0.6), line(0, 1.8, 0, 1.2), poly([(0, 1.2), (0.8, 0), (0, -1.2), (-0.8, 0)])],
             "Water flow indicator", "Indicador de flujo de agua"),
            ("dry_pipe_valve", dry_pipe_valve(), "Dry pipe valve", "Válvula de tubería seca"),
            ("dry_pipe_valve_quick", dry_pipe_valve(quick=True), "Dry pipe valve with quick opening device (accelerator or exhauster)",
             "Válvula de tubería seca con dispositivo de apertura rápida"),
            ("dry_pipe_valve_nitrogen", dry_pipe_valve(nitrogen=True), "Dry pipe valve, nitrogen charged", "Válvula de tubería seca, cargada con nitrógeno"),
            ("dry_pipe_valve_quick_nitrogen", dry_pipe_valve(quick=True, nitrogen=True), "Dry pipe valve with quick opening device, nitrogen charged",
             "Válvula de tubería seca con apertura rápida, cargada con nitrógeno"),
            ("deluge_valve", [poly([(-3, 0), (0, 1.4), (3, 0), (0, -1.4)])], "Deluge valve", "Válvula de diluvio"),
            ("preaction_valve", [poly([(-3, 0), (0, 1.4), (3, 0), (0, -1.4)]), line(0, -1.4, 0, 1.4)], "Preaction valve", "Válvula de preacción"),
            ("preaction_valve_nitrogen", [poly([(-3, 0), (0, 1.4), (3, 0), (0, -1.4)]), line(0, -1.4, 0, 1.4), centred(0, -2.9, "N", 2.2)],
             "Preaction valve, nitrogen charged", "Válvula de preacción, cargada con nitrógeno"),
            ("air_vent", bowtie(solid=True), "Air vent", "Purga de aire"),
            ("test_drain_sight_glass", bowtie() + [line(0, 0, 0, 2.2), line(0, 2.2, 1.2, 2.2), line(2.5, 0, 2.9, 0), circle(3.7, 0, 0.8)],
             "Test and drain with sight glass", "Prueba y drenaje con visor"),
            ("sight_glass", [poly([(-2, -1.5), (2, -1.5), (2, 1.5), (-2, 1.5)]), circle(0, 0, 1.2)], "Sight glass", "Visor"),
            ("pressure_gauge", [circle(0, 1.5, 1.2), line(0, 0.3, 0, -2), line(0, 1.5, 0, 2.3), line(0, 1.5, -0.7, 1.1), line(0, 1.5, 0.7, 1.1)],
             "Pressure gauge", "Manómetro")]
    return rows


def triangle_points(scale=1.0, dy=0.0):
    return [(-2.0 * scale, -1.6 * scale + dy), (2.0 * scale, -1.6 * scale + dy), (0, 1.86 * scale + dy)]


def extinguishers():
    base = [poly(triangle_points())]
    sq = [(-0.55, -1.6), (0.55, -1.6), (0.55, -0.5), (-0.55, -0.5)]
    mid = [(-1.0, 0.13), (1.0, 0.13), (0, -1.6)]
    return [("extinguisher", base, "Portable fire extinguisher, basic shape", "Extintor portátil, forma básica"),
            ("extinguisher_water", list(base), "Water extinguisher", "Extintor de agua"),
            ("extinguisher_foam", base + [circle(0, -0.55, 0.75), line(-0.53, -1.08, 0.53, -0.02), line(-0.53, -0.02, 0.53, -1.08)],
             "Foam extinguisher", "Extintor de espuma"),
            ("extinguisher_bc", base + [poly(sq)], "Dry chemical extinguisher for liquid, gas or electrical fires (BC)", "Extintor de polvo BC"),
            ("extinguisher_abc", base + [fill(sq)], "Dry chemical extinguisher for fires of all types except metals (ABC)", "Extintor de polvo ABC"),
            ("extinguisher_co2", base + [fill(triangle_points(0.55, -0.72))], "CO₂ extinguisher", "Extintor de CO₂"),
            ("extinguisher_clean_agent", base + [poly(triangle_points(0.55, -0.72))], "Halon or clean agent extinguisher", "Extintor de halón o agente limpio"),
            ("extinguisher_metal", base + [poly(mid)], "Extinguisher for metal fires", "Extintor para fuegos de metales")]


def reel(inner):
    out = [arc(0, 0, 2.4, 0, 180), line(-2.4, 0, 2.4, 0), line(0, 1.0, 3.2, 3.0), arrow_head(3.2, 3.0, math.degrees(math.atan2(2.0, 3.2)))]
    return out + inner


def equipment():
    sq = [(-0.8, 0), (0.8, 0), (0.8, 1.6), (-0.8, 1.6)]
    return [("equipment", [arc(0, 0, 2.4, 0, 180), line(-2.4, 0, 2.4, 0)], "Firefighting equipment, basic shape", "Equipo de bomberos, forma básica"),
            ("reel_co2", reel([fill([(-1.0, 0), (1.0, 0), (0, 1.8)])]), "CO₂ reel station", "Devanadera de CO₂"),
            ("reel_dry_chemical", reel([poly(sq)]), "Dry chemical reel station", "Devanadera de polvo químico"),
            ("hose_valve_connection", [line(-2, 0, 1.5, 0), line(-0.3, 0, -0.3, 1.0), line(-0.9, 1.0, 0.3, 1.0),
                                       fill([(1.5, -0.7), (1.9, -0.7), (1.9, 0.7), (1.5, 0.7)])],
             "Fire hose valve connection (specify thread size)", "Conexión de válvula de manguera (indicar rosca)"),
            ("reel_foam", reel([circle(0, 0.9, 0.85), line(-0.6, 0.3, 0.6, 1.5), line(-0.6, 1.5, 0.6, 0.3)]), "Foam reel station", "Devanadera de espuma"),
            ("hose_station_dry", reel([circle(0, 0.95, 0.95)]), "Hose station, dry standpipe", "Puesto de manguera, columna seca"),
            ("hose_station_wet", reel([disc(0, 0.95, 0.95)]), "Hose station, wet standpipe", "Puesto de manguera, columna húmeda"),
            ("monitor_nozzle_dry", [line(-2.0, 0, -0.8, 0), circle(0, 0, 0.8), line(0.7, 0.4, 3.0, 1.6), arrow_head(3.0, 1.6, 27.5)],
             "Monitor nozzle, dry (specify orifice size)", "Monitor, seco (indicar orificio)"),
            ("monitor_nozzle_charged", [line(-2.0, 0, -0.8, 0), disc(0, 0, 0.8), line(0.7, 0.4, 3.0, 1.6), arrow_head(3.0, 1.6, 27.5)],
             "Monitor nozzle, charged (specify orifice size)", "Monitor, cargado (indicar orificio)")]


# ---------------------------------------------------------------- water supply (7.2)
def valve_body(cx=0.0):
    return [poly([(cx - 2.5, 1.5), (cx + 2.5, -1.5), (cx + 2.5, 1.5), (cx - 2.5, -1.5)])]


def stem_valve(top):
    out = valve_body() + [line(0, 0, 0, 2.2)]
    if top == "post":
        out.append(disc(0, 2.6, 0.5))
    elif top == "key":
        out.append(fill([(-0.9, 2.2), (0.9, 2.2), (0.9, 2.8), (-0.9, 2.8)]))
    elif top == "osy":
        out += [line(0, 2.2, 0, 3.2), line(-0.6, 2.6, 0.6, 2.6)]
    elif top == "butterfly":
        out.append(fill([(0, 2.2), (1.2, 2.2), (1.2, 3.2), (0, 3.2)]))
    elif top == "nonindicating":
        out.append(line(-0.8, 2.2, 0.8, 2.2))
    return out


def riser(kind):
    """Risers: a circle with a cross; wet ones have two opposite quarters filled; dry ones sit in a solid triangle and
    preaction ones in a solid diamond; N marks a nitrogen filling."""
    cross = rays(0, 0, 0, 1.5)
    if kind == "riser":
        return [circle(0, 0, 1.5)] + cross
    if kind == "wet":
        quarter = lambda a: fill([(0, 0)] + [(1.5 * math.cos(math.radians(a + k * 6)), 1.5 * math.sin(math.radians(a + k * 6))) for k in range(16)])
        return [circle(0, 0, 1.5), quarter(45), quarter(225)] + cross
    out = []
    if kind in ("dry", "dry_n"):
        out.append(fill([(-3.2, -1.6), (3.2, -1.6), (0, 3.2)]))
    else:
        out.append(fill([(0, 3.0), (1.6, 0), (0, -3.0), (-1.6, 0)]))
    out += [fill(ring(0, 0, 1.4), WHITE), circle(0, 0, 1.4)] + rays(0, 0, 0, 1.4)
    if kind.endswith("_n"):
        out.append(text(1.8, 1.4, "N", 2.2, "start"))
    return out


def hydrant(kind):
    out = [line(2.2, -3, 2.2, 3, dashed="long")]
    if kind == "private":
        return out + [circle(0, 0, 1.0), line(1.0, 0, 2.2, 0), line(-1.0, 0, -1.8, 0)]
    out += [disc(0, 0, 1.0), line(1.0, 0, 2.2, 0), line(0, 1.0, 0, 1.8), line(0, -1.0, 0, -1.8)]
    if kind == "pumper":
        out.append(fill([(-0.6, 0), (-1.8, 1.0), (-1.8, -1.0)]))
    return out


def fdc(inlets, freestanding=False):
    """Fire department connections: one small circle per inlet on a header; freestanding ones have a body circle."""
    r = 0.7
    if not freestanding:
        if inlets == 1:
            return [circle(0, 3.0, r), line(0, 2.3, 0, 0)]
        xs = [(-(inlets - 1) / 2 + k) * 2.0 for k in range(inlets)]
        out = [circle(x, 3.0, r) for x in xs] + [line(x, 2.3, x, 1.5) for x in xs] + [line(xs[0], 1.5, xs[-1], 1.5), line(0, 1.5, 0, 0)]
        return out
    if inlets == 4:
        return [circle(0, 0, 0.9)] + [circle(sx * 1.8, sy * 1.4, r) for sx in (-1, 1) for sy in (-1, 1)] + [
            line(-1.8, -0.7, -1.8, 0.7), line(1.8, -0.7, 1.8, 0.7), line(-1.8, 0, -0.9, 0), line(0.9, 0, 1.8, 0)]
    xs = [(-(inlets - 1) / 2 + k) * 2.0 for k in range(inlets)]
    out = [circle(0, 0, 0.9)] + [circle(x, 2.2, r) for x in xs]
    if inlets == 2:
        return out + [line(xs[0] + 0.4, 1.6, -0.5, 0.7), line(xs[1] - 0.4, 1.6, 0.5, 0.7)]
    return out + [line(x, 1.5, x, 1.0) for x in xs] + [line(xs[0], 1.0, xs[-1], 1.0), line(0, 1.0, 0, 0.9)]


def marked_main(mark):
    return [line(-7, 0, -5.4, 0), centred(-4.4, 0, mark, 2.2), line(-3.4, 0, -1.6, 0), centred(-0.6, 0, mark, 2.2),
            line(0.4, 0, 2.2, 0), centred(3.2, 0, mark, 2.2)]


def pill(code):
    w = box_width(code) + 1.0
    half = 1.2
    return [arc(-w / 2 + half, 0, half, 90, 270), arc(w / 2 - half, 0, half, 270, 90), line(-w / 2 + half, half, w / 2 - half, half),
            line(-w / 2 + half, -half, w / 2 - half, -half), centred(0, 0, code)]


def water_supply():
    checks = lambda x: [poly([(x - 1.5, -1.5), (x - 1.5, 1.5), (x + 1.5, -1.5), (x + 1.5, 1.5)], closed=False),
                        line(x - 1.0, -2.3, x + 0.6, -2.3), arrow_head(x + 1.2, -2.3, 0)]
    osy = lambda x: [poly([(x - 2.0, 1.2), (x + 2.0, -1.2), (x + 2.0, 1.2), (x - 2.0, -1.2)]), line(x, 0, x, 2.2), line(x - 0.5, 1.8, x + 0.5, 1.8)]
    return [("public_water_main", marked_main("W"), "City or county public water main (indicate size and material)", "Red pública de agua (indicar diámetro y material)"),
            ("private_fire_main", marked_main("F"), "Private fire line water main", "Red privada de agua contra incendio"),
            ("main_under_building", [line(-6, 0.6, 6, 0.6, dashed="long"), line(-6, -0.6, 6, -0.6, dashed="long")],
             "Water main under building", "Cañería de agua bajo el edificio"),
            ("suction_pipe", [fill([(-6, -0.7), (6, -0.7), (6, 0.7), (-6, 0.7)])] + [fill([(x, -0.3), (x + 1.0, -0.3), (x + 1.0, 0.3), (x, 0.3)], WHITE) for x in (-4, -1, 2)],
             "Suction pipe", "Cañería de aspiración"),
            ("thrust_block", [line(-6, 0, 0, 0, dashed=True), line(0, 0, 3, -3, dashed=True), fill([(0, 0), (1.4, 2.0), (2.2, 0.6)])],
             "Thrust block", "Bloque de anclaje"),
            ("riser", riser("riser"), "Riser", "Montante"), ("riser_wet", riser("wet"), "Wet riser", "Montante húmeda"),
            ("riser_dry", riser("dry"), "Dry riser", "Montante seca"), ("riser_preaction", riser("preaction"), "Preaction riser", "Montante de preacción"),
            ("riser_dry_nitrogen", riser("dry_n"), "Nitrogen-filled dry riser", "Montante seca con nitrógeno"),
            ("riser_preaction_nitrogen", riser("preaction_n"), "Nitrogen-filled preaction riser", "Montante de preacción con nitrógeno"),
            ("pipe_elbow", [line(-6, 0, -1.0, 0), arc(0, 0, 1.0, 90, 270), line(0, 0, 6, 0)], "Pipe elbow up or down", "Codo hacia arriba o abajo"),
            ("pipe_tee", [line(-6, 0, -1.0, 0), circle(0, 0, 1.0), line(-1.0, 0, 6, 0)], "Pipe tee up or down", "Te hacia arriba o abajo"),
            ("valve", valve_body(), "Valve (general, indicate size)", "Válvula (general, indicar diámetro)"),
            ("valve_in_pit", valve_body() + [arc(0, 0, 3.2, a, a + 20) for a in range(0, 360, 40)], "Valve in pit", "Válvula en cámara"),
            ("post_indicator_valve", stem_valve("post"), "Post-indicator valve", "Válvula con poste indicador"),
            ("key_operated_valve", stem_valve("key"), "Key-operated valve", "Válvula de accionamiento con llave"),
            ("osy_valve", stem_valve("osy"), "OS&Y valve (outside screw and yoke, rising stem)", "Válvula OS&Y (vástago ascendente)"),
            ("butterfly_valve", stem_valve("butterfly"), "Indicating butterfly valve", "Válvula mariposa indicadora"),
            ("nonindicating_valve", stem_valve("nonindicating"), "Nonindicating valve (nonrising stem)", "Válvula no indicadora (vástago fijo)"),
            ("check_valve_supply", checks(0), "Check valve (indicate size and flow direction)", "Válvula de retención (indicar diámetro y sentido)"),
            ("backflow_double_check", osy(-6.5) + checks(-2.2) + checks(2.2) + osy(6.5), "Backflow preventer, double check type",
             "Antirretorno de doble retención"),
            ("backflow_rpz", osy(-8.5) + checks(-4.2) + [circle(0, 0, 1.4), line(0, -1.4, 0, -2.4), line(0, -2.4, 0.8, -2.4)] + checks(4.2) + osy(8.5),
             "Backflow preventer, reduced pressure zone (RPZ) type", "Antirretorno de zona de presión reducida (RPZ)"),
            ("pressure_regulating_valve", valve_body() + [line(0, 0, 0, 2.4), arrow_head(0, 0.2, 270), arc(0, 2.4, 1.0, 180, 360),
                                                          fill([(-1.0, 2.4)] + [(math.cos(math.radians(a)), 2.4 + math.sin(math.radians(a))) for a in range(190, 360, 10)] + [(1.0, 2.4)])],
             "Pressure-regulating valve", "Válvula reguladora de presión"),
            ("pressure_relief_valve", valve_body() + [line(0, 0, 0, 2.8), arrow_head(0, 0.2, 270), line(0, 0, 0, -2.8), line(0, -2.8, 1.2, -2.8)],
             "Pressure relief valve", "Válvula de alivio"),
            ("float_valve", valve_body() + [line(0, 0, 0, 2.6), line(0, 2.6, -1.8, 2.6), circle(-2.4, 2.6, 0.6)], "Float valve", "Válvula a flotante"),
            ("meter", [circle(0, 0, 1.8), line(0.9, -0.9, -0.6, 0.6), arrow_head(-0.9, 0.9, 135)], "Meter (indicate type)", "Medidor (indicar tipo)"),
            ("hydrant_private", hydrant("private"), "Private hydrant, one hose outlet", "Hidrante privado, una salida"),
            ("hydrant_public", hydrant("public"), "Public hydrant, two hose outlets", "Hidrante público, dos salidas"),
            ("hydrant_public_pumper", hydrant("pumper"), "Public hydrant, two hose outlets and pumper connection", "Hidrante público, dos salidas y boca de autobomba"),
            ("hydrant_wall", [line(0, -3, 0, 3, dashed="long"), line(0, -1.0, 0, 1.0), arc(-1.2, 0, 1.0, 300, 60), line(-0.2, 0.6, -1.4, 1.4), line(-0.2, -0.6, -1.4, -1.4)],
             "Wall hydrant, two hose outlets", "Hidrante de pared, dos salidas"),
            ("hydrant_housed", [line(2.6, -3, 2.6, 3, dashed="long"), poly([(-2.6, 0), (-1.6, 1.0), (1.6, 1.0), (1.6, -1.0), (-1.6, -1.0)]),
                                circle(0.4, 0, 0.5), line(0.9, 0, 2.6, 0), line(0.4, 0.5, 0.4, 1.0)],
             "Private housed hydrant, two hose outlets", "Hidrante privado en caseta, dos salidas"),
            ("fdc_single", fdc(1), "Single fire department connection", "Boca de impulsión simple"),
            ("fdc_siamese", [circle(-1.4, 3.0, 0.7), circle(1.4, 3.0, 0.7), line(-0.9, 2.5, 0, 1.4), line(0.9, 2.5, 0, 1.4), line(0, 1.4, 0, 0)],
             "Siamese fire department connection", "Boca de impulsión siamesa"),
            ("fdc_wall_2", fdc(2), "Wall flush 2 inlet fire department connection", "Boca de impulsión de pared, 2 entradas"),
            ("fdc_wall_3", fdc(3), "Wall flush 3 inlet fire department connection", "Boca de impulsión de pared, 3 entradas"),
            ("fdc_wall_4", fdc(4), "Wall flush 4 inlet fire department connection", "Boca de impulsión de pared, 4 entradas"),
            ("fdc_freestanding_siamese", fdc(2, True), "Freestanding siamese fire department connection", "Boca de impulsión siamesa exenta"),
            ("fdc_freestanding_3", fdc(3, True), "Freestanding 3 inlet fire department connection", "Boca de impulsión exenta, 3 entradas"),
            ("fdc_freestanding_4", fdc(4, True), "Freestanding 4 inlet fire department connection", "Boca de impulsión exenta, 4 entradas"),
            ("strainer", [poly([(-1.2, -2.6), (1.2, -2.6), (1.2, 2.6), (-1.2, 2.6)])] + [line(-1.2, y, 1.2, y + 1.6) for y in (-2.6, -1.6, -0.6, 0.4)]
             + [line(-1.2, 1.4, 0.0, 2.6)], "Screen/strainer", "Filtro"),
            ("riser_air_compressor", box("A", width=BOX_H), "Riser air compressor", "Compresor de aire de montante"),
            ("tank_air_compressor", pill("A"), "Tank air compressor", "Compresor de aire con tanque"),
            ("tank_nitrogen_generator", pill("N"), "Tank nitrogen generator", "Generador de nitrógeno con tanque")]


# ---------------------------------------------------------------- extinguishing systems and fire pumps (7.6.1.x)
def system(inner, manual, big=False):
    """A system symbol: a circle when automatically actuated, a square when manually actuated, around its sign."""
    size = 2.6 if big else 1.8
    frame = [poly([(-size, -size), (size, -size), (size, size), (-size, size)])] if manual else [circle(0, 0, size)]
    return frame + inner


def pillow(half, bow, n=8):
    """A square whose four sides bow inwards: the outline of a partially sprinklered space."""
    corners = [(-half, -half), (half, -half), (half, half), (-half, half)]
    points = []
    for (x0, y0), (x1, y1) in zip(corners, corners[1:] + corners[:1]):
        mx, my = (x0 + x1) / 2, (y0 + y1) / 2
        for k in range(n):
            t = k / n
            depth = bow * 4 * t * (1 - t)
            points.append((x0 + (x1 - x0) * t - mx / half * depth, y0 + (y1 - y0) * t - my / half * depth))
    return points


def extinguishing_systems():
    dot = [disc(0, 0, 1.2)]
    ring_ = [circle(0, 0, 1.2)]
    n = [circle(0, 0, 1.2), centred(0, 0, "N", 1.8)]
    thick = [disc(0, 0, 1.5), fill(ring(0, 0, 1.15), WHITE)]
    thick_n = thick + [centred(0, 0, "N", 1.8)]
    foam = [circle(0, 0, 1.2)] + rays(0, 0, 0, 1.2)
    mist = [fill([(0, 1.4), (0.6, 0), (0, -1.4), (-0.6, 0)])]
    hybrid = [poly([(0, 1.4), (1.4, 0), (0, -1.4), (-1.4, 0)])]
    sq_open, sq_solid = [poly([(-0.9, -0.9), (0.9, -0.9), (0.9, 0.9), (-0.9, 0.9)])], [fill([(-0.9, -0.9), (0.9, -0.9), (0.9, 0.9), (-0.9, 0.9)])]
    tri = [(-1.0, -0.8), (1.0, -0.8), (0, 1.1)]
    rows = []
    kinds = [("wet", dot, "Wet charged system", "Sistema húmedo"), ("dry_air", ring_, "Dry system, air filled", "Sistema seco con aire"),
             ("dry_nitrogen", n, "Dry system, nitrogen filled", "Sistema seco con nitrógeno"),
             ("preaction_air", thick, "Preaction dry system, air filled", "Sistema de preacción con aire"),
             ("preaction_nitrogen", thick_n, "Preaction dry system, nitrogen filled", "Sistema de preacción con nitrógeno"),
             ("foam", foam, "Foam system", "Sistema de espuma"), ("water_mist", mist, "Water mist extinguishing system", "Sistema de agua nebulizada"),
             ("hybrid_water", hybrid, "Hybrid (water and inert gas) fire-extinguishing system", "Sistema híbrido (agua y gas inerte)"),
             ("dry_chemical_bc", sq_open, "Dry chemical system for liquid, gas and electrical fires", "Sistema de polvo para fuegos de líquidos, gases y eléctricos"),
             ("dry_chemical_abc", sq_solid, "Dry chemical system for fires of all types except metals", "Sistema de polvo para todo tipo de fuego salvo metales"),
             ("co2", [fill(tri)], "Carbon dioxide system", "Sistema de dióxido de carbono"),
             ("clean_agent", [poly(tri)], "Halon or clean agent extinguishing system", "Sistema de halón o agente limpio"),
             ("hybrid_gas", hybrid, "Hybrid (water and inert gas) fire-extinguishing system, gaseous medium", "Sistema híbrido (agua y gas inerte), medio gaseoso")]
    for key, inner, en, es in kinds:
        big = key.startswith("hybrid")
        rows.append((f"system_{key}_automatic", system(inner, False, big), f"{en}, automatically actuated", f"{es}, de actuación automática"))
        rows.append((f"system_{key}_manual", system(inner, True, big), f"{en}, manually actuated", f"{es}, de actuación manual"))
    rows += [("space_fully_sprinklered", [circle(0, 0, 1.9), centred(0, 0, "AS", 1.8)], "Fully sprinklered space", "Local totalmente protegido con rociadores"),
             ("space_partially_sprinklered", [poly(pillow(2.0, 0.45)), centred(0, 0, "AS", 1.8)], "Partially sprinklered space", "Local parcialmente protegido con rociadores"),
             ("space_nonsprinklered", [poly([(-3.6, 0), (0, 2.0), (3.6, 0), (0, -2.0)]), centred(0, 0, "NS", 1.8)], "Nonsprinklered space", "Local sin rociadores"),
             ("water_spray_system", [circle(0, 0, 1.9), centred(0, 0, "WS", 1.8)], "Water spray system", "Sistema de agua pulverizada")]
    return rows


def pump(letter_, both_flanges=True):
    out = [circle(0, 0, 1.8), centred(0, 0.3, letter_, 1.8), line(-0.8, -1.0, 0.6, -1.0), arrow_head(1.0, -1.0, 0),
           line(-1.8, 0, -2.6, 0), line(-2.6, -0.8, -2.6, 0.8)]
    if both_flanges:
        out += [line(1.8, 0, 2.6, 0), line(2.6, -0.8, 2.6, 0.8)]
    return out


def driver(code):
    motor = [(1.4 * math.cos(2 * math.pi * k / 24) - 4.2, 0.9 * math.sin(2 * math.pi * k / 24)) for k in range(24)]
    w = box_width(code, 1.8) + 1.0
    return [poly(motor), line(-4.2, -0.9, -4.2, -1.5), line(-5.0, -1.5, -3.4, -1.5), line(-2.8, 0, -2.2, 0),
            poly([(-2.2, -1.3), (-2.2 + w, -1.3), (-2.2 + w, 1.3), (-2.2, 1.3)]), line(-1.6, -0.8, -1.6, 0.4), arrow_head(-1.6, 0.9, 90),
            centred(-2.2 + (w + 1.0) / 2, 0, code, 1.8)]


def bypass():
    """Two indicating butterfly valves with a check valve between them."""
    out = []
    for x in (-6.0, 6.0):
        out += [poly([(x - 2.5, 1.5), (x + 2.5, -1.5), (x + 2.5, 1.5), (x - 2.5, -1.5)]), line(x, 0, x, 2.2),
                fill([(x, 2.2), (x + 1.2, 2.2), (x + 1.2, 3.2), (x, 3.2)])]
    return out + check_valve()


def fire_pumps():
    return [("pump_vertical_inline", pump("V"), "Vertical in-line pump (VIP)", "Bomba vertical en línea"),
            ("pump_split_case_electric", driver("E-HSC"), "Horizontal split case pump, electric", "Bomba de carcasa partida horizontal, eléctrica"),
            ("pump_split_case_diesel", driver("D-HSC") + [line(1.0, 1.3, 1.0, 1.9), line(1.0, 1.9, 2.4, 1.9)],
             "Horizontal split case pump, diesel", "Bomba de carcasa partida horizontal, diésel"),
            ("pump_vertical_turbine", pump("T", both_flanges=False) + [line(0, -1.8, 0, -2.5), line(-0.7, -2.5, 0.7, -2.5)],
             "Vertical turbine pump", "Bomba de turbina vertical"),
            ("pump_steam_turbine", driver("S-HSC") + [arc(1.0, 1.9, 0.4, 0, 180), arc(1.8, 1.9, 0.4, 180, 360)],
             "Steam turbine drive pump", "Bomba accionada por turbina de vapor"),
            ("pump_jockey", pump("J"), "Jockey pump", "Bomba jockey"),
            ("reducer_eccentric", [line(-2, -2, -2, 2, weight=PIPE), line(2, -2, 2, 2, weight=PIPE), line(-2, -2, 2, -2, weight=PIPE), line(-2, 0.6, 2, 2, weight=PIPE)],
             "Eccentric reducer", "Reducción excéntrica"),
            ("reducer_concentric", [line(-2, -2, -2, 2, weight=PIPE), line(2, -2, 2, 2, weight=PIPE), line(-2, -1.6, 2, 0, weight=PIPE), line(-2, 1.6, 2, 0, weight=PIPE)],
             "Concentric reducer", "Reducción concéntrica"),
            ("test_header_wall", [poly([(-5, -2.5), (5, -2.5), (5, 0), (-5, 0)]), centred(0, -1.25, "FPTH", 2.0), fill([(-1.6, -3.1), (1.6, -3.1), (1.6, -2.5), (-1.6, -2.5)])]
             + [e for x in (-3, 0, 3) for e in (line(x, 0, x, 0.6), circle(x, 1.8, 1.2), line(x - 0.85, 0.95, x + 0.85, 2.65), line(x - 0.85, 2.65, x + 0.85, 0.95))],
             "Wall-mounted test header", "Cabezal de prueba de pared"),
            ("test_header_freestanding", [arc(0, -1.0, 2.6, 180, 360), poly([(-5, -2.5), (5, -2.5), (5, 0), (-5, 0)]), centred(0, -1.25, "FPTH", 2.0)]
             + [e for x in (-3, 0, 3) for e in (line(x, 0, x, 0.6), circle(x, 1.8, 1.2), line(x - 0.85, 0.95, x + 0.85, 2.65), line(x - 0.85, 2.65, x + 0.85, 0.95))],
             "Freestanding test header", "Cabezal de prueba exento"),
            ("suction_control_valve", [poly([(3.6 * math.cos(2 * math.pi * k / 32), 2.0 * math.sin(2 * math.pi * k / 32)) for k in range(32)]),
                                       centred(0, 0, "SCV", 2.2), line(-3.6, 0, -4.4, 0), line(-4.4, -1.4, -4.4, 1.4), line(3.6, 0, 4.4, 0), line(4.4, -1.4, 4.4, 1.4),
                                       poly([(-1.6, 2.0), (1.6, 2.0), (1.6, 2.6), (-1.6, 2.6)]), poly([(-0.4, 2.6), (0, 3.8), (0.4, 2.6)], closed=False)],
             "Suction control valve", "Válvula de control de aspiración"),
            ("fire_meter", [circle(0, 2.4, 1.6), line(-0.7, 3.2, 0.5, 1.8), line(0, 0.8, 0, 0.3), poly([(-2.6, -2.6), (2.6, -2.6), (2.6, 0.3), (-2.6, 0.3)]),
                            circle(-1.2, -0.7, 0.4), circle(1.0, -2.0, 0.4)], "Fire meter (indicate size)", "Medidor de caudal de incendio (indicar diámetro)"),
            ("pump_bypass", bypass(),
             "Bypass of two butterfly valves and one check valve", "By-pass de dos válvulas mariposa y una de retención"),
            ("fire_pump_control_panel", box("FPCP"), "Fire pump control panel", "Tablero de control de la bomba de incendio"),
            ("jockey_pump_control_panel", box("JPCP"), "Jockey pump control panel", "Tablero de control de la bomba jockey"),
            ("transfer_switch_panel", box("TSP"), "Transfer switch panel", "Tablero de transferencia")]


# ---------------------------------------------------------------- smoke control (8.6)
def fan_blades(cx, cy, vertical=False):
    if vertical:
        return [circle(cx, cy + 0.55, 0.55), circle(cx, cy - 0.55, 0.55)]
    return [circle(cx - 0.55, cy, 0.55), circle(cx + 0.55, cy, 0.55)]


def damper(dot=False, smoke=False, motor=False):
    out = [line(-3.0, 0.8, 3.0, 0.8), line(-3.0, -0.8, 3.0, -0.8), line(0, 2.0, 0, -1.8)]
    y = -1.8
    if dot:
        out.append(disc(0, -2.6, 0.8)); y = -3.4
    if smoke:
        cy = y - 1.3
        out += [line(0, y, 0, cy + 1.04), poly(hexagon_points(0, cy, 1.2)), centred(0, cy, "S", 1.5)]
        if motor:
            out += sub_at(1.4, cy - 1.4, "M")
    return out


def smoke_control():
    return [("damper_barometric", [poly([(-1.4, 1.6), (-1.4, -1.6)], closed=False), poly([(1.4, 1.6), (1.4, -1.6)], closed=False),
                                    line(-1.0, 1.2, 1.0, -1.2), line(-1.0, 0.4, 0.6, -1.2), line(-0.6, 1.2, 1.0, -0.4),
                                    poly([(-1.8, 1.6), (-1.4, 1.6), (-1.4, 1.0), (-1.8, 1.0)]), poly([(1.4, 1.6), (1.8, 1.6), (1.8, 1.0), (1.4, 1.0)])],
             "Damper, barometric", "Compuerta barométrica"),
            ("damper_fire", damper(dot=True), "Damper, fire", "Compuerta cortafuego"),
            ("damper_fire_smoke", damper(dot=True, smoke=True), "Damper, fire/smoke", "Compuerta cortafuego y cortahumo"),
            ("damper_fire_smoke_motorized", damper(dot=True, smoke=True, motor=True), "Damper, motorized fire/smoke", "Compuerta cortafuego y cortahumo motorizada"),
            ("damper_smoke", damper(smoke=True), "Damper, smoke", "Compuerta cortahumo"),
            ("fan_duct", [arc(0, 0, 2.2, 90, 360), line(0, 2.2, 3.2, 2.2), line(3.2, 2.2, 3.2, 0.8), line(3.2, 0.8, 2.2, 0.8)],
             "Fan, duct (arrow shows flow)", "Ventilador de conducto (la flecha indica el flujo)"),
            ("fan_general", fan_blades(0, 0) + [line(0, -1.0, 0, 1.6), arrow_head(0, 2.2, 90)], "Fan, general (arrow shows flow)", "Ventilador general (la flecha indica el flujo)"),
            ("fan_roof", [arc(0, -0.8, 2.2, 0, 180), line(-2.2, -0.8, 2.2, -0.8)] + fan_blades(0, 0) + [line(0, -0.8, 0, 0.8), arrow_head(0, 1.4, 90)],
             "Fan, roof (arrow shows flow)", "Ventilador de techo (la flecha indica el flujo)"),
            ("fan_wall", fan_blades(0, 0, vertical=True) + [line(1.0, 0, -1.6, 0), arrow_head(-2.2, 0, 180)], "Fan, wall (arrow shows flow)", "Ventilador de pared (la flecha indica el flujo)"),
            ("hand_off_auto", box(width=BOX_H) + fan_blades(0, 0, vertical=True) + [line(BOX_H / 2, 0, BOX_H / 2 + 1.0, 0), line(BOX_H / 2 + 1.0, -0.8, BOX_H / 2 + 1.0, 0.8)]
             + sub_at(BOX_H / 2 + 0.4, -BOX_H / 2 - 1.6, "HOA"), "Hand (manual)/off-automatic", "Manual, apagado y automático"),
            ("pressurized_stairwell", box(width=BOX_H) + fan_blades(0, 1.4) + [line(x, -2.5, x + 0.8, 0.6) for x in (-2.2, -1.4, -0.6)],
             "Pressurized stairwell", "Escalera presurizada"),
            ("purge_manual", box(width=BOX_H) + fan_blades(0, 0, vertical=True) + [line(BOX_H / 2, 0, BOX_H / 2 + 1.0, 0), line(BOX_H / 2 + 1.0, -0.8, BOX_H / 2 + 1.0, 0.8)],
             "Purge controls, manual control", "Control de purga, manual"),
            ("ventilation_opening", [line(-4, 0, -0.6, 0), line(0.6, 0, 4, 0), line(0, -0.8, 0, 1.0), arrow_head(0, 1.6, 90)],
             "Ventilation opening (orient for intake or exhaust)", "Abertura de ventilación (orientar según admisión o extracción)")]


# ---------------------------------------------------------------- walls, openings and building features (6.3.x)
RATINGS = [("half", "1/2", "½"), ("three_quarter", "3/4", "¾"), ("1", "1", "1"), ("one_and_half", "1 1/2", "1½"),
           ("2", "2", "2"), ("3", "3", "3"), ("4", "4", "4")]


def rating_marks(rating, x0, y=0.0, h=0.8):
    """Solid marks of a fire rating from left to right; returns the drawing and the x where it ends."""
    def diamond_at(x):
        return fill([(x, y), (x + h, y + h), (x + 2 * h, y), (x + h, y - h)])
    if rating == "half":
        return [fill([(x0, y + h), (x0 + h, y), (x0, y - h)])], x0 + h
    if rating == "three_quarter":
        return [fill([(x0 + h, y), (x0 + h, y + h), (x0 + 2 * h, y), (x0 + h, y - h), (x0, y)])], x0 + 2 * h
    if rating == "one_and_half":
        return [diamond_at(x0), fill([(x0 + 2 * h, y), (x0 + 3 * h, y + h), (x0 + 3 * h, y - h)])], x0 + 3 * h
    n = int(rating)
    return [diamond_at(x0 + 2 * h * k) for k in range(n)], x0 + 2 * h * n


def wall(rating=None, smoke=False, fire_wall=False):
    out = [line(-6, 0, 6, 0)]
    end = -1.0
    if rating:
        marks, end = rating_marks(rating, -1.6)
        out += marks
    if smoke:
        out.append(text(end + 0.3, -0.7, "S", 1.8, "start"))
    if fire_wall:
        out.append(text(end + 0.3, 0.5, "F", 1.8, "start"))
    return out


def door(rating=None, smoke=False):
    """A door swing seen in plan: frame, dashed quarter arc, threshold double line; the rating marks inside."""
    out = [line(-4, 0.3, 4, 0.3), line(-4, -0.3, 4, -0.3), line(-4.4, -0.6, -4.0, 0.6), line(4.0, -0.6, 4.4, 0.6),
           line(-3.6, 0.3, -3.6, 7.0, dashed=True), line(-3.6, 7.0, -2.8, 7.0)]
    out += [arc(-3.6, 0.3, 7.0, a, a + 7) for a in range(0, 84, 12)]
    end = -1.8
    if rating:
        marks, end = rating_marks(rating, -1.8, 2.6)
        out += marks
    if smoke:
        out.append(text(end + 0.3, 1.9, "S", 1.8, "start"))
    return out


def brackets(w, h, dashed=False, corners=False):
    """A shaft outline: a full rectangle, or only its corners."""
    x, y = w / 2, h / 2
    if not corners:
        return [line(-x, -y, x, -y, dashed), line(x, -y, x, y, dashed), line(x, y, -x, y, dashed), line(-x, y, -x, -y, dashed)]
    c = min(w, h) * 0.3
    out = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            out += [line(sx * x, sy * y, sx * (x - c), sy * y, dashed), line(sx * x, sy * y, sx * x, sy * (y - c), dashed)]
    return out


def stairs(outline_dashed=None, open_shaft=False):
    w, h = (8.0, 1.6) if open_shaft else (8.0, 5.0)
    out = [] if outline_dashed is None else brackets(w + 1.2, h + 1.2, dashed=outline_dashed)
    out += [poly([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)])]
    out += [line(-w / 2 + k * w / 10, -h / 2, -w / 2 + k * w / 10, h / 2) for k in range(1, 10)]
    if not open_shaft:
        out.append(line(-w / 2, 0, w / 2, 0))
    return out


def tank(w, h, dashed=False):
    r = h / 2
    pts = [(w / 2 - r + r * math.cos(math.radians(a)), r * math.sin(math.radians(a))) for a in range(-90, 91, 15)]
    pts += [(-w / 2 + r + r * math.cos(math.radians(a)), r * math.sin(math.radians(a))) for a in range(90, 271, 15)]
    return [line(*pts[k], *pts[(k + 1) % len(pts)], dashed) for k in range(len(pts))] if dashed else [poly(pts)]


def heart(cx, cy, s):
    pts = []
    for k in range(48):
        t = 2 * math.pi * k / 48
        pts.append((cx + s * 16 * math.sin(t) ** 3 / 16, cy + s * (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)) / 16))
    return poly(pts)


def walls():
    rows = [("wall", wall(), "Wall (basic shape)", "Muro (forma básica)"),
            ("wall_smoke", [line(-6, 0, 6, 0), centred(0, 0.9, "S", 1.8)], "Smoke-rated wall", "Muro cortahumo")]
    for key, en_h, es_h in RATINGS:
        if key == "one_and_half":
            continue
        rows.append((f"wall_fire_{key}h", wall(key), f"{en_h}-hour fire-rated wall", f"Muro con resistencia al fuego de {es_h} h"))
        if key in ("2", "3", "4"):
            rows.append((f"fire_wall_{key}h", wall(key, fire_wall=True), f"{en_h}-hour fire wall", f"Muro cortafuego de {es_h} h"))
        rows.append((f"wall_fire_smoke_{key}h", wall(key, smoke=True), f"{en_h}-hour fire/smoke-rated wall",
                     f"Muro cortafuego y cortahumo de {es_h} h"))
    rows.append(("parapet", [line(0, -2.5, 0, 2.5), line(0, 0, 4.5, 0)] + [line(x, -0.7, x, 0.7) for x in (1.3, 2.4, 3.5)],
                 "Parapet (one cross for each 150 mm above the roof)", "Parapeto (una marca por cada 150 mm sobre la cubierta)"))
    return rows


def openings():
    rows = [("wall_opening", [line(-6, 0, -1.8, 0), line(1.8, 0, 6, 0)], "Opening in wall", "Abertura en muro"),
            ("wall_fire_door", [line(-6, 0, -1.8, 0), line(-1.8, 0, 0.4, 1.4), line(1.8, 0, 6, 0)],
             "Rated fire door in wall (less than 3 hours)", "Puerta cortafuego en muro (menos de 3 h)"),
            ("wall_fire_door_3h", [line(-6, 0, -1.8, 0), poly([(-1.8, 0), (0.4, 1.4), (0.7, 1.0), (-1.4, -0.3)]), line(1.8, 0, 6, 0)],
             "Fire door in wall (3-hour rated)", "Puerta cortafuego en muro (3 h)"),
            ("elevator_combustible_shaft", brackets(5, 5, dashed=True) + [centred(0, 0, "E")], "Elevator in combustible shaft", "Ascensor en pasadizo combustible"),
            ("elevator_noncombustible_shaft", brackets(5, 5) + [centred(0, 0, "E")], "Elevator in noncombustible shaft", "Ascensor en pasadizo incombustible"),
            ("open_hoistway", brackets(5, 5, corners=True) + [centred(0, 0, "E")], "Open hoistway", "Pasadizo abierto"),
            ("escalator", brackets(9.2, 4.2) + [poly([(-4, -1.5), (4, -1.5), (4, 1.5), (-4, 1.5)])] + [line(x, -1.5, x, 1.5) for x in (-3, -2, -1, 0, 1, 2, 3)],
             "Escalator", "Escalera mecánica"),
            ("stairs_combustible_shaft", stairs(True), "Stairs in combustible shaft", "Escalera en caja combustible"),
            ("stairs_fire_rated_shaft", stairs(False), "Stairs in fire-rated shaft", "Escalera en caja resistente al fuego"),
            ("stairs_open_shaft", stairs(None, open_shaft=True), "Stairs in open shaft", "Escalera abierta"),
            ("skylight", brackets(6, 5, dashed=True, corners=True) + [centred(0, 0, "SL")], "Skylight", "Claraboya"),
            ("egress_identifier", [text(-0.2, -0.9, "E:", H, "end"), slot("component", 0.2, -0.9, "EX1", H)],
             "Egress component identifier (EX#, HE, EP, CP...)", "Identificador de componente de egreso (EX#, HE, EP, CP...)"),
            ("egress_capacity", [text(-4.8, -0.9, "<", H, "middle"), slot("capacity", 0, -0.9, "25", H, "middle"), text(4.8, -0.9, ">", H, "middle")],
             "Egress component capacity (persons)", "Capacidad del componente de egreso (personas)"),
            ("governing_capacity", [text(-5.6, -0.9, "<<", H, "middle"), slot("capacity", 0, -0.9, "100", H, "middle"), text(5.6, -0.9, ">>", H, "middle")],
             "Governing component capacity (persons)", "Capacidad del componente que gobierna (personas)"),
            ("travel_distance", [slot("to_component", -1.2, -0.9, "30", H, "end"), text(0, -0.9, ">", H, "middle"), slot("to_exit", 1.2, -0.9, "45", H, "start")],
             "Travel distance (to the egress component and to the exit)", "Distancia de recorrido (al componente de egreso y a la salida)"),
            ("occupancy_capacity", [slot("capacity", 0, 0.8, "120", H, "middle"), line(-3, 0, 3, 0), disc(-3.6, 0, 0.3), slot("load", 0, -3.0, "95", H, "middle")],
             "Occupancy capacity (top: capacity, bottom: occupant load)", "Capacidad de ocupación (arriba: capacidad, abajo: carga de ocupantes)")]
    rows += [("fire_door", door(), "Fire door", "Puerta cortafuego"),
             ("door_nonrated", door(), "Non-rated fire door", "Puerta sin resistencia al fuego"),
             ("door_nonrated_smoke", door(smoke=True), "Non-rated smoke-resistant fire door", "Puerta cortahumo sin resistencia al fuego"),
             ("door_fire_20min", door() + [poly([(-1.8, 3.4), (-1.0, 2.6), (-1.8, 1.8)])], "20-minute fire-rated fire door", "Puerta cortafuego de 20 min"),
             ("door_fire_20min_smoke", door(smoke=True) + [poly([(-1.8, 3.4), (-1.0, 2.6), (-1.8, 1.8)])],
              "20-minute fire-rated, smoke-resistant fire door", "Puerta cortafuego y cortahumo de 20 min")]
    for key, en_h, es_h in RATINGS[:-1]:  # the standard has no 4-hour door
        rows.append((f"door_fire_{key}h", door(key), f"{en_h}-hour fire-rated fire door", f"Puerta cortafuego de {es_h} h"))
        rows.append((f"door_fire_{key}h_smoke", door(key, smoke=True), f"{en_h}-hour fire-rated, smoke-resistant fire door",
                     f"Puerta cortafuego y cortahumo de {es_h} h"))
    rows += [("exit", [line(-6, 0, 6, 0, weight=100)], "Exit (wide solid line)", "Salida (línea ancha continua)"),
             ("exit_access", [line(-6, 0, 6, 0, dashed="long", weight=100)], "Exit access (wide dashed line)", "Acceso a la salida (línea ancha a trazos)"),
             ("exit_discharge", [line(-6, 0, 6, 0, dashed=True, weight=100)], "Exit discharge (wide short dashed line)", "Descarga de la salida (línea ancha a trazos cortos)")]
    return rows


def floors():
    ground = []
    for k in range(4):
        x = -6 + 3 * k
        ground += [line(x, y, x + 1.2, y) for y in (-0.4, 0, 0.4)] + [line(x + 1.5 + 0.4 * j, -0.4, x + 1.5 + 0.4 * j, 0.4) for j in range(3)]
    return [("floor_fire_resistive", [line(-6, 0, 6, 0, weight=50)], "Fire-resistive floor or roof", "Entrepiso o cubierta resistente al fuego"),
            ("floor_wood_joisted", [line(-6, 0, 6, 0)] + [line(x, 0, x, -0.9) for x in range(-6, 7, 1)], "Wood-joisted floor or roof", "Entrepiso o cubierta de vigas de madera"),
            ("floor_other", [line(-6, 0, 6, 0), slot("construction", 0, -2.6, "steel deck on steel joists", SUB, "middle")],
             "Other floor or roof (note construction)", "Otro entrepiso o cubierta (indicar construcción)"),
            ("floor_ceiling_assembly", [line(-6, 0.4, 6, 0.4), line(-6, -0.4, 6, -0.4)], "Floor/ceiling or roof/ceiling assembly", "Conjunto entrepiso-cielorraso o cubierta-cielorraso"),
            ("floor_on_ground", ground, "Floor on ground", "Piso sobre terreno"),
            ("roof_truss", [poly([(-6, 0), (6, 0), (0, 3.4)]), line(0, 3.4, 0, 0, dashed=True), line(-3, 1.7, 0, 0, dashed=True), line(3, 1.7, 0, 0, dashed=True)],
             "Truss roof (note construction)", "Cubierta de cerchas (indicar construcción)")]


def building_features():
    boiler = [poly([(-3, -2), (3, -2), (3, 2), (-3, 2)])]
    for k in range(1, 10):
        d = k * 1.0
        boiler.append(line(-3 + max(0, d - 4), -2 + min(d, 4), -3 + min(d, 6), -2 + max(0, d - 6)))
        boiler.append(line(3 - max(0, d - 4), -2 + min(d, 4), 3 - min(d, 6), -2 + max(0, d - 6)))
    return [("boiler", boiler, "Boiler", "Caldera"),
            ("chimney", [circle(0, 0, 2.2), disc(0, 0, 0.7)] + [line(0.7 * math.cos(math.radians(a)), 0.7 * math.sin(math.radians(a)),
                                                                         2.2 * math.cos(math.radians(a)), 2.2 * math.sin(math.radians(a))) for a in (60, 200, 320)],
             "Chimney (describe height and construction)", "Chimenea (indicar altura y construcción)"),
            ("fire_escape", [line(0, -4, 0, 4, dashed="long"), poly([(0, 1.6), (3.0, -0.4), (3.6, 0.4), (0.6, 2.4)])]
             + [line(0.6 + 0.6 * k, 1.2 - 0.4 * k, 1.2 + 0.6 * k, 2.0 - 0.4 * k) for k in range(4)], "Fire escape", "Escalera exterior de escape"),
            ("tank_horizontal_aboveground", tank(7, 2.8), "Horizontal aboveground tank", "Tanque horizontal sobre el terreno"),
            ("tank_vertical_aboveground", [circle(0, 0, 2.4)], "Vertical aboveground tank", "Tanque vertical sobre el terreno"),
            ("tank_belowground", tank(7, 2.8, dashed=True), "Belowground tank", "Tanque enterrado"),
            ("hazardous_class1_div1", [fill([(-3.5, -2), (3.5, -2), (3.5, 2), (-3.5, 2)], 0xD0D0D0), poly([(-3.5, -2), (3.5, -2), (3.5, 2), (-3.5, 2)])],
             "Class I, Division 1 or Zone 0 hazardous location (hatch)", "Área clasificada Clase I, División 1 o Zona 0 (relleno)"),
            ("aed", [line(-5, 0, 5, 0), line(-5, -1.6, 5, -1.6), line(-5, 0.6, -5, -2.2), line(5, 0.6, 5, -2.2), heart(0, 1.6, 1.1)],
             "Automated external defibrillator (AED) location", "Ubicación de desfibrilador externo automático (DEA)")]


# ---------------------------------------------------------------- emergency lighting, exit marking and alarms (7.4, 7.5)
def x_circle(r=1.6, quarters=()):
    """A circle with an X; the listed quarters (bottom, top, left, right) are filled."""
    out = [circle(0, 0, r)] + rays(0, 0, 0, r)
    centre = {"right": 0, "top": 90, "left": 180, "bottom": 270}
    for q in quarters:
        a = centre[q]
        out.append(fill([(0, 0)] + [(r * math.cos(math.radians(a - 45 + 6 * k)), r * math.sin(math.radians(a - 45 + 6 * k))) for k in range(16)]))
    return out


def battery_unit(centre=None):
    out = [poly([(-4, 0), (4, 0), (4, 2.2), (-4, 2.2)]), poly([(-4.8, 0), (-3.6, 0), (-4.2, -1.2)])]
    for x in (0.0, 4.2):
        if x == 0.0 and centre:
            continue
        out += [line(x - 0.6, 0, x, -1.2, dashed=True), line(x, -1.2, x + 0.6, 0, dashed=True)]
    if centre:
        out += [circle(0, 0.6, 0.9)] + rays(0, 0.6, 0, 0.9) + [fill([(0, 0.6), (-0.64, -0.04), (0.64, -0.04)])]
    return out


def wall_line(x0=-6, x1=6):
    return [line(x0, 0, x1, 0), line(x0, -0.8, x1, -0.8), line(x0 + 0.3, 0.4, x0 - 0.3, -1.2), line(x1 + 0.3, 0.4, x1 - 0.3, -1.2)]


def lighting():
    sounder = [poly([(-1.8, 0), (0, 1.8), (1.8, 0), (0, -1.8)]), centred(0, 0, "E", 1.8), line(2.6, -1.4, 2.6, 1.4), arrow_head(2.6, 2.0, 90)]
    return [("emergency_light_battery", battery_unit(), "Emergency light, battery-powered (indicate number of lamps)",
             "Luz de emergencia autónoma (indicar número de lámparas)"),
            ("exit_sign_single", x_circle(quarters=("bottom",)) + [line(-0.8, -2.6, 0.6, -2.6), arrow_head(1.2, -2.6, 0)],
             "Illuminated exit sign, single face (indicate flow direction)", "Cartel de salida iluminado, una cara (indicar sentido)"),
            ("exit_sign_double", x_circle(quarters=("bottom", "top")) + [line(-0.8, -2.6, 0.6, -2.6), arrow_head(1.2, -2.6, 0),
                                                                        line(-0.8, 2.6, 0.6, 2.6), arrow_head(1.2, 2.6, 0)],
             "Illuminated exit sign, double face (indicate flow direction)", "Cartel de salida iluminado, dos caras (indicar sentido)"),
            ("emergency_light_exit_sign", battery_unit(centre=True), "Combined battery-powered emergency light and exit sign",
             "Luz de emergencia autónoma con cartel de salida"),
            ("exit_lighting", x_circle(quarters=("left", "bottom")) + [line(1.6, 0, 2.6, 0), line(2.6, -1.2, 2.6, 1.2),
                                                                       line(-2.6, -1.2, -2.6, 1.0), arrow_head(-2.6, 1.6, 90)],
             "Exit lighting (fixture, arrows and exit face as on drawings)", "Iluminación de salida (equipo, flechas y cara según planos)"),
            ("emergency_luminaire", [circle(0, 0, 1.4), fill([(1.4 * math.cos(math.radians(a)), 1.4 * math.sin(math.radians(a))) for a in range(45, 226, 10)])],
             "Luminaire providing emergency illumination", "Luminaria con iluminación de emergencia"),
            ("directional_sounder_wall", [line(-3.4, -1.2, -3.4, 1.2), line(-3.4, 0, -1.8, 0)] + sounder,
             "Directional sounder, exit marking audible appliance, wall mounted", "Sonador direccional de señalización de salida, de pared"),
            ("directional_sounder_ceiling", sounder, "Directional sounder, exit marking audible appliance, ceiling mounted",
             "Sonador direccional de señalización de salida, de techo"),
            ("exit_strip_lighting", [line(-2.2, -1.4, -2.2, 1.4), line(2.2, -1.4, 2.2, 1.4), line(-2.2, 0, 1.0, 0), arrow_head(1.8, 0, 0), centred(0, 1.8, "E", 1.8)],
             "Directional exit indicating strip lighting", "Banda luminosa direccional de salida"),
            ("water_motor_gong", wall_line() + [fill([(1.2 * math.cos(math.radians(a)), 1.2 * math.sin(math.radians(a))) for a in range(0, 181, 15)]),
                                                arc(0, 0, 2.0, 40, 140), centred(0, 3.4, "W", 2.0)],
             "Water motor alarm (water motor gong)", "Alarma hidromecánica (campana hidráulica)"),
            ("electric_bell", wall_line() + [fill([(1.2 * math.cos(math.radians(a)), 1.2 * math.sin(math.radians(a))) for a in range(0, 181, 15)]),
                                             centred(0, 2.6, "E", 2.0)], "Electric bell", "Campana eléctrica")]


# ---------------------------------------------------------------- special extinguishing equipment (7.9)
def container(code="", big=False):
    r = 1.8 if big else 1.3
    out = [poly([(-2.6, -r), (-1.0, -r), (-1.0, r), (-2.6, r)]), line(-2.0, -r, -2.0, r), arc(-1.0 + r * 0.05, 0, r, -90, 90),
           line(-1.0, r, -1.0 + r * 0.05, r), line(-1.0, -r, -1.0 + r * 0.05, -r)]
    return out + sub_at(r * 0.4, -r - 1.6, code)


def special_equipment():
    link = [arc(-2.2, 0, 1.2, 90, 270), arc(2.2, 0, 1.2, 270, 90), line(-2.2, 1.2, 2.2, 1.2), line(-2.2, -1.2, 2.2, -1.2),
            circle(-2.2, 0, 0.3), circle(2.2, 0, 0.3), poly([(-0.4, 1.2), (0.3, 0.1), (-0.3, -0.1), (0.4, -1.2)], closed=False)]
    rows = [("agent_container", container(), "Agent storage container (specify agent and mounting)", "Contenedor de agente (indicar agente y montaje)")]
    for key, code, en, es in [("foam", "FO", "foam", "espuma"), ("halon", "HL", "Halon", "halón"), ("co2", "CO₂", "carbon dioxide", "dióxido de carbono"),
                              ("clean_agent", "CA", "clean agent", "agente limpio"), ("dry_chemical", "DC", "dry chemical", "polvo químico"),
                              ("water_mist", "WM", "water mist", "agua nebulizada"), ("wet_chemical", "WC", "wet chemical", "químico húmedo")]:
        rows.append((f"agent_container_{key}", container(code), f"Agent storage container, {en}", f"Contenedor de agente, {es}"))
    rows += [("agent_container_hybrid_water", container("HY-W", big=True), "Water storage container of a hybrid (water and inert gas) system",
              "Contenedor de agua de sistema híbrido (agua y gas inerte)"),
             ("agent_container_hybrid_gas", container("HY-IG", big=True), "Inert gas storage container of a hybrid (water and inert gas) system",
              "Contenedor de gas inerte de sistema híbrido (agua y gas inerte)"),
             ("special_spray_nozzle", [line(-5, 0, 5, 0, dashed="long"), line(0, 0, 0, 2.0), arrow_head(0, 2.8, 90)],
              "Special spray nozzle (specify type, orifice and size)", "Boquilla especial (indicar tipo, orificio y tamaño)"),
             ("fusible_link", link, "Fusible link (specify degrees)", "Fusible térmico (indicar temperatura)"),
             ("fusible_link_electrothermal", link + sub_at(3.0, -2.6, "ETL"), "Fusible link with electrothermal feature", "Fusible térmico con disparo electrotérmico"),
             ("sprinkler_upright_sprig_rated", head("sprig") + [slot("temperature", 1.4, 1.0, "93 °C", SUB)],
              "Upright sprinkler on sprig with its temperature rating", "Rociador montante sobre derivación con su temperatura"),
             ("sprinkler_pendent_drop_rated", head("drop") + [slot("temperature", 1.4, 1.0, "141 °C", SUB)],
              "Pendent sprinkler on drop with its temperature rating", "Rociador colgante sobre bajada con su temperatura")]
    return rows


# ---------------------------------------------------------------- emergency responder radio (8.7)
def antenna(stem=False):
    out = [disc(0, 0, 0.3)] + [arc(0, 0, r, a - 40, a + 40) for r in (1.0, 1.7) for a in (0, 180)]
    if stem:
        out += [line(0, 0, 0, -2.4), line(-1.0, -2.4, 1.0, -2.4)]
    return out


def radio():
    return [("arcs", box("ARCS", height=3.6), "In-building auxiliary radio communication system", "Sistema auxiliar de radiocomunicación en el edificio"),
            ("erces", box("ERCES", height=3.6), "Emergency responder communication enhancement system (ERCES)",
             "Sistema de refuerzo de comunicaciones para servicios de emergencia (ERCES)"),
            ("erces_fiber_repeater", box("ERCES", "F", height=3.6), "ERCES fiber repeater", "Repetidor de fibra del ERCES"),
            ("erces_annunciator", box("ERCES A", height=3.6), "ERCES annunciator", "Anunciador del ERCES"),
            ("antenna_ceiling", antenna(), "Ceiling-mounted antenna", "Antena de techo"),
            ("antenna_wall", antenna(stem=True), "Wall-mounted antenna", "Antena de pared"),
            ("antenna_wall_donor", antenna(stem=True) + sub_at(1.2, -3.4, "D"), "Wall-mounted antenna (donor)", "Antena de pared (donante)"),
            ("antenna_directional", antenna() + [line(1.6, 2.4, -1.0, 2.4), arrow_head(-1.6, 2.4, 180)], "Directional antenna", "Antena direccional"),
            ("antenna_omnidirectional", antenna() + [line(-1.0, 2.4, 1.0, 2.4), arrow_head(-1.6, 2.4, 180), arrow_head(1.6, 2.4, 0)],
             "Omnidirectional antenna", "Antena omnidireccional"),
            ("splitter", [line(-1.6, 0, 0.6, 0), arrow_head(-2.2, 0, 180), line(0.6, 0, 2.4, 1.2), line(0.6, 0, 2.4, -1.2),
                          arrow_head(2.9, 1.5, 33.7), arrow_head(2.9, -1.5, -33.7)], "Splitter", "Divisor")]


# ---------------------------------------------------------------- pre-incident planning (9.2 to 9.5)
def plan_triangle(code=""):
    out = [poly([(-3.0, -2.2), (3.0, -2.2), (0, 3.0)])]
    return out + ([centred(0, -0.9, code, 1.7 if len(code) > 2 else 1.9)] if code else [])


def plan_diamond(code=""):
    out = [poly([(-3.6, 0), (0, 2.1), (3.6, 0), (0, -2.1)])]
    return out + ([centred(0, 0, code, 1.8)] if code else [])


def plan_circle(code=""):
    return [circle(0, 0, 2.2)] + ([centred(0, 0, code, 1.6 if len(code) > 2 else 1.9)] if code else [])


def plan_square(code=""):
    return [poly([(-2.2, -2.2), (2.2, -2.2), (2.2, 2.2), (-2.2, 2.2)])] + ([centred(0, 0, code, 1.9)] if code else [])


def preplan():
    rows = [("preplan_feature", plan_triangle(), "Pre-incident plan: access, assessment, ventilation features and utility shutoffs (basic shape)",
             "Plan de preincendio: accesos, puntos de evaluación, ventilación y cortes de servicios (forma básica)")]
    for code, key, en, es in [("FD", "access_point", "Fire department access point", "Acceso para bomberos"),
                              ("K", "key_box", "Fire department key box", "Caja de llaves para bomberos"),
                              ("RA", "roof_access", "Roof access", "Acceso a la cubierta"),
                              ("AP", "annunciator", "Fire alarm annunciator panel", "Panel anunciador de alarma"),
                              ("RP", "reset_panel", "Fire alarm reset panel", "Panel de reposición de alarma"),
                              ("CP", "voice_panel", "Fire alarm voice communication panel", "Panel de comunicación por voz"),
                              ("SP", "smoke_control_panel", "Smoke control and pressurization panel", "Panel de control de humo y presurización"),
                              ("WB", "water_flow_bell", "Sprinkler system water flow bell", "Campana de flujo del sistema de rociadores"),
                              ("SL", "skylight", "Ventilation feature: skylight", "Ventilación: claraboya"),
                              ("SV", "smoke_vent", "Ventilation feature: smoke vent", "Ventilación: exutorio de humo"),
                              ("E", "shutoff_electric", "Utility shutoff: electric", "Corte de servicio: electricidad"),
                              ("W", "shutoff_water", "Utility shutoff: domestic water", "Corte de servicio: agua"),
                              ("G", "shutoff_gas", "Utility shutoff: gas", "Corte de servicio: gas"),
                              ("LPG", "shutoff_lpg", "LP-Gas shutoff", "Corte de GLP"),
                              ("NG", "shutoff_natural_gas", "Natural gas shutoff", "Corte de gas natural"),
                              ("CNG", "shutoff_cng", "Compressed natural gas shutoff", "Corte de GNC")]:
        rows.append((f"preplan_{key}", plan_triangle(code), en, es))
    rows.append(("preplan_detection", plan_diamond(), "Pre-incident plan: detection and extinguishing equipment (basic shape)",
                 "Plan de preincendio: detección y extinción (forma básica)"))
    for code, key, en, es in [("DD", "duct_detector", "Duct detector", "Detector de conducto"), ("HD", "heat_detector", "Heat detector", "Detector de temperatura"),
                              ("SD", "smoke_detector", "Smoke detector", "Detector de humo"), ("FS", "flow_switch", "Flow switch (water)", "Interruptor de flujo (agua)"),
                              ("FG", "fuel_gas", "Fuel gas system", "Sistema de gas combustible"),
                              ("PS", "pull_station", "Manual station (pull station, fire alarm box)", "Pulsador manual"),
                              ("TS", "tamper_switch", "Tamper switch", "Supervisor de válvula"), ("HL", "halon", "Halon system", "Sistema de halón"),
                              ("DC", "dry_chemical", "Dry chemical system", "Sistema de polvo químico"),
                              ("CO₂", "co2", "Carbon dioxide system", "Sistema de dióxido de carbono"),
                              ("WC", "wet_chemical", "Wet chemical system", "Sistema de químico húmedo"), ("FO", "foam", "Foam system", "Sistema de espuma"),
                              ("CA", "clean_agent", "Clean agent system", "Sistema de agente limpio"),
                              ("BSD", "beam_detector", "Beam smoke detector", "Detector de humo lineal")]:
        rows.append((f"preplan_{key}", plan_diamond(code), en, es))
    rows.append(("preplan_water", plan_circle(), "Pre-incident plan: water flow control valves and water sources (basic shape)",
                 "Plan de preincendio: válvulas de control y fuentes de agua (forma básica)"))
    for code, key, en, es in [("PIV", "post_indicator_valve", "Post-indicator valve", "Válvula con poste indicador"),
                              ("RV", "riser_valve", "Riser valve", "Válvula de montante"), ("ZV", "zone_valve", "Sprinkler zone valve", "Válvula de zona de rociadores"),
                              ("SCV", "sectional_valve", "Sectional control valve", "Válvula de sectorización"),
                              ("HC", "hose_cabinet", "Hose cabinet or connection", "Gabinete o conexión de manguera"),
                              ("WH", "wall_hydrant", "Wall hydrant", "Hidrante de pared"), ("TH", "test_header", "Test header (fire pump)", "Cabezal de prueba (bomba)"),
                              ("TC", "inspector_test", "Inspector's test connection", "Conexión de prueba del inspector"),
                              ("FH", "fire_hydrant", "Fire hydrant", "Hidrante"), ("FDC", "fdc", "Fire department connection", "Boca de impulsión"),
                              ("DS", "drafting_site", "Drafting site", "Punto de aspiración"), ("WT", "water_tank", "Water tank", "Tanque de agua")]:
        rows.append((f"preplan_{key}", plan_circle(code), en, es))
    rows.append(("preplan_room", plan_square(), "Pre-incident plan: equipment room (basic shape)", "Plan de preincendio: sala de equipos (forma básica)"))
    for code, key, en, es in [("AC", "ac_room", "Air-conditioning equipment room", "Sala de aire acondicionado"),
                              ("EE", "elevator_room", "Elevator equipment room", "Sala de máquinas de ascensores"),
                              ("EG", "generator_room", "Emergency generator room", "Sala del grupo electrógeno"),
                              ("FP", "fire_pump_room", "Fire pump room", "Sala de bombas de incendio"),
                              ("TE", "telephone_room", "Telephone equipment room", "Sala de equipos telefónicos"),
                              ("BR", "boiler_room", "Boiler room", "Sala de calderas"),
                              ("ET", "electrical_room", "Electrical/transformer room", "Sala eléctrica o de transformadores")]:
        rows.append((f"preplan_{key}", plan_square(code), en, es))
    return rows


# ---------------------------------------------------------------- safety signs (4.2, 5.2)
# Own simplified pictograms in the safety colours, drawn from primitives (not traced from the standard).
GREEN, RED, BLUE, YELLOW = 0x008A3E, 0xC8102E, 0x1F5AA6, 0xF2B705
SIGN = 5.0  # half side of a square sign


def rect(x0, y0, x1, y1, c):
    return fill([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], c)


def cdisc(cx, cy, r, c):
    return fill(ring(cx, cy, r), c)


def annulus(cx, cy, r_out, r_in, c, n=48):
    outer = [(cx + r_out * math.cos(2 * math.pi * k / n), cy + r_out * math.sin(2 * math.pi * k / n)) for k in range(n + 1)]
    inner = [(cx + r_in * math.cos(-2 * math.pi * k / n), cy + r_in * math.sin(-2 * math.pi * k / n)) for k in range(n + 1)]
    return fill(outer + inner, c)


def bar(x1, y1, x2, y2, w, c):
    """A straight stroke of width w as a filled quadrilateral, with round ends."""
    dx, dy = x2 - x1, y2 - y1
    n = math.hypot(dx, dy) or 1.0
    ox, oy = -dy / n * w / 2, dx / n * w / 2
    return [fill([(x1 + ox, y1 + oy), (x2 + ox, y2 + oy), (x2 - ox, y2 - oy), (x1 - ox, y1 - oy)], c), cdisc(x1, y1, w / 2, c), cdisc(x2, y2, w / 2, c)]


def strokes(points, w, c, ox=0.0, oy=0.0, s=1.0):
    out = []
    for (x1, y1), (x2, y2) in zip(points, points[1:]):
        out += bar(ox + s * x1, oy + s * y1, ox + s * x2, oy + s * y2, w * s, c)
    return out


POSES = {"run": dict(head=(0.14, 0.9), limbs=[[(0.08, 0.74), (-0.02, 0.44)], [(0.08, 0.7), (0.26, 0.6), (0.42, 0.7)],
                                                [(0.08, 0.7), (-0.1, 0.62), (-0.24, 0.5)], [(-0.02, 0.44), (0.18, 0.28), (0.14, 0.04), (0.28, 0.02)],
                                                [(-0.02, 0.44), (-0.16, 0.26), (-0.38, 0.22)]]),
         "walk": dict(head=(0.06, 0.9), limbs=[[(0.04, 0.76), (0.0, 0.46)], [(0.04, 0.72), (0.2, 0.56)], [(0.04, 0.72), (-0.12, 0.56)],
                                                 [(0.0, 0.46), (0.16, 0.28), (0.14, 0.06)], [(0.0, 0.46), (-0.1, 0.25), (-0.1, 0.02)]]),
         "stand": dict(head=(0.0, 0.9), limbs=[[(0.0, 0.76), (0.0, 0.44)], [(0.0, 0.72), (0.12, 0.46)], [(0.0, 0.72), (-0.12, 0.46)],
                                                 [(0.0, 0.44), (0.08, 0.02)], [(0.0, 0.44), (-0.08, 0.02)]])}


def figure(pose, ox, oy, s, c, mirror=False):
    p = POSES[pose]
    m = -1 if mirror else 1
    out = [cdisc(ox + m * s * p["head"][0], oy + s * p["head"][1], 0.09 * s, c)]
    for limb in p["limbs"]:
        out += strokes([(m * x, y) for x, y in limb], 0.1, c, ox, oy, s)
    return out


def block_arrow(cx, cy, length, angle, c):
    a = math.radians(angle)
    pts = [(-0.5, -0.17), (0.05, -0.17), (0.05, -0.45), (0.5, 0), (0.05, 0.45), (0.05, 0.17), (-0.5, 0.17)]
    return fill([(cx + length * (x * math.cos(a) - y * math.sin(a)), cy + length * (x * math.sin(a) + y * math.cos(a))) for x, y in pts], c)


def flame_shape(cx, cy, h, c):
    pts = [(0, 1), (0.16, 0.66), (0.3, 0.78), (0.38, 0.4), (0.3, 0.1), (0.12, 0), (-0.12, 0), (-0.3, 0.1), (-0.36, 0.36), (-0.22, 0.58),
           (-0.12, 0.44), (-0.04, 0.7)]
    return fill([(cx + h * x, cy + h * y) for x, y in pts], c)


def square_field(c, half=SIGN):
    return [rect(-half, -half, half, half, c)]


def framed_white(half_w=SIGN, half_h=SIGN):
    return [rect(-half_w, -half_h, half_w, half_h, WHITE), poly([(-half_w, -half_h), (half_w, -half_h), (half_w, half_h), (-half_w, half_h)])]


def exit_pictogram(cx=0.0, cy=0.0, half=SIGN, field=GREEN, extra=None):
    out = [rect(cx - half, cy - half, cx + half, cy + half, field), rect(cx - 0.6 * half, cy - 0.85 * half, cx + 0.8 * half, cy + 0.85 * half, WHITE)]
    out += figure("run", cx - 0.05 * half, cy - 0.8 * half, 1.5 * half, field)
    return out + (extra or [])


def wheelchair(ox, oy, s, c):
    out = [cdisc(ox + 0.12 * s, oy + 0.9 * s, 0.09 * s, c), annulus(ox + 0.02 * s, oy + 0.28 * s, 0.3 * s, 0.22 * s, c)]
    out += strokes([(0.08, 0.76), (0.04, 0.46), (0.34, 0.46), (0.46, 0.12)], 0.1, c, ox, oy, s)
    return out + strokes([(0.06, 0.66), (0.3, 0.62)], 0.08, c, ox, oy, s)


def prohibition(inner, r=SIGN):
    slash = bar(-0.7 * r, 0.7 * r, 0.7 * r, -0.7 * r, 0.16 * r, RED)
    return [cdisc(0, 0, r, WHITE)] + inner + [annulus(0, 0, r, 0.82 * r, RED)] + slash


def stairs_fill(x0, y0, w, h, steps, c, down_left=True):
    pts = [(x0, y0), (x0 + w, y0)]
    for k in range(steps):
        x = x0 + w - k * w / steps
        y = y0 + (k + 1) * h / steps
        pts += [(x, y), (x - w / steps, y)]
    return fill(pts if down_left else [(2 * x0 + w - x, y) for x, y in pts], c)


def sprinkler_head(ox, oy, s, c, field):
    return [annulus(ox, oy, 0.22 * s, 0.14 * s, c), rect(ox - 0.035 * s, oy - 0.2 * s, ox + 0.035 * s, oy + 0.2 * s, c),
            rect(ox - 0.12 * s, oy + 0.2 * s, ox + 0.12 * s, oy + 0.27 * s, c), rect(ox - 0.06 * s, oy - 0.3 * s, ox + 0.06 * s, oy - 0.2 * s, c)]


def siamese(ox, oy, s, c):
    return strokes([(0, 0.25), (0, 0.05)], 0.12, c, ox, oy, s) + strokes([(0, 0.05), (-0.3, -0.25)], 0.12, c, ox, oy, s) + \
        strokes([(0, 0.05), (0.3, -0.25)], 0.12, c, ox, oy, s)


def hose_reel(ox, oy, s, c):
    out = [rect(ox + s * (-0.4 + 0.11 * k), oy - 0.3 * s, ox + s * (-0.34 + 0.11 * k), oy + 0.3 * s, c) for k in range(6)]
    out += strokes([(0.28, 0.25), (0.28, -0.35)], 0.06, c, ox, oy, s)
    return out + [annulus(ox + 0.42 * s, oy + 0.15 * s, 0.08 * s, 0.05 * s, c)]


def extinguisher(ox, oy, s, c):
    out = [rect(ox - 0.2 * s, oy - 0.45 * s, ox + 0.2 * s, oy + 0.2 * s, c), cdisc(ox, oy + 0.2 * s, 0.2 * s, c),
           rect(ox - 0.06 * s, oy + 0.38 * s, ox + 0.06 * s, oy + 0.48 * s, c)]
    out += strokes([(0.06, 0.45), (0.3, 0.42), (0.34, 0.1)], 0.05, c, ox, oy, s)
    return out + strokes([(-0.04, 0.5), (-0.26, 0.56)], 0.05, c, ox, oy, s)


def fire_equipment(pictogram):
    return square_field(RED) + pictogram + [flame_shape(3.3, -2.0, 3.2, WHITE)]


def hydrant_shape(ox, oy, s, c):
    return [rect(ox - 0.2 * s, oy - 0.4 * s, ox + 0.2 * s, oy + 0.25 * s, c), fill([(ox + 0.22 * s * math.cos(math.radians(a)), oy + 0.25 * s + 0.2 * s * math.sin(math.radians(a))) for a in range(0, 181, 15)], c),
            rect(ox - 0.34 * s, oy - 0.05 * s, ox + 0.34 * s, oy + 0.12 * s, c), rect(ox - 0.3 * s, oy - 0.48 * s, ox + 0.3 * s, oy - 0.4 * s, c),
            rect(ox - 0.05 * s, oy + 0.45 * s, ox + 0.05 * s, oy + 0.52 * s, c)]


def handwheel(ox, oy, r, c):
    return [annulus(ox, oy, r, 0.8 * r, c)] + [e for a in (0, 60, 120) for e in bar(ox - r * math.cos(math.radians(a)), oy - r * math.sin(math.radians(a)),
                                                                                       ox + r * math.cos(math.radians(a)), oy + r * math.sin(math.radians(a)), 0.15 * r, c)]


def heart_points(cx, cy, size):
    return [(cx + size * math.sin(t) ** 3, cy + size * (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)) / 16)
            for t in (2 * math.pi * k / 48 for k in range(48))]


def octagon_ring(r_out, r_in, c):
    outer = [(r_out * math.cos(math.radians(22.5 + 45 * k)), r_out * math.sin(math.radians(22.5 + 45 * k))) for k in range(9)]
    inner = [(r_in * math.cos(math.radians(22.5 - 45 * k)), r_in * math.sin(math.radians(22.5 - 45 * k))) for k in range(9)]
    return fill(outer + inner, c)


def signs_42():
    exit_dirs = [(1, 0, "right", "derecha"), (2, 45, "up and right", "arriba a la derecha"), (3, -45, "down and right", "abajo a la derecha"),
                 (4, 90, "up", "arriba"), (5, -90, "down", "abajo"), (6, 180, "left", "izquierda"), (7, 135, "up and left", "arriba a la izquierda"),
                 (8, 225, "down and left", "abajo a la izquierda")]
    rows = [("sign_exit", exit_pictogram(), "Emergency exit sign", "Señal de salida de emergencia")]
    for n, angle, en, es in exit_dirs:
        left = math.cos(math.radians(angle)) > -0.01
        ex, ax = (-5.5, 5.5) if left else (5.5, -5.5)
        drawing = [rect(-11.2, -5.2, 11.2, 5.2, WHITE), poly([(-11.2, -5.2), (11.2, -5.2), (11.2, 5.2), (-11.2, 5.2)])]
        drawing += exit_pictogram(ex, 0, 4.6) + [block_arrow(ax, 0, 8.0, angle, GREEN)]
        rows.append((f"sign_exit_route_{n}", drawing, f"Route to an emergency exit, arrow {en}", f"Recorrido hacia la salida de emergencia, flecha {es}"))
    small_isa = wheelchair(-4.4, 2.2, 2.4, WHITE)
    rows += [("sign_emergency_route", exit_pictogram(), "Route to be used in an emergency", "Recorrido a utilizar en una emergencia"),
             ("sign_exit_arrow", square_field(GREEN) + [block_arrow(0, 0, 8.0, 0, WHITE)], "Arrow for an exit sign (green field)",
              "Flecha para señal de salida (campo verde)"),
             ("sign_accessible_exit", exit_pictogram(extra=small_isa), "Emergency exit accessible to disabled users",
              "Salida de emergencia accesible para personas con discapacidad"),
             ("sign_accessible_route", exit_pictogram(extra=small_isa) + [block_arrow(0, -4.0, 3.0, 0, WHITE)],
              "Route to an emergency exit accessible to disabled users", "Recorrido hacia salida accesible para personas con discapacidad"),
             ("sign_accessibility", square_field(BLUE) + wheelchair(-2.6, -4.0, 8.0, WHITE), "International symbol of accessibility",
              "Símbolo internacional de accesibilidad"),
             ("sign_accessible_arrow", square_field(GREEN) + [block_arrow(0, 0, 8.0, 0, WHITE)], "Arrow for an accessible route sign",
              "Flecha para señal de recorrido accesible"),
             ("sign_not_an_exit", prohibition([rect(-2.6, -3.2, 2.6, 3.2, BLACK), rect(-1.8, -2.8, 2.2, 2.8, WHITE)] + figure("run", 0.0, -2.8, 5.0, BLACK)),
              "Door that does not lead to an exit", "Puerta que no conduce a una salida"),
             ("sign_stairs_down_fire", framed_white() + [stairs_fill(-5, -5, 6.0, 4.0, 4, BLACK)] + figure("walk", -2.2, -1.6, 4.6, BLACK, mirror=True)
              + [flame_shape(3.0, -2.0, 4.6, RED)], "Use stairs (downward egress) in case of fire", "Usar la escalera (descenso) en caso de incendio"),
             ("sign_stairs_up_fire", framed_white() + [stairs_fill(-5, -1.0, 6.0, 4.0, 4, BLACK, down_left=False)] + figure("walk", -1.4, 0.6, 4.2, BLACK)
              + [flame_shape(3.0, -4.6, 4.6, RED)], "Use stairs (upward egress) in case of fire", "Usar la escalera (ascenso) en caso de incendio"),
             ("sign_no_elevator_fire", framed_white(7.0, 5.0) + [e for e in prohibition([poly([(-2.4, -2.6), (2.4, -2.6), (2.4, 2.6), (-2.4, 2.6)])]
                                                                                    + figure("stand", -1.0, -2.4, 3.6, BLACK) + figure("stand", 1.0, -2.4, 3.6, BLACK), r=4.6)]
              + [flame_shape(5.6, -2.0, 3.6, RED)], "Do not use elevators in case of fire", "No usar los ascensores en caso de incendio"),
             ("sign_no_open_flame", prohibition([flame_shape(0, -3.0, 6.0, BLACK)]), "Open flame prohibited", "Prohibido el fuego abierto"),
             ("sign_no_matches", prohibition(bar(-3.2, -1.0, 1.4, -1.0, 0.5, BLACK) + [flame_shape(2.2, -1.4, 2.8, BLACK)]), "Do not use lighted matches",
              "Prohibido encender fósforos"),
             ("sign_no_smoking", prohibition([rect(-3.6, -1.6, 2.0, -0.6, BLACK), rect(2.2, -1.6, 3.0, -0.6, BLACK)]
                                             + strokes([(2.0, 0.0), (2.4, 0.8), (2.0, 1.6), (2.4, 2.4)], 0.3, BLACK)), "No smoking", "Prohibido fumar"),
             ("sign_no_campfire", prohibition(bar(-3.0, -3.0, 3.0, -1.8, 0.8, BLACK) + bar(-3.0, -1.8, 3.0, -3.0, 0.8, BLACK) + [flame_shape(0, -2.2, 4.6, BLACK)]),
              "Campfires not permitted", "Prohibido hacer fogatas"),
             ("sign_fire_alarm_call_point", square_field(RED, 5.0) + [rect(-4.4, 1.6, -1.6, 4.4, WHITE), rect(-3.8, 2.2, -2.2, 3.8, RED),
                                                                    cdisc(-3.0, 3.0, 0.5, WHITE)]
              + [rect(-4.0, -4.4, -0.6, -0.6, WHITE)] + bar(-3.0, -0.6, -3.0, 2.6, 0.7, WHITE) + [flame_shape(2.8, -2.4, 4.6, WHITE)],
              "Actuate the fire alarm in a fire emergency", "Accionar la alarma de incendio en caso de emergencia"),
             ("sign_no_cooking", prohibition([rect(-2.8, -2.0, 2.8, 1.0, BLACK)] + bar(-3.8, 0.6, -2.8, 0.6, 0.4, BLACK) + bar(2.8, 0.6, 3.8, 0.6, 0.4, BLACK)
                                             + [flame_shape(0, -3.8, 1.6, BLACK)] + strokes([(-1.0, 1.6), (-0.6, 2.4), (-1.0, 3.2)], 0.25, BLACK)
                                             + strokes([(1.0, 1.6), (1.4, 2.4), (1.0, 3.2)], 0.25, BLACK)), "Do not cook food in this area", "Prohibido cocinar en esta área"),
             ("sign_area_of_refuge", framed_white() + wheelchair(-4.2, -2.6, 5.0, BLACK) + [rect(-0.2, -4.4, 0.4, 4.4, BLACK), flame_shape(3.0, -2.0, 4.6, RED)],
              "Area of refuge", "Área de refugio"),
             ("sign_storm_shelter", square_field(YELLOW) + [arc(1.0, -4.4, 5.6, 95, 175)] + figure("stand", 1.4, -4.4, 4.2, BLACK) + figure("stand", 3.2, -4.4, 4.2, BLACK)
              + [rect(-4.4 + 0.25 * k, 3.4 - 0.9 * k, -1.4 - 0.25 * k, 3.0 - 0.9 * k, BLACK) for k in range(6)], "Severe weather shelter (add the storm symbol)",
              "Refugio contra tormentas severas (agregar el símbolo de la tormenta)"),
             ("sign_no_hanging_on_sprinklers", prohibition(strokes([(-3.4, -1.6), (3.4, -1.6), (0, 0.8), (-3.4, -1.6)], 0.35, BLACK)
                                                         + strokes([(0, 0.8), (0, 1.8), (0.6, 2.4), (1.2, 1.8)], 0.3, BLACK)),
              "Do not hang clothes or other items from sprinklers", "Prohibido colgar ropa u objetos de los rociadores"),
             ("sign_aed", framed_white() + [centred(0, 3.4, "AED", 2.4), fill(heart_points(0, -0.6, 3.6), RED),
                                            fill([(0.4, 1.6), (-1.2, -0.8), (0.0, -0.8), (-0.6, -3.0), (1.2, 0.0), (0.0, 0.0)], WHITE)],
              "Automated external defibrillator (AED)", "Desfibrilador externo automático (DEA)"),
             ("sign_fire_extinguisher", fire_equipment(extinguisher(-1.6, 0.0, 8.0, WHITE)), "Fire extinguisher", "Matafuego"),
             ("sign_fire_hose_reel", fire_equipment(hose_reel(-1.2, 0.4, 7.0, WHITE)), "Fire hose reel", "Devanadera de manguera de incendio")]
    return rows


def signs_52():
    red = lambda *parts: square_field(RED) + [e for part in parts for e in part]
    return [("sign_fdc_sprinkler", red(sprinkler_head(0, 2.2, 8.0, WHITE, RED), siamese(0, -1.8, 8.0, WHITE)),
             "Fire department automatic sprinkler connection", "Boca de impulsión de rociadores"),
            ("sign_fdc_sprinkler_single", red(sprinkler_head(0, 2.2, 8.0, WHITE, RED), strokes([(0, 0.4), (0, 0.0), (-0.3, -0.35)], 0.12, WHITE, 0, -1.6, 8.0)),
             "Fire department automatic sprinkler connection, single inlet", "Boca de impulsión de rociadores, una entrada"),
            ("sign_fdc_standpipe", red(hose_reel(0.4, 2.2, 6.0, WHITE), siamese(0, -1.8, 8.0, WHITE)), "Fire department standpipe connection",
             "Boca de impulsión de columna"),
            ("sign_fdc_combined", red(sprinkler_head(-2.6, 2.2, 6.0, WHITE, RED), hose_reel(1.6, 2.2, 5.0, WHITE), siamese(0, -1.8, 8.0, WHITE)),
             "Fire department combined sprinkler and standpipe connection", "Boca de impulsión combinada de rociadores y columna"),
            ("sign_fire_hydrant", red(hydrant_shape(0, 0, 8.0, WHITE)), "Fire hydrant", "Hidrante"),
            ("sign_sprinkler_control_valve", red(sprinkler_head(0, 2.4, 6.0, WHITE, RED), [rect(-2.6, -3.6, 0.4, -1.4, WHITE)], handwheel(2.2, -2.4, 1.6, WHITE)),
             "Automatic sprinkler control valve", "Válvula de control de rociadores"),
            ("sign_electric_shutoff", square_field(BLUE) + [rect(-3.0, -3.6, 2.4, 3.6, WHITE), fill([(0.6, 2.6), (-1.4, 0.0), (0.0, 0.0), (-0.8, -2.6), (1.4, 0.4), (0.0, 0.4)], BLUE)]
             + strokes([(2.4, 1.4), (3.4, 1.4), (3.4, -0.6)], 0.4, WHITE), "Electrical panel or electric shutoff", "Tablero o corte eléctrico"),
            ("sign_gas_shutoff", red(strokes([(-3.8, -3.6), (-3.8, 0.6), (3.8, 0.6), (3.8, -3.6)], 0.9, WHITE), [rect(-1.2, -0.2, 1.2, 1.6, WHITE), centred(0, 0.7, "G", 1.4)],
                                     bar(0, 1.6, 0, 3.0, 0.4, WHITE), bar(0, 3.0, 1.4, 3.8, 0.4, WHITE)), "Gas shutoff valve", "Válvula de corte de gas"),
            ("sign_fire_hose", red(hose_reel(0, 0, 8.0, WHITE)), "Firefighting hose or standpipe outlet", "Manguera o salida de columna"),
            ("sign_extinguisher", red(extinguisher(0, -0.4, 9.0, WHITE)), "Fire extinguisher location", "Ubicación de matafuego"),
            ("sign_direction_arrow", square_field(RED) + [block_arrow(0, 0, 8.0, 0, WHITE)], "Direction to firefighting equipment or utility (with another sign)",
             "Dirección a equipo de incendio o servicio (junto a otra señal)"),
            ("sign_direction_arrow_diagonal", square_field(RED) + [block_arrow(0, 0, 8.0, 45, WHITE)], "Diagonal direction to firefighting equipment or utility",
             "Dirección diagonal a equipo de incendio o servicio"),
            ("sign_childcare", framed_white() + [cdisc(0, 1.6, 0.7, BLUE), rect(-0.7, -1.2, 0.7, 0.8, BLUE)] + strokes([(-3.6, 1.0), (-3.2, -2.6), (-0.6, -3.6)], 0.8, BLUE)
             + strokes([(3.6, 1.0), (3.2, -2.6), (0.6, -3.6)], 0.8, BLUE), "Childcare center", "Guardería"),
            ("sign_emergency_phone", red(strokes([(1.4, 3.4), (-0.6, 3.4), (-1.2, 2.2), (-1.2, -2.2), (-0.6, -3.4), (1.4, -3.4)], 1.0, WHITE)),
             "Fire service or emergency telephone", "Teléfono de bomberos o de emergencia"),
            ("sign_no_firefighting", prohibition([octagon_ring(3.8, 3.3, BLACK), rect(-2.6, -1.2, 1.2, 0.8, BLACK), rect(1.2, -1.2, 2.6, 0.2, BLACK),
                                                  cdisc(-1.6, -1.6, 0.5, BLACK), cdisc(1.6, -1.6, 0.5, BLACK)]),
             "No firefighting at this building", "No combatir el fuego en este edificio"),
            ("sign_scba", [rect(-5.0, -6.0, 5.0, 6.0, GREEN), annulus(-1.2, 2.2, 2.4, 1.9, WHITE), rect(-2.6, 0.6, 0.2, 2.6, WHITE), rect(2.4, -4.6, 3.8, 1.0, WHITE),
                           cdisc(3.1, 1.0, 0.7, WHITE)] + strokes([(-1.2, 0.6), (-1.2, -2.6), (1.6, -3.6), (2.4, -2.4)], 0.4, WHITE),
             "Self-contained breathing apparatus, breathing air connection or refill", "Equipo de respiración autónomo, conexión o recarga de aire"),
            ("sign_dry_hydrant", red([rect(-0.8, -4.0, 1.2, 0.6, WHITE), rect(-1.6, -4.4, 2.0, -3.8, WHITE)], strokes([(0.2, 0.6), (0.2, 2.2), (-1.8, 2.2)], 2.0, WHITE),
                                     [rect(-3.8, 1.2, -2.8, 3.2, WHITE)]), "Dry hydrant or drafting port", "Hidrante seco o toma de aspiración")]


GROUPS = [("8.2", "control units", control_units), ("8.3", "initiating devices", initiating),
          ("8.4.2", "notification appliances", lambda: notification()[:19]),
          ("8.4.3", "emergency communications notification", lambda: notification()[19:]),
          ("8.5", "related equipment", related),
          ("7.6.2", "sprinklers", sprinklers), ("7.6.3", "piping and valves", piping),
          ("7.7", "portable fire extinguishers", extinguishers), ("7.8", "firefighting equipment", equipment),
          ("7.2", "water supply and distribution", water_supply), ("7.6.1", "extinguishing systems", extinguishing_systems),
          ("7.6.1.5", "fire pumps and pump room", fire_pumps), ("8.6", "smoke control", smoke_control),
          ("6.3.3", "walls", walls), ("6.3.4", "openings, vertical shafts and egress", openings), ("6.3.5", "floors and roofs", floors),
          ("6.3.6", "building features", building_features), ("7.4", "emergency lighting and exit marking", lambda: lighting()[:9]),
          ("7.5", "alarm indicating appliances", lambda: lighting()[9:]), ("7.9", "special extinguishing equipment", lambda: special_equipment()[:13]),
          ("A.7.6.2.1", "sprinklers with temperature rating", lambda: special_equipment()[13:]), ("8.7", "emergency responder radio", radio),
          ("9.2", "pre-incident planning: access, assessment, ventilation and shutoffs", lambda: preplan()[:17]),
          ("9.3", "pre-incident planning: detection and extinguishing", lambda: preplan()[17:32]),
          ("9.4", "pre-incident planning: water control and sources", lambda: preplan()[32:45]),
          ("9.5", "pre-incident planning: equipment rooms", lambda: preplan()[45:]),
          ("4.2", "safety signs: egress and prohibitions", signs_42), ("5.2", "safety signs: fire service features", signs_52)]


# ---------------------------------------------------------------- DXF writing
def _num(v):
    text_ = f"{v:.4f}".rstrip("0").rstrip(".")
    return "0" if text_ in ("-0", "") else text_


def _escape(value):
    return "".join(c if ord(c) < 128 or c in "áéíóúñÁÉÍÓÚÑ" else f"\\U+{ord(c):04X}" for c in value)


def _entity(kind, d):
    head = [("0", kind), ("8", "0"), ("100", "AcDbEntity")]
    if kind == "LINE":
        out = head + [("420", d.get("colour", BLACK)), ("370", d["weight"] or WEIGHT)]
        if d["dashed"]:
            out.append(("6", LONG_DASH if d["dashed"] == "long" else DASH))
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
             ("0", "TABLE"), ("2", "LTYPE"), ("70", 3),
             ("0", "LTYPE"), ("2", "CONTINUOUS"), ("70", 0), ("3", "Solid line"), ("72", 65), ("73", 0), ("40", "0.0"),
             ("0", "LTYPE"), ("2", DASH), ("70", 0), ("3", "SVG dash"), ("72", 65), ("73", 2), ("40", "1.0"), ("49", "0.6"), ("49", "-0.4"),
             ("0", "LTYPE"), ("2", LONG_DASH), ("70", 0), ("3", "SVG dash"), ("72", 65), ("73", 2), ("40", "3.0"), ("49", "2.0"), ("49", "-1.0"),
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
        elif kind == "CIRCLE":
            xs += [d["cx"] - d["r"], d["cx"] + d["r"]]; ys += [d["cy"] - d["r"], d["cy"] + d["r"]]
        elif kind == "ARC":
            sweep = (d["a1"] - d["a0"]) % 360
            for k in range(17):
                a = math.radians(d["a0"] + sweep * k / 16)
                xs.append(d["cx"] + d["r"] * math.cos(a)); ys.append(d["cy"] + d["r"] * math.sin(a))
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
    refresh = "--refresh" in sys.argv
    known = {r["id"] for r in catalogue["symbols"]}
    index = {r["id"]: i for i, r in enumerate(catalogue["symbols"])}
    created = 0
    for table, group, build in GROUPS:
        for key, drawing, en, es in build():
            if not re.fullmatch(r"[a-z0-9_]+", key):
                sys.exit(f"bad id {key}")
            stem = PREFIX + key
            dxf = FOLDER / f"{stem}.dxf"
            if refresh or not dxf.is_file():
                dxf.write_bytes(dxf_text(stem, drawing).encode("cp1252"))
                created += 1
            record = {"id": f"fire_{key}", "file": f"{stem}.svg", "origin": SOURCE, "group": group, "standard_table": table,
                      "viewBox": extent(drawing), "size": {"w": 0, "h": 0}, "ports": [], "label_slots": [],
                      "title": {"en": en, "es": es}}
            if f"fire_{key}" not in known:
                catalogue["symbols"].append(record)
                known.add(f"fire_{key}")
            elif refresh:
                catalogue["symbols"][index[f"fire_{key}"]] = record
    path.write_bytes((json.dumps(catalogue, ensure_ascii=False, indent=1) + "\n").encode("utf-8"))
    print(f"{created} DXF blocks written; {len(catalogue['symbols'])} symbols in the catalogue")


if __name__ == "__main__":
    main()
