# Old one-piece forearm box, kept for reference. Superseded by ../forearm/forearm_box.py (two pods).
# Run:  freecadcmd forearm_box_one_piece.py
# X = along the arm (x=0 wrist end), Y = across, Z = away from the arm.
import os
import FreeCAD as App, Part, Mesh
from FreeCAD import Vector as V

# measured parts, mm
MCU_L, MCU_W, MCU_H = 36.0, 18.5, 5.0   # Inland Pro Micro (33 x 18 board + USB overhang), wires soldered direct, no pin headers (~11 with headers)
BATT_L, BATT_W, BATT_H = 41.0, 25.0, 10.0 # MakerHawk 1100 mAh pouch, as measured
PERF_L = 34.0       # LED driver perfboard + Pololu 2122 regulator bay
CHG_L = 26.0        # TP4056 USB-C board (25 x 16.5) bay at the elbow end
BAY_GAP = 2.0       # clearance between bays
WALL, FLOOR, LID_T = 2.0, 2.0, 2.0
ARM_R = 45.0        # forearm curvature across the box (underside is concave to this radius)
RND = 3.0           # vertical corner radius
EAR, STRAP_W, STRAP_T = 6.0, 21.0, 3.2   # strap tabs each side, for MENDA 35655 hook-and-loop tie (19 mm wide)
SCREW_D = 1.8       # M2 self-tapping pilot in the corner bosses (lid screws 2.4 clearance)
JST_W, JST_H, JST_Y, JST_Z = 7.0, 6.0, 5.0, 3.0   # 2 plug openings in the wrist wall (JST-PH 2-pin), centres +-JST_Y
USB_W, USB_H, USB_Z = 9.6, 3.8, 3.2      # TP4056 USB-C opening in the elbow wall (centre height above floor)
USB_Y = -3.5       # charger sits off-centre (y -11.75 .. +4.75) so the switch fits beside it
SW_W, SW_H, SW_Y = 7.0, 3.6, 9.5         # slide-switch knob opening in the elbow wall
# Same Sky SLW-883935-2A-D: body 8.8 x 3.9 x 3.5, knob 1.5 sq sticking up 2 mm -> wall thinned to 1 mm behind it
SW_BODY_L, SW_BODY_H, SW_WALL = 8.8, 3.9, 1.0

# ---- derived ----
in_w = max(MCU_W, BATT_W) + 2.0
in_l = PERF_L + (MCU_L + BAY_GAP) + (BATT_L + BAY_GAP) + CHG_L
in_h = max(MCU_H, BATT_H, 10.0) + 1.0
out_l, out_w = in_l + 2 * WALL, in_w + 2 * WALL
sag = ARM_R - (ARM_R ** 2 - (out_w / 2) ** 2) ** 0.5   # extra depth at the edges from the concave underside
z_bot = -(FLOOR + sag)                                  # lowest point (box edges)
x0 = -WALL                                              # outer wrist end


def box(x, y, z, lx, ly, lz):
    return Part.makeBox(lx, ly, lz, V(x, y, z))


# ---- base ----
base = box(x0, -out_w / 2, z_bot, out_l, out_w, in_h - z_bot)
base = base.makeFillet(RND, [e for e in base.Edges if abs(e.Vertexes[0].Point.z - e.Vertexes[1].Point.z) > 1])
base = base.cut(box(0, -in_w / 2, 0, in_l, in_w, in_h + 1))                       # cavity (floor at z=0)
arm = Part.makeCylinder(ARM_R, out_l + 20, V(x0 - 10, 0, -FLOOR - ARM_R), V(1, 0, 0))
base = base.cut(arm)                                                               # concave underside

# strap tabs: 2 per side, near each end; the strap threads down through the slot and around the arm
for xc in (out_l * 0.2 + x0, out_l * 0.8 + x0):
    for sy in (-1, 1):
        y_in = sy * (out_w / 2 - 1)
        ear = box(xc - (STRAP_W + 6) / 2, min(y_in, y_in + sy * EAR), z_bot, STRAP_W + 6, EAR + 1, 5.0)
        slot = box(xc - STRAP_W / 2, min(sy * (out_w / 2 + 1.0), sy * (out_w / 2 + 1.0 + STRAP_T)), z_bot - 1,
                   STRAP_W, STRAP_T, 7.0)
        base = base.fuse(ear.cut(arm)).cut(slot)

# corner bosses for the lid screws
# lid: 2 screws at the wrist end; the elbow end hooks a tongue into a slot (keeps the corners free for the
# charger + switch)
boss_xy = [(2.0, -in_w / 2 + 2.0), (2.0, in_w / 2 - 2.0)]   # centres 2.0 in, r 2.6: overlaps the walls (tangent left a non-manifold mesh)
for x, y in boss_xy:
    base = base.fuse(Part.makeCylinder(2.6, in_h, V(x, y, 0)))
    base = base.cut(Part.makeCylinder(SCREW_D / 2, in_h + 1, V(x, y, in_h - 10)))

# wrist wall: 2 plug openings; elbow wall: USB-C + switch
for sy in (-1, 1):
    base = base.cut(box(x0 - 1, sy * JST_Y - JST_W / 2, JST_Z, WALL + 2, JST_W, JST_H))
base = base.cut(box(in_l - 1, USB_Y - USB_W / 2, USB_Z - USB_H / 2, WALL + 2, USB_W, USB_H))
base = base.cut(box(in_l - 1, SW_Y - SW_W / 2, USB_Z - SW_H / 2, WALL + 2, SW_W, SW_H))
base = base.cut(box(in_l - 0.01, SW_Y - (SW_BODY_L + 0.6) / 2, USB_Z - (SW_BODY_H + 0.6) / 2,
                    WALL - SW_WALL + 0.01, SW_BODY_L + 0.6, SW_BODY_H + 0.6))       # switch pocket: knob pokes ~1 mm out
tongue_w = in_w - 4
base = base.fuse(box(in_l - 1.2, -(tongue_w + 0.6) / 2, in_h - 2.4, 1.21, tongue_w + 0.6, 1.2))  # ledge the lid hooks under
base = base.removeSplitter()

# ---- lid: plate + short locating lip at the wrist end + hook tongue at the elbow end ----
lid = box(x0, -out_w / 2, in_h, out_l, out_w, LID_T)
lid = lid.makeFillet(RND, [e for e in lid.Edges if abs(e.Vertexes[0].Point.z - e.Vertexes[1].Point.z) > 1])
lip = box(5.6, -in_w / 2 + 0.3, in_h - 1.5, 1.2, in_w - 0.6, 1.5)                  # in the perfboard bay, clear of the Pro Micro
tongue = box(in_l - 2.8, -tongue_w / 2, in_h - 3.4, 1.2, tongue_w, 3.4).fuse(          # drop
         box(in_l - 2.8, -tongue_w / 2, in_h - 3.4, 2.6, tongue_w, 0.8))               # toe: slides 1 mm under the ledge
lid = lid.fuse([lip, tongue])
for x, y in boss_xy:
    lid = lid.cut(Part.makeCylinder(3.0, 2, V(x, y, in_h - 1.6)))                  # clear the bosses
    lid = lid.cut(Part.makeCylinder(1.2, LID_T + 4, V(x, y, in_h - 2)))            # M2 clearance
lid = lid.removeSplitter()

for n, sh in (("base", base), ("lid", lid)):
    assert sh.isValid() and len(sh.Solids) == 1, n

out = os.getcwd()
doc = App.newDocument("ForearmBox")
doc.addObject("Part::Feature", "forearm_box_base").Shape = base
doc.addObject("Part::Feature", "forearm_box_lid").Shape = lid
doc.saveAs(os.path.join(out, "forearm_box.FCStd"))


def export(sh, name, flip):
    s = sh.copy()
    if flip:
        s.rotate(V(0, 0, 0), V(1, 0, 0), 180)
    bb = s.BoundBox
    s.translate(V(-bb.Center.x, -bb.Center.y, -bb.ZMin))
    Mesh.Mesh(s.tessellate(0.05)).write(os.path.join(out, "stl", "one piece housing", name + ".stl"))
    b = s.BoundBox
    print("%-18s %6.1f x %5.1f x %5.1f  %s" % (name, b.XLength, b.YLength, b.ZLength,
                                             "OK" if max(b.XLength, b.YLength) <= 180 else "TOO BIG"))


export(base, "forearm_box_base", False)  # floor down, open side up (upside down left the floor as a ceiling over the cavity); curved underside needs supports
export(lid, "forearm_box_lid", True)     # flat face down, lip up
print("inside %.0f x %.0f x %.0f mm, thickness at centre %.1f mm, at edges %.1f mm"
      % (in_l, in_w, in_h, in_h + FLOOR + LID_T, in_h - z_bot + LID_T))
