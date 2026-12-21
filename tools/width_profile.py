#!/usr/bin/env python3
"""Width profile of the model's section at the sec. 23.16 midpoint (setup doc sec. 25.2; user 2026-12-21).

    python3 tools/width_profile.py CASEDIR [--level=1585] [--mid=10] [--tmax=T]

Above the plate (z = +0.25, +0.75, ...): width of the DEPOSIT, the alpha.metal = 0.5 edge, interpolated in y, from the
live field at the last write (bead_toe.py's edge). Below the plate (z = -0.25, -0.75, ...): width of the 1585 K
ENVELOPE (cell-wise max over all writes of T in metal cells; section_shape.py's envelope and pool_width.width()).
Every value is the mean over the four planes within 1 mm of --mid (9.25 .. 10.75 for 10), with the plane range.
"""
import re, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pool_width as pw

args = [a for a in sys.argv[1:] if not a.startswith("--")]
fl = dict(a[2:].split("=", 1) for a in sys.argv[1:] if a.startswith("--") and "=" in a)
case = Path(args[0]); LEV = float(fl.get("level", 1585)); MID = float(fl.get("mid", 10))
TMAX = float(fl.get("tmax", 1e9))
cx, cy, cz = (np.round(np.array(pw.read_field(case / "0" / n)) * 1e3, 4) for n in ("Cx", "Cy", "Cz"))
n = len(cx)
times = sorted((float(d.name), d) for d in case.iterdir() if d.is_dir() and re.fullmatch(r"\d+(\.\d+)?", d.name)
               and 0 < float(d.name) <= TMAX + 1e-9 and ((d / "T").exists() or (d / "T.gz").exists()))
xs = [x for x in np.unique(cx) if abs(x - MID) < 1.0 + 1e-6]
zs = np.unique(cz)
ZA = [z for z in zs if 0 < z < 6.0]; ZB = [z for z in zs if -4.0 < z < 0]
sel = np.isin(cx, xs)
idx = {}
for i in np.nonzero(sel)[0]:
    idx[(cx[i], cz[i], cy[i])] = i
ys = {x: sorted({k[2] for k in idx if k[0] == x}) for x in xs}

Tenv = np.zeros(n)
for t, d in times:
    T = np.array(pw.read_field(d / "T")); A = np.array(pw.read_field(d / "alpha.metal"))
    if len(A) == 1: A = np.full(n, A[0])
    if len(T) == 1: T = np.full(n, T[0])
    Tenv = np.maximum(Tenv, np.where(A > 0.5, T, 0.0))
A = np.array(pw.read_field(times[-1][1] / "alpha.metal"))


def cross(yv, f, lev):                       # bead_toe.py's edge: full extent where f >= lev, interpolated
    f = np.asarray(f); j = int(np.argmax(f))
    if f[j] < lev: return 0.0
    def e(dd):
        k = j
        while 0 <= k + dd < len(yv) and f[k + dd] >= lev: k += dd
        if not (0 <= k + dd < len(yv)): return yv[k]
        return yv[k] + (f[k] - lev) / (f[k] - f[k + dd]) * (yv[k + dd] - yv[k])
    return e(1) - e(-1)


print(f"  case {case.name}, t = {times[-1][0]:g} s ({len(times)} writes), planes {', '.join(f'{x:g}' for x in xs)}")
print(f"  {'z mm':>6}  {'width mm':>8}  {'plane range':>15}  measure")
for z in sorted(ZA, reverse=True) + sorted(ZB, reverse=True):
    w = []
    for x in xs:
        yv = ys[x]; ii = [idx[(x, z, y)] for y in yv]
        if z > 0:
            w.append(cross(yv, A[ii], 0.5))
        else:
            tv = [Tenv[i] if Tenv[i] > 0 else pw.VOID for i in ii]
            w.append(pw.width([y * 1e-3 for y in yv], tv, LEV))
    w = np.array(w)
    if w.max() <= 0: continue
    lab = "deposit edge (alpha 0.5, live)" if z > 0 else f"{LEV:g} K envelope"
    print(f"  {z:+6.2f}  {w.mean():8.3f}  {w.min():7.3f}..{w.max():6.3f}  {lab}")
