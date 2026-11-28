"""Draw the LED strip wiring diagram -> wiring.png.

Run:  python wiring_diagram.py
"""
from PIL import Image, ImageDraw, ImageFont

W, H = 1800, 1240
RED, BLK, GRN = (205, 45, 45), (30, 30, 30), (20, 125, 80)
GREY, LGREY, TAN = (105, 105, 105), (228, 228, 228), (196, 140, 72)
BOARD, LED_Y = (52, 92, 120), (250, 214, 92)
PW, SW = 8, 6                      # power / signal wire width

F = "C:/Windows/Fonts/arial.ttf"
FB = "C:/Windows/Fonts/arialbd.ttf"
f40, f26, f22, f19 = (ImageFont.truetype(FB, 40), ImageFont.truetype(FB, 26),
                      ImageFont.truetype(F, 22), ImageFont.truetype(F, 19))

img = Image.new("RGB", (W, H), "white")
d = ImageDraw.Draw(img)


def wire(pts, col, w=PW):
    d.line(pts, fill=col, width=w, joint="curve")
    for p in pts:                                  # round the corners off
        d.ellipse([p[0] - w // 2, p[1] - w // 2, p[0] + w // 2, p[1] + w // 2], fill=col)


def hop(x, y, x_from, x_to, col, w=PW, r=16):
    """Horizontal run x_from -> x_to at y, arcing OVER a vertical wire at x."""
    lo, hi = min(x_from, x_to), max(x_from, x_to)
    wire([(lo, y), (x - r, y)], col, w)
    wire([(x + r, y), (hi, y)], col, w)
    d.arc([x - r, y - r, x + r, y + r], 180, 360, fill=col, width=w)


def txt(xy, s, font=f22, col=BLK, anchor="lm"):
    d.text(xy, s, font=font, fill=col, anchor=anchor)


def dot(p, col=BLK, r=11):
    d.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=col)


def cut_end(sheath, target, col):
    """Bare copper right at the cut, then the wire on to where it lands."""
    dx, dy = target[0] - sheath[0], target[1] - sheath[1]
    n = (dx * dx + dy * dy) ** 0.5
    mid = (sheath[0] + dx / n * 34, sheath[1] + dy / n * 34)
    wire([sheath, mid], TAN)
    wire([mid, target], col)


txt((W / 2, 46), "Lantern LED strip  —  IRLZ44N low-side switch", f40, BLK, "mm")
txt((W / 2, 92), "stock USB controller removed  ·  firmware: lantern_audio.ino, GPIO 5",
    f22, GREY, "mm")

Y_POS, Y_NEG = 215, 395                        # the two long rails
Y_D, Y_GATE, Y_GND = 920, 975, 1055            # the three low rails
X_STAR, X_10K = 700, 1000
LEG = {"G": 1040, "D": 1112, "S": 1184}
LEG_TOP, LEG_BOT = 760, 880

# ---------------------------------------------------------------- USB, left
d.rounded_rectangle([60, 240, 150, 330], 8, fill=LGREY, outline=GREY, width=3)
d.rounded_rectangle([150, 262, 196, 308], 4, fill=(150, 150, 150), outline=GREY, width=3)
txt((105, 360), "USB-A", f26, BLK, "mm")
txt((105, 392), "to power bank", f19, GREY, "mm")
wire([(196, 285), (268, 285)], GREY, 26)
txt((232, 212), "severed", f19, GREY, "mm")
d.line([262, 250, 274, 320], fill=GREY, width=3)               # cut mark
cut_end((268, 285), (330, Y_POS), RED)
cut_end((268, 285), (330, 420), BLK)

# ---------------------------------------------------------------- LED strip, right
d.rounded_rectangle([1640, 180, 1750, 470], 8, fill=BOARD, outline=GREY, width=3)
for i in range(4):
    y = 212 + i * 70
    d.rectangle([1664, y, 1700, y + 36], fill=LED_Y, outline=(120, 100, 30), width=2)
    d.rectangle([1712, y + 10, 1736, y + 26], fill=(40, 40, 40))
d.line([1648, 185, 1648, 465], fill=RED, width=5)
txt((1695, 500), "LED strip", f26, BLK, "mm")
txt((1695, 532), 'marked "5V+"', f19, GREY, "mm")
txt((1695, 556), "along the red edge", f19, GREY, "mm")
wire([(1640, 325), (1568, 325)], GREY, 26)
txt((1604, 252), "severed", f19, GREY, "mm")
d.line([1562, 290, 1574, 360], fill=GREY, width=3)
cut_end((1568, 325), (1506, Y_POS), RED)
cut_end((1568, 325), (1506, Y_NEG), BLK)

# ---------------------------------------------------------------- MOSFET
d.rounded_rectangle([1010, 492, 1214, 548], 5, fill=(170, 174, 178), outline=GREY, width=3)
d.ellipse([1100, 506, 1124, 530], fill="white", outline=GREY, width=3)
d.rounded_rectangle([1010, 548, 1214, 706], 6, fill=(58, 58, 58))
txt((1112, 588), "IRLZ44N", f26, "white", "mm")
txt((1112, 626), "TO-220", f19, (190, 190, 190), "mm")
txt((1112, 662), "front view", f19, (190, 190, 190), "mm")
txt((1224, 520), "tab = DRAIN", f19, GREY, "lm")
for k, x in LEG.items():
    d.rectangle([x - 6, LEG_TOP, x + 6, LEG_BOT], fill=(150, 150, 150))
    txt((x, 733), k, f26, GRN if k == "G" else BLK, "mm")

# ---------------------------------------------------------------- ESP32
d.rounded_rectangle([380, 600, 690, 846], 10, fill=BOARD, outline=GREY, width=3)
txt((535, 648), "ESP32-S3", f26, "white", "mm")
txt((535, 682), "DevKitC-1", f19, (200, 210, 220), "mm")
for y, lbl in ((760, "GPIO 5"), (816, "GND")):
    d.rectangle([668, y - 7, 690, y + 7], fill=LED_Y)
    txt((656, y), lbl, f19, "white", "rm")

# ---------------------------------------------------------------- the five joints
# 1. +5 V straight across, nothing in series
wire([(330, Y_POS), (1506, Y_POS)], RED)
txt((790, Y_POS - 28), "+5 V  —  no switch on this side", f22, RED, "lm")

# 2. strip - down to the DRAIN leg (hops OVER the Source wire, not joined to it)
wire([(1506, Y_NEG), (1400, Y_NEG), (1400, Y_D)], BLK)
hop(LEG["S"], Y_D, 1400, LEG["D"], BLK)
wire([(LEG["D"], Y_D), (LEG["D"], LEG_BOT)], BLK)
txt((1416, Y_NEG - 28), "strip  −", f22, BLK, "lm")

# 3. SOURCE + USB GND + ESP32 GND, all on one point
wire([(LEG["S"], LEG_BOT), (LEG["S"], Y_GND), (330, Y_GND)], BLK)
wire([(690, 816), (X_STAR, 816), (X_STAR, Y_GND)], BLK)
wire([(330, 420), (330, Y_GND)], BLK)
dot((X_STAR, Y_GND))
txt((X_STAR + 26, Y_GND + 44), "STAR GROUND  —  all three meet at the Source leg",
    f22, BLK, "lm")
txt((350, Y_GND - 30), "GND", f22, BLK, "lm")

# 4. GPIO 5 -> 220R -> GATE
wire([(690, 760), (790, 760), (790, Y_GATE), (LEG["G"], Y_GATE), (LEG["G"], LEG_BOT)], GRN, SW)
d.rectangle([862, Y_GATE - 19, 962, Y_GATE + 19], fill=(242, 226, 190), outline=BLK, width=3)
txt((912, Y_GATE - 42), "220 Ω", f22, GRN, "mm")

# 5. 10k GATE -> SOURCE, holds it off at boot
wire([(X_10K, Y_GATE), (X_10K, Y_GND)], GRN, SW)
d.rectangle([X_10K - 19, 995, X_10K + 19, 1035], fill=(242, 226, 190), outline=BLK, width=3)
txt((X_10K + 32, 1015), "10 kΩ", f22, GRN, "lm")
dot((X_10K, Y_GATE), GRN, 9)
dot((X_10K, Y_GND), BLK, 9)

# ---------------------------------------------------------------- pinout inset
d.rounded_rectangle([1300, 940, 1752, 1190], 10, fill=(248, 248, 248), outline=GREY, width=3)
txt((1526, 976), "legs down, printing toward you", f19, GREY, "mm")
d.rounded_rectangle([1470, 1000, 1582, 1030], 4, fill=(170, 174, 178), outline=GREY, width=2)
d.rounded_rectangle([1470, 1030, 1582, 1098], 5, fill=(58, 58, 58))
for x, lbl, col in ((1494, "G", GRN), (1526, "D", BLK), (1558, "S", BLK)):
    d.rectangle([x - 4, 1098, x + 4, 1130], fill=(150, 150, 150))
    txt((x, 1152), lbl, f26, col, "mm")
txt((1600, 1050), "G  Gate", f19, GRN, "lm")
txt((1600, 1076), "D  Drain (= tab)", f19, BLK, "lm")
txt((1600, 1102), "S  Source", f19, BLK, "lm")

# ---------------------------------------------------------------- notes
for i, s in enumerate([
    "Drain and Source swapped = strip stuck on at full brightness, gate does nothing. Flip those two.",
    "The tab is electrically Drain (the strip's negative). Keep it off anything conductive.",
    "Strip's return must reach ground AT the Source leg — not through the devkit's ground pin.",
    "The 10 kΩ holds the gate low so the strip stays dark while the ESP32 boots.",
]):
    txt((60, 1130 + i * 32), "•  " + s, f19, (70, 70, 70), "lm")

img.save("wiring.png")
print(f"wiring.png  {W}x{H}")
