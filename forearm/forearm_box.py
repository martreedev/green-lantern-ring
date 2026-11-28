"""Forearm controller, two pods joined by a 2-wire cable.

Driver pod: perfboard or carrier PCB with the Pro Micro. Wrist end takes the glove
plugs, elbow end the power link. Worn on the inner forearm.
Power pod: LiPo, TP4056 and slide switch. USB-C and switch at the elbow end.

Run with FreeCAD 1.1:  freecadcmd forearm_box.py
Writes stl/pod housing/*.stl and cad/forearm_pods.FCStd.
X = along the arm (x=0 wrist end), Y = across, Z = away from the arm.
"""
import os
import FreeCAD as App, Part, Mesh
from FreeCAD import Vector as V

HERE = os.path.dirname(os.path.abspath(__file__))
STL = os.path.join(HERE, "stl", "pod housing")
CAD = os.path.join(HERE, "cad")
os.makedirs(STL, exist_ok=True)
os.makedirs(CAD, exist_ok=True)

# measured parts, mm
PERF_L, PERF_W, PERF_H = 51.05, 29.88, 18.54   # driver perfboard with regulator, sockets, MOSFET
SNIP = 5.08                                     # snipped wrist corners, for the lid screws
MCU_L, MCU_W, MCU_H = 36.0, 18.5, 5.0           # Inland Pro Micro, no headers
BATT_L, BATT_W, BATT_H = 41.0, 25.0, 10.0       # MakerHawk 1100 mAh
CHG_L, CHG_W = 26.0, 16.5                       # TP4056
CLR = 0.5
LINK_BAY = 9.0

# box
WALL, FLOOR, LID_T = 2.0, 2.0, 2.0
ARM_R = 45.0        # concave underside
RND = 3.0
STRAP_W, STRAP_T, EAR = 21.0, 3.2, 6.0           # MENDA 35655 tie
SCREW_D = 1.8       # M2 pilot
D_LID_RISE = 4.0    # wires stand above the rim, so the driver lid is raised
JST_W, JST_H = 7.0, 6.0
USB_W, USB_H, USB_Z, USB_Y = 9.6, 3.8, 3.2, -3.5
SW_W, SW_H, SW_Y = 7.0, 3.6, 9.5
SW_BODY_L, SW_BODY_H, SW_WALL = 8.8, 3.9, 1.0


def box(x, y, z, lx, ly, lz):
    return Part.makeBox(lx, ly, lz, V(x, y, z))


def window(x, y, z, w, h):
    """Opening through a wall with a 45 degree peaked roof."""
    pts = [V(x, y - w / 2, z), V(x, y + w / 2, z), V(x, y + w / 2, z + h), V(x, y, z + h + w / 2), V(x, y - w / 2, z + h)]
    return Part.Face(Part.makePolygon(pts + [pts[0]])).extrude(V(WALL + 2, 0, 0))


def pod(in_l, in_w, in_h, wrist, elbow, switch=False, lip=True, rise=0.0):
    """wrist / elbow: (y centre, z bottom, w, h) wall openings. rise: lid headroom."""
    out_l, out_w = in_l + 2 * WALL, in_w + 2 * WALL
    sag = ARM_R - (ARM_R ** 2 - (out_w / 2) ** 2) ** 0.5
    z_bot, x0 = -(FLOOR + sag), -WALL
    vert = lambda s: [e for e in s.Edges if abs(e.Vertexes[0].Point.z - e.Vertexes[1].Point.z) > 1]

    base = box(x0, -out_w / 2, z_bot, out_l, out_w, in_h - z_bot)
    base = base.makeFillet(RND, vert(base))
    base = base.cut(box(0, -in_w / 2, 0, in_l, in_w, in_h + 1))
    arm = Part.makeCylinder(ARM_R, out_l + 20, V(x0 - 10, 0, -FLOOR - ARM_R), V(1, 0, 0))
    base = base.cut(arm)
    for xc in (out_l * 0.2 + x0, out_l * 0.8 + x0):                    # strap tabs
        for sy in (-1, 1):
            y_in = sy * (out_w / 2 - 1)
            ear = box(xc - (STRAP_W + 6) / 2, min(y_in, y_in + sy * EAR), z_bot, STRAP_W + 6, EAR + 1, 5.0)
            slot = box(xc - STRAP_W / 2, min(sy * (out_w / 2 + 1.0), sy * (out_w / 2 + 1.0 + STRAP_T)), z_bot - 1,
                       STRAP_W, STRAP_T, 7.0)
            base = base.fuse(ear.cut(arm)).cut(slot)
    boss_xy = [(2.0, -in_w / 2 + 2.0), (2.0, in_w / 2 - 2.0)]        # two lid screws at the wrist end
    for x, y in boss_xy:
        base = base.fuse(Part.makeCylinder(2.6, in_h, V(x, y, 0)))
        base = base.cut(Part.makeCylinder(SCREW_D / 2, in_h + 1, V(x, y, in_h - 10)))
    for y, z, w, h in wrist:
        base = base.cut(window(x0 - 1, y, z, w, h))
    for y, z, w, h in elbow:
        base = base.cut(window(in_l - 1, y, z, w, h))
    if switch:
        base = base.cut(box(in_l - 0.01, SW_Y - (SW_BODY_L + 0.6) / 2, USB_Z - (SW_BODY_H + 0.6) / 2,
                            WALL - SW_WALL + 0.01, SW_BODY_L + 0.6, SW_BODY_H + 0.6))
    tw = in_w - 4
    base = base.fuse(box(in_l - 1.2, -(tw + 0.6) / 2, in_h - 2.4, 1.21, tw + 0.6, 1.2))   # ledge the lid hooks under
    base = base.removeSplitter()

    lid = box(x0, -out_w / 2, in_h, out_l, out_w, rise + LID_T)
    lid = lid.makeFillet(RND, vert(lid))
    parts = [box(in_l - 2.8, -tw / 2, in_h - 3.4, 1.2, tw, 3.4), box(in_l - 2.8, -tw / 2, in_h - 3.4, 2.6, tw, 0.8)]
    if rise:    # raised lid, wires stand above the rim
        lid = lid.cut(box(0, -in_w / 2, in_h - 1, in_l, in_w, rise + 1))
        lid = lid.fuse([Part.makeCylinder(3.4, rise, V(x, y, in_h)) for x, y in boss_xy])   # screw columns
        brace = [V(in_l - 2.8, -tw / 2, in_h), V(in_l + 0.01, -tw / 2, in_h), V(in_l + 0.01, -tw / 2, in_h + 2.81)]
        parts.append(Part.Face(Part.makePolygon(brace + [brace[0]])).extrude(V(0, tw, 0)))  # 45 degree brace
    if lip:
        parts.append(box(5.6, -in_w / 2 + 0.3, in_h - 1.5, 1.2, in_w - 0.6, 1.5))
    lid = lid.fuse(parts)
    for x, y in boss_xy:
        lid = lid.cut(Part.makeCylinder(3.0, 2, V(x, y, in_h - 1.6)))
        lid = lid.cut(Part.makeCylinder(1.2, rise + LID_T + 4, V(x, y, in_h - 2)))
        if rise:                                                       # screw head well
            lid = lid.cut(Part.makeCylinder(2.2, rise + LID_T, V(x, y, in_h + 2)))
    lid = lid.removeSplitter()
    assert base.isValid() and len(base.Solids) == 1 and lid.isValid() and len(lid.Solids) == 1
    assert base.common(lid).Volume < 0.01, "lid clashes with base"
    return base, lid


# ---- driver pod: perfboard (wrist end) + Pro Micro (elbow end) ----
d_l = PERF_L + 2 * CLR + 1.0 + MCU_L + CLR
d_w = PERF_W + 2 * CLR
d_h = PERF_H + CLR
jy = 2 * 2.54                                                   # socket rows +-5.08 from the centre line
d_base, d_lid = pod(d_l, d_w, d_h,
                    wrist=[(-jy, 3.0, JST_W, JST_H), (jy, 3.0, JST_W, JST_H)],      # sensor and ring plugs
                    elbow=[(d_w / 2 - 5.5, 1.0, JST_W, JST_H)], lip=False, rise=D_LID_RISE)         # power link

# ---- power pod ----
p_l = LINK_BAY + BATT_L + 2.0 + CHG_L
p_w = 27.0
p_h = BATT_H + 2.0
p_base, p_lid = pod(p_l, p_w, p_h,
                    wrist=[(0, 3.0, JST_W, JST_H)],
                    elbow=[(USB_Y, USB_Z - USB_H / 2, USB_W, USB_H), (SW_Y, USB_Z - SW_H / 2, SW_W, SW_H)],
                    switch=True)


# part envelopes must not touch the walls or bosses
def clash(name, part, base):
    v = part.common(base).Volume
    assert v < 0.5, "%s clashes with the base: %.1f mm3" % (name, v)


perf = box(CLR, -PERF_W / 2, 0, PERF_L, PERF_W, PERF_H)
perf = perf.cut(box(CLR - 1, PERF_W / 2 - SNIP, -1, SNIP + 1, SNIP + 1, PERF_H + 2))    # snipped wrist corners
perf = perf.cut(box(CLR - 1, -PERF_W / 2 - 1, -1, SNIP + 1, SNIP + 1, PERF_H + 2))
clash("perfboard", perf, d_base)
clash("pro micro", box(d_l - MCU_L - CLR, -d_w / 2 + CLR, 0, MCU_L, MCU_W, MCU_H), d_base)
clash("battery", box(LINK_BAY, -BATT_W / 2, 0, BATT_L, BATT_W, BATT_H), p_base)
clash("tp4056", box(p_l - CHG_L, USB_Y - CHG_W / 2, 0, CHG_L, CHG_W, 5.0), p_base)

doc = App.newDocument("ForearmPods")
for n, sh, dx in (("pod_driver_base", d_base, 0), ("pod_driver_lid", d_lid, 0),
                  ("pod_power_base", p_base, d_l + 30), ("pod_power_lid", p_lid, d_l + 30)):
    s = sh.copy()
    s.translate(V(dx, 0, 0))
    doc.addObject("Part::Feature", n).Shape = s
doc.saveAs(os.path.join(CAD, "forearm_pods.FCStd"))


def export(sh, name, flip=True):
    s = sh.copy()
    if flip:
        s.rotate(V(0, 0, 0), V(1, 0, 0), 180)
    bb = s.BoundBox
    s.translate(V(-bb.Center.x, -bb.Center.y, -bb.ZMin))
    Mesh.Mesh(s.tessellate(0.05)).write(os.path.join(STL, name + ".stl"))
    b = s.BoundBox
    print("%-18s %6.1f x %5.1f x %5.1f  %s" % (name, b.XLength, b.YLength, b.ZLength,
                                             "OK" if max(b.XLength, b.YLength) <= 180 else "TOO BIG"))


for n, sh in (("pod_driver_base", d_base), ("pod_driver_lid", d_lid), ("pod_power_base", p_base), ("pod_power_lid", p_lid)):
    export(sh, n, flip=n.endswith("lid"))   # bases floor-down, lids flat face down
print("driver pod inside %.1f x %.1f x %.1f, thickness %.1f" % (d_l, d_w, d_h, d_h + FLOOR + D_LID_RISE + LID_T))
print("power pod  inside %.1f x %.1f x %.1f, thickness %.1f" % (p_l, p_w, p_h, p_h + FLOOR + LID_T))
