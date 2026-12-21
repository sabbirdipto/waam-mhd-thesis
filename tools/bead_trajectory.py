#!/usr/bin/env python3
"""Per-write bead metrics at the MOVING bead midpoint (sec. 23.22, user 2026-12-13).

    python3 tools/bead_trajectory.py [--tmax=T] [--iso=1585] [--x=X] CASEDIR

At every write t (all writes from t = 0 are read; envelopes need them all):
  window   the three x-planes centred on the bead midpoint at t,
           X(t) = arc_x0 + U_S t / 2, snapped to the nearest cell-centre plane
           (planes X - 0.5, X, X + 0.5 mm). At t = 2.0 s: 2.75 / 3.25 / 3.75,
           the window sec. 23.21 used. --x=X fixes the window instead.
  w, d, A  width, max depth and fused area at the isotherm (default 1585 K, the
           fit isotherm) from the ENVELOPE (cell-wise max metal T over all writes
           <= t), as section_shape.py --protocol, averaged over the 3 planes.
  crownE, AabE  crown and deposit area above z = 0: per plane the max over writes
           <= t of the live value, averaged over the 3 planes.
  d/w = mean d / mean w;  ff = mean A / (mean w * mean d)  (fill factor).
Definitions copied from tools/section_shape.py (crown, depth, plane width), which is
NOT modified. Read-only.

--surface (sec. 23.23, R4; ON AUTOMATICALLY when caseParameters has `droplet_mass none`):
  adds the width at the plate SURFACE, extrapolated linearly from the two top plate-cell
  planes (z = -0.25 and -0.75 mm), per x-plane:  w_s = 1.5 w(-0.25) - 0.5 w(-0.75),
  then averaged over the window; plus w(-0.75) and the offset w_s - w(-0.25). A plane
  whose envelope does not reach z = -0.75 at the isotherm makes w_s 'nan' (not clean).
  Ou's 7.66 and the macrograph's 7.42 are surface widths; 7.10 is the -0.25 plane.
  Without the flag (and without droplet_mass none) the output is unchanged.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
_argv = sys.argv[1:]
sys.argv = sys.argv[:1]
import pool_width as pw  # noqa: E402

flags = dict(a[2:].split("=", 1) for a in _argv if a.startswith("--") and "=" in a)
args = [a for a in _argv if not a.startswith("--")]
case = Path(args[0]).resolve() if args else Path.cwd()
tmax = float(flags.get("tmax", "inf"))
ISO = float(flags.get("iso", "1585"))
XFIX = float(flags["x"]) if "x" in flags else None
SURF = "--surface" in _argv or bool(re.search(
    r"^\s*droplet_mass\s+none\s*;", (case/"constant"/"caseParameters").read_text(), re.M))


def cp_value(key):
    f = case/"constant"/"caseParameters"
    m = re.search(r"^\s*" + key + r"\s+([-+0-9.eE]+)\s*;", f.read_text(), re.M)
    return float(m.group(1))


x0, us = cp_value("arc_x0_m"), cp_value("travel_speed_m_s")
cx, cy, cz, V = (pw.read_field(case/"0"/n) for n in ("Cx", "Cy", "Cz", "V"))
n = len(cx)
xk = [round(v*1e6) for v in cx]
yk = [round(v*1e6) for v in cy]
xs, ys = sorted(set(xk)), sorted(set(yk))
dy = {}
for j, k in enumerate(ys):
    lo = ys[j - 1] if j else k - (ys[1] - ys[0])
    hi = ys[j + 1] if j + 1 < len(ys) else k + (ys[-1] - ys[-2])
    dy[k] = (hi - lo)/2*1e-6
up, down = {}, {}
for i in range(n):
    (up if cz[i] > 0 else down).setdefault((xk[i], yk[i]), []).append(i)
for c in up.values():
    c.sort(key=lambda i: cz[i])
for c in down.values():
    c.sort(key=lambda i: -cz[i])


def crown(col, A):
    h = 0.0
    for j, i in enumerate(col):
        lo = 0.0 if j == 0 else (cz[col[j - 1]] + cz[i])/2
        hi = 2*cz[i] - lo
        h += A[i]*(hi - lo)
        if A[i] < 0.5:
            break
    return h


def depth(col, T, A, lev):
    if A[col[0]] <= 0.5 or T[col[0]] < lev:
        return 0.0
    for a, b in zip(col, col[1:]):
        if T[b] < lev or A[b] <= 0.5:
            if A[b] <= 0.5:
                return -(cz[a] + cz[b])/2
            f = (T[a] - lev)/(T[a] - T[b])
            return -(cz[a] + f*(cz[b] - cz[a]))
    return -cz[col[-1]]


def live(x, A):
    h = [crown(up.get((x, y), []), A) for y in ys]
    return max(h)*1e3, sum(hj*dy[y] for hj, y in zip(h, ys))*1e6


def env_metrics(x, T, A):
    dd = [depth(down[(x, y)], T, A, ISO) for y in ys]
    top = [T[down[(x, y)][0]] if A[down[(x, y)][0]] > 0.5 else pw.VOID for y in ys]
    return (pw.width([y*1e-6 for y in ys], top, ISO), max(dd)*1e3,
            sum(d*dy[y] for d, y in zip(dd, ys))*1e6)


def width2(x, T, A):
    """Width at the SECOND plate-cell plane (z = -0.75 mm), for the surface extrapolation."""
    top = [T[down[(x, y)][1]] if A[down[(x, y)][1]] > 0.5 else pw.VOID for y in ys]
    return pw.width([y*1e-6 for y in ys], top, ISO)


times = sorted((float(d.name), d) for d in case.iterdir()
               if d.is_dir() and re.fullmatch(r"\d+(\.\d+)?", d.name)
               and float(d.name) <= tmax + 1e-9 and ((d/"T").exists() or (d/"T.gz").exists()))
print(f"# case {case.name}; isotherm {ISO:g} K; window = 3 planes at the "
      + (f"fixed x = {XFIX:g} mm" if XFIX is not None else "moving bead midpoint x0 + U t/2")
      + "; envelopes over all writes <= t")
print(f"# {'t':>6} {'arc x':>6} {'window':>17} {'w':>6} {'d':>6} {'A fus':>6} {'crownE':>6} "
      f"{'AabE':>6} {'d/w':>6} {'ff':>6}" + (f" {'w0.75':>6} {'w_surf':>6} {'offset':>6}" if SURF else ""))
Tenv = None
cenv, aenv = {}, {}
for t, d in times:
    T = pw.read_field(d/"T")
    A = pw.read_field(d/"alpha.metal")
    if len(A) == 1:
        A = A*n
    if len(T) == 1:
        T = T*n
    Tm = [T[i] if A[i] > 0.5 else 0.0 for i in range(n)]
    Tenv = Tm if Tenv is None else [max(a, b) for a, b in zip(Tenv, Tm)]
    Aenv = [1.0 if v > 0 else 0.0 for v in Tenv]
    for x in xs:
        c, a = live(x, A)
        cenv[x] = max(cenv.get(x, 0.0), c)
        aenv[x] = max(aenv.get(x, 0.0), a)
    X = XFIX if XFIX is not None else (x0 + us*t/2)*1e3
    j = min(range(len(xs)), key=lambda k: abs(xs[k]*1e-3 - X))
    win = xs[max(j - 1, 0):j + 2]
    ms = [env_metrics(x, Tenv, Aenv) for x in win]
    w = sum(m[0] for m in ms)/3
    dd = sum(m[1] for m in ms)/3
    af = sum(m[2] for m in ms)/3
    ce = sum(cenv[x] for x in win)/3
    ae = sum(aenv[x] for x in win)/3
    dw = dd/w if w > 0 else float("nan")
    ff = af/(w*dd) if w > 0 and dd > 0 else float("nan")
    extra = ""
    if SURF:
        w2s = [width2(x, Tenv, Aenv) for x in win]
        w2 = sum(w2s)/3
        ws = (sum(1.5*m[0] - 0.5*v for m, v in zip(ms, w2s))/3
              if all(v > 0 for v in w2s) else float("nan"))
        extra = f" {w2:6.3f} {ws:6.3f} {ws - w:6.3f}"
    print(f"  {t:6.3f} {(x0 + us*t)*1e3:6.2f} {win[0]*1e-3:5.2f}..{win[-1]*1e-3:5.2f} mm {w:6.3f} {dd:6.3f} "
          f"{af:6.2f} {ce:6.3f} {ae:6.2f} {dw:6.3f} {ff:6.3f}" + extra, flush=True)
