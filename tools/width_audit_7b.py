#!/usr/bin/env python3
"""Ou 2018 Fig. 7b: every width, re-measured from the NATIVE embedded image (2026-12-21, user: "check each width
thoroughly"). Setup doc sec. 25.

    pdfimages -f 6 -l 6 docs/references/papers/2018IJHMT_Ou.pdf OUT/fig7     # OUT/fig7-001.ppm, 300 ppi
    python3 tools/width_audit_7b.py OUT/fig7-001.ppm

Photo (right half of the macrograph): 3 mm bar = 207 px -> 69.0 px/mm (native; nothing finer exists in the PDF).
Centreline = the photo's left edge, col 492 (crown circle fit puts the apex within 0.03 mm of it). Plate surface
row 970.5 +- 1 (far-field dark->bright transition). Edges are half-level crossings, linear between pixels.
Computed half: plot axes calibrated as in tools/ou_plot_vs_photo.py (Width 59.19 px/mm, Depth 65.26 px/mm,
Width 0 at col 493.3, Depth 17 at row 959.1); red = the 1585 K region.
Model widths come from tools/bead_toe.py (bead edge) and tools/section_shape.py --midpoint (1585 K envelope).
"""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
from macrograph_area import load_ppm, px

img = load_ppm(sys.argv[1] if len(sys.argv) > 1 else "fig7-001.ppm")
XC, S, YS = 492, 207 / 3.0, 970.5
g = lambda x, y: sum(px(img, x, y)) / 3


def bead_edge(y, lev):                       # bead (~112) -> dark background (~48), scanning outward
    for x in range(600, 815):
        a, b = g(x, y), g(x + 1, y)
        if a >= lev > b:
            return x + (a - lev) / (a - b)


def bead_w(z, ys, lev):                      # full width at z mm ABOVE the surface row ys
    yf = ys - z * S; y0 = int(yf); f = yf - y0
    return 2 * ((1 - f) * bead_edge(y0, lev) + f * bead_edge(y0 + 1, lev) - XC) / S


print("PHOTO bead width (alpha-like edge), mm: surface row x threshold")
for ys in (969.5, 970.5, 971.5):
    for lev in (70, 78, 88):
        w0, w1, w2 = bead_w(0, ys, lev), bead_w(0.25, ys, lev), bead_w(0.75, ys, lev)
        print(f"  row {ys} lev {lev}: z=0 {w0:.3f}  z=+0.25 {w1:.3f}  z=+0.75 {w2:.3f}  two-row rule {w1 + (w1 - w2) / 2:.3f}")

gs = lambda x, y: np.mean([g(x, yy) for yy in (y - 1, y, y + 1)])
print("PHOTO fused width below the surface (fused ~115 vs plate ~90 grey), mm")
rows = []
for y in range(976, 1000):
    fz = np.mean([gs(x, y) for x in range(700, 721)]); pl = np.mean([gs(x, y) for x in range(775, 796)])
    lev = (fz + pl) / 2
    prof = [np.mean([gs(x + k, y) for k in (-1, 0, 1)]) for x in range(700, 790)]
    e = None
    for i in range(len(prof) - 1):
        if prof[i] >= lev > prof[i + 1]:
            e = 700 + i + (prof[i] - lev) / (prof[i] - prof[i + 1])
    rows.append(((y - YS) / S, 2 * (e - XC) / S))
r = np.array(rows); m = (r[:, 0] > 0.1) & (r[:, 0] < 0.4); c = np.polyfit(r[m, 0], r[m, 1], 1)
print(f"  d 0.254: {np.interp(0.25, r[:, 0], r[:, 1]):.3f}   linear fit 0.1-0.4 mm -> w(0.25) {np.polyval(c, 0.25):.3f}")

red = lambda c: c[0] > 200 and c[1] < 140 and c[2] < 140
XW0, SW, Y17, SD = 493.3, 59.19, 959.1, 65.26


def red_w(dz):                               # dz mm BELOW the surface (negative = above)
    yf = Y17 + dz * SD; out = []
    for y in (int(yf), int(yf) + 1):
        for x in range(150, 494):
            if red(px(img, x, y)) and red(px(img, x + 1, y)) and red(px(img, x + 2, y)):
                out.append(x - 0.5); break
    f = yf - int(yf)
    return 2 * (XW0 - ((1 - f) * out[0] + f * out[1])) / SW


print("OU COMPUTED 1585 K width, mm")
w1, w2 = red_w(-0.25), red_w(-0.75)
print(f"  z=0 {red_w(0):.3f}  z=+0.25 {w1:.3f}  z=+0.75 {w2:.3f}  two-row rule {w1 + (w1 - w2) / 2:.3f}  0.25 below {red_w(0.25):.3f}")
