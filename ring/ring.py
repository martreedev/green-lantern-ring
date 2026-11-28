"""Green Lantern ring, first design: bars + crescents face with a concentric beam option.

Run with FreeCAD 1.1:  freecadcmd ring.py
Writes cad/ring.FCStd and stl/ring_body.stl, stl/emblem_insert.stl.
Frame: finger axis = Y, face on +Z.
"""
import math
import os
import FreeCAD as App, Part, Mesh
from FreeCAD import Vector as V

HERE = os.path.dirname(os.path.abspath(__file__))
STL = os.path.join(HERE, "stl")
CAD = os.path.join(HERE, "cad")
os.makedirs(STL, exist_ok=True)
os.makedirs(CAD, exist_ok=True)

# dimensions in mm
ID        = 19.8    # finished bore
PAINT     = 0.2     # per surface: primer + colour + clear
WALL      = 3.5     # band thickness under the face
T_SIDE    = 2.0     # band thickness at the sides and palm
BAND_TOP  = 20.0
BAND_BOT  = 16.0
OVER      = 0.75    # face overhang over the band
FRAME     = 1.0     # raised frame around each enamel recess
HALO_W    = 2.5     # clear green ring around the insert
HALO      = FRAME + HALO_W
FLARE     = 4.0
BLEND     = 1.5
BEZ_Y     = BAND_TOP + 2 * (OVER + HALO)
BEZ_X     = 0.965 * BEZ_Y
R_SIL     = 0.52 * BEZ_Y
BEAM      = False   # True adds the second LED and TIR tube
WALL_T    = 1.75    # face wall / insert thickness
LED_H     = 1.98    # SST-10-G package height
GAP       = 0.87    # LED top to insert underside
RIB_P     = 1.0
RIB_D     = 0.4
LEDGE     = 1.0
BEZ_H     = 7.0 if BEAM else LED_H + GAP + WALL_T
WIN_D     = 13.0    # insert diameter
FIT       = 0.175   # opening oversize for paint
TIR_D     = 6.0
TIR_CLR   = 0.3
TUBE_WALL = 1.2
LIP       = 1.0
LED_A_X   = -5.4
BORE      = 2.2     # wire hole, drill to size after printing
GROOVE_W  = 2.0
GROOVE_D  = 1.2
REC_D     = 0.8
CRES_IN   = 1.4

R_in = ID / 2 + PAINT
R_out = R_in + T_SIDE
z0 = R_in + WALL
ztop = z0 + BEZ_H
zfloor = z0 + WALL_T if BEAM else z0
tube_ri = (TIR_D + TIR_CLR) / 2
tube_ro = tube_ri + TUBE_WALL
win_r = (WIN_D + FIT) / 2
br = BORE / 2


def cyl(r, h, base, axis=V(0, 0, 1)):
    return Part.makeCylinder(r, h, base, axis)


def ybox(x, y1, y2, z1, h):
    """Box |x|<=x, y1<=y<=y2."""
    return Part.makeBox(2 * x, y2 - y1, h, V(-x, y1, z1))


# emblem outline: top and bottom bars joined by the bulging middle
halo_r = win_r + HALO
y_bar = halo_r


def outline(z1, h, inset=0.0):
    r, bx, by = R_SIL - inset, BEZ_X / 2 - inset, BEZ_Y / 2 - inset
    mid = cyl(r, h, V(0, 0, z1)).common(ybox(r, -y_bar, y_bar, z1, h))
    return mid.fuse([ybox(bx, y_bar, by, z1, h), ybox(bx, -by, -y_bar, z1, h)]).removeSplitter()


# ---- band + bezel ----
# signet band: flat sides, linear taper to the palm
yax = V(0, 1, 0)
zf = z0 - FLARE
k = (BAND_TOP - BAND_BOT) / 2 / (z0 + R_out)
hw = lambda z: BAND_BOT / 2 + k * (z + R_out)
zt, zb = z0 + 1, -R_out - 1


def profile(pts):
    """Face through points; a ('b', ctrl) entry makes a Bezier edge to the next point."""
    edges, i = [], 0
    while i < len(pts) - 1:
        if isinstance(pts[i + 1], tuple):
            c = Part.BezierCurve(); c.setPoles([pts[i], pts[i + 1][1], pts[i + 2]])
            edges.append(c.toShape()); i += 2
        else:
            edges.append(Part.LineSegment(pts[i], pts[i + 1]).toShape()); i += 1
    return Part.Face(Part.Wire(edges))


# side view: taper that curves into the face underside
yf, yt = BEZ_Y / 2 - OVER, BAND_TOP / 2
P = lambda y, z: V(-20, y, z)
trap = profile([P(-yf, zt), P(yf, zt), P(yf, z0), ('b', P(yt, z0)), P(hw(zf), zf), P(hw(zb), zb),
                P(-hw(zb), zb), P(-hw(zf), zf), ('b', P(-yt, z0)), P(-yf, z0), P(-yf, zt)]).extrude(V(40, 0, 0))
# end view: flanks off the band circle, short blend into the face
ex = BEZ_X / 2 - OVER
sx = ex - BLEND
a = math.atan2(z0, sx) - math.acos(R_out / math.hypot(sx, z0))
tx, tz = R_out * math.cos(a), R_out * math.sin(a)
zc = z0 - 1.5 * BLEND
fx = tx + (sx - tx) * (zc - tz) / (z0 - tz)
Q = lambda x, z: V(x, -20, z)
fan = profile([Q(0, 0), Q(tx, tz), Q(fx, zc), ('b', Q(sx, z0)), Q(ex, z0), Q(ex, zt), Q(-ex, zt),
               Q(-ex, z0), ('b', Q(-sx, z0)), Q(-fx, zc), Q(-tx, tz), Q(0, 0)]).extrude(V(0, 40, 0))
band = cyl(R_out, 40, V(0, -20, 0), yax).fuse(fan).common(trap).cut(cyl(R_in, 40, V(0, -20, 0), yax))
bore_edges = [e for f in band.Faces if isinstance(f.Surface, Part.Cylinder) and abs(f.Surface.Radius - R_in) < 1e-6
              for e in f.Edges if not isinstance(e.Curve, Part.Line)]
band = band.makeFillet(1.0, bore_edges)                            # comfort edges
# trim the band corners back to the round middle of the emblem
r_top = R_SIL - OVER
r_bot = math.hypot(R_out, hw(0)) + 0.5
trim = ybox(30, -y_bar, y_bar, 0, zt).cut(Part.makeCone(r_bot, r_top, z0, V(0, 0, 0))
                                          .fuse(cyl(r_top, zt - z0, V(0, 0, z0))))
band = band.cut(trim)
bezel = outline(z0, BEZ_H)
body = band.fuse(bezel)

# ---- chambers ----
if BEAM:
    body = body.cut(cyl(win_r, BEZ_H, V(0, 0, zfloor)))                   # LED A chamber
    tube = cyl(tube_ro, ztop - LIP - zfloor, V(0, 0, zfloor))
    body = body.fuse(tube).cut(cyl(tube_ri, BEZ_H, V(0, 0, zfloor)))      # LED B / TIR tube
else:
    body = body.cut(cyl(win_r, WALL_T + 1, V(0, 0, ztop - WALL_T)))       # insert opening
    body = body.cut(cyl(win_r - LEDGE, ztop - WALL_T - zfloor, V(0, 0, zfloor)))  # LED chamber

# ---- emblem face ----
zr = ztop - REC_D
bx, by1, by2 = BEZ_X / 2 - FRAME, y_bar + FRAME, BEZ_Y / 2 - FRAME
bars = ybox(bx, by1, by2, zr, 2).fuse(ybox(bx, -by2, -by1, zr, 2))
halo = cyl(halo_r, 2, V(0, 0, zr)).cut(cyl(win_r + FRAME, 2, V(0, 0, zr)))
cres = cyl(R_SIL - FRAME, 2, V(0, 0, zr)).cut(cyl(halo_r + CRES_IN, 2, V(0, 0, zr))) \
    .common(ybox(R_SIL, -y_bar, y_bar, zr, 2))
body = body.cut(bars.fuse(cres).fuse(halo))

# ---- wiring: hole through the chamber floor, groove along the inner face ----
wire = []
for x in ([0.0, LED_A_X] if BEAM else [0.0]):
    zs = (R_in ** 2 - x ** 2) ** 0.5
    wire.append(cyl(br, zfloor - zs + 2.1, V(x, 0, zs - 2)))
    wire.append(ybox(GROOVE_W / 2, -20, 0, zs - 2, 2 + GROOVE_D).translate(V(x, 0, 0)))
body = body.cut(wire).removeSplitter()

# ---- insert (translucent PLA) ----
if BEAM:
    insert = cyl(WIN_D/2, LIP, V(0, 0, ztop - LIP)).cut(cyl(tube_ri, 5, V(0, 0, ztop - 3)))
    insert = insert.fuse(cyl(WIN_D/2, WALL_T - LIP, V(0, 0, ztop - WALL_T))
                         .cut(cyl(tube_ro + 0.1, 5, V(0, 0, ztop - 3)))).removeSplitter()
else:
    insert = cyl(WIN_D/2, WALL_T, V(0, 0, ztop - WALL_T))
# concentric ridges on the top face
grooves, r = [], WIN_D/2 - RIB_P/2
while r - RIB_P/2 >= RIB_P/2 - 1e-6:
    grooves.append(cyl(r, RIB_D + 1, V(0, 0, ztop - RIB_D)).cut(cyl(r - RIB_P/2, RIB_D + 2, V(0, 0, ztop - RIB_D - 1))))
    r -= RIB_P
insert = insert.cut(grooves).removeSplitter()

assert body.isValid() and insert.isValid()
assert len(body.Solids) == 1 and len(insert.Solids) == 1

# ---- export ----
doc = App.newDocument("GLRing")
doc.addObject("Part::Feature", "RingBody").Shape = body
doc.addObject("Part::Feature", "EmblemInsert").Shape = insert
doc.saveAs(os.path.join(CAD, "ring.FCStd"))


def export(shape, name, rot_axis, deg):
    s = shape.copy()
    s.rotate(V(0, 0, 0), rot_axis, deg)
    bb = s.BoundBox
    s.translate(V(-bb.Center.x, -bb.Center.y, -bb.ZMin))
    Mesh.Mesh(s.tessellate(0.01)).write(os.path.join(STL, name))
    print(name, "bbox %.1f x %.1f x %.1f  vol %.0f mm3" % (s.BoundBox.XLength, s.BoundBox.YLength,
                                                          s.BoundBox.ZLength, s.Volume))


export(body, "ring_body.stl", V(1, 0, 0), 90)       # finger axis vertical
# insert support pins, part of the STL: bed pad plus tapered pins on the sanded underside
SUP_GAP  = 2.0
SUP_PAD  = 0.6
SUP_TIP  = 0.6
SUP_BASE = 1.6
SUP_P    = 2.5
zb = ztop - WALL_T
sup = cyl(WIN_D/2 + 1, SUP_PAD, V(0, 0, zb - SUP_GAP))
n = int(WIN_D/2 // SUP_P)
for i in range(-n, n + 1):
    for j in range(-n, n + 1):
        if math.hypot(i, j) * SUP_P <= WIN_D/2 - SUP_TIP:
            sup = sup.fuse(Part.makeCone(SUP_BASE/2, SUP_TIP/2, SUP_GAP - SUP_PAD,
                                         V(i * SUP_P, j * SUP_P, zb - SUP_GAP + SUP_PAD)))
insert_print = insert.fuse(sup).removeSplitter()
assert insert_print.isValid() and len(insert_print.Solids) == 1
export(insert_print, "emblem_insert.stl", V(1, 0, 0), 0)    # underside up on pins, ridges up
