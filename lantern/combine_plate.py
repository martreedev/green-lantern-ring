"""Mix several STLs onto one print plate and save the result as a single STL.

Run with FreeCAD 1.1:  freecadcmd combine_plate.py
Set PARTS and OUT below.
"""
import os
import Mesh

HERE = os.path.dirname(os.path.abspath(__file__))
STL = os.path.join(HERE, "stl")

BED = 180.0     # A1 mini
PACK_W = 160.0
GAP = 5.0       # between parts; raise if you use brims
PARTS = [       # list a file twice to get two copies
    "medallion_plate_WHITE",
    "medallion_boss_WHITE",
    "led_ring_holder_WHITE",
    "hoop_standoff_upper_WHITE",
    "hoop_standoff_lower_WHITE",
    "side_drum_WHITE_x2",
    "side_drum_WHITE_x2",
]
OUT = "plate_1_WHITE.stl"

meshes = [(n, Mesh.Mesh(os.path.join(STL, n + ".stl"))) for n in PARTS]
meshes.sort(key=lambda nm: -nm[1].BoundBox.YLength)      # deepest row first

total, placed = Mesh.Mesh(), []
x = y = row_h = 0.0
for n, m in meshes:
    b = m.BoundBox
    if x > 0 and x + b.XLength > PACK_W:                 # next shelf
        x, y, row_h = 0.0, y + row_h + GAP, 0.0
    m.translate(x - b.XMin, y - b.YMin, -b.ZMin)
    total.addMesh(m)
    placed.append((n, x, y, b.XLength, b.YLength, b.ZLength))
    x += b.XLength + GAP
    row_h = max(row_h, b.YLength)

b = total.BoundBox
total.translate((BED - b.XLength) / 2 - b.XMin, (BED - b.YLength) / 2 - b.YMin, -b.ZMin)
total.write(os.path.join(STL, OUT))

for n, px, py, lx, ly, lz in placed:
    print("  %-28s %6.1f x %6.1f x %6.1f  at (%5.1f, %5.1f)" % (n, lx, ly, lz, px, py))
print("%d parts -> stl/%s   block %.1f x %.1f mm, tallest %.1f mm  %s"
      % (len(placed), OUT, b.XLength, b.YLength, b.ZLength,
         "OK" if max(b.XLength, b.YLength) <= BED else "TOO BIG FOR THE BED"))
