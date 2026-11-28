# Forearm box: circuit diagram and perfboard placement.
# Run:  python wiring_diagrams.py   (pip install schemdraw matplotlib)
# Writes ../assets/forearm_schematic.png/.svg and forearm_perfboard.png
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, Polygon
import schemdraw
import schemdraw.elements as elm

ASSETS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets")
os.makedirs(ASSETS, exist_ok=True)

schemdraw.use("matplotlib")

# ============================== schematic ==============================
with schemdraw.Drawing(show=False) as d:
    d.config(fontsize=10, unit=2.5)

    # ---- power: LiPo -> TP4056 -> switch -> VBAT -> Pro Micro RAW ----
    elm.Label().at((0, 7.6)).label("POWER (elbow end)", fontsize=12, halign="left")
    bat = elm.Battery().up().at((1, 2)).label("LiPo 3.7 V\n1100 mAh", loc="bot")
    chg = elm.Ic(pins=[elm.IcPin(name="B+", side="left", slot="2/2"), elm.IcPin(name="B−", side="left", slot="1/2"),
                       elm.IcPin(name="OUT+", side="right", slot="2/2"), elm.IcPin(name="OUT−", side="right", slot="1/2")],
                 w=3.4, h=2.6, pinspacing=1.2).right().at((4, 4)).anchor("B+").label("TP4056 USB-C + DW01", loc="bot")
    for pts in (((1, 4.5), (2.5, 4.5), (2.5, 4.0), (4, 4.0)), ((1, 2.0), (2.5, 2.0), (2.5, 2.8), (4, 2.8))):  # B+ / B− pins
        for p0, p1 in zip(pts, pts[1:]):
            elm.Line().at(p0).to(p1)
    sw = elm.Switch().at(chg["OUT+"]).right().label("power switch\nSLW-883935", loc="top")
    elm.Line().right().length(1)
    elm.Vdd().label("VBAT")
    elm.Line().at(chg["OUT−"]).right().length(0.5)
    elm.Ground()

    # ---- Pro Micro ----
    elm.Label().at((0, -2.4)).label("CONTROLLER", fontsize=12, halign="left")
    mcu = elm.Ic(pins=[elm.IcPin(name="VCC", side="left", slot="4/4"), elm.IcPin(name="GND", side="left", slot="3/4"),
                       elm.IcPin(name="RAW", side="left", slot="1/4"),
                       elm.IcPin(name="D9", side="right", slot="4/4"), elm.IcPin(name="D7", side="right", slot="3/4"),
                       elm.IcPin(name="A0", side="right", slot="2/4"), elm.IcPin(name="A1", side="right", slot="1/4")],
                 w=3.2, h=4.4, pinspacing=1.0).at((4, -4)).anchor("VCC").label("Inland Pro Micro (ATmega32U4)", loc="top")
    elm.Line().at(mcu["VCC"]).left().length(2.2)
    elm.Vdd().label("VCC ≈ 4 V")
    elm.Line().at(mcu["GND"]).left().length(1.6)
    elm.Ground()
    elm.Line().at(mcu["RAW"]).left().length(0.6)
    elm.Tag(width=1.8).left().label("VBAT")
    for pin, net in (("D9", "PWM"), ("D7", "FSR_PWR"), ("A0", "FSR_SIG"), ("A1", "VSENSE")):
        elm.Line().at(mcu[pin]).right().length(1.2)
        elm.Tag(width=2.2).right().label(net)
    elm.Label().at((4, -9.6)).label("Board's own regulator: RAW → VCC ≈ VBAT − 0.1 V\nUSB: only with the power switch OFF (no diode on VCC)", fontsize=9, halign="left")

    # ---- LED constant-current sink ----
    X = 17
    elm.Label().at((X, 7.6)).label("LED DRIVER (perfboard)", fontsize=12, halign="left")
    elm.Tag(width=1.6).at((X, 0)).left().label("PWM")
    r1 = elm.Resistor().at((X, 0)).right().label("68k")
    elm.Dot()
    set_ = r1.end
    elm.Resistor().at(set_).down().label("10k", loc="bot")
    elm.Ground()
    elm.Line().at(set_).right().length(1.5)
    elm.Dot()
    c1 = elm.Capacitor().down().label("1µ", loc="bot", ofst=(0.6, 0))
    elm.Ground()
    elm.Line().at(c1.start).right().length(1.2)
    op = elm.Opamp(leads=True).anchor("in2").right().label("op-amp\nMCP6001", loc="center", ofst=(-0.4, 0))
    elm.Line().at(op["out"]).right().length(0.5)
    r3 = elm.Resistor().right().label("100Ω")
    q = elm.NFet().at(r3.end).anchor("gate").right().reverse().label("MOSFET\nIRLZ44N", loc="right")
    elm.Dot().at(r3.end)
    elm.Line().at(r3.end).down().toy(-1.7)
    elm.Resistor().down().toy(-4.2).label("100k", loc="bot")
    elm.Ground()
    elm.Line().at(q.source).down().toy(-1.2)
    elm.Dot()
    sense = elm.Resistor().down().label("1Ω\n1%", loc="bot")
    elm.Ground()
    elm.Line().at(sense.start).tox(op["in1"].x - 0.5).left()
    elm.Line().toy(op["in1"]).up()
    elm.Line().tox(op["in1"]).right()
    elm.Line().at(q.drain).up().length(0.6)
    elm.Dot(open=True).label("ring socket −", loc="right")
    elm.Line().up().length(0.5)
    elm.LED().up().label("ring LED\nSST-10-G\n(in ring)", loc="bot")
    elm.Line().up().length(0.5)
    elm.Dot(open=True).label("ring socket +", loc="right")
    elm.Line().up().length(0.5)
    elm.Vdd().label("VBAT")
    elm.Label().at((X, -4.6)).label("op-amp supply: pin 6 VDD = Pro Micro VCC (≈ 4 V), pin 2 VSS = GND", fontsize=9, halign="left")
    elm.Label().at((X, -5.3)).label("I_LED = V(+) / 1 Ω = VCC × 10/78 × duty  →  100 % ≈ 510 mA at VCC 4 V", fontsize=9, halign="left")

    # ---- FSR divider ----
    elm.Label().at((X, -7.0)).label("SQUEEZE SENSOR", fontsize=12, halign="left")
    elm.Tag(width=2.2).at((X, -9)).left().label("FSR_PWR")
    elm.Line().at((X, -9)).right().length(2.2)
    elm.Dot(open=True).label("sensor socket 1", loc="top", halign="right")
    elm.ResistorVar().right().label("FSR 402\n(palm)", loc="bot")
    elm.Dot(open=True).label("sensor socket 2", loc="top", halign="left")
    elm.Line().right().length(0.8)
    fs = elm.Dot()
    elm.Resistor().at(fs.center).down().label("4.7k", loc="bot")
    elm.Ground()
    elm.Line().at(fs.center).right().length(1.6)
    elm.Dot()
    cf = elm.Capacitor().down().label("100n", loc="bot")
    elm.Ground()
    elm.Line().at(cf.start).right().length(1)
    elm.Tag(width=2.2).right().label("FSR_SIG")

    # ---- battery sense ----
    Y = -14
    elm.Label().at((X, Y + 1.8)).label("BATTERY SENSE", fontsize=12, halign="left")
    elm.Vdd().at((X + 0.5, Y + 1)).label("VBAT")
    elm.Resistor().at((X + 0.5, Y + 1)).down().label("100k", loc="bot")
    bs = elm.Dot()
    elm.Resistor().down().label("100k", loc="bot")
    elm.Ground()
    elm.Line().at(bs.center).right().length(1.6)
    elm.Dot()
    cb = elm.Capacitor().down().label("100n", loc="bot")
    elm.Ground()
    elm.Line().at(cb.start).right().length(1)
    elm.Tag(width=2.2).right().label("VSENSE")

    d.save(os.path.join(ASSETS, "forearm_schematic.svg"))
    d.save(os.path.join(ASSETS, "forearm_schematic.png"), dpi=160)

# ============================== perfboard ==============================
P = 2.54
COLS, ROWS = 18, 10            # 45.7 x 25.4 mm. Col 0 = wrist wall (plug end), row 0 = one long edge
NOTCH = [(0, 0), (1, 0), (0, 1), (1, 1), (0, 8), (1, 8), (0, 9), (1, 9)]   # snip off: clears the lid screw bosses

NETS = {  # net: (colour, holes in the net as (col, row))
    "GND":     ("#222222", [(c, 0) for c in range(2, 11)] + [(4, 1), (6, 1), (8, 1), (10, 1), (10, 2),
                            (7, 9), (5, 6)]),                 # (7,9) 100k gate resistor low end, (5,6) op-amp pin 2 VSS
    "VBAT":    ("#d62728", [(2, 7), (9, 7), (17, 3)]),   # (17,3): VBAT tie point
    "VCC":     ("#ff7f0e", [(8, 7)]),
    "LED−":    ("#8c564b", [(2, 6), (10, 7)]),
    "SENSE":   ("#9467bd", [(10, 6), (10, 5), (8, 5)]),
    "GATE":    ("#e377c2", [(10, 8), (9, 8), (8, 8), (10, 9)]),
    "OPA_OUT": ("#17becf", [(5, 7), (5, 8)]),
    "SET":     ("#1f77b4", [(5, 3), (6, 3), (5, 4), (4, 4), (5, 5)]),
    "PWM":     ("#7f7f7f", [(4, 7)]),
    "FSR_SIG": ("#2ca02c", [(2, 3), (3, 3), (4, 3)]),
    "FSR_PWR": ("#bcbd22", [(2, 2)]),
    "VSENSE":  ("#aec7e8", [(8, 3), (9, 3), (9, 4)]),
}
# (label, value, pin holes, body rectangle (col0, row0, col1, row1) in hole units, colour)
PARTS = [
    ("Sensor", "socket", [(2, 2), (2, 3)], (-0.45, 1.3, 2.6, 3.7), "#f0e6c8"),
    ("Ring", "socket", [(2, 6), (2, 7)], (-0.45, 5.3, 2.6, 7.7), "#f0e6c8"),
    ("4.7k", "", [(3, 0), (3, 3)], (2.55, 0.4, 3.45, 2.6), "#c8a26b"),
    ("100n", "", [(4, 1), (4, 3)], (3.6, 1.5, 4.4, 2.5), "#e8c040"),
    ("10k", "", [(5, 0), (5, 3)], (4.55, 0.4, 5.45, 2.6), "#c8a26b"),
    ("1µ", "", [(6, 1), (6, 3)], (5.6, 1.5, 6.4, 2.5), "#e8c040"),
    ("100n", "", [(8, 1), (8, 3)], (7.6, 1.5, 8.4, 2.5), "#e8c040"),
    ("100k", "", [(9, 0), (9, 3)], (8.55, 0.4, 9.45, 2.6), "#c8a26b"),
    ("1Ω", "", [(10, 2), (10, 5)], (9.55, 2.4, 10.45, 4.6), "#c8a26b"),
    ("68k", "", [(4, 4), (4, 7)], (3.55, 4.4, 4.45, 6.6), "#c8a26b"),
    ("100k", "", [(9, 4), (9, 7)], (8.55, 4.4, 9.45, 6.6), "#c8a26b"),
    ("op-amp", "", [(5, 7), (5, 6), (5, 5), (8, 5), (8, 6), (8, 7)], (4.6, 4.45, 8.4, 7.55), "#9ec5e8"),
    ("100Ω", "", [(5, 8), (8, 8)], (5.4, 7.6, 7.6, 8.4), "#c8a26b"),
    ("100k", "", [(10, 9), (7, 9)], (7.4, 8.6, 9.6, 9.4), "#c8a26b"),
    ("MOSFET", "IRLZ44N\nlaid flat, label up\n(metal tab = drain)", [(10, 6), (10, 7), (10, 8)], (11.0, 5.0, 17.1, 9.0), "#555555"),
]
EDGES = {"VBAT": [((17, 3), (9, 7)), ((17, 3), (2, 7))]}   # jumpers from (17,3)
PIN_TXT = {(5, 7): "1", (5, 6): "2", (5, 5): "3", (8, 5): "4", (8, 6): "5", (8, 7): "6",
           (10, 6): "S", (10, 7): "D", (10, 8): "G", (2, 2): "1", (2, 3): "2", (2, 6): "−", (2, 7): "+"}
WIRES = [  # off-board wires to the Pro Micro, soldered on the underside: (hole, text, label x offset in mm)
    ((2, 2), "D7", -9), ((3, 3), "A0", 5), ((9, 3), "A1", 0), ((4, 7), "D9", 0),
    ((8, 7), "VCC", 4), ((17, 3), "RAW", 0),
]


def mst(holes):
    """Minimum spanning tree (Prim) over a net's holes -> list of hole pairs."""
    pts = sorted(set(holes))
    done, edges = [pts.pop(0)], []
    while pts:
        a, b = min(((a, b) for a in done for b in pts), key=lambda e: (e[0][0] - e[1][0]) ** 2 + (e[0][1] - e[1][1]) ** 2)
        done.append(b)
        pts.remove(b)
        edges.append((a, b))
    return edges


fig, ax = plt.subplots(figsize=(17, 9))
xy = lambda c, r: ((c + 0.5) * P, (r + 0.5) * P)
W, H = COLS * P, ROWS * P
outline = [(2 * P, 0), (W, 0), (W, H), (2 * P, H), (2 * P, 8 * P), (0, 8 * P), (0, 2 * P), (2 * P, 2 * P)]
ax.add_patch(Polygon(outline, closed=True, fc="#d9b98a", ec="#7a5a2a", lw=2))
for c in range(COLS):
    for r in range(ROWS):
        if (c, r) not in NOTCH:
            ax.add_patch(Circle(xy(c, r), 0.45, fc="#b38b52", ec="#8a6a3a", lw=0.5))

for net, (col, holes) in NETS.items():
    for a, b in EDGES.get(net) or mst(holes):
        near = abs(a[0] - b[0]) + abs(a[1] - b[1]) == 1 or (a[1] == b[1] == 0)
        ax.plot(*zip(xy(*a), xy(*b)), color=col, lw=(4 if net == "GND" else 3.2) if near else 1.8,
                ls="-" if near else (0, (4, 2)), alpha=0.9, solid_capstyle="round", zorder=2)

for name, val, pins, (c0, r0, c1, r1), fc in PARTS:
    ax.add_patch(Rectangle((c0 * P, r0 * P), (c1 - c0) * P, (r1 - r0) * P, fc=fc, ec="black", lw=1.2, alpha=0.93, zorder=3))
    dark = fc == "#555555"
    cx, cy = (c0 + c1) / 2 * P, (r0 + r1) / 2 * P
    big = name in ("MOSFET", "Ring", "Sensor")
    ax.text(cx, cy, f"{name}\n{val}" if big else name, ha="center", va="center", zorder=5,
            fontsize=9 if big else (5.5 if (r1 - r0) < 1.2 and (c1 - c0) < 1.2 else 7.5), color="white" if dark else "black", weight="bold",
            rotation=90 if (c1 - c0) < 1.2 and (r1 - r0) > 1.5 else 0)
    for p in pins:
        ax.add_patch(Circle(xy(*p), 0.6, fc="silver", ec="black", lw=1, zorder=4))
        if p in PIN_TXT:
            ax.text(*xy(*p), PIN_TXT[p], ha="center", va="center", fontsize=6.5, weight="bold", zorder=6)

# off-board wires
for p, t, dx in WIRES:
    x, y = xy(*p)
    ax.annotate(f"→ Pro Micro {t}", xy=(x, y), xytext=(x + dx, -7.5 if p[1] < 5 else H + 4), fontsize=8.5, ha="center",
                arrowprops=dict(arrowstyle="-", color="#555", lw=0.8, ls=":"), zorder=7)
ax.text(W + 2, 2.5 * P, "No regulator: (17,1), (17,2), (17,4) stay empty.\n(17,3) = VBAT tie point: jumpers to (9,7) and (2,7)\n+ Pro Micro RAW. Pro Micro VCC -> op-amp pin 6 (8,7).",
        va="center", fontsize=8.5)

ax.text(-1.5, H / 2, "WRIST WALL\n(plugs exit here)", ha="right", va="center", fontsize=10, weight="bold")
ax.text(W + 2, H - 2, "ELBOW →\nPro Micro bay", ha="left", va="top", fontsize=10, weight="bold")
for c in range(0, COLS):
    ax.text(*xy(c, -1.1), str(c), ha="center", va="center", fontsize=6.5, color="#666")
for r in range(ROWS):
    ax.text(W + 0.7, (r + 0.5) * P, str(r), va="center", fontsize=6.5, color="#666")
ax.text(W / 2 + 10, -13, f"TOP VIEW (component side).  {COLS} × {ROWS} holes = {W:.1f} × {H:.1f} mm.   "
        "Solid lines: underside links between neighbouring holes (solder bridge / bare wire).\n"
        "Dashed: insulated wire on the underside.   Thick black row 0 = GND bus.   "
        "Snip the two wrist corners (2 × 2 holes) to clear the lid screw bosses.",
        ha="center", va="top", fontsize=9)
bom = ("Resistors are labelled by value (all ¼ W, laid flat; the 1Ω is 1 %).   Capacitors: 1µ = 1 µF ceramic, 100n = 100 nF\n"
       "op-amp = MCP6001 on its SOT23-6 adapter (pad 5 unused)   "
       "sockets = JST-PH S2B-PH-K-S (bend the 2 mm-pitch pins out to 2.54)")
ax.text(W / 2 + 10, -22, bom, ha="center", va="top", fontsize=9)
handles = [plt.Line2D([], [], color=c, lw=3, label=n) for n, (c, _) in NETS.items()]
ax.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.0, 1.0), fontsize=8, title="nets", frameon=False, ncol=1)
ax.set_xlim(-34, W + 66)
ax.set_ylim(-30, H + 9)
ax.set_aspect("equal")
ax.axis("off")
ax.set_title("Forearm box driver perfboard: part placement", fontsize=14, weight="bold")
fig.savefig(os.path.join(ASSETS, "forearm_perfboard.png"), dpi=200, bbox_inches="tight")
print("wrote assets/forearm_schematic.png/.svg, assets/forearm_perfboard.png")
