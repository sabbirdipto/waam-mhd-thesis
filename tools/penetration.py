#!/usr/bin/env python3
"""Penetration below the original plate surface (z = 0) at one or more isotherms,
and the vertical thermal gradient at the pool bottom.

    python3 tools/penetration.py [--levels=1745,1585] [--tmin=T] [CASEDIR]

For every (x, y) column of plate cells (z < 0) the depth where T falls through
each level is found by linear interpolation between cell centres; the
penetration is the maximum over columns at each saved time. G at the bottom:
  G_cell   dT/dz across the cell pair straddling the shallower level, in the
           column where that level is deepest;
  G_span   (level difference) / (depth difference), same column -- the mean
           gradient between the two isotherms, which is what "160 K / G"
           means.
Reads cell centres from 0/Cx,Cy,Cz (postProcess -func writeCellCentres).
Read-only: never writes into the case.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.argv, _argv = sys.argv[:1], sys.argv[1:]
import pool_width as pw

flags = dict(a[2:].split("=", 1) for a in _argv if a.startswith("--") and "=" in a)
args = [a for a in _argv if not a.startswith("--")]
case = Path(args[0]).resolve() if args else Path.cwd()
if "levels" in flags:
    levels = [float(v) for v in flags["levels"].split(",")]
else:            # the case's recorded fusion isotherms (pool_width.case_isotherms)
    i1, i2 = pw.case_isotherms(case)
    levels = [v for v in (i1 or 1745.0, i2 or 1585.0)]
tmin = float(flags.get("tmin", "0"))

cx, cy, cz = (pw.read_field(case / "0" / n) for n in ("Cx", "Cy", "Cz"))
if not cx:
    sys.exit("no 0/Cx: run postProcess -func writeCellCentres -time 0")
cols = {}
for i in range(len(cx)):
    if cz[i] < 0:
        cols.setdefault((round(cx[i], 9), round(cy[i], 9)), []).append(i)
for k in cols:
    cols[k].sort(key=lambda i: -cz[i])          # top (z = -0.25 mm) downward

def crossing(col, T, lev):
    """Depth (m, positive down) where T falls through lev, or None."""
    if T[col[0]] < lev:
        return None, None
    for a, b in zip(col, col[1:]):
        if T[a] >= lev > T[b]:
            f = (T[a] - lev) / (T[a] - T[b])
            z = cz[a] + f * (cz[b] - cz[a])
            return -z, (T[a] - T[b]) / (cz[a] - cz[b])
    return -cz[col[-1]], None                    # hotter than lev to the bottom

times = sorted((float(d.name), d) for d in case.iterdir()
               if d.is_dir() and d.name.replace(".", "", 1).isdigit()
               and float(d.name) > tmin and ((d / "T").exists() or (d / "T.gz").exists()))
L = sorted(levels, reverse=True)
print(f"  case {case.name}; levels {', '.join(f'{l:g}' for l in L)} K; depth below z = 0")
hdr = "  ".join(f"d@{l:g} K" for l in L)
print(f"  {'t':>7}  {hdr}  {'diff':>6}  {'x,y of deepest (mm)':>20}  {'G_cell':>9}  {'G_span':>9}  {'dT/diff':>8}")
for t, d in times:
    T = pw.read_field(d / "T")
    best = {}
    for k, col in cols.items():
        for l in L:
            dep, g = crossing(col, T, l)
            if dep is not None and dep > best.get(l, (-1,))[0]:
                best[l] = (dep, k, g)
    if L[0] not in best:
        print(f"  {t:7.3f}  no fusion"); continue
    dep0, k0, g0 = best[L[0]]
    col = cols[k0]
    deps = [best[l][0] if l in best else float('nan') for l in L]
    # second level in the SAME column as the deepest first-level point
    d1, _ = crossing(col, T, L[-1])
    diff = (d1 - dep0) if d1 is not None else float('nan')
    gspan = (L[0] - L[-1]) / diff if diff and diff > 0 else float('nan')
    print(f"  {t:7.3f}  " + "  ".join(f"{v*1e3:7.3f}" for v in deps)
          + f"  {diff*1e3:6.3f}  {k0[0]*1e3:9.2f},{k0[1]*1e3:6.2f}  {g0:9.3g}  {gspan:9.3g}"
          + f"  {(deps[-1]-deps[0])*1e3:8.3f}")
print("""
  d@...     max depth over all plate columns where T >= level (mm)
  diff      depth difference between the two levels in the column where the
            first level is deepest (mm)
  dT/diff   the same difference taken from the column-wise maxima (mm)
  G_cell    dT/dz across the cell pair holding the first level (K/m)
  G_span    level difference / diff (K/m): the gradient that '160 K / G' uses""")
