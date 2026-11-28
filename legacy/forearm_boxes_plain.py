# Plain pod boxes without plug / USB / switch openings; cut those yourself.
# Run with FreeCAD 1.1:  freecadcmd forearm_boxes_plain.py
# Writes box_<driver|power>_<base|lid>.stl. Kept for reference.
import os
import Part, Mesh
from FreeCAD import Vector as V

WALL, FLOOR, LID_T, RND = 2.0, 2.0, 2.0, 3.0
ARM_R = 45.0                                     # underside is concave to this radius
STRAP_W, STRAP_T, EAR = 21.0, 3.2, 6.0           # MENDA 35655 hook-and-loop tie (19 mm wide)
SCREW_D = 1.8                                    # M2 self-tapping pilot (lid hole 2.4 clearance)
# inside sizes (L along arm, x=0 wrist end; W across; H up) as in forearm_box.py
BOXES = {"driver": (89.5, 30.9, 19.0), "power": (78.0, 27.0, 12.0)}


def box(x, y, z, lx, ly, lz):
    return Part.makeBox(lx, ly, lz, V(x, y, z))


def vert(s):
    return [e for e in s.Edges if abs(e.Vertexes[0].Point.z - e.Vertexes[1].Point.z) > 1]


def pod(in_l, in_w, in_h):
    out_l, out_w = in_l + 2 * WALL, in_w + 2 * WALL
    sag = ARM_R - (ARM_R ** 2 - (out_w / 2) ** 2) ** 0.5
    z_bot, x0 = -(FLOOR + sag), -WALL

    base = box(x0, -out_w / 2, z_bot, out_l, out_w, in_h - z_bot)
    base = base.makeFillet(RND, vert(base))
    base = base.cut(box(0, -in_w / 2, 0, in_l, in_w, in_h + 1))
    arm = Part.makeCylinder(ARM_R, out_l + 20, V(x0 - 10, 0, -FLOOR - ARM_R), V(1, 0, 0))
    base = base.cut(arm)
    for xc in (out_l * 0.2 + x0, out_l * 0.8 + x0):                    # strap ears, both sides
        for sy in (-1, 1):
            y_in = sy * (out_w / 2 - 1)
            ear = box(xc - (STRAP_W + 6) / 2, min(y_in, y_in + sy * EAR), z_bot, STRAP_W + 6, EAR + 1, 5.0)
            slot = box(xc - STRAP_W / 2, min(sy * (out_w / 2 + 1.0), sy * (out_w / 2 + 1.0 + STRAP_T)), z_bot - 1,
                       STRAP_W, STRAP_T, 7.0)
            base = base.fuse(ear.cut(arm)).cut(slot)
    sx, sy = 2.0, in_w / 2 - 2.0                                       # the one lid screw: wrist end, +y corner
    base = base.fuse(Part.makeCylinder(2.6, in_h, V(sx, sy, 0)))
    base = base.cut(Part.makeCylinder(SCREW_D / 2, in_h + 1, V(sx, sy, in_h - 10)))
    tw = in_w - 4
    base = base.fuse(box(in_l - 1.2, -(tw + 0.6) / 2, in_h - 2.4, 1.21, tw + 0.6, 1.2))   # ledge the lid hooks under
    base = base.removeSplitter()

    lid = box(x0, -out_w / 2, in_h, out_l, out_w, LID_T)
    lid = lid.makeFillet(RND, vert(lid))
    lid = lid.fuse([box(in_l - 2.8, -tw / 2, in_h - 3.4, 1.2, tw, 3.4),          # hook
                    box(in_l - 2.8, -tw / 2, in_h - 3.4, 2.6, tw, 0.8)])         # hook foot, under the ledge
    lid = lid.cut(Part.makeCylinder(3.0, 2, V(sx, sy, in_h - 1.6)))              # clears the boss top
    lid = lid.cut(Part.makeCylinder(1.2, LID_T + 4, V(sx, sy, in_h - 2)))        # screw clearance
    lid = lid.removeSplitter()
    assert base.isValid() and len(base.Solids) == 1 and lid.isValid() and len(lid.Solids) == 1
    assert base.common(lid).Volume < 0.01, "lid clashes with base"
    return base, lid


out = os.getcwd()
for name, (l, w, h) in BOXES.items():
    for part, sh in zip(("base", "lid"), pod(l, w, h)):
        s = sh.copy()
        if part == "lid":
            s.rotate(V(0, 0, 0), V(1, 0, 0), 180)                     # flat face down
        bb = s.BoundBox
        s.translate(V(-bb.Center.x, -bb.Center.y, -bb.ZMin))
        Mesh.Mesh(s.tessellate(0.05)).write(os.path.join(out, "stl", "box housing", "box_%s_%s.stl" % (name, part)))
        b = s.BoundBox
        print("box_%s_%s  %.1f x %.1f x %.1f" % (name, part, b.XLength, b.YLength, b.ZLength))
