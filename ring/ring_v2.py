"""Green Lantern ring v2: round signet face with the raised logo and domed lens.

Run with FreeCAD 1.1:  freecadcmd ring_v2.py
Writes cad/ring_v2.FCStd and stl/ring_v2_body.stl, stl/emblem_insert_v2.stl.
The insert is smaller than v1's, so the two are not interchangeable.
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

# electronics and fit (same as ring.py)
ID        = 19.8    # finished bore
PAINT     = 0.2     # per surface: primer + colour + clear
WALL      = 3.5
T_SIDE    = 2.0
WALL_T    = 1.75
LED_H     = 1.98    # SST-10-G package height
GAP       = 2.37    # LED top to insert underside
LEDGE     = 1.0
WIN_D     = 9.0     # insert diameter
FIT       = 0.175
DOME_H    = 1.5     # domed lens height
BORE      = 2.2
GROOVE_W  = 2.0
GROOVE_D  = 1.2
BEZ_H     = LED_H + GAP + WALL_T

# face styling
BAND_BOT  = 10.0
OVER      = 0.0
FRAME     = 1.0
REC_D     = 0.8
GAP_G     = 1.0     # green gap between logo circle and rim
CRES_GAP  = 1.6     # green gap between insert ring and crescents
CRES_W    = 2.6
CAP_Y     = 0.845   # logo proportions, as fractions of the logo radius
CRES_Y    = 0.636
CRES_T    = 0.76
CRES_S    = 0.525
RIM_W     = 2.0
TICK_ANG  = (45, 135, 225, 315)
# light cavity under the green field, fed through narrow windows
L_FLOOR   = 1.0
L_SKIN    = 1.0
L_COLLAR  = 1.0
L_WIN     = 1.5
L_WIN_ANG = (0, 90, 180, 270)
L_RIB     = 1.2
TICK_N, TICK_P, TICK_W, TICK_D = 3, 2.0, 1.0, 0.6
TRI_TOP   = 3.0
TRI_BOT   = 4.0
TRI_STEP  = 0.4
COL_Z     = 1.6
COL_H     = 0.6
COL_D     = 0.5
EDGE_CH   = 0.5
GLY_R     = (1.2, 0.4)
CH_ANG    = 40.0
CH_W      = 6.0
CH_D      = 0.5
CH_Z      = 6.5

R_in = ID / 2 + PAINT
R_out = R_in + T_SIDE
z0 = R_in + WALL              # face base
ztop = z0 + BEZ_H
win_r = (WIN_D + FIT) / 2
ring_r = win_r + FRAME
cres_in = ring_r + CRES_GAP
RL = cres_in + CRES_W
rim_in = RL + GAP_G
RF = rim_in + RIM_W


def cyl(r, h, base, axis=V(0, 0, 1), ang=360):
    return Part.makeCylinder(r, h, base, axis, ang)


def ybox(x, y1, y2, z1, h):
    """Box |x|<=x, y1<=y<=y2."""
    return Part.makeBox(2 * x, y2 - y1, h, V(-x, y1, z1))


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


# ---- band (same construction as v1, round face) ----
yax = V(0, 1, 0)
zt, zb = z0 + 1, -R_out - 1
yf = RF - OVER
hw = lambda z: BAND_BOT / 2 + (yf - BAND_BOT / 2) * (z + R_out) / (z0 + R_out)
P = lambda y, z: V(-20, y, z)
# side view: taper to the palm
trap = profile([P(-yf, zt), P(yf, zt), P(yf, z0), P(hw(zb), zb), P(-hw(zb), zb), P(-yf, z0), P(-yf, zt)]).extrude(V(40, 0, 0))
# end view: flanks meet the band circle tangentially
sx = ex = RF - OVER
a = math.atan2(z0, sx) - math.acos(R_out / math.hypot(sx, z0))
tx, tz = R_out * math.cos(a), R_out * math.sin(a)
Q = lambda x, z: V(x, -20, z)
fan = profile([Q(0, 0), Q(tx, tz), Q(ex, z0), Q(ex, zt), Q(-ex, zt), Q(-ex, z0), Q(-tx, tz), Q(0, 0)]).extrude(V(0, 40, 0))
band = cyl(R_out, 40, V(0, -20, 0), yax).fuse(fan).common(trap).cut(cyl(R_in, 40, V(0, -20, 0), yax))
bore_edges = [e for f in band.Faces if isinstance(f.Surface, Part.Cylinder) and abs(f.Surface.Radius - R_in) < 1e-6
              for e in f.Edges if not isinstance(e.Curve, Part.Line)]
band = band.makeFillet(1.0, bore_edges)
# trim the band corners back to the round face
r_top = RF - OVER
r_bot = math.hypot(R_out, hw(0)) + 0.5
trim = ybox(30, -30, 30, 0, zt).cut(Part.makeCone(r_bot, r_top, z0, V(0, 0, 0))
                                    .fuse(cyl(r_top, zt - z0, V(0, 0, z0))))
band = band.cut(trim)

# shoulder triangles: gold border, green inlay, glyph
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
# green channels down the shoulder corners
shell = Part.makeCone(r_bot + 1, r_top + 1, z0, V(0, 0, 0)).cut(Part.makeCone(r_bot - CH_D, r_top - CH_D, z0, V(0, 0, 0)))
chans = []
for a_ in (CH_ANG, 180 - CH_ANG, 180 + CH_ANG, -CH_ANG):
    wedge = cyl(30, z0 - CH_Z - 0.6, V(0, 0, CH_Z), ang=CH_W).rotate(V(0, 0, 0), V(0, 0, 1), a_ - CH_W / 2)
    chans.append(shell.common(wedge))
band = band.cut(chans)

face = cyl(RF, BEZ_H, V(0, 0, z0))
face = face.makeChamfer(EDGE_CH, [e for e in face.Edges if abs(e.BoundBox.ZMin - ztop) < 1e-6])
body = band.fuse(face)

# ---- insert opening + LED chamber ----
body = body.cut(cyl(win_r, WALL_T + 1, V(0, 0, ztop - WALL_T)))
body = body.cut(cyl(win_r - LEDGE, ztop - WALL_T - z0, V(0, 0, z0)))
# light cavity under the green field, fed by four windows in the chamber wall
ch_r = win_r - LEDGE
lz0, lz1 = z0 + L_FLOOR, ztop - REC_D - L_SKIN
lcav = cyl(rim_in, lz1 - lz0, V(0, 0, lz0)).cut(cyl(ch_r + L_COLLAR, lz1 - lz0, V(0, 0, lz0)))
lcav = lcav.cut([ybox(L_RIB / 2, 0, rim_in + 1, lz0, lz1 - lz0).rotate(V(0, 0, 0), V(0, 0, 1), a_ - 90)
                 for a_ in TICK_ANG])
lwin = [ybox(L_WIN / 2, ch_r - 0.5, ch_r + L_COLLAR + 0.5, lz0, lz1 - lz0 - 0.5).rotate(V(0, 0, 0), V(0, 0, 1), a_ - 90)
        for a_ in L_WIN_ANG]
body = body.cut(lcav.fuse(lwin))

# ---- emblem face: green field with the raised logo ----
zr = ztop - REC_D
H = REC_D + 1
poly = lambda pts: Part.Face(Part.makePolygon([V(x, y, zr) for x, y in pts + pts[:1]])).extrude(V(0, 0, H))
caps = cyl(RL, H, V(0, 0, zr)).cut(ybox(RL, -CAP_Y * RL, CAP_Y * RL, zr, H))
# crescent: flat top, then a steep diagonal out to the logo circle
yc, yt = CRES_Y * RL, CRES_T * RL
xt = math.sqrt(RL ** 2 - yt ** 2)
xn = xt - (yt - yc) * CRES_S
ex_, ey_ = xn + 3 * CRES_S, yc + 3
keep = poly([(0, yc), (xn, yc), (ex_, ey_), (30, ey_), (30, -ey_), (ex_, -ey_), (xn, -yc), (0, -yc)])
cres = cyl(RL, H, V(0, 0, zr)).cut(cyl(cres_in, H, V(0, 0, zr))).common(keep)
logo = caps.fuse([cres, cres.copy().rotate(V(0, 0, 0), V(0, 0, 1), 180)])
field = cyl(rim_in, H, V(0, 0, zr)).cut(cyl(ring_r, H, V(0, 0, zr))).cut(logo)
ticks = []
for ang in TICK_ANG:
    for i in range(TICK_N):
        t = ybox(TICK_W / 2, rim_in - 0.5, RF + 0.5, ztop - TICK_D, 1).rotate(
            V(0, 0, 0), V(0, 0, 1), ang - 90 + math.degrees((i - (TICK_N - 1) / 2) * TICK_P / (rim_in + RIM_W / 2)))
        ticks.append(t)
# collar groove round the side, with the tick notches running down to it
zcol = z0 + COL_Z
collar = cyl(RF + 1, COL_H, V(0, 0, zcol)).cut(cyl(RF - COL_D, COL_H, V(0, 0, zcol)))
for ang in TICK_ANG:
    for i in range(TICK_N):
        ticks.append(ybox(TICK_W / 2, RF - COL_D / 2, RF + 1, zcol, ztop - zcol).rotate(
            V(0, 0, 0), V(0, 0, 1), ang - 90 + math.degrees((i - (TICK_N - 1) / 2) * TICK_P / (rim_in + RIM_W / 2))))
body = body.cut([field, collar] + ticks)

# ---- wiring ----
zs = R_in
body = body.cut([cyl(BORE / 2, z0 - zs + 2.1, V(0, 0, zs - 2)),
                 ybox(GROOVE_W / 2, -20, 0, zs - 2, 2 + GROOVE_D)]).removeSplitter()

# ---- insert: flush disc plus domed lens ----
rs = ((WIN_D / 2) ** 2 + DOME_H ** 2) / (2 * DOME_H)
dome = Part.makeSphere(rs, V(0, 0, ztop + DOME_H - rs)).common(cyl(WIN_D / 2, DOME_H, V(0, 0, ztop)))
insert = cyl(WIN_D / 2, WALL_T, V(0, 0, ztop - WALL_T)).fuse(dome).removeSplitter()

assert body.isValid() and insert.isValid()
assert len(body.Solids) == 1 and len(insert.Solids) == 1

# ---- export ----
doc = App.newDocument("GLRingV2")
doc.addObject("Part::Feature", "RingBody").Shape = body
doc.addObject("Part::Feature", "EmblemInsert").Shape = insert
doc.saveAs(os.path.join(CAD, "ring_v2.FCStd"))
s = body.copy()
s.rotate(V(0, 0, 0), V(1, 0, 0), 90)                              # finger axis vertical
bb = s.BoundBox
s.translate(V(-bb.Center.x, -bb.Center.y, -bb.ZMin))
Mesh.Mesh(s.tessellate(0.01)).write(os.path.join(STL, "ring_v2_body.stl"))

# insert support pins, part of the STL
SUP_GAP, SUP_PAD, SUP_TIP, SUP_BASE, SUP_P = 2.0, 0.6, 0.6, 1.6, 2.5
zb_i = ztop - WALL_T
sup = cyl(WIN_D / 2 + 1, SUP_PAD, V(0, 0, zb_i - SUP_GAP))
n_p = int(WIN_D / 2 // SUP_P)
for i in range(-n_p, n_p + 1):
    for j in range(-n_p, n_p + 1):
        if math.hypot(i, j) * SUP_P <= WIN_D / 2 - SUP_TIP:
            sup = sup.fuse(Part.makeCone(SUP_BASE / 2, SUP_TIP / 2, SUP_GAP - SUP_PAD,
                                         V(i * SUP_P, j * SUP_P, zb_i - SUP_GAP + SUP_PAD)))
ins = insert.fuse(sup).removeSplitter()
assert ins.isValid() and len(ins.Solids) == 1
bb = ins.BoundBox
ins.translate(V(-bb.Center.x, -bb.Center.y, -bb.ZMin))
Mesh.Mesh(ins.tessellate(0.01)).write(os.path.join(STL, "emblem_insert_v2.stl"))
