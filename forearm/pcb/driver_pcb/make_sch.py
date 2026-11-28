# Generates driver_pcb.kicad_sch (plus project and symbol/footprint tables).
# Same circuit as ../assets/forearm_schematic.png, with the AO3400A and a Pro Micro on top.
# Run:  python make_sch.py   then make_pcb.py with KiCad's python
import json, os, re, uuid

HERE = os.path.dirname(os.path.abspath(__file__))
KISYM = r"C:/Program Files/KiCad/10.0/share/kicad/symbols/"
NAME = "driver_pcb"
uid = lambda: str(uuid.uuid4())


# ---------------- tiny s-expression reader / writer ----------------
class Q(str):  # quoted string
    pass


def parse(text):
    toks = re.findall(r'\(|\)|"(?:\\.|[^"\\])*"|[^\s()"]+', text)
    stack = [[]]
    for t in toks:
        if t == "(":
            stack.append([])
        elif t == ")":
            done = stack.pop()
            stack[-1].append(done)
        elif t[0] == '"':
            stack[-1].append(Q(t[1:-1]))                      # kept escaped, written back as-is
        else:
            stack[-1].append(t)
    return stack[0][0]


def dump(x, ind=0):
    if isinstance(x, list):
        if all(not isinstance(i, list) for i in x):
            return "(" + " ".join(dump(i) for i in x) + ")"
        out = "(" + " ".join(dump(i) for i in x[:1])
        for i in x[1:]:
            out += "\n" + "\t" * (ind + 1) + dump(i, ind + 1)
        return out + "\n" + "\t" * ind + ")"
    if isinstance(x, Q):
        return '"' + x + '"'
    if isinstance(x, float):
        return ("%.4f" % x).rstrip("0").rstrip(".")
    return str(x)


def child(node, key):
    return next((c for c in node if isinstance(c, list) and c and c[0] == key), None)


_libs = {}


def lib_symbol(lib, name):
    """Flattened library symbol, name prefixed with the library."""
    if lib not in _libs:
        _libs[lib] = parse(open(KISYM + lib + ".kicad_sym", encoding="utf-8").read())
    syms = {c[1]: c for c in _libs[lib] if isinstance(c, list) and c[0] == "symbol"}

    def flat(n):
        s = syms[n]
        ext = child(s, "extends")
        if not ext:
            return [list(c) if isinstance(c, list) else c for c in s]
        base = flat(ext[1])
        props = {c[1]: c for c in s if isinstance(c, list) and c[0] == "property"}
        out = []
        for c in base:
            if isinstance(c, list) and c[0] == "property" and c[1] in props:
                out.append(props.pop(c[1]))
            elif isinstance(c, list) and c[0] == "symbol":           # sub-unit: rename Parent_x_y -> n_x_y
                out.append([c[0], Q(n + c[1][len(ext[1]):])] + c[2:])
            else:
                out.append(c)
        out[1] = Q(n)
        i = max(k for k, c in enumerate(out) if isinstance(c, list) and c[0] == "property")
        return out[:i + 1] + list(props.values()) + out[i + 1:]

    s = flat(name)
    s[1] = Q(lib + ":" + name)
    return s


def pins_of(sym):
    """{number: (x, y, angle)} in library coordinates."""
    out = {}
    for unit in (c for c in sym if isinstance(c, list) and c[0] == "symbol"):
        for p in (c for c in unit if isinstance(c, list) and c[0] == "pin"):
            at = child(p, "at")
            out[str(child(p, "number")[1])] = (float(at[1]), float(at[2]), float(at[3]) if len(at) > 3 else 0.0)
    return out


# ---------------- Pro Micro symbol (project library) ----------------
LEFT = ["TX0", "RX1", "GND", "GND", "D2", "D3", "D4", "D5", "D6", "D7", "D8", "D9"]            # pins 1..12
RIGHT = ["RAW", "GND", "RST", "VCC", "A3", "A2", "A1", "A0", "D15", "D14", "D16", "D10"]       # pins 24..13
PTYPE = {"RAW": "power_in", "VCC": "power_out", "GND": "power_in"}


def promicro_symbol(prefix):
    pins = []
    for i, n in enumerate(LEFT):
        pins.append((str(i + 1), n, -12.7, 13.97 - 2.54 * i, 0))
    for i, n in enumerate(RIGHT):
        pins.append((str(24 - i), n, 12.7, 13.97 - 2.54 * i, 180))
    body = "".join(
        '(pin %s line (at %s %s %d) (length 2.54) (name "%s" (effects (font (size 1.27 1.27)))) (number "%s" (effects (font (size 1.27 1.27)))))'
        % (PTYPE.get(n, "bidirectional"), x, y, a, n, num) for num, n, x, y, a in pins)
    return parse('''(symbol "%sProMicro" (pin_names (offset 1.016)) (exclude_from_sim no) (in_bom no) (on_board yes)
  (property "Reference" "U" (at 0 17.78 0) (effects (font (size 1.27 1.27))))
  (property "Value" "Inland Pro Micro" (at 0 -17.78 0) (effects (font (size 1.27 1.27))))
  (property "Footprint" "forearm:ProMicro_Carrier" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
  (property "Datasheet" "" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
  (property "Description" "ATmega32U4 Pro Micro (SparkFun pinout), soldered on top of the carrier" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
  (symbol "ProMicro_0_1" (rectangle (start -10.16 16.51) (end 10.16 -16.51) (stroke (width 0.254) (type default)) (fill (type background))))
  (symbol "ProMicro_1_1" %s))''' % (prefix, body)), pins


# ---------------- the circuit ----------------
# ref: (lib, symbol, value, footprint, position, {pin: net}, extra fields)
F_R = "Resistor_SMD:R_0603_1608Metric"
F_C = "Capacitor_SMD:C_0603_1608Metric"
F_JST = "Connector_JST:JST_PH_S2B-PH-K_1x02_P2.00mm_Horizontal"
PARTS = {
    # power in (link cable from the power pod)
    "J3": ("Connector_Generic", "Conn_01x02", "BATT_IN", "Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical",
           (90, 45), {"1": "VBAT", "2": "GND"}, {"Description": "Wire pads: power-pod link cable (+ = switch ON leg, - = TP4056 OUT-)"}),
    # battery sense
    "R6": ("Device", "R", "100k", F_R, (160, 45), {"1": "VBAT", "2": "VSENSE"}, {"LCSC": "C25803"}),
    "R7": ("Device", "R", "100k", F_R, (185, 45), {"1": "VSENSE", "2": "GND"}, {"LCSC": "C25803"}),
    "C2": ("Device", "C", "100n", F_C, (205, 45), {"1": "VSENSE", "2": "GND"}, {"LCSC": "C14663"}),
    # LED current sink
    "R1": ("Device", "R", "68k", F_R, (90, 95), {"1": "PWM", "2": "SET"}, {"LCSC": "C23231"}),
    "R2": ("Device", "R", "10k", F_R, (110, 95), {"1": "SET", "2": "GND"}, {"LCSC": "C25804"}),
    "C1": ("Device", "C", "1u", F_C, (130, 95), {"1": "SET", "2": "GND"}, {"LCSC": "C15849"}),
    "U1": ("Amplifier_Operational", "MCP6001-OT", "MCP6001", "Package_TO_SOT_SMD:SOT-23-5", (160, 95),
           {"1": "OPA_OUT", "2": "GND", "3": "SET", "4": "SENSE", "5": "VCC"}, {"LCSC": "C116490", "MPN": "MCP6001T-I/OT"}),
    "R3": ("Device", "R", "100", F_R, (185, 95), {"1": "OPA_OUT", "2": "GATE"}, {"LCSC": "C22775"}),
    "R4": ("Device", "R", "100k", F_R, (205, 95), {"1": "GATE", "2": "GND"}, {"LCSC": "C25803"}),
    "Q1": ("Transistor_FET", "AO3400A", "AO3400A", "Package_TO_SOT_SMD:SOT-23", (230, 95),
           {"1": "GATE", "2": "SENSE", "3": "LED-"}, {"LCSC": "C20917", "MPN": "AO3400A"}),
    "R5": ("Device", "R", "1R 1%", "Resistor_SMD:R_1206_3216Metric", (255, 95), {"1": "SENSE", "2": "GND"},
           {"LCSC": "C17928", "MPN": "1206W4F100KT5E"}),
    "J1": ("Connector_Generic", "Conn_01x02", "RING_LED", F_JST, (280, 95), {"1": "VBAT", "2": "LED-"},
           {"LCSC": "C173752", "MPN": "S2B-PH-K-S", "Description": "Ring LED plug: pin 1 = LED anode (+), pin 2 = cathode"}),
    # squeeze sensor
    "J2": ("Connector_Generic", "Conn_01x02", "FSR", F_JST, (90, 150), {"1": "FSR_PWR", "2": "FSR_SIG"},
           {"LCSC": "C173752", "MPN": "S2B-PH-K-S", "Description": "FSR 402 plug (no polarity)"}),
    "R8": ("Device", "R", "4.7k", F_R, (115, 150), {"1": "FSR_SIG", "2": "GND"}, {"LCSC": "C23162"}),
    "C3": ("Device", "C", "100n", F_C, (135, 150), {"1": "FSR_SIG", "2": "GND"}, {"LCSC": "C14663"}),
}
PM_NETS = {"RAW": "VBAT", "VCC": "VCC", "GND": "GND", "D9": "PWM", "D7": "FSR_PWR", "A0": "FSR_SIG", "A1": "VSENSE"}


def main():
    root = uid()
    lib_syms, items = {}, []
    pm_sym, pm_pins = promicro_symbol("forearm:")
    lib_syms["forearm:ProMicro"] = pm_sym
    flag = lib_symbol("power", "PWR_FLAG")
    lib_syms["power:PWR_FLAG"] = flag

    def fx(v):
        return round(v, 2)

    def place(lib_id, sym, ref, value, fp, pos, pin_nets, fields, in_bom=True):
        X, Y = (round(v / 2.54) * 2.54 for v in pos)          # on the 100 mil connection grid
        props = []
        for c in sym:
            if isinstance(c, list) and c[0] == "property" and not c[1].startswith("ki_"):   # ki_*: library-only metadata
                p = [list(x) if isinstance(x, list) else x for x in c]
                at = child(p, "at")
                at[1], at[2] = fx(X + float(at[1])), fx(Y - float(at[2]))
                if p[1] == "Reference":
                    p[2] = Q(ref)
                elif p[1] == "Value":
                    p[2] = Q(value)
                elif p[1] == "Footprint":
                    p[2] = Q(fp)
                elif p[1] in fields:
                    p[2] = Q(fields[p[1]])
                props.append(p)
        have = {p[1] for p in props}
        for k, v in fields.items():
            if k not in have:
                props.append([ "property", Q(k), Q(v), ["at", X, Y, 0], ["effects", ["font", ["size", 1.27, 1.27]], ["hide", "yes"]]])
        pins = pins_of(sym)
        node = ["symbol", ["lib_id", Q(lib_id)], ["at", X, Y, 0], ["unit", 1], ["exclude_from_sim", "no"],
                ["in_bom", "yes" if in_bom else "no"], ["on_board", "yes"], ["dnp", "no"], ["uuid", Q(uid())]] + props
        node += [["pin", Q(n), ["uuid", Q(uid())]] for n in pins]
        node.append(["instances", ["project", Q(NAME), ["path", Q("/" + root), ["reference", Q(ref)], ["unit", 1]]]])
        items.append(node)
        for n, (px, py, a) in pins.items():
            sx, sy = fx(X + px), fx(Y - py)
            net = pin_nets.get(n)
            if net is None:
                items.append(["no_connect", ["at", sx, sy], ["uuid", Q(uid())]])
                continue
            o = (a + 180) % 360                                   # outward direction
            dx, dy = {0: (2.54, 0), 90: (0, -2.54), 180: (-2.54, 0), 270: (0, 2.54)}[int(o)]
            ex, ey = fx(sx + dx), fx(sy + dy)
            items.append(["wire", ["pts", ["xy", sx, sy], ["xy", ex, ey]], ["stroke", ["width", 0], ["type", "default"]], ["uuid", Q(uid())]])
            just = {0: "left", 90: "left", 180: "right", 270: "right"}[int(o)]
            items.append(["label", Q(net), ["at", ex, ey, int(o)],
                          ["effects", ["font", ["size", 1.27, 1.27]], ["justify", just, "bottom"]], ["uuid", Q(uid())]])

    for ref, (lib, sname, value, fp, pos, nets, fields) in PARTS.items():
        key = lib + ":" + sname
        if key not in lib_syms:
            lib_syms[key] = lib_symbol(lib, sname)
        place(key, lib_syms[key], ref, value, fp, pos, nets, fields, in_bom=ref != "J3")

    pm_nets = {num: PM_NETS[name] for num, name, *_ in pm_pins if name in PM_NETS}
    place("forearm:ProMicro", pm_sym, "U2", "Inland Pro Micro", "forearm:ProMicro_Carrier", (40, 110), pm_nets, {}, in_bom=False)
    for i, net in enumerate(("VBAT", "GND")):                  # VCC is driven by the Pro Micro's power_out pin
        place("power:PWR_FLAG", flag, "#FLG0%d" % (i + 1), "PWR_FLAG", "", (115 + 15 * i, 45), {"1": net}, {}, in_bom=False)

    notes = ("Forearm box driver carrier.  Pro Micro (5 V / 16 MHz) runs from the battery on RAW; its own regulator makes VCC (about 4 V),\\n"
             "which also powers the op-amp.  I_LED = VCC x 10/78 x D9 duty / 1 ohm  (100 %% = about 510 mA at VCC 4 V; firmware Blast = 68 %% = 350 mA).\\n"
             "Battery sense on A1 reads VBAT/2: read it against the internal 2.56 V reference, not VCC.\\n"
             "Flash the Pro Micro only with the power switch OFF (USB 5 V and the battery meet on VCC).")
    items.append(["text", Q(notes.replace("%%", "%")), ["exclude_from_sim", "no"], ["at", 85, 175, 0],
                  ["effects", ["font", ["size", 1.6, 1.6]], ["justify", "left", "bottom"]], ["uuid", Q(uid())]])

    sch = ["kicad_sch", ["version", 20250610], ["generator", Q("eeschema")], ["generator_version", Q("10.0")],
           ["uuid", Q(root)], ["paper", Q("A3")],
           ["title_block", ["title", Q("Green Lantern forearm driver carrier")], ["rev", Q("1")],
            ["comment", 1, Q("Pro Micro carrier: ring LED current sink, squeeze sensor, battery sense")]],
           ["lib_symbols"] + list(lib_syms.values())] + items + [
           ["sheet_instances", ["path", Q("/"), ["page", Q("1")]]], ["embedded_fonts", "no"]]
    open(os.path.join(HERE, NAME + ".kicad_sch"), "w", encoding="utf-8", newline="\n").write(dump(sch) + "\n")

    # project library for the Pro Micro symbol, plus lib tables
    lib = ["kicad_symbol_lib", ["version", 20251024], ["generator", Q("make_sch.py")], promicro_symbol("")[0]]
    open(os.path.join(HERE, "forearm.kicad_sym"), "w", encoding="utf-8", newline="\n").write(dump(lib) + "\n")
    open(os.path.join(HERE, "sym-lib-table"), "w", newline="\n").write(
        '(sym_lib_table\n\t(version 7)\n\t(lib (name "forearm") (type "KiCad") (uri "${KIPRJMOD}/forearm.kicad_sym") (options "") (descr "Forearm driver project symbols"))\n)\n')
    open(os.path.join(HERE, "fp-lib-table"), "w", newline="\n").write(
        '(fp_lib_table\n\t(version 7)\n\t(lib (name "forearm") (type "KiCad") (uri "${KIPRJMOD}/forearm.pretty") (options "") (descr "Forearm driver project footprints"))\n)\n')
    pro = os.path.join(HERE, NAME + ".kicad_pro")
    if not os.path.exists(pro):
        json.dump({"meta": {"filename": NAME + ".kicad_pro", "version": 3}}, open(pro, "w"), indent=2)
    print("wrote", NAME + ".kicad_sch")


if __name__ == "__main__":
    main()
