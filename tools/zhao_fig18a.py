#!/usr/bin/env python3
"""Measure Zhao 2021 Fig. 18a (SPSL, X = 25 mm): the EXPERIMENTAL half-section (right half).

Zhao never tabulates bead width or penetration (Table 5 has height and length only), but
Fig. 18a overlays the etched macrograph on the plot axes. This reads, from the axes (no scale
bar on the photo): bead toe at the plate surface, fusion-line depth, crown.

Needs poppler (pdftoppm) and numpy. Usage:
    python3 tools/zhao_fig18a.py [PDF]   (default docs/references/papers/s40194021011231.pdf)
Results and caveats: docs/analysis/zhao-fig18a-measured.md
"""
import os, subprocess, sys, tempfile
import numpy as np

PDF = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser(
    "~/thesis/docs/references/papers/s40194021011231.pdf")
# page 18 at 500 dpi, crop around panel (a)
tmp = tempfile.mkdtemp()
subprocess.run(["pdftoppm", "-f", "18", "-l", "18", "-r", "500", "-x", "636", "-y", "2909",
                "-W", "1205", "-H", "660", PDF, os.path.join(tmp, "a")], check=True)
p = [f for f in os.listdir(tmp) if f.endswith(".ppm")][0]
b = open(os.path.join(tmp, p), "rb").read()
parts = b.split(maxsplit=4); W, H = int(parts[1]), int(parts[2])
im = np.frombuffer(parts[4][-W*H*3:], np.uint8).reshape(H, W, 3).astype(float)
R, G, B = im[..., 0], im[..., 1], im[..., 2]
dark = (R < 80) & (G < 80) & (B < 80)

def grp(v):
    g = []
    for i in v:
        if g and i - g[-1][-1] <= 2: g[-1].append(i)
        else: g.append([i])
    return [float(np.mean(x)) for x in g]

# axes: x-axis = darkest row in the lower half; major ticks just below it; y-axis = darkest
# column in the left quarter; major ticks just left of it
xa = int(np.argmax(dark.sum(1)[H//2:])) + H//2
xt = grp([i for i in range(W) if dark[xa+3:xa+14].sum(0)[i] >= 5])      # y = -6..6 step 2
ya = int(np.argmax(dark.sum(0)[:W//4]))
zt = [z for z in grp([i for i in range(H) if dark[:, max(ya-12, 0):ya-3].sum(1)[i] >= 5]) if z > 50]
sx = (xt[-1] - xt[0])/12.0; sz = (zt[-1] - zt[0])/(2.0*(len(zt) - 1))
X0 = xt[len(xt)//2]; Z4 = [z for z in zt][1]                             # ticks z = 6, 4, 2
S = 0.5*(sx + sz)
print(f"axes: {sx:.2f} px/mm across, {sz:.2f} px/mm vertical (isotropic to "
      f"{100*abs(sx-sz)/S:.1f} %); y=0 at px {X0:.1f}, z=4 at px {Z4:.1f}")

red = (R > 150) & (G < 110) & (B < 110)          # Zhao's simulated outline
metal = ((R + G + B) > 250) & ~red
zs = float(np.median([next(r for r in range(150, 400) if metal[r, c])
                      for c in range(int(X0 + 4.5*S), int(X0 + 6.5*S))]))
print(f"photo plate surface at px {zs:.1f} ({(zs-Z4)/S:+.3f} mm from the axis z = 4)")

# toe: deposit edge just above the photo's surface, extrapolated to h = 0
hs, ys = [], []
for dz in (2, 4, 6, 8, 12, 16, 20):
    r = int(zs - dz); c = int(X0) + 5
    while c < W - 1 and metal[r, c]: c += 1
    hs.append(dz/S); ys.append((c - X0)/S)
k = np.polyfit(hs[:4], ys[:4], 1)
print("deposit edge y at h = " + ", ".join(f"{h:.3f}:{y:.3f}" for h, y in zip(hs, ys)))
print(f"TOE at the plate surface (extrapolated, lowest 4 rows): half {k[1]:.3f} mm -> "
      f"full width {2*k[1]:.2f} mm (assumes a symmetric bead)")
rr = [c for r in range(int(zs) - 6, int(zs) + 3) for c in range(W) if red[r, c]]
print(f"Zhao's SIMULATED toe (red curve): half {(max(rr)-X0)/S:.3f} -> full {2*(max(rr)-X0)/S:.2f} mm")

# fusion line: grey weld metal (B-R ~ 55-65) vs blue plate (B-R ~ 90-100)
d = B - R
print("fusion-line depth below the photo surface (mm), by threshold on B-R:")
for th in (70, 74, 78, 82, 86):
    out = []
    for yy in (0.3, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0):
        c = int(X0 + yy*S); r = int(zs) + 3
        while r < H - 15 and np.median(d[r:r+5, c-2:c+3]) < th: r += 1
        out.append((r + 2 - zs)/S)
    print(f"  th {th}: " + "  ".join(f"y{yy:.1f}:{p:.2f}" for yy, p in
                                     zip((0.3, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0), out)))
# crown
cr = []
for c in range(int(X0) + 10, int(X0) + 24, 2):
    top = next(r for r in range(100, int(zs)) if metal[r, c] and metal[r+1, c] and metal[r+2, c])
    cr.append((zs - top)/S)
print(f"crown (y 0.13-0.30 mm): {np.mean(cr):.3f} mm above the photo surface")
