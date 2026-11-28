"""Green Lantern ring v3: v2 band with the v1 emblem face on top.

Oversized to be worn over a glove: the bore, band and face are all scaled up.
Run with FreeCAD 1.1:  freecadcmd ring_v3.py
Writes cad/ring_v3.FCStd and stl/ring_v3_body.stl, stl/emblem_insert_v3.stl.
Frame: finger axis = Y, face on +Z.
"""
import math
import os
import FreeCAD as App, Part, Mesh
from FreeCAD import Vector as V

ID        = 23.0    # over-glove bore after paint; not a bare-finger size
PAINT     = 0.2     # per surface: primer + colour + clear
WALL      = 3.5     # band thickness under the face
T_SIDE    = 2.0     # band thickness at the sides and palm
BAND_TOP  = 20.0    # band width at the face
BAND_BOT  = 10.0    # band width at the palm
OVER      = 0.75    # face overhang over the band
FRAME     = 1.0     # raised frame around each enamel recess
HALO_W    = 2.5     # clear green ring around the insert
HALO      = FRAME + HALO_W
FLARE     = 4.0     # band-to-face curve along the finger
BLEND     = 1.5     # band-to-face curve across the finger
BEZ_Y     = BAND_TOP + 2 * (OVER + HALO)
BEZ_X     = 0.965 * BEZ_Y
R_SIL     = 0.52 * BEZ_Y
BEAM      = False   # True adds the LED B / TIR tube, needs the extra electronics
WALL_T    = 1.75    # face wall / insert thickness
LED_H     = 1.98    # SST-10-G package height
GAP       = 2.37    # LED top to insert underside
RIB_P     = 1.0     # insert ridge pitch
RIB_D     = 0.4     # insert groove depth
LEDGE     = 1.0     # ledge the insert sits on
BEZ_H     = 7.0 if BEAM else LED_H + GAP + WALL_T
WIN_D     = 13.0    # insert diameter
FIT       = 0.175   # insert opening oversize for paint
TIR_D     = 6.0
TIR_CLR   = 0.3
TUBE_WALL = 1.2
LIP       = 1.0
LED_A_X   = -5.4
BORE      = 3.2     # wire hole through the chamber floor
GROOVE_W  = 2.0     # wire groove, two 30 AWG side by side
GROOVE_D  = 1.2
REC_D     = 0.8     # enamel recess depth
CRES_IN   = 1.4
# band styling inherited from v2
RF_B      = (9.0 + FIT) / 2 + 1.0 + 1.6 + 2.6 + 1.0 + 2.0
TRI_TOP, TRI_BOT, TRI_STEP = 3.0, 4.0, 0.4   # shoulder triangle
GLY_R     = (1.2, 0.4)                       # triangle glyph
CH_ANG, CH_W, CH_D, CH_Z = 40.0, 6.0, 0.5, 6.5   # corner channels

R_in = ID / 2 + PAINT
R_out = R_in + T_SIDE
z0 = R_in + WALL
ztop = z0 + BEZ_H
zfloor = z0 + WALL_T if BEAM else z0
tube_ri = (TIR_D + TIR_CLR) / 2
tube_ro = tube_ri + TUBE_WALL
win_r = (WIN_D + FIT) / 2
br = BORE / 2


def cyl(r, h, base, axis=V(0, 0, 1), ang=360):
    return Part.makeCylinder(r, h, base, axis, ang)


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


# ---- band (same construction as v2) ----
def profile(pts):
    """Face through points; a ('b', ctrl) entry makes a Bezier edge to the next point."""
    edges, i = [], 0
    while i < len(pts) - 1:
        if isinstance(pts[i + 1], tuple):
            c = Part.BezierCurve(); c.setPoles([pts[i], *pts[i + 1][1:], pts[i + 2]])
            edges.append(c.toShape()); i += 2
        else:
            edges.append(Part.LineSegment(pts[i], pts[i + 1]).toShape()); i += 1
    return Part.Face(Part.Wire(edges))


yax = V(0, 1, 0)
zt, zb = z0 + 1, -R_out - 1
yf = RF_B
hw = lambda z: BAND_BOT / 2 + (yf - BAND_BOT / 2) * (z + R_out) / (z0 + R_out)
P = lambda y, z: V(-20, y, z)
# side view: taper to the palm
trap = profile([P(-yf, zt), P(yf, zt), P(yf, z0), P(hw(zb), zb), P(-hw(zb), zb), P(-yf, z0), P(-yf, zt)]).extrude(V(40, 0, 0))
# end view: flanks meet the band circle tangentially
sx = ex = RF_B
a = math.atan2(z0, sx) - math.acos(R_out / math.hypot(sx, z0))
tx, tz = R_out * math.cos(a), R_out * math.sin(a)
Q = lambda x, z: V(x, -20, z)
fan = profile([Q(0, 0), Q(tx, tz), Q(ex, z0), Q(ex, zt), Q(-ex, zt), Q(-ex, z0), Q(-tx, tz), Q(0, 0)]).extrude(V(0, 40, 0))
band = cyl(R_out, 40, V(0, -20, 0), yax).fuse(fan).common(trap).cut(cyl(R_in, 40, V(0, -20, 0), yax))
bore_edges = [e for f in band.Faces if isinstance(f.Surface, Part.Cylinder) and abs(f.Surface.Radius - R_in) < 1e-6
              for e in f.Edges if not isinstance(e.Curve, Part.Line)]
band = band.makeFillet(1.0, bore_edges)   # comfort edges
# trim the band corners back to the round face
r_top = RF_B
r_bot = math.hypot(R_out, hw(0)) + 0.5
trim = ybox(30, -30, 30, 0, zt).cut(Part.makeCone(r_bot, r_top, z0, V(0, 0, 0))
                                    .fuse(cyl(r_top, zt - z0, V(0, 0, z0))))
band = band.cut(trim)

# shoulder triangles: shallow gold border, green inlay, glyph in the middle
fl = lambda z: tx + (sx - tx) * (z - tz) / (z0 - tz)
d = V(sx - tx, 0, z0 - tz); d.normalize()
n = V(d.z, 0, -d.x)
zb_t, za_t = z0 - TRI_TOP, TRI_BOT
r_at = lambda z: r_bot + (r_top - r_bot) * z / z0
w_t = math.sqrt(r_at(zb_t) ** 2 - fl(zb_t) ** 2) - FRAME - 0.5
tris = []
for s in (1, -1):
    pts = [V(s * fl(zb_t), -w_t, zb_t), V(s * fl(zb_t), w_t, zb_t), V(s * fl(za_t), 0, za_t)]
    nn = V(s * n.x, 0, n.z)
    ln = [(pts[(i + 1) % 3] - pts[(i + 2) % 3]).Length for i in range(3)]
    inc = (pts[0] * ln[0] + pts[1] * ln[1] + pts[2] * ln[2]) * (1 / sum(ln))
    r_i = (pts[1] - pts[0]).cross(pts[2] - pts[0]).Length / sum(ln)
    inner = [inc + (p_ - inc) * ((r_i - FRAME) / r_i) for p_ in pts]
    prism = lambda f, dep: f.translate(nn * 1.0).extrude(nn * -(1.0 + dep))
    tris.append(prism(Part.Face(Part.makePolygon(pts + [pts[0]])), TRI_STEP))
    glyph = prism(Part.Face(Part.Wire(Part.makeCircle(GLY_R[0], inc, nn)))
                  .cut(Part.Face(Part.Wire(Part.makeCircle(GLY_R[1], inc, nn)))), REC_D)
    tris.append(prism(Part.Face(Part.makePolygon(inner + [inner[0]])), REC_D).cut(glyph))
band = band.cut(tris)
# green channels down the four rounded shoulder corners
shell = Part.makeCone(r_bot + 1, r_top + 1, z0, V(0, 0, 0)).cut(Part.makeCone(r_bot - CH_D, r_top - CH_D, z0, V(0, 0, 0)))
chans = []
for a_ in (CH_ANG, 180 - CH_ANG, 180 + CH_ANG, -CH_ANG):
    wedge = cyl(30, z0 - CH_Z - 0.6, V(0, 0, CH_Z), ang=CH_W).rotate(V(0, 0, 0), V(0, 0, 1), a_ - CH_W / 2)
    chans.append(shell.common(wedge))
band = band.cut(chans)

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
HERE = os.path.dirname(os.path.abspath(__file__))
STL = os.path.join(HERE, "stl")
CAD = os.path.join(HERE, "cad")
os.makedirs(STL, exist_ok=True)
os.makedirs(CAD, exist_ok=True)

doc = App.newDocument("GLRingV3")
doc.addObject("Part::Feature", "RingBody").Shape = body
doc.addObject("Part::Feature", "EmblemInsert").Shape = insert
doc.saveAs(os.path.join(CAD, "ring_v3.FCStd"))


def export(shape, name, rot_axis, deg):
    s = shape.copy()
    s.rotate(V(0, 0, 0), rot_axis, deg)
    bb = s.BoundBox
    s.translate(V(-bb.Center.x, -bb.Center.y, -bb.ZMin))
    Mesh.Mesh(s.tessellate(0.01)).write(os.path.join(STL, name))
    print(name, "bbox %.1f x %.1f x %.1f  vol %.0f mm3" % (s.BoundBox.XLength, s.BoundBox.YLength,
                                                          s.BoundBox.ZLength, s.Volume))


export(body, "ring_v3_body.stl", V(1, 0, 0), 90)       # finger axis vertical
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
export(insert_print, "emblem_insert_v3.stl", V(1, 0, 0), 0)    # underside up on pins, ridges up
