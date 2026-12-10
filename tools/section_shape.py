#!/usr/bin/env python3
"""Cross-section shape: crown height, deposit area above the plate, fused area
below the plate, and the two size-independent shape ratios.

    python3 tools/section_shape.py [--levels=1745,1585] [--tmin=T] [--table=t] [CASEDIR]

WHY (user, 2026-12-10). Width and penetration are single extreme points, and
both grow while the pool is still heating. The shape ratios depth/width and
dilution are independent of overall pool size, so they separate "the run is
still early" from "the geometry is wrong".

Per x-plane (cell-centre plane of the mesh):

  crown h     height of metal above the original plate surface z = 0. In each
              (x, y) column, the equivalent thickness sum(alpha dz) of the
              cells above z = 0, walking up and stopping after the first cell
              with alpha < 0.5 (the interface cell). Exact for a sharp
              interface. Metal above a gas gap (droplets in flight, spatter
              frozen at the ceiling) is not counted. Crown = max over y.
              (Interpolating alpha = 0.5 between centres from z = 0 gave every
              bare-plate column 0.125 mm: rejected 2026-12-10.)
  A above     integral of h dy over the plane: area under the bead profile,
              mm2. (deposit_area.py's sum(alpha V)/dx also counts airborne
              metal; it is printed alongside as 'A alpha'.)
  A fus@K     fused area BELOW z = 0 at isotherm K: per column, the depth where
              T falls through K walking down from the top plate cell
              (penetration.py's interpolation), integrated over y, mm2. A
              column counts only if its top plate cell is metal (alpha > 0.5)
              at or above K -- the same cell the width uses.
  w@K, d@K    width at the top plate layer (pool_width.py's interpolated edges)
              and max column depth, in that plane.
  d/w         d@1745 / w@1745 in ONE plane (macrograph 2.80/7.10 = 0.394).
  dilution    A fus / (A above + A fus) in ONE plane (macrograph
              10.08/(13.43 + 10.08) = 42.9 %).

Each observable's headline value is its MAXIMUM over x-planes, with its x --
the fused-width convention. The shape ratios are taken in a single plane,
never by mixing maxima from different planes: --table prints every plane
behind the arc so the plane can be chosen in view of all of them.

INSTANTANEOUS T. The macrograph's fusion line is where T EVER exceeded the
level. The solver writes no peak-temperature field, so 'A fus' and 'd' here
are the CURRENT isotherm, like w fuse and penetration.py. 'env' columns give
the envelope max over the saved writes (a lower bound on the peak at 0.1 s
write spacing). Read-only.
"""
import re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
_argv = sys.argv[1:]; sys.argv = sys.argv[:1]
import pool_width as pw

flags = dict(a[2:].split("=", 1) for a in _argv if a.startswith("--") and "=" in a)
args = [a for a in _argv if not a.startswith("--")]
case = Path(args[0]).resolve() if args else Path.cwd()
tmin = float(flags.get("tmin", "0"))
if "levels" in flags:
    LV = [float(v) for v in flags["levels"].split(",")]
else:
    i1, i2 = pw.case_isotherms(case)
    LV = [i1 or 1745.0] + ([i2] if i2 else [1585.0])
L1 = LV[0]
TGT = dict(crown=(2.76, 0.05), above=(13.43, None), below=(10.08, 0.35),
           width=(7.10, 0.12), depth=(2.80, 0.20))
TGT["dw"] = TGT["depth"][0] / TGT["width"][0]
TGT["dil"] = TGT["below"][0] / (TGT["above"][0] + TGT["below"][0])


def cp_value(key):
    f = case / "constant" / "caseParameters"
    m = re.search(r"^\s*" + key + r"\s+([-+0-9.eE]+)\s*;", f.read_text(), re.M) if f.exists() else None
    return float(m.group(1)) if m else None


x0, us = cp_value("arc_x0_m"), cp_value("travel_speed_m_s")
cx, cy, cz, V = (pw.read_field(case / "0" / n) for n in ("Cx", "Cy", "Cz", "V"))
if not (cx and V):
    sys.exit("need 0/Cx,Cy,Cz (writeCellCentres) and 0/V (writeCellVolumes)")
n = len(cx)


def spacing(vals):
    """sorted unique plane coordinates (um keys) and each plane's width (m)."""
    ks = sorted(set(vals)); w = {}
    for j, k in enumerate(ks):
        lo = ks[j - 1] if j else k - (ks[1] - ks[0])
        hi = ks[j + 1] if j + 1 < len(ks) else k + (ks[-1] - ks[-2])
        w[k] = (hi - lo) / 2 * 1e-6
    return ks, w


xk = [round(v * 1e6) for v in cx]; yk = [round(v * 1e6) for v in cy]
xs, dx = spacing(xk); ys, dy = spacing(yk)
up, down = {}, {}                       # (x, y) -> cell ids, ascending / descending z
for i in range(n):
    (up if cz[i] > 0 else down).setdefault((xk[i], yk[i]), []).append(i)
for c in up.values(): c.sort(key=lambda i: cz[i])
for c in down.values(): c.sort(key=lambda i: -cz[i])


def crown(col, A):
    """equivalent metal thickness (m) of the plate-connected column above z = 0:
    sum(alpha dz) up to and including the first cell with alpha < 0.5 (the
    interface cell). Exact for a sharp interface; metal above a gas gap
    (droplets in flight, ceiling spatter) is not counted."""
    h = 0.0
    for j, i in enumerate(col):
        lo = 0.0 if j == 0 else (cz[col[j - 1]] + cz[i]) / 2
        hi = 2 * cz[i] - lo
        h += A[i] * (hi - lo)
        if A[i] < 0.5:
            break
    return h


def depth(col, T, A, lev):
    """depth (m, positive) where metal T falls through lev, 0 if the top plate cell is not fused."""
    if A[col[0]] <= 0.5 or T[col[0]] < lev:
        return 0.0
    for a, b in zip(col, col[1:]):
        if T[b] < lev or A[b] <= 0.5:
            if A[b] <= 0.5:
                return -(cz[a] + cz[b]) / 2
            f = (T[a] - lev) / (T[a] - T[b])
            return -(cz[a] + f * (cz[b] - cz[a]))
    return -cz[col[-1]]


def plane_rows(T, A):
    rows = {}
    for x in xs:
        h = [crown(up.get((x, y), []), A) for y in ys]
        aal = sum(A[i] * V[i] for y in ys for i in up.get((x, y), [])) / dx[x]
        r = dict(x=x * 1e-3, crown=max(h) * 1e3, above=sum(hj * dy[y] for hj, y in zip(h, ys)) * 1e6,
                 aalpha=aal * 1e6)
        top = [T[down[(x, y)][0]] if A[down[(x, y)][0]] > 0.5 else pw.VOID for y in ys]
        for lev in LV:
            dd = [depth(down[(x, y)], T, A, lev) for y in ys]
            r[f"A{lev:g}"] = sum(d * dy[y] for d, y in zip(dd, ys)) * 1e6
            r[f"d{lev:g}"] = max(dd) * 1e3
            r[f"w{lev:g}"] = pw.width([y * 1e-6 for y in ys], top, lev)
        rows[x] = r
    return rows


times = sorted((float(d.name), d) for d in case.iterdir()
               if d.is_dir() and re.fullmatch(r"\d+(\.\d+)?", d.name)
               and float(d.name) > tmin and ((d / "T").exists() or (d / "T.gz").exists()))
want = flags.get("table")
print(f"  case {case.name}; isotherms {', '.join(f'{l:g}' for l in LV)} K; "
      f"arc x0 {x0*1e3:g} mm, U_S {us*1e3:g} mm/s")
print(f"  macrograph targets (setup doc sec. 17): crown {TGT['crown'][0]} +- {TGT['crown'][1]} mm, "
      f"A above {TGT['above'][0]} mm2, A fus {TGT['below'][0]} +- {TGT['below'][1]} mm2, "
      f"d/w {TGT['dw']:.3f}, dilution {100*TGT['dil']:.1f} %")
hdr = (f"  {'t':>5}  {'crown':>6} {'x':>6}  {'A above':>7} {'x':>6}  "
       + "  ".join(f"{'A fus@'+format(l,'g'):>11} {'x':>6} {'env':>6}" for l in LV)
       + "  " + "  ".join(f"{'w@'+format(l,'g'):>7} {'d':>6} {'d/w':>6} {'x':>6} {'d/w med':>7}" for l in LV))
print("\n" + hdr + "\n  " + "-" * (len(hdr) - 2))
Tenv = None
last = None
for t, d in times:
    T = pw.read_field(d / "T"); A = pw.read_field(d / "alpha.metal")
    if len(A) == 1: A = A * n
    Tm = [T[i] if A[i] > 0.5 else 0.0 for i in range(n)]
    Tenv = Tm if Tenv is None else [max(a, b) for a, b in zip(Tenv, Tm)]
    rows = plane_rows(T, A)
    env = plane_rows(Tenv, [1.0 if Tenv[i] > 0 else 0.0 for i in range(n)])
    pick = lambda key: max(rows.values(), key=lambda r: r[key])
    rc, ra = pick("crown"), pick("above")
    line = f"  {t:5.2f}  {rc['crown']:6.3f} {rc['x']:6.2f}  {ra['above']:7.2f} {ra['x']:6.2f}"
    for l in LV:
        rb = pick(f"A{l:g}"); eb = max(env.values(), key=lambda r: r[f"A{l:g}"])
        xs_ = f"{rb['x']:6.2f}" if rb[f'A{l:g}'] > 0 else f"{'-':>6}"
        line += f"  {rb[f'A{l:g}']:11.2f} {xs_} {eb[f'A{l:g}']:6.2f}"
    # d/w (user, 2026-12-10: THE primary diagnostic). In the plane of the
    # widest fusion at that isotherm, and the median over every plane at least
    # 80 % as wide (robust to which plane happens to be widest).
    for l in LV:
        rw = pick(f"w{l:g}"); wm = rw[f"w{l:g}"]
        if wm <= 0:
            line += f"  {0:7.3f} {'-':>6} {'-':>6} {'-':>6} {'-':>7}"; continue
        dev = sorted(r[f"d{l:g}"] / r[f"w{l:g}"] for r in rows.values() if r[f"w{l:g}"] >= 0.8 * wm)
        med = dev[len(dev) // 2] if len(dev) % 2 else 0.5 * (dev[len(dev) // 2 - 1] + dev[len(dev) // 2])
        line += f"  {wm:7.3f} {rw[f'd{l:g}']:6.3f} {rw[f'd{l:g}'] / wm:6.3f} {rw['x']:6.2f} {med:7.3f}"
    print(line)
    last = (t, d, rows, env)
    if want and abs(float(want) - t) < 1e-9:
        break

if last is None:
    sys.exit(0)                         # header only (no write yet, or --table before the first)
t, d, rows, env = last
ax = (x0 + us * t) * 1e3
print(f"\n  PER PLANE at t = {d.name} s (arc at x = {ax:.2f} mm; planes from the arc start"
      f" {x0*1e3:g} mm to 1 mm ahead of the arc). One plane per row: the ratios are"
      f" never mixed across planes.")
h = (f"  {'x':>6} {'crown':>6} {'A above':>7} {'A alpha':>7} "
     + " ".join(f"{'w@'+format(l,'g'):>7} {'d@'+format(l,'g'):>7} {'Afus@'+format(l,'g'):>9}" for l in LV)
     + f" {'d/w':>6} " + " ".join(f"{'dil@'+format(l,'g'):>8}" for l in LV) + f" {'Afus env':>8}")
print(h + "\n  " + "-" * (len(h) - 2))
for x in xs:
    r = rows[x]
    if not (x0 * 1e3 - 0.5 <= r["x"] <= ax + 1.0):
        continue
    w, dd = r[f"w{L1:g}"], r[f"d{L1:g}"]
    s = f"  {r['x']:6.2f} {r['crown']:6.3f} {r['above']:7.2f} {r['aalpha']:7.2f} "
    s += " ".join(f"{r[f'w{l:g}']:7.3f} {r[f'd{l:g}']:7.3f} {r[f'A{l:g}']:9.2f}" for l in LV)
    s += f" {dd / w if w > 0 else float('nan'):6.3f} "
    s += " ".join(f"{100*r[f'A{l:g}']/(r['above']+r[f'A{l:g}']) if r['above']+r[f'A{l:g}'] > 0 else float('nan'):7.1f}%"
                  for l in LV)
    s += f" {env[x][f'A{L1:g}']:8.2f}"
    print(s)
print(f"""
  crown    max over y of the plate-connected equivalent metal thickness above z = 0 (mm)
  A above  area under that profile (mm2); A alpha = sum(alpha V)/dx above z = 0,
           which also counts airborne droplets (deposit_area.py's A)
  w, d     width at the top plate layer and max depth at the isotherm, this plane
  Afus     fused metal area below z = 0 at the isotherm, CURRENT T (mm2)
  d/w      d@{L1:g} / w@{L1:g}, this plane; macrograph {TGT['dw']:.3f}
  dil      Afus / (A above + Afus), this plane; macrograph {100*TGT['dil']:.1f} %
  env      Afus from the max T over all saved writes up to t (lower bound on the
           peak: the solver writes no peak-temperature field)
  headline w@K d d/w x: width, depth and d/w in the plane of the widest fusion at K;
           d/w med: median d/w over every plane >= 80 % of that width""")
