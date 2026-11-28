"""Group the reprint STLs into single-filament print plates.

One plate = one filament, so the AMS does not swap on every layer.
Run:  python make_plates.py
"""
import struct, os

SRC  = os.path.join(os.path.dirname(os.path.abspath(__file__)), "stl")
OUT  = os.path.join(SRC, "plates")
BED  = 180.0          # Bambu A1 mini
EDGE = 5.0            # keep off the bed edge
GAP  = 3.0            # min gap between parts

# shelf-packed, biggest first
PACK = [
    "medallion_plate_WHITE.stl",
    "side_drum_WHITE_x2.stl",
    "side_drum_WHITE_x2.stl",
    "medallion_boss_WHITE.stl",
    "led_ring_holder_WHITE.stl",
    "hoop_standoff_upper_WHITE.stl",
    "hoop_standoff_lower_WHITE.stl",
]
# one part per plate: too big to share the bed
SOLO = [
    ("plate_2_WHITE",       "hoop_lower_WHITE.stl"),
    ("plate_3_WHITE",       "hoop_upper_WHITE.stl"),
    ("plate_4_TRANSLUCENT", "glass_TRANSLUCENT.stl"),
    ("plate_5_TRANSLUCENT", "medallion_stack_TRANSLUCENT.stl"),
]


def read_stl(path):
    b = open(path, "rb").read()
    n = struct.unpack("<I", b[80:84])[0]
    if 84 + n * 50 != len(b):
        raise ValueError(f"{path}: not a binary STL")
    facets, lo, hi = [], [1e9] * 3, [-1e9] * 3
    for i in range(n):
        o = 84 + i * 50
        f = [struct.unpack("<fff", b[o + v * 12:o + v * 12 + 12]) for v in range(4)]
        facets.append(f)
        for v in f[1:]:
            for k in range(3):
                lo[k] = min(lo[k], v[k]); hi[k] = max(hi[k], v[k])
    return facets, lo, hi


def write_stl(path, facets):
    os.makedirs(OUT, exist_ok=True)
    with open(path, "wb") as fh:
        fh.write(b"\0" * 80 + struct.pack("<I", len(facets)))
        for f in facets:
            for v in f:
                fh.write(struct.pack("<fff", *v))
            fh.write(b"\0\0")


def emit(name, placed):
    """placed: [(filename, facets, lo, hi, dx, dy)] -> merged STL + report"""
    out, boxes, tall = [], [], 0.0
    for fn, facets, lo, hi, dx, dy in placed:
        for nrm, *vs in facets:
            out.append([nrm] + [(v[0] + dx, v[1] + dy, v[2]) for v in vs])
        boxes.append((fn, lo[0] + dx, hi[0] + dx, lo[1] + dy, hi[1] + dy, hi[2]))
        tall = max(tall, hi[2])

    half = BED / 2 - EDGE
    for fn, x0, x1, y0, y1, _ in boxes:
        assert max(abs(x0), abs(x1), abs(y0), abs(y1)) <= half + 1e-6, \
            f"{name}: {fn} runs off the {BED:.0f} mm bed"
    for i in range(len(boxes)):
        for j in range(i + 1, len(boxes)):
            a, b = boxes[i], boxes[j]
            assert not (a[1] < b[2] + GAP and b[1] < a[2] + GAP and
                        a[3] < b[4] + GAP and b[3] < a[4] + GAP), \
                f"{name}: {a[0]} and {b[0]} are closer than {GAP} mm"

    write_stl(os.path.join(OUT, name + ".stl"), out)
    w = max(b[2] for b in boxes) - min(b[1] for b in boxes)
    d = max(b[4] for b in boxes) - min(b[3] for b in boxes)
    print(f"\n{name}  --  {len(placed)} object(s), {w:.1f} x {d:.1f} x {tall:.1f} mm, {len(out)} tris")
    for fn, x0, x1, y0, y1, z in boxes:
        print(f"    {fn:32s} x[{x0:7.1f},{x1:7.1f}] y[{y0:7.1f},{y1:7.1f}] z..{z:6.2f}")


def pack(name, files):
    """First-fit shelf pack, tallest footprint first. Reports anything left over."""
    parts = []
    for fn in files:
        facets, lo, hi = read_stl(os.path.join(SRC, fn))
        parts.append([fn, facets, lo, hi, hi[0] - lo[0], hi[1] - lo[1]])
    parts.sort(key=lambda p: -p[5])

    span = BED - 2 * EDGE
    placed, shelves, left = [], [], []       # shelves: [y0, height, x_cursor]
    for fn, facets, lo, hi, w, d in parts:
        for sh in shelves:
            if w + GAP <= span - sh[2] and d <= sh[1]:
                break
        else:
            y0 = (shelves[-1][0] + shelves[-1][1] + GAP) if shelves else 0.0
            if y0 + d > span:
                left.append(fn); continue
            sh = [y0, d, 0.0]; shelves.append(sh)
        x = sh[2] + (GAP if sh[2] else 0.0)
        placed.append((fn, facets, lo, hi, x - lo[0] - span / 2, sh[0] - lo[1] - span / 2))
        sh[2] = x + w
    emit(name, placed)
    if left:
        print(f"    !! would not fit, needs its own plate: {', '.join(left)}")


if __name__ == "__main__":
    pack("plate_1_WHITE", PACK)
    for name, fn in SOLO:
        facets, lo, hi = read_stl(os.path.join(SRC, fn))
        emit(name, [(fn, facets, lo, hi, -(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2)])
    print(f"\n-> {OUT}")
