#!/usr/bin/env python3
"""Deposit cross-section along the track, pool length, and backward drift.

    python3 tools/deposit_area.py [--tmin=T] [--step=2] [--ad=13.18] [CASEDIR]

WHY THIS EXISTS. 7b run 1 (2026-12-08) reported a believable fused width for
two days while the deposit drained backward along an 18 mm liquid pool into a
30 mm2 hump at the track start, leaving a trough under the arc. Width alone
cannot see that. Every run is now checked for:

  A(x)      metal cross-section ABOVE the original plate surface (z > 0),
            sum(alpha.metal * V) / dx per x-plane, at stations every --step mm
            from the arc start to the arc. Steady deposition gives
            A = Vdot / U_S everywhere behind the pool (7b: 13.18 mm2).
  hole(x)   original plate section now EMPTY (z < 0, (1 - alpha) * V / dx):
            a gouged trough under or behind the arc.
  pool      x-extent of metal at or above the liquidus (any y, z): its length
            and its rear end relative to the arc.
  Ux        liquid-volume-weighted mean x-velocity of that pool. Negative and
            larger than the travel speed = liquid moving BACKWARD.
  centroid  x-centroid of all metal above z = 0, against the centroid a
            uniform bead from the arc start to the arc would have. A centroid
            lagging further and further behind = net backward mass transport.

Arc position and travel speed are read from constant/caseParameters
(arc_x0_m, travel_speed_m_s). Read-only; needs 0/Cx,Cy,Cz,V (Allrun writes them).
"""
import re, sys
from collections import defaultdict
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
_argv = sys.argv[1:]; sys.argv = sys.argv[:1]
import pool_width as pw

flags = dict(a[2:].split("=", 1) for a in _argv if a.startswith("--") and "=" in a)
args = [a for a in _argv if not a.startswith("--")]
case = Path(args[0]).resolve() if args else Path.cwd()
tmin = float(flags.get("tmin", "0"))
step = float(flags.get("step", "2"))


def cp_value(key):
    f = case / "constant" / "caseParameters"
    m = re.search(r"^\s*" + key + r"\s+([-+0-9.eE]+)\s*;", f.read_text(), re.M) if f.exists() else None
    return float(m.group(1)) if m else None


x0, us = cp_value("arc_x0_m"), cp_value("travel_speed_m_s")
if x0 is None or us is None:
    sys.exit("no arc_x0_m / travel_speed_m_s in constant/caseParameters")
ad = float(flags["ad"]) if "ad" in flags else None
if ad is None:
    pv = case / "PROVENANCE.txt"
    m = re.search(r"A_d\s+([\d.]+)\s*mm2", pv.read_text()) if pv.exists() else None
    ad = float(m.group(1)) if m else None
_, TL = pw.case_melt_range(case)

cx, cy, cz, V = (pw.read_field(case / "0" / n) for n in ("Cx", "Cy", "Cz", "V"))
if not (cx and V):
    sys.exit("need 0/Cx,Cy,Cz (writeCellCentres) and 0/V (writeCellVolumes)")
n = len(cx)
xk = [round(x * 1e6) for x in cx]                       # um, plane key
planes = sorted(set(xk))
dx = {}
for j, k in enumerate(planes):
    lo = planes[j - 1] if j else k - (planes[1] - planes[0])
    hi = planes[j + 1] if j + 1 < len(planes) else k + (planes[-1] - planes[-2])
    dx[k] = (hi - lo) / 2 * 1e-6

times = sorted((float(d.name), d) for d in case.iterdir()
               if d.is_dir() and re.fullmatch(r"\d+(\.\d+)?", d.name)
               and float(d.name) > tmin and ((d / "alpha.metal").exists() or (d / "alpha.metal.gz").exists()))

print(f"  case {case.name}: arc x0 {x0*1e3:g} mm, U_S {us*1e3:g} mm/s, liquidus {TL:g} K"
      + (f", steady A_d {ad:g} mm2" if ad else ""))
for t, d in times:
    A = pw.read_field(d / "alpha.metal"); T = pw.read_field(d / "T"); U = pw.read_field(d / "U")
    if len(A) == 1: A = A * n
    ax = (x0 + us * t) * 1e3
    up, hole = defaultdict(float), defaultdict(float)
    liq_x, uxv, vliq = [], 0.0, 0.0
    for i in range(n):
        if cz[i] > 0:
            up[xk[i]] += A[i] * V[i]
        else:
            hole[xk[i]] += (1 - A[i]) * V[i]
        if A[i] > 0.5 and T[i] >= TL:
            liq_x.append(cx[i]); uxv += U[i][0] * V[i]; vliq += V[i]
    area = lambda k: up[k] / dx[k] * 1e6
    holea = lambda k: hole[k] / dx[k] * 1e6
    tot = sum(up.values())
    cen = sum(k * v for k, v in up.items()) / tot * 1e-3 if tot else float("nan")
    uni = (x0 * 1e3 + ax) / 2
    print(f"\n  t = {d.name} s   arc at x = {ax:.2f} mm")
    if liq_x:
        lx0, lx1 = min(liq_x) * 1e3, max(liq_x) * 1e3
        print(f"    pool (T >= {TL:g} K): x {lx0:.2f} .. {lx1:.2f} mm, length {lx1 - lx0 + 0.5:.2f} mm "
              f"(cell-inclusive), rear end {ax - lx0:.2f} mm behind the arc; "
              f"Ux (liquid mean) {uxv / vliq:+.4f} m/s vs U_S {us:+.4f}")
    else:
        print("    pool: no liquid")
    tmax = max(T); imax = T.index(tmax)
    tmet = max((T[i] for i in range(n) if A[i] > 0.5), default=float("nan"))
    print(f"    max T anywhere {tmax:.0f} K at ({cx[imax]*1e3:.2f}, {cy[imax]*1e3:.2f}, "
          f"{cz[imax]*1e3:.2f}) mm, alpha {A[imax]:.2f}; max T in metal {tmet:.0f} K "
          f"(iron boils at 3134 K; vaporisation is OFF)")
    print(f"    deposit volume {tot*1e9:.1f} mm3; centroid x {cen:.2f} mm vs uniform-bead {uni:.2f} mm "
          f"(lag {uni - cen:+.2f} mm)")
    st, s = [], x0 * 1e3 + step / 2
    while s < ax:
        k = min(planes, key=lambda q: abs(q - s * 1e3)); st.append((k / 1e3, area(k), holea(k))); s += step
    print("    x (mm)   " + " ".join(f"{x:7.2f}" for x, _, _ in st))
    print("    A (mm2)  " + " ".join(f"{a:7.2f}" for _, a, _ in st))
    if any(h > 0.05 for _, _, h in st):
        print("    hole     " + " ".join(f"{h:7.2f}" for _, _, h in st) + "   <- plate section EMPTY (trough)")
    if ad and st:
        print("    A/A_d    " + " ".join(f"{a/ad:7.2f}" for _, a, _ in st))
print("""
  Steady, healthy deposition: A/A_d ~ 1 behind the pool and ramping to 0 at the
  arc; no hole; centroid lag ~ half the pool length and NOT growing; Ux about
  zero. A growing lag, A/A_d >> 1 near the start, or a hole = backward drainage.""")
