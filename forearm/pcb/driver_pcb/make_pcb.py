# Builds driver_pcb.kicad_pcb from driver_pcb.kicad_sch: placement, routing, GND pours,
# DRC, then the JLCPCB files in jlcpcb/.
# Run:  ".../KiCad/10.0/bin/python.exe" make_pcb.py [--export]
import csv, json, os, subprocess, sys
import pcbnew
from make_sch import parse, child

HERE = os.path.dirname(os.path.abspath(__file__))
NAME = "driver_pcb"
KICAD = r"C:/Program Files/KiCad/10.0/"
CLI = KICAD + "bin/kicad-cli.exe"
FPLIB = KICAD + "share/kicad/footprints/"
P = lambda *a: os.path.join(HERE, *a)
mm = pcbnew.FromMM
V = lambda x, y: pcbnew.VECTOR2I(mm(OX + x), mm(OY + y))

# ---------------- board geometry (mm, origin = USB-end top corner) ----------------
OX, OY = 100.0, 100.0
BW, BL = 19.0, 41.8              # width, length (USB end -> plug end; the plug fronts sit 0.5 mm in)
PM_X0 = 3.81                     # first Pro Micro hole from the USB end (SparkFun: 0.15")
ROW_T, ROW_B = BW / 2 - 7.62, BW / 2 + 7.62     # the two hole rows, 0.6" apart

# ref: (x, y, rotation deg)   rotation: KiCad convention, CCW positive
# Pro Micro holes: top row y 1.88 (RAW 3.81, GND 6.35, VCC 11.43, A1 19.05, A0 21.59),
#                  bottom row y 17.12 (GND 8.89 / 11.43, D7 26.67, D9 31.75)
PLACE = {
    "U2": (0, BW / 2 - 8.89, 0),                 # Pro Micro footprint origin = its USB-end top corner (17.78 wide board)
    "J2": (35.0, 5.0, 90),                       # squeeze sensor plug, top corner (next to A0)
    "J1": (35.0, 16.0, 90),                      # ring LED plug, bottom corner (next to the LED driver)
    "J3": (37.54, 9.5, 270),                     # battery wire pads: pin 1 BAT+ (37.54), pin 2 GND (35.0)
    # battery sense, under A1
    "R6": (15.6, 4.4, 0), "C2": (17.0, 6.6, 0), "R7": (19.4, 6.2, 270),
    # squeeze sensor pull-down + filter, under A0
    "R8": (23.0, 5.0, 270), "C3": (24.8, 5.0, 270),
    # LED current sink
    "U1": (26.5, 10.6, 0), "R3": (27.2, 8.0, 0), "R4": (29.8, 6.4, 0),
    "Q1": (31.0, 11.2, 0), "R5": (26.6, 14.4, 180),
    "R1": (23.0, 14.6, 90), "R2": (21.4, 12.8, 270), "C1": (19.8, 12.8, 270),
}
# (net, layer, width mm, [points]) -- F = top, B = bottom. GND is the pour on both layers plus vias.
F, B = "F", "B"
TRACKS = [
    ("VBAT", B, 0.3, [(3.81, 1.88), (2.0, 1.88), (2.0, 18.35), (33.5, 18.35), (35.0, 16.85), (35.0, 16.0)]),   # RAW -> ring plug, along the bottom edge (0.3 mm carries ~0.8 A)
    ("VBAT", F, 0.5, [(37.54, 9.5), (37.54, 12.9), (36.6, 13.84), (36.6, 15.3), (35.9, 16.0), (35.0, 16.0)]),   # battery pads -> ring plug
    ("VBAT", F, 0.3, [(3.81, 1.88), (3.81, 3.4), (14.0, 3.4), (14.78, 4.18), (14.78, 4.4)]),                   # RAW -> battery divider
    ("VSENSE", F, 0.25, [(19.05, 1.88), (19.05, 4.4), (16.42, 4.4), (16.42, 6.6)]),
    ("VSENSE", F, 0.25, [(19.05, 4.4), (19.4, 4.75), (19.4, 5.38)]),
    ("FSR_SIG", F, 0.25, [(21.59, 1.88), (21.59, 3.3), (34.3, 3.3), (35.0, 3.0)]),
    ("FSR_SIG", F, 0.25, [(23.0, 3.3), (23.0, 4.18)]),
    ("FSR_SIG", F, 0.25, [(24.8, 3.3), (24.8, 4.22)]),
    ("FSR_PWR", B, 0.3, [(26.67, 17.12), (26.67, 16.0), (32.6, 10.07), (32.6, 5.8), (33.4, 5.0), (35.0, 5.0)]),
    ("VCC", B, 0.3, [(11.43, 1.88), (11.43, 9.65), (28.5, 9.65)]),
    ("VCC", F, 0.3, [(28.5, 9.65), (27.64, 9.65)]),
    ("PWM", F, 0.25, [(31.75, 17.12), (31.75, 15.85), (23.0, 15.85), (23.0, 15.42)]),
    ("SET", F, 0.25, [(23.0, 13.78), (23.0, 12.3), (23.75, 11.55), (25.36, 11.55)]),
    ("SET", F, 0.25, [(23.0, 12.3), (19.8, 12.3), (19.8, 12.03)]),
    ("OPA_OUT", F, 0.25, [(25.36, 9.65), (25.36, 8.0), (26.38, 8.0)]),
    ("GATE", F, 0.25, [(28.02, 8.0), (28.98, 8.0), (28.98, 6.4)]),
    ("GATE", F, 0.25, [(28.98, 8.0), (30.06, 9.08), (30.06, 10.25)]),
    ("SENSE", F, 0.6, [(30.06, 12.15), (30.06, 12.7), (28.36, 14.4), (28.06, 14.4)]),
    ("SENSE", F, 0.25, [(27.64, 11.55), (28.8, 11.55), (29.4, 12.15), (30.06, 12.15)]),
    ("LED-", F, 0.6, [(31.94, 11.2), (32.9, 11.2), (33.6, 11.9), (33.6, 13.4), (34.2, 14.0), (35.0, 14.0)]),
]
VIAS = [  # (net, x, y): GND stitches next to every GND pad, plus the VCC drop to the op-amp
    ("VCC", 28.5, 9.65),
    ("GND", 17.78, 7.7), ("GND", 19.4, 8.0), ("GND", 23.0, 6.9), ("GND", 24.8, 6.9), ("GND", 24.3, 10.6),
    ("GND", 21.4, 14.7), ("GND", 19.8, 14.7), ("GND", 24.2, 13.9), ("GND", 24.2, 14.9), ("GND", 31.6, 6.4),
    ("GND", 9.0, 9.5), ("GND", 6.0, 14.0), ("GND", 15.0, 15.0), ("GND", 36.3, 7.4), ("GND", 39.0, 9.5),
]
GND_STUBS = [  # short top-layer links from GND pads to their vias
    [(17.78, 6.6), (17.78, 7.7)], [(19.4, 7.02), (19.4, 8.0)], [(23.0, 5.82), (23.0, 6.9)], [(24.8, 5.78), (24.8, 6.9)],
    [(26.5 - 1.14, 10.6), (24.3, 10.6)], [(21.4, 13.62), (21.4, 14.7)], [(19.8, 13.58), (19.8, 14.7)],
    [(25.14, 14.4), (24.2, 14.4), (24.2, 13.9)], [(24.2, 14.4), (24.2, 14.9)], [(30.62, 6.4), (31.6, 6.4)],
]
POWER_NETS = ["VBAT", "GND", "LED-", "SENSE"]


def promicro_footprint():
    """24 plated holes in the SparkFun Pro Micro pattern; pin numbers match forearm:ProMicro."""
    top = ["RAW", "GND", "RST", "VCC", "A3", "A2", "A1", "A0", "D15", "D14", "D16", "D10"]   # pins 24..13
    bot = ["TX0", "RX1", "GND", "GND", "D2", "D3", "D4", "D5", "D6", "D7", "D8", "D9"]        # pins 1..12
    y_t, y_b = 8.89 - 7.62, 8.89 + 7.62
    pads, silk = [], []
    for k in range(12):
        x = PM_X0 + 2.54 * k
        for num, y, name in ((k + 1, y_b, bot[k]), (24 - k, y_t, top[k])):
            shape = "rect" if num == 1 else "circle"
            pads.append('  (pad "%d" thru_hole %s (at %.3f %.3f) (size 1.7 1.7) (drill 1.0) (layers "*.Cu" "*.Mask"))' % (num, shape, x, y))
            silk.append('  (fp_text user "%s" (at %.3f %.3f 90) (layer "F.Fab") (effects (font (size 0.5 0.5) (thickness 0.08))))'
                        % (name, x, y + (-1.6 if y == y_t else 1.6)))
    return """(footprint "ProMicro_Carrier"
  (version 20241229)
  (generator "make_pcb.py")
  (layer "F.Cu")
  (descr "Inland/SparkFun Pro Micro soldered on top of the carrier with male header pins. 2 x 12, 2.54 mm pitch, rows 15.24 mm apart. USB end at x = 0")
  (attr through_hole exclude_from_pos_files exclude_from_bom)
  (property "Reference" "REF**" (at 16.5 -1.2 0) (layer "F.SilkS") (effects (font (size 0.8 0.8) (thickness 0.12))))
  (property "Value" "ProMicro_Carrier" (at 16.5 8.89 0) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))
  (fp_rect (start 0 0) (end 33.02 17.78) (stroke (width 0.1) (type default)) (fill no) (layer "F.Fab"))
  (fp_line (start 0.3 0.3) (end 0.3 17.48) (stroke (width 0.12) (type default)) (layer "F.SilkS"))
  (fp_text user "USB" (at 1.4 8.89 90) (layer "F.SilkS") (effects (font (size 0.8 0.8) (thickness 0.12))))
  (fp_text user "PRO MICRO ON TOP" (at 16.5 8.89 0) (layer "F.Fab") (effects (font (size 0.8 0.8) (thickness 0.12))))
%s
%s
)
""" % ("\n".join(pads), "\n".join(silk))


def project_file():
    pro = json.load(open(P(NAME + ".kicad_pro")))
    cls = lambda name, w, via, drill, prio: {
        "name": name, "clearance": 0.2, "track_width": w, "via_diameter": via, "via_drill": drill, "priority": prio,
        "bus_width": 12, "wire_width": 6, "diff_pair_gap": 0.25, "diff_pair_via_gap": 0.25, "diff_pair_width": 0.2,
        "microvia_diameter": 0.3, "microvia_drill": 0.1, "line_style": 0,
        "pcb_color": "rgba(0, 0, 0, 0.000)", "schematic_color": "rgba(0, 0, 0, 0.000)", "tuning_profile": ""}
    pro["net_settings"] = {"meta": {"version": 5},
                           "classes": [cls("Default", 0.25, 0.6, 0.3, 2147483647), cls("Power", 0.5, 0.8, 0.4, 0)],
                           "netclass_patterns": [{"netclass": "Power", "pattern": "*" + n} for n in POWER_NETS]}
    # JLCPCB standard 2-layer capabilities, with margin
    pro.setdefault("board", {}).setdefault("design_settings", {})["rules"] = {
        "min_clearance": 0.15, "min_track_width": 0.15, "min_via_diameter": 0.5, "min_via_annular_width": 0.13,
        "min_through_hole_diameter": 0.3, "min_hole_to_hole": 0.25, "min_hole_clearance": 0.25,
        "min_copper_edge_clearance": 0.3, "min_silk_clearance": 0.0, "min_text_height": 0.8, "min_text_thickness": 0.12,
        "solder_mask_to_copper_clearance": 0.0, "max_error": 0.005, "min_connection": 0.0, "min_resolved_spokes": 1,
        "min_groove_width": 0.0, "min_microvia_diameter": 0.2, "min_microvia_drill": 0.1, "use_height_for_length_calcs": True}
    json.dump(pro, open(P(NAME + ".kicad_pro"), "w"), indent=2)


def netlist():
    """Components and nets straight from the schematic (kicad-cli netlist export)."""
    out = P("build", NAME + ".net")
    subprocess.run([CLI, "sch", "export", "netlist", "--format", "kicadsexpr", "-o", out, P(NAME + ".kicad_sch")], check=True)
    root = parse(open(out, encoding="utf-8").read())
    comps, nets = {}, {}
    for c in child(root, "components")[1:]:
        val = lambda k: str((child(c, k) or [None, ""])[1])
        fields = {str(child(f, "name")[1]): str(f[2]) for f in (child(c, "fields") or [])[1:] if len(f) > 2}
        comps[val("ref")] = {"value": val("value"), "footprint": val("footprint"), "uuid": val("tstamps"), "fields": fields}
    for n in child(root, "nets")[1:]:
        for node in (x for x in n if isinstance(x, list) and x[0] == "node"):
            nets[(str(child(node, "ref")[1]), str(child(node, "pin")[1]))] = str(child(n, "name")[1])
    return comps, nets


def build():
    os.makedirs(P("build"), exist_ok=True)
    os.makedirs(P("forearm.pretty"), exist_ok=True)
    open(P("forearm.pretty", "ProMicro_Carrier.kicad_mod"), "w", newline="\n").write(promicro_footprint())
    project_file()
    comps, pin_net = netlist()

    board = pcbnew.BOARD()
    board.SetFileName(P(NAME + ".kicad_pcb"))
    netinfo = {}
    for name in sorted(set(pin_net.values())):
        netinfo[name] = pcbnew.NETINFO_ITEM(board, name)
        board.Add(netinfo[name])

    for ref, c in comps.items():
        lib, fpname = c["footprint"].split(":")
        libdir = P("forearm.pretty") if lib == "forearm" else FPLIB + lib + ".pretty"
        fp = pcbnew.FootprintLoad(libdir, fpname)
        fp.SetReference(ref)
        fp.SetValue(c["value"])
        fp.SetPath(pcbnew.KIID_PATH("/" + c["uuid"]))
        fp.SetFPID(pcbnew.LIB_ID(lib, fpname))
        for k, v in c["fields"].items():                    # keep every symbol field in sync (DRC schematic parity)
            if k != "Footprint":
                fp.SetField(k, v)
                fp.GetField(k).SetVisible(False)
        if ref == "J3":
            fp.SetExcludedFromBOM(True)
        x, y, r = PLACE[ref]
        fp.SetPosition(V(x, y))
        fp.SetOrientationDegrees(r)
        for pad in fp.Pads():
            n = pin_net.get((ref, pad.GetNumber()))
            if n:
                pad.SetNet(netinfo[n])
        fp.Reference().SetVisible(False)                   # parts sit under the Pro Micro; labels go on the back
        board.Add(fp)

    # outline
    for (x0, y0), (x1, y1) in (((0, 0), (BL, 0)), ((BL, 0), (BL, BW)), ((BL, BW), (0, BW)), ((0, BW), (0, 0))):
        s = pcbnew.PCB_SHAPE(board)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetLayer(pcbnew.Edge_Cuts)
        s.SetStart(V(x0, y0))
        s.SetEnd(V(x1, y1))
        s.SetWidth(mm(0.1))
        board.Add(s)

    # labels on the bottom silkscreen (the top is covered by the Pro Micro and the plugs)
    def text(t, x, y, rot=0, size=0.8, layer=pcbnew.B_SilkS):
        tx = pcbnew.PCB_TEXT(board)
        tx.SetText(t)
        tx.SetPosition(V(x, y))
        tx.SetLayer(layer)
        tx.SetTextAngleDegrees(rot)
        tx.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size)))
        tx.SetTextThickness(mm(0.15))
        tx.SetMirrored(layer == pcbnew.B_SilkS)
        board.Add(tx)
    text("SQUEEZE", 38.3, 1.3)
    text("RING", 38.6, 17.9)
    text("+", 33.4, 16.0, 0, 1.0)
    text("-", 33.4, 14.0, 0, 1.0)
    text("BAT+", 37.54, 11.3)
    text("GND", 35.0, 7.7)
    text("GL forearm driver v1", 17.0, 5.0, 0, 1.0)
    text("Pro Micro on the other side", 17.0, 12.6, 0, 0.8)

    pcbnew.SaveBoard(P(NAME + ".kicad_pcb"), board)
    return board


def route(board):
    board = pcbnew.LoadBoard(P(NAME + ".kicad_pcb"))      # reload so the project's net classes apply
    net = lambda n: board.FindNet("/" + n)
    for n, layer, w, pts in TRACKS + [("GND", F, 0.4, p) for p in GND_STUBS]:
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            t = pcbnew.PCB_TRACK(board)
            t.SetStart(V(x0, y0))
            t.SetEnd(V(x1, y1))
            t.SetWidth(mm(w))
            t.SetLayer(pcbnew.F_Cu if layer == F else pcbnew.B_Cu)
            t.SetNet(net(n))
            board.Add(t)
    for n, x, y in VIAS:
        v = pcbnew.PCB_VIA(board)
        v.SetPosition(V(x, y))
        v.SetWidth(mm(0.6))
        v.SetDrill(mm(0.3))
        v.SetNet(net(n))
        board.Add(v)
    return board


def finish(board):
    # GND pour on both layers, plus a drain-side copper patch on Q1 for heat (~0.4 W in Blast)
    def zone(net, layer, pts, prio=0):
        z = pcbnew.ZONE(board)
        z.SetLayer(layer)
        z.SetNet(board.FindNet(net))
        z.SetAssignedPriority(prio)
        z.SetLocalClearance(mm(0.25))
        z.SetMinThickness(mm(0.2))
        z.SetThermalReliefGap(mm(0.3))
        z.SetThermalReliefSpokeWidth(mm(0.4))
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        o = z.Outline()
        o.NewOutline()
        for x, y in pts:
            o.Append(mm(OX + x), mm(OY + y))
        board.Add(z)
    full = [(0.2, 0.2), (BL - 0.2, 0.2), (BL - 0.2, BW - 0.2), (0.2, BW - 0.2)]
    gnd = next(n for n in board.GetNetsByName().keys() if str(n).endswith("GND"))
    led = next(n for n in board.GetNetsByName().keys() if str(n).endswith("LED-"))
    zone(str(gnd), pcbnew.B_Cu, full)
    zone(str(gnd), pcbnew.F_Cu, full)
    qx, qy, _ = PLACE["Q1"]
    zone(str(led), pcbnew.F_Cu, [(qx + 0.4, qy - 1.0), (qx + 2.0, qy - 1.0), (qx + 2.0, qy + 1.0), (qx + 0.4, qy + 1.0)], prio=1)
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    pcbnew.SaveBoard(P(NAME + ".kicad_pcb"), board)


def drc():
    out = P("build", "drc.json")
    subprocess.run([CLI, "pcb", "drc", "--schematic-parity", "--severity-all", "--format", "json", "-o", out, P(NAME + ".kicad_pcb")])
    d = json.load(open(out))
    rows = [(v["severity"], v["type"], v["description"], [i["description"] for i in v["items"]]) for v in d.get("violations", [])]
    rows += [("error", "unconnected", v["description"], [i["description"] for i in v["items"]]) for v in d.get("unconnected_items", [])]
    rows += [(v["severity"], "parity:" + v["type"], v["description"], [i["description"] for i in v["items"]]) for v in d.get("schematic_parity", [])]
    for r in rows:
        print("  DRC", *r)
    print("DRC: %d issues (%d errors)" % (len(rows), sum(r[0] == "error" for r in rows)))


def jlc_outputs():
    out = P("jlcpcb")
    os.makedirs(out, exist_ok=True)
    g = os.path.join(out, "gerbers")
    os.makedirs(g, exist_ok=True)
    pcb = P(NAME + ".kicad_pcb")
    subprocess.run([CLI, "pcb", "export", "gerbers", "--layers", "F.Cu,B.Cu,F.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts",
                    "--subtract-soldermask", "--no-protel-ext", "-o", g, pcb], check=True)
    subprocess.run([CLI, "pcb", "export", "drill", "--format", "excellon", "--excellon-separate-th", "--generate-map",
                    "--map-format", "gerberx2", "-o", g + os.sep, pcb], check=True)
    pos = os.path.join(out, "build_pos.csv")
    subprocess.run([CLI, "pcb", "export", "pos", "--format", "csv", "--units", "mm", "--side", "front", "--smd-only",
                    "--exclude-dnp", "-o", pos, pcb], check=True)
    # JLCPCB CPL
    with open(pos, newline="") as f, open(os.path.join(out, "CPL_driver_pcb.csv"), "w", newline="") as o:
        w = csv.writer(o)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for r in csv.DictReader(f):
            w.writerow([r["Ref"], r["PosX"] + "mm", r["PosY"] + "mm", "Top", "%g" % (float(r["Rot"]) % 360)])
    os.remove(pos)
    # JLCPCB BOM (SMD parts only; the JST sockets, wire pads and Pro Micro are hand-soldered)
    comps, _ = netlist()
    groups = {}
    for ref, c in sorted(comps.items()):
        lcsc = c["fields"].get("LCSC")
        if not lcsc or ref.startswith("J"):
            continue
        groups.setdefault((c["value"], c["footprint"].split(":")[1], lcsc), []).append(ref)
    with open(os.path.join(out, "BOM_driver_pcb.csv"), "w", newline="") as o:
        w = csv.writer(o)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
        for (val, fp, lcsc), refs in groups.items():
            w.writerow([val, ",".join(refs), fp, lcsc])
    import zipfile
    with zipfile.ZipFile(os.path.join(out, "gerbers_driver_pcb.zip"), "w", zipfile.ZIP_DEFLATED) as z:
        for f in os.listdir(g):
            z.write(os.path.join(g, f), f)
    for side in ("F", "B"):
        subprocess.run([CLI, "pcb", "export", "svg", "--layers", "%s.Cu,%s.SilkS,%s.Fab,Edge.Cuts" % (side, side, side),
                        "--mode-single", "--fit-page-to-board", "--exclude-drawing-sheet",
                        "-o", P("build", "board_%s.svg" % side), pcb], check=True)


if __name__ == "__main__":
    finish(route(build()))
    drc()
    if "--export" in sys.argv:
        jlc_outputs()
