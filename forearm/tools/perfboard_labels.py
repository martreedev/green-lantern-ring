# Shows where to mark "0" and "wrist" on the cut perfboard, both sides.
# Run: python perfboard_labels.py  -> ../assets/perfboard_labels.png
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Polygon

ASSETS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets")

P, COLS, ROWS = 2.54, 18, 10
W, H = COLS * P, ROWS * P
NOTCH = {(c, r) for c in (0, 1) for r in (0, 1, 8, 9)}


def board(ax, flip, title):
    X = (lambda x: W - x) if flip else (lambda x: x)
    pts = [(2 * P, 0), (W, 0), (W, H), (2 * P, H), (2 * P, 8 * P), (0, 8 * P), (0, 2 * P), (2 * P, 2 * P)]
    ax.add_patch(Polygon([(X(x), y) for x, y in pts], closed=True, fc="#d9b98a", ec="#7a5a2a", lw=2))
    for c in range(COLS):
        for r in range(ROWS):
            if (c, r) not in NOTCH:
                ax.add_patch(Circle((X((c + 0.5) * P), (r + 0.5) * P), 0.55, fc="#c9a25e", ec="#8a6a3a", lw=0.6))
    # marker labels, drawn like handwriting on the board
    ax.text(X(9 * P), -2.6, "0", ha="center", va="top", fontsize=26, color="#c00000", weight="bold")
    ax.text(X(9 * P), -7.2, "row 0 edge (GND bus)", ha="center", va="top", fontsize=10, color="#c00000")
    ax.text(X(-1.2), H / 2, "wrist", ha="right" if not flip else "left", va="center", fontsize=20, color="#c00000",
            weight="bold", rotation=0)
    ax.text(X(W + 1.2), H / 2, "elbow end", ha="left" if not flip else "right", va="center", fontsize=10, color="#555")
    for c in (0, 17):
        ax.text(X((c + 0.5) * P), H + 1.0, f"col {c}", ha="center", va="bottom", fontsize=8, color="#555")
    for r in (0, 9):
        ax.text(X(W + 0.4) if not flip else X(W + 0.4), (r + 0.5) * P, f"row {r}", ha="left" if not flip else "right",
                va="center", fontsize=8, color="#555")
    ax.set_title(title, fontsize=13, weight="bold", pad=18)
    ax.set_xlim(-22, W + 22)
    ax.set_ylim(-14, H + 6)
    ax.set_aspect("equal")
    ax.axis("off")


fig, (a, b) = plt.subplots(2, 1, figsize=(9, 9))
board(a, False, "TOP (component side): parts go on this side")
board(b, True, "UNDERSIDE (solder side): board flipped over left-to-right")
fig.text(0.5, 0.01, "Write the red marks on BOTH sides with a fine marker. Cut size 18 × 10 holes ≈ 45.7 × 25.4 mm.\n"
         "Flipping the board moves 'wrist' to the right, but '0' stays on the bottom edge.",
         ha="center", fontsize=10)
fig.tight_layout(rect=(0, 0.05, 1, 1))
fig.savefig(os.path.join(ASSETS, "perfboard_labels.png"), dpi=150)
print("wrote assets/perfboard_labels.png")
