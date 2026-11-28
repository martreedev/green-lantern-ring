"""Green Lantern power battery: multi-part FDM lantern with a ring slot in the medallion.

Run with FreeCAD 1.1:  freecadcmd lantern.py
Writes stl/*.stl (print-ready) and cad/lantern.FCStd.
Frame: lantern axis = Z, medallion and ring slot face -Y.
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

# ring face dims read from the ring model, so the slot always matches
_src = open(os.path.join(HERE, "..", "ring", "ring_v3.py"), encoding="utf-8").read()
ring = {}
exec(_src[:_src.index("def cyl(")], ring)
RING_FACE_H = ring["BEZ_H"]           # slot depth
RING_PAINT = ring["PAINT"]            # paint build-up on the ring, per side
DOME_H = 0.0                          # v3's insert is flat

# dimensions in mm
GS        = 1.2     # glass scale
H_G       = 140.0 * GS
WALL_G    = 2.4     # glass wall
# body silhouette (z, outer r), traced from the reference render
G_PROFILE = [(z * GS, r_ * GS) for z, r_ in [(0, 47.5), (7, 49.3), (14, 49.2), (24, 47.2), (32, 45.4), (42, 47.0), (55, 50.5), (67, 52.9), (78, 52.0), (88, 49.3), (98, 45.6), (109, 42.1), (118, 44.0), (128, 45.6), (134, 43.5), (138, 40), (140, 40)]]   # (z, outer r) x GS
Z_MED     = 65.0 * GS    # medallion height, on the main bulge
RIB_P     = 7.0     # rib pitch
RIB_A     = 1.0     # rib height
RIB_ZONES = [(10 * GS, 10 * GS + 4 * RIB_P), (10 * GS + 15 * RIB_P, 10 * GS + 20 * RIB_P)]   # foot and top ribs; middle stays smooth
SEAT      = 2.5     # glass depth into the base and cap grooves
SEAT_CLR  = 0.2

# battery pack, lying flat in the base
BATT_L, BATT_W, BATT_T = 96.3, 64.4, 26.4
BATT_GAP  = 14.0    # clearance above the pack
SPK_GAP   = 3.0
COVER_T   = 3.0
TOP_PLATE = 7.0
SPK_H     = 16.0
BASE_GROW = 13.5    # base widened for the pack corners
# base outer profile (r, z), bottom to top; 45 degree bevels so it prints upside down
BASE_EXTRA = SPK_GAP + COVER_T + SPK_H + BATT_T + BATT_GAP + TOP_PLATE - 40.0
BASE_PROFILE = [(r + BASE_GROW, z + (BASE_EXTRA if z >= 20.5 else 0)) for r, z in
                [(58, 0), (58, 4), (56, 6), (56, 16), (57.5, 16), (57.5, 20.5), (54, 24), (54, 32),
                 (53, 33), (53, 36), (51, 38), (51, 40)]]
H_BASE    = 40.0 + BASE_EXTRA
BASE_CAV  = 62.0
VENTS     = 6
VENT_W    = 14.0
SPK_L, SPK_W = 31.0, 28.0
SPK_X, SPK_Y = 0.0, 0.0
TRAY_WALL, TRAY_RIM, TRAY_LEDGE = 1.6, 8.0, 5.0
COVER_R   = BASE_CAV + 4.0
BOSS_R, BOSS_A = 52.0, 25.0   # cover screw bosses

INSERT_D  = 1.7     # M2 pilot hole
M2_HEAD_D, M2_HEAD_H = 3.8, 2.0
M2_CLR    = 2.4

SW_W, SW_H   = 8.0, 3.6   # switch knob slot
SW_BODY_L, SW_BODY_H = 8.8, 3.9

# cap profile (r, z) from the underside
CAP_PROFILE = [(r_ * GS, z) for r_, z in [(45, 0), (45, 5), (43, 5), (43, 16)]] + [(45 * GS, 16 + 2 * GS)] +     [(r_ * GS, z) for r_, z in [(45, 22), (41, 22), (41, 24.5), (34, 24.5), (34, 27), (26, 27), (26, 29.5)]]
H_CAP     = 29.5
CAP_BOSS  = 20.0

# pillar, knob, handle
PILLAR_D  = 25.0
HELIX_TURNS = 3
GROOVE_W  = 5.6
GROOVE_D  = 1.0
PILLAR_END = 12.0
WIRE_HOLE = 10.0
LEDRING_OD = 32.5
LEDRING_HOLDER = 12.0
KNOB_R    = 12.0
KNOB_H    = 26.0
HANDLE_R  = 45.0
HANDLE_S  = 6.0

# medallion: collar plate, translucent stack, boss with the ring slot
MED_R     = 32.0
PLATE_T   = 8.0
STEPS     = [(27.0, 1.2), (24.0, 1.2), (21.0, 1.2)]   # (radius, height)
BOSS_RM   = 1.89    # boss radius / slot radius
POST_ID   = 15.6
POST_D    = 19.6
POCKET_CLR = 0.3    # slot clearance per side
# button, measured off the real switch
BTN_LEN   = 18.0      # body base to cap tip
BTN_CAP_D, BTN_CAP_H = 10.31, 5.3
BTN_L, BTN_W, BTN_H  = 22.5, 14.01, 9.5
BTN_THR_D = 11.57
BTN_THR_H = BTN_LEN - BTN_CAP_H - BTN_H
BTN_NUT_D, BTN_NUT_T = 15.0, 2.5
BTN_TRAVEL = 1.5      # cap stroke
BTN_CLR   = 0.3
WEB_T     = 1.0
FLOOR     = 2.4

# hoops
HOOP_W    = 5.0
HOOP_DZ   = 13.0
HOOP_CLR  = 0.3
SOCKET_DEG = 5.0

# side drums
DRUM_R    = 28.0
DRUM_L    = 14.0

# ---- derived ----
zg0 = H_BASE - SEAT                   # glass bottom
zg1 = zg0 + H_G                       # glass top
zc0 = zg1 - SEAT                      # cap underside
zc1 = zc0 + H_CAP                     # cap top / knob base
z_med = zg0 + Z_MED                   # medallion centre height


def cyl(r, h, base, axis=V(0, 0, 1)):
    return Part.makeCylinder(r, h, base, axis)


def revolve(pts):
    """Solid of revolution about Z from an (r, z) outline closed to the axis."""
    p = [V(0, 0, pts[0][1])] + [V(r, 0, z) for r, z in pts] + [V(0, 0, pts[-1][1])]
    return Part.Face(Part.makePolygon(p + [p[0]])).revolve(V(0, 0, 0), V(0, 0, 1), 360)


def hexagon(af, h, base):
    r = af / math.sqrt(3)
    p = [base + V(r * math.cos(math.radians(60 * i)), r * math.sin(math.radians(60 * i)), 0) for i in range(6)]
    return Part.Face(Part.makePolygon(p + [p[0]])).extrude(V(0, 0, h))


def sector(r_in, r_out, z1, h, th1, th2):
    """Annular sector between angles th1..th2 (deg, from +X, CCW)."""
    s = cyl(r_out, h, V(0, 0, z1)).cut(cyl(r_in, h, V(0, 0, z1)))
    wedge = Part.makeCylinder(r_out + 1, h, V(0, 0, z1), V(0, 0, 1), th2 - th1)
    wedge.rotate(V(0, 0, 0), V(0, 0, 1), th1)
    return s.common(wedge)


def rev_poly(pts_rz, th1, th2):
    """(r, z) polygon revolved about Z from angle th1 to th2 (deg)."""
    pts_ = [V(r_, 0, z_) for r_, z_ in pts_rz]
    sh_ = Part.Face(Part.makePolygon(pts_ + [pts_[0]])).revolve(V(0, 0, 0), V(0, 0, 1), th2 - th1)
    sh_.rotate(V(0, 0, 0), V(0, 0, 1), th1)
    return sh_


# ---- glass: spline profile + ribs ----
def _samples(profile):
    c = Part.BSplineCurve()
    c.interpolate([V(r, 0, z) for z, r in profile])
    return [c.value(c.FirstParameter + (c.LastParameter - c.FirstParameter) * i / 2000) for i in range(2001)]


_samp = _samples(G_PROFILE)


def rb(z):
    """Glass base outer radius at local height z (0..H_G), no ribs."""
    for a, b in zip(_samp, _samp[1:]):
        if a.z <= z <= b.z:
            return a.x + (b.x - a.x) * (z - a.z) / ((b.z - a.z) or 1)
    return _samp[-1].x if z > 0 else _samp[0].x


def rib(z):
    for z0, z1 in RIB_ZONES:
        if z0 <= z <= z1:
            return RIB_A * (0.5 - 0.5 * math.cos(2 * math.pi * (z - z0) / RIB_P))
    return 0.0


def spline(pts):
    c = Part.BSplineCurve()
    c.interpolate(pts)
    return c.toShape()


zs = [i * 0.5 for i in range(int(H_G / 0.5) + 1)]
outer = spline([V(rb(z) + rib(z), 0, z) for z in zs])
inner = spline([V(rb(z) - WALL_G, 0, z) for z in reversed(zs[::4])])
o0, o1 = outer.Vertexes[0].Point, outer.Vertexes[-1].Point
i1, i0 = inner.Vertexes[0].Point, inner.Vertexes[-1].Point
glass = Part.Face(Part.Wire([outer, Part.makeLine(o1, i1), inner, Part.makeLine(i0, o0)])) \
    .revolve(V(0, 0, 0), V(0, 0, 1), 360)
glass.translate(V(0, 0, zg0))
_ww, _wh = BTN_L + 2 * BTN_CLR, BTN_W + 2 * BTN_CLR                  # switch body window, peaked roof
_win = Part.Face(Part.makePolygon([V(-_ww / 2, 0, z_med - _wh / 2), V(_ww / 2, 0, z_med - _wh / 2), V(_ww / 2, 0, z_med + _wh / 2),
                                   V(0, 0, z_med + _wh / 2 + _ww / 2), V(-_ww / 2, 0, z_med + _wh / 2), V(-_ww / 2, 0, z_med - _wh / 2)]))
glass = glass.cut(_win.extrude(V(0, 20, 0)).translate(V(0, -(rb(Z_MED) + 3), 0)))

# outer envelope with clearance; medallion and standoffs are cut to hug it
env_c = spline([V(rb(z) + rib(z) + 0.15, 0, z) for z in zs])
e0, e1 = env_c.Vertexes[0].Point, env_c.Vertexes[-1].Point
envelope = Part.Face(Part.Wire([Part.makeLine(V(0, 0, 0), e0), env_c, Part.makeLine(e1, V(0, 0, H_G)),
                                Part.makeLine(V(0, 0, H_G), V(0, 0, 0))])).revolve(V(0, 0, 0), V(0, 0, 1), 360)
envelope.translate(V(0, 0, zg0))
# widest glass under the collar plate; the medallion has to clear this
R_GM = max(rb(Z_MED + MED_R * i / 20.0) + rib(Z_MED + MED_R * i / 20.0) for i in range(-20, 21))

# ---- base (electronics bay) ----
base = revolve(BASE_PROFILE)
zp = H_BASE - TOP_PLATE               # top plate underside
zcv = SPK_GAP + COVER_T               # cover top face
base = base.cut(cyl(BASE_CAV, zp, V(0, 0, 0))).cut(cyl(COVER_R + 0.2, zcv, V(0, 0, 0)))
for i in range(VENTS):                # sound vents through the foot ring
    v = Part.makeBox(VENT_W, 20 + BASE_GROW + 5, SPK_GAP, V(-VENT_W / 2, 45, -0.01))
    v.rotate(V(0, 0, 0), V(0, 0, 1), 30 + i * 360 / VENTS)
    base = base.cut(v)
boss_xy = [V(BOSS_R * math.cos(math.radians(a_)), BOSS_R * math.sin(math.radians(a_)), 0) for a_ in (BOSS_A, 180 - BOSS_A, 180 + BOSS_A, -BOSS_A)]
base = base.fuse([cyl(4.5, zp - zcv, p + V(0, 0, zcv)) for p in boss_xy])
base = base.cut([cyl(INSERT_D / 2, 6.5, p + V(0, 0, zcv)) for p in boss_xy])
_zs = [SEAT * i / 10 for i in range(11)]                        # groove sized for the flared seat
g_in, g_out = min(rb(z) for z in _zs) - WALL_G - SEAT_CLR, max(rb(z) for z in _zs) + SEAT_CLR
def peaked_groove(r_in, r_out, z_roof, z_top, up):              # 45 degree roof, prints without a bridge
    h_ = (r_out - r_in) / 2
    pts_ = [V(r_in, 0, z_top), V(r_in, 0, z_roof), V((r_in + r_out) / 2, 0, z_roof + up * h_), V(r_out, 0, z_roof), V(r_out, 0, z_top), V(r_in, 0, z_top)]
    return Part.Face(Part.makePolygon(pts_)).revolve(V(0, 0, 0), V(0, 0, 1), 360)
base = base.cut(peaked_groove(g_in, g_out, H_BASE - SEAT, H_BASE + 1, -1))
sock_r = PILLAR_D / 2 + 0.2
base = base.cut(cyl(WIRE_HOLE / 2, TOP_PLATE + 1, V(0, -22, zp - 0.5)))               # wire hole
# slide switch pocket in the back-right wall
SW_ANG, y_o = -55, 55 + BASE_GROW
def vbox(w, h, y0, length, zc):                                      # box along +y with a V floor
    pts_ = [V(-w / 2, y0, zc + h / 2), V(w / 2, y0, zc + h / 2), V(w / 2, y0, zc - h / 2), V(0, y0, zc - h / 2 - w / 2), V(-w / 2, y0, zc - h / 2), V(-w / 2, y0, zc + h / 2)]
    return Part.Face(Part.makePolygon(pts_)).extrude(V(0, length, 0))
sw = vbox(SW_W, SW_H, y_o - 10, 20 + BASE_GROW, 11).fuse(vbox(SW_BODY_L + 0.6, SW_BODY_H + 0.6, y_o - 10, 10, 11))
sw.rotate(V(0, 0, 0), V(0, 0, 1), SW_ANG)
base = base.cut(sw).removeSplitter()

cover = cyl(COVER_R, COVER_T, V(0, 0, 0))
sc = V(SPK_X, SPK_Y, 0)
spk_in = Part.makeBox(SPK_L + 0.4, SPK_W + 0.4, 10, sc + V(-(SPK_L + 0.4) / 2, -(SPK_W + 0.4) / 2, 0))
spk_out = Part.makeBox(SPK_L + 2.8, SPK_W + 2.8, COVER_T + 3, sc + V(-(SPK_L + 2.8) / 2, -(SPK_W + 2.8) / 2, 0))
cover = cover.fuse(spk_out.cut(spk_in))  # speaker frame
grille = []
for i in range(-5, 6):                 # hex grille
    for j in range(-5, 6):
        x, y = 4.0 * (j + 0.5 * (i % 2)), 3.46 * i
        if abs(x) <= SPK_L / 2 - 4 and abs(y) <= SPK_W / 2 - 4:
            grille.append(cyl(1.2, COVER_T + 1, sc + V(x, y, -0.5)))
cover = cover.cut(grille)
# battery cradle over the speaker, open at the back for the ports, two zip-tie slots
ti = V(BATT_W + 0.8, BATT_L + 0.8, 0)
to = ti + V(2 * TRAY_WALL, 2 * TRAY_WALL, 0)
z_seat_c = COVER_T + SPK_H
tray = Part.makeBox(to.x, to.y, z_seat_c + TRAY_RIM, V(-to.x / 2, -to.y / 2, 0))
tray = tray.cut(Part.makeBox(ti.x, ti.y, TRAY_RIM + 1, V(-ti.x / 2, -ti.y / 2, z_seat_c)))
tray = tray.cut(Part.makeBox(ti.x - 2 * TRAY_LEDGE, ti.y - 2 * TRAY_LEDGE, z_seat_c, V(-(ti.x - 2 * TRAY_LEDGE) / 2, -(ti.y - 2 * TRAY_LEDGE) / 2, COVER_T)))
tray = tray.cut(Part.makeBox(ti.x, TRAY_WALL + 2, TRAY_RIM + 1, V(-ti.x / 2, to.y / 2 - TRAY_WALL - 1, z_seat_c)))
# wire slot through the port-end wall, peaked roof
WS_W, WS_H = 12.0, 6.0
_y0 = to.y / 2 - TRAY_WALL - TRAY_LEDGE - 1
_wp = [V(-WS_W / 2, _y0, COVER_T), V(WS_W / 2, _y0, COVER_T), V(WS_W / 2, _y0, COVER_T + WS_H), V(0, _y0, COVER_T + WS_H + WS_W / 2), V(-WS_W / 2, _y0, COVER_T + WS_H), V(-WS_W / 2, _y0, COVER_T)]
tray = tray.cut(Part.Face(Part.makePolygon(_wp)).extrude(V(0, TRAY_WALL + TRAY_LEDGE + 3, 0)))
cover = cover.fuse(tray)
for y in (-BATT_L / 4, BATT_L / 4):
    for sx in (-1, 1):
        x = sx * (to.x / 2 + 1.8)
        cover = cover.cut(Part.makeBox(2.6, 4.5, COVER_T + 2, V(x - 1.3, y - 2.25, -1)))
for p in boss_xy:
    cover = cover.cut(cyl(M2_CLR / 2, COVER_T + 1, p + V(0, 0, -0.5))).cut(cyl(M2_HEAD_D / 2 + 0.3, 1.9, p + V(0, 0, -0.01))).cut(Part.makeCone(M2_HEAD_D / 2 + 0.3, M2_CLR / 2, M2_HEAD_D / 2 + 0.3 - M2_CLR / 2, p + V(0, 0, 1.89)))   # screw counterbore
cover = cover.removeSplitter()
cover.translate(V(0, 0, SPK_GAP))

# ---- cap ----
cap = revolve(CAP_PROFILE)
_zt = [H_G - SEAT * i / 10 for i in range(11)]
t_in, t_out = min(rb(z) for z in _zt) - WALL_G - SEAT_CLR, max(rb(z) for z in _zt) + SEAT_CLR
cap_cav = t_in - 2.4
cav = [V(CAP_BOSS, 0, 0), V(cap_cav, 0, 0), V(CAP_BOSS, 0, cap_cav - CAP_BOSS)]
cap = cap.cut(Part.Face(Part.makePolygon(cav + [cav[0]])).revolve(V(0, 0, 0), V(0, 0, 1), 360))  # cone hollow
cap = cap.cut(peaked_groove(t_in, t_out, SEAT + 0.1, -0.5, 1))
SOCK_CONE = sock_r              # cone socket, prints without a bridge
cap = cap.cut(Part.Face(Part.makePolygon([V(0, 0, -0.01), V(sock_r + 0.01, 0, -0.01), V(0, 0, SOCK_CONE), V(0, 0, -0.01)])).revolve(V(0, 0, 0), V(0, 0, 1), 360))
cap = cap.removeSplitter()
cap.translate(V(0, 0, zc0))

# ---- pillar with the LED strip groove ----
pz0 = H_BASE                          # stands on the base plate, glued
p_len = (zc0 + SOCK_CONE) - pz0 - 1.5
pr = PILLAR_D / 2
pillar = cyl(pr, p_len, V(0, 0, pz0))
_zt = pz0 + p_len                                                  # chamfered top
pillar = pillar.cut(Part.Face(Part.makePolygon([V(pr + 1, 0, _zt - (pr - 1.0) - 1), V(pr + 1, 0, _zt + 1), V(0, 0, _zt + 1), V(pr + 1, 0, _zt - (pr - 1.0) - 1)])).revolve(V(0, 0, 0), V(0, 0, 1), 360))
h_len = p_len - 2 * PILLAR_END
helix = Part.makeHelix(h_len / HELIX_TURNS, h_len, pr - GROOVE_D + GROOVE_D / 2)
prof = Part.makePolygon([V(pr - GROOVE_D, 0, -GROOVE_W / 2), V(pr + 1, 0, -GROOVE_W / 2),            # 45 degree groove roof
                         V(pr + 1, 0, GROOVE_W / 2 - 1), V(pr - GROOVE_D, 0, GROOVE_W / 2 + GROOVE_D), V(pr - GROOVE_D, 0, -GROOVE_W / 2)])
groove = Part.Wire(helix).makePipeShell([prof], True, True)
groove.rotate(V(0, 0, 0), V(0, 0, 1), -90)                         # strip starts at the front
groove.translate(V(0, 0, pz0 + PILLAR_END))
pillar = pillar.cut(groove).removeSplitter()
strip_len = HELIX_TURNS * math.hypot(2 * math.pi * (pr - GROOVE_D), h_len / HELIX_TURNS)

# ---- knob, two halves ----
dome = Part.makeSphere(KNOB_R, V(0, 0, 0))
m = App.Matrix()
m.scale(1, 1, (KNOB_H - 9) / KNOB_R)
dome = dome.transformGeometry(m).common(cyl(KNOB_R + 1, KNOB_H, V(0, 0, 0)))
dome.translate(V(0, 0, 9))
knob = cyl(KNOB_R, 9, V(0, 0, 0)).fuse(dome)
z_hh = 17.0
R_h = 4.3
q_ = 1 / math.sqrt(2)
hole_h = cyl(R_h, 40, V(-20, 0, z_hh), V(1, 0, 0))                    # handle hole, pointed roof
def peak(R, sg, base_pt, ext, along):                            # 45 degree roof toward sg*y
    k_ = R * q_
    h_ = k_
    pts_ = [(k_, -k_), (k_ + h_, 0), (k_, k_), (k_, -k_)]
    if along == "x":
        return Part.Face(Part.makePolygon([base_pt + V(0, sg * y_, z_) for y_, z_ in pts_])).extrude(V(ext, 0, 0))
    return Part.Face(Part.makePolygon([base_pt + V(z_, sg * y_, 0) for y_, z_ in pts_])).extrude(V(0, 0, ext))
for sg in (1, -1):
    hole_h = hole_h.fuse(peak(R_h, sg, V(-20, 0, z_hh), 40, "x"))
knob = knob.cut(hole_h)
knob = knob.removeSplitter()
knob.translate(V(0, 0, zc1))
knob_a = knob.common(Part.makeBox(40, 40, 60, V(-20, 0, zc1 - 1)))
knob_b = knob.common(Part.makeBox(40, 40, 60, V(-20, -40, zc1 - 1)))

# ---- handle ----
hs = HANDLE_S
handle = Part.Face(Part.makePolygon([V(HANDLE_R - hs / 2, 0, -hs / 2), V(HANDLE_R + hs / 2, 0, -hs / 2),
                                     V(HANDLE_R + hs / 2, 0, hs / 2), V(HANDLE_R - hs / 2, 0, hs / 2),
                                     V(HANDLE_R - hs / 2, 0, -hs / 2)])).revolve(V(0, 0, 0), V(0, 0, 1), 360)
handle = handle.makeFillet(1.5, handle.Edges)
handle.rotate(V(0, 0, 0), V(1, 0, 0), 90)                           # vertical ring in the XZ plane
handle.translate(V(0, 0, zc1 + z_hh + HANDLE_R))

# ---- medallion: collar plate, translucent stack, boss with the ring slot ----
# built face-up, then rotated onto the glass; the post carries the push load into the plate
# wrap the plate back past the glass curve so the envelope cut makes a saddle
WRAP = 1 + max(R_GM - math.sqrt(rb(Z_MED + MED_R * math.sin(math.radians(a))) ** 2 - (MED_R * math.cos(math.radians(a))) ** 2)
               for a in range(0, 360, 5))
plate = cyl(MED_R, PLATE_T + WRAP, V(0, 0, -(PLATE_T + WRAP)))
spokes = []
for a in (90, 210, 330):
    sp = Part.makeBox(4, 40, 50, V(-2, 0, -45))
    sp.rotate(V(0, 0, 0), V(0, 0, 1), a - 90)
    spokes.append(sp)
window = cyl(STEPS[0][0] - 1, 40, V(0, 0, -40)).cut(cyl(POST_D / 2 + 2.5, 50, V(0, 0, -45))).cut(spokes)
plate = plate.cut(window)                                           # LED ring light reaches the stack

stack, z = None, 0.0
for r, t in STEPS:
    st = cyl(r, t, V(0, 0, z))
    stack = st if stack is None else stack.fuse(st)
    z += t
STACK_H = z
z_seat0 = STACK_H + FLOOR + DOME_H                                   # slot floor
z_b = z_seat0 - DOME_H + BTN_TRAVEL - BTN_CAP_H - BTN_THR_H          # switch body top
zw = z_b + WEB_T                                                     # web top
assert zw + BTN_NUT_T <= STACK_H and z_b + BTN_THR_H <= STACK_H, "button neck / nut hits the boss floor"
assert z_b + WEB_T <= 1e-6, (                                        # the switch must reach the slot floor
    "the switch cannot reach the slot floor: it is %.2f mm short. Thin STEPS / FLOOR / WEB_T (they total %.2f mm and the switch only "
    "gives %.2f mm above its body), or widen POST_ID/POST_D so the body can sit inside the post."
    % (z_b + WEB_T, STACK_H + FLOOR + WEB_T, BTN_THR_H + BTN_CAP_H - BTN_TRAVEL))
plate = plate.cut(Part.makeBox(BTN_L + 2 * BTN_CLR, BTN_W + 2 * BTN_CLR, 40, V(-(BTN_L / 2 + BTN_CLR), -(BTN_W / 2 + BTN_CLR), z_b - 40)))   # body pocket
plate = plate.cut(cyl(BTN_THR_D / 2 + BTN_CLR, 10, V(0, 0, z_b - 1)))       # neck hole
plate = plate.cut(cyl(POST_D / 2 + 0.15, 20, V(0, 0, zw)))                  # post socket
stack = stack.cut(cyl(POST_D / 2 + 0.2, 50, V(0, 0, -1))).removeSplitter()

BOSS_T = RING_FACE_H + DOME_H + FLOOR
z_face = STACK_H + BOSS_T
r_slot = ring["RF_B"] + POCKET_CLR
boss = cyl(BOSS_RM * r_slot, BOSS_T, V(0, 0, STACK_H))             # boss disc
boss = boss.fuse(cyl(POST_D / 2, STACK_H - zw, V(0, 0, zw)))                                 # post
z_seat = z_face - RING_FACE_H                                      # ring face top lands here
def ring_face(off):                                                 # ring face footprint, grown by off
    r_, hx, hy, yb = ring["R_SIL"], ring["BEZ_X"] / 2, ring["BEZ_Y"] / 2, ring["win_r"] + ring["HALO"]
    mid = cyl(r_, 1, V(0, 0, 0)).common(Part.makeBox(2 * r_, 2 * yb, 1, V(-r_, -yb, 0)))
    s_ = mid.fuse([Part.makeBox(2 * hx, hy - yb, 1, V(-hx, yb, 0)), Part.makeBox(2 * hx, hy - yb, 1, V(-hx, -hy, 0))]).removeSplitter()
    return min(s_.Faces, key=lambda f: f.CenterOfMass.z).makeOffset2D(off, join=0)
SLOT_OFF = POCKET_CLR + RING_PAINT + 0.4                            # clearance + ring paint + 0.4 fit allowance per side
boss = boss.cut(ring_face(SLOT_OFF).extrude(V(0, 0, RING_FACE_H + 1)).translate(V(0, 0, z_seat)))  # ring slot
assert abs(z_seat - z_seat0) < 1e-6
boss = boss.cut(cyl(BTN_CAP_D / 2 + BTN_CLR, z_seat - STACK_H + 1, V(0, 0, STACK_H - 0.5)))   # cap bore
boss = boss.cut(cyl(POST_ID / 2, STACK_H - zw + 0.5, V(0, 0, zw - 0.5))).removeSplitter()    # nut well

MED_T = PLATE_T + z_face
y_plate = -(R_GM + PLATE_T)
btn = Part.makeBox(BTN_L, BTN_W, BTN_H, V(-BTN_L / 2, -BTN_W / 2, z_b - BTN_H)).fuse(cyl(BTN_THR_D / 2, BTN_THR_H, V(0, 0, z_b)))     .fuse(cyl(BTN_CAP_D / 2, BTN_CAP_H, V(0, 0, z_b + BTN_THR_H)))
nut = cyl(BTN_NUT_D / 2, BTN_NUT_T, V(0, 0, zw)).cut(cyl(BTN_THR_D / 2, 10, V(0, 0, zw - 1)))
for sh in (plate, stack, boss, btn, nut):
    sh.rotate(V(0, 0, 0), V(1, 0, 0), 90)                           # +z -> -y
    sh.translate(V(0, y_plate, z_med))

# ---- hoops ----
R_H = R_GM + PLATE_T + 1.0
x_edge = math.sqrt(MED_R ** 2 - HOOP_DZ ** 2)
phi_e = math.degrees(math.asin(x_edge / R_H))
phi_0 = phi_e - SOCKET_DEG
hoops, sockets, hw = [], [], HOOP_W / 2
for sgn in (1, -1):
    hz = z_med + sgn * HOOP_DZ
    h = sector(R_H - hw, R_H + hw, hz - hw, HOOP_W, 270 + phi_0, 270 - phi_0 + 360)
    hoops.append(h.makeFillet(1.0, [e for e in h.Edges if isinstance(e.Curve, Part.Circle) and e.Vertexes[0].Point.z > hz]))   # top edges only
    c = hw + HOOP_CLR
    ramp = 1.0 * 30                                                  # slot wall leans back 45 degrees
    if sgn > 0:
        sp_ = [(R_H + c, hz - c), (R_H + c, hz + 30), (R_H - c - ramp, hz + 30), (R_H - c, hz - c)]
    else:
        sp_ = [(R_H + c, hz + c), (R_H + c, hz - 30), (R_H - c - ramp, hz - 30), (R_H - c, hz + c)]
    for a1, a2 in ((270 + phi_0 - 0.5, 270 + phi_e + 2), (270 - phi_e - 2, 270 - phi_0 + 0.5)):
        sockets.append(rev_poly(sp_, a1, a2))
plate = plate.cut(sockets).cut(envelope).removeSplitter()
if len(plate.Solids) > 1:                                           # weld touching solids left by the envelope cut
    plate = plate.Solids[0].fuse(plate.Solids[1:]).removeSplitter()
plate_gaps = []
for a in range(0, 360, 10):                                         # check the rim sits 0.5 mm off the glass
    x, dz = (MED_R - 1) * math.cos(math.radians(a)), (MED_R - 1) * math.sin(math.radians(a))
    r = rb(Z_MED + dz) + rib(Z_MED + dz) + 0.5
    if not plate.isInside(V(x, -math.sqrt(r * r - x * x), z_med + dz), 0.01, True):
        plate_gaps.append(a)
print("plate rim not touching the glass (hoop slot notches) at deg:", plate_gaps)
for _nm, _o in (("collar plate", plate), ("stack", stack), ("boss", boss)):
    assert _o.common(glass).Volume < 0.01, _nm + " runs into the glass (%.1f mm3)" % _o.common(glass).Volume

# hoop standoffs: clip on the hoop at the back, face glued to the glass
standoffs = []
for sgn in (1, -1):
    hz = z_med + sgn * HOOP_DZ
    r0 = rb(Z_MED + sgn * HOOP_DZ) - 3
    so = Part.makeBox(6, (R_H + hw + 1.5) - r0, HOOP_W + 3, V(-3, r0, hz - hw - 1.5))
    so = so.cut(Part.makeBox(8, 30, HOOP_W + 2 * HOOP_CLR, V(-4, R_H - hw - HOOP_CLR, hz - hw - HOOP_CLR)))
    standoffs.append(so.cut(envelope).removeSplitter())

# ---- side drums ----
xs = R_GM + DRUM_L
dprof = [(30, 0), (30, DRUM_R), (xs, DRUM_R), (xs + 3, DRUM_R - 3), (xs + 7, DRUM_R - 3), (xs + 10, DRUM_R - 6), (xs + 14, DRUM_R - 6), (xs + 14, 0)]
dpts = [V(x, 0, r) for x, r in dprof]                                # (x, r), revolved about X
drum = Part.Face(Part.makePolygon(dpts + [dpts[0]])).revolve(V(0, 0, 0), V(1, 0, 0), 360)
drum.translate(V(0, 0, z_med))
tun = None
for sgn in (1, -1):                                                  # hoop tunnels
    c = hw + HOOP_CLR
    hz_ = z_med + sgn * HOOP_DZ                                      # pentagon section, peaked toward the glass
    ring_c = rev_poly([(R_H + c, hz_ - c), (R_H + c, hz_ + c), (R_H - c, hz_ + c), (R_H - 2 * c, hz_), (R_H - c, hz_ - c)], 0, 360)
    tun = ring_c if tun is None else tun.fuse(ring_c)
# concentric V grooves on the outer face
D_RIBS, D_RG = 5, 1.8
D_P = (DRUM_R - 6) / D_RIBS
grooves = []
for i in range(D_RIBS):
    rho = D_P * (i + 0.5)
    lo_ = rho - D_RG - 1
    gp_ = ([V(xs + 14 + 1, 0, z_med + lo_)] if lo_ > 0 else [V(xs + 14 + 1, 0, z_med), V(xs + 14 - D_RG + rho, 0, z_med)]) + [V(xs + 14 - D_RG, 0, z_med + rho), V(xs + 14 + 1, 0, z_med + rho + D_RG + 1)]
    grooves.append(Part.Face(Part.makePolygon(gp_ + [gp_[0]])).revolve(V(0, 0, z_med), V(1, 0, 0), 360))
drum = drum.cut(grooves).cut(envelope).cut(tun).removeSplitter()
drums = [drum, drum.mirror(V(0, 0, 0), V(1, 0, 0))]
for d_ in drums:
    for o_ in hoops + [plate, boss, stack]:
        assert o_.common(d_).Volume < 0.01, "side drum overlaps a medallion/hoop part"


# ---- LED ring holder inside the glass behind the medallion ----
in_c = spline([V(rb(z) - WALL_G - 0.15, 0, z) for z in zs[::4]])
n0, n1 = in_c.Vertexes[0].Point, in_c.Vertexes[-1].Point
inner_env = Part.Face(Part.Wire([Part.makeLine(V(0, 0, 0), n0), in_c, Part.makeLine(n1, V(0, 0, H_G)),
                                 Part.makeLine(V(0, 0, H_G), V(0, 0, 0))])).revolve(V(0, 0, 0), V(0, 0, 1), 360)
inner_env.translate(V(0, 0, zg0))
y_in = -(rb(Z_MED) - WALL_G)                                        # glass inner wall at the medallion
yax = V(0, 1, 0)
holder = cyl(LEDRING_OD / 2 + 1.6, LEDRING_HOLDER + 4, V(0, y_in - 4, z_med), yax)
holder = holder.cut(cyl(LEDRING_OD / 2 + 0.2, LEDRING_HOLDER + 3, V(0, y_in - 4, z_med), yax))   # PCB bore
holder = holder.cut(cyl(13.0, 10, V(0, y_in, z_med), yax))                                        # back lip ID 26
holder = holder.common(inner_env).removeSplitter()
for o_n, o_ in (("glass", glass), ("plate", plate), ("stack", stack), ("boss", boss), ("LED holder", holder)):
    for b_n, b_ in (("button", btn), ("nut", nut)):
        assert o_.common(b_).Volume < 0.01, "%s overlaps %s" % (b_n, o_n)

parts = {  # name: (shape, print rotation axis, deg). Suffix = filament
    "base_WHITE":             (base, V(1, 0, 0), 180),          # top plate on the bed
    "base_cover_WHITE":       (cover, V(1, 0, 0), 0),
    "glass_TRANSLUCENT":      (glass, V(1, 0, 0), 0),
    "pillar_WHITE":           (pillar, V(1, 0, 0), 0),          # upright
    "led_ring_holder_WHITE":  (holder, V(1, 0, 0), -90),        # back lip down
    "cap_WHITE":              (cap, V(1, 0, 0), 0),
    "knob_half_A_WHITE":      (knob_a, V(1, 0, 0), 90),        # cut face down
    "knob_half_B_WHITE":      (knob_b, V(1, 0, 0), -90),
    "handle_WHITE":           (handle, V(1, 0, 0), 90),         # flat
    "medallion_plate_WHITE":  (plate, V(1, 0, 0), 90),          # face down
    "medallion_stack_TRANSLUCENT": (stack, V(1, 0, 0), -90),    # largest step down
    "medallion_boss_WHITE":   (boss, V(1, 0, 0), 90),           # face down, post up
    "hoop_upper_WHITE":       (hoops[0], V(1, 0, 0), 0),
    "hoop_lower_WHITE":       (hoops[1], V(1, 0, 0), 0),
    "hoop_standoff_upper_WHITE": (standoffs[0], V(0, 1, 0), 90),
    "hoop_standoff_lower_WHITE": (standoffs[1], V(0, 1, 0), 90),
    "side_drum_WHITE_x2":     (drums[0], V(0, 1, 0), 90),       # outer face down; mirror in the slicer
}

for n, (sh, _, _) in parts.items():
    assert sh.isValid() and len(sh.Solids) == 1, (n, sh.isValid(), len(sh.Solids), [x.Volume for x in sh.Solids])

doc = App.newDocument("GLLantern")
for n, (sh, _, _) in parts.items():
    doc.addObject("Part::Feature", n).Shape = sh
doc.addObject("Part::Feature", "side_drum_WHITE_x2_mirror").Shape = drums[1]   # assembly only
doc.saveAs(os.path.join(CAD, "lantern.FCStd"))

for n, (sh, ax, deg) in parts.items():
    s = sh.copy()
    s.rotate(V(0, 0, 0), ax, deg)
    bb = s.BoundBox
    s.translate(V(-bb.Center.x, -bb.Center.y, -bb.ZMin))
    mesh = Mesh.Mesh(s.tessellate(0.02))
    mb = mesh.BoundBox
    mesh.translate(-mb.Center.x, -mb.Center.y, -mb.ZMin)             # centre it on the bed
    mesh.write(os.path.join(STL, n + ".stl"))
    b = s.BoundBox
    print("%-28s %6.1f x %6.1f x %6.1f  %s" % (n, b.XLength, b.YLength, b.ZLength,
                                              "OK" if max(b.XLength, b.YLength, b.ZLength) <= 180 else "TOO BIG FOR A1 MINI"))
print("LED strip length on helix: %.0f mm (~%d LEDs at 144/m)" % (strip_len, strip_len * 0.144))
print("button: body top z=%.2f, cap rests %.2f above dome pocket floor" % (z_b, BTN_TRAVEL))
print("medallion face stands %.1f mm off its mounting plane (%.1f mm off the glass at the waist), slot depth %.2f, floor %.2f"
      % (MED_T, MED_T + R_GM - rb(Z_MED), RING_FACE_H, FLOOR))
print("base glass groove r %.3f..%.3f, cap glass groove r %.3f..%.3f" % (g_in, g_out, t_in, t_out))
_lean = max(math.degrees(math.atan2((rb(z + 0.5) + rib(z + 0.5)) - (rb(z) + rib(z)), 0.5)) for z in zs[:-1])
print("glass: r %.1f..%.1f, medallion bulge r%.1f, top r%.1f, worst outward wall lean %.0f deg (keep under 45 for no supports)"
      % (min(rb(z) for z in zs), max(rb(z) for z in zs), rb(Z_MED), rb(H_G), _lean))
