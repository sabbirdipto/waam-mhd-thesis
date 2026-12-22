#!/usr/bin/env python3
"""Solidification conditions at the TRAILING liquidus front from saved fields (user 2026-12-22: "compare the production
run and field off run of H13 and predict grain").

    python3 tools/front_gr.py CASEDIR [CASEDIR ...] [--t=1,1.5,2] [--tl=K] [--band=25] [--back=12]

The same method on every case, so cases with and without a per-step recorder compare like for like. Quasi-steady
moving source (arc at x_a = arc_x0 + U_S t, travelling +x): dT/dt = -U_S dT/dx, so behind the arc
  cr = U_S * dT/dx   (cooling where dT/dx > 0),   G = |grad T|,   R = cr / G = U_S cos(theta).
Front cells: metal (alpha > 0.5), |T - TL| <= band, x_a - back <= x <= x_a, dT/dx > 0. Gradients by np.gradient on the
structured cell-centre grid (uniform 0.5 mm in the pool). Reported as medians and quartiles, overall and by depth class
(top = deposit/upper pool z >= -0.5 mm, bottom = z < -0.5 mm; y>0 / y<0 sides). Read-only.

Derived, RELATIVE grain-scale indicators (absolute constants unknown for H13; ratios between cases are what is meant):
  G/R       morphology: higher = more columnar/cellular-stable (constitutional supercooling criterion)
  cr = G R  scale: secondary arm spacing lambda2 ~ cr^-n, n ~ 1/3;  primary spacing lambda1 ~ G^-1/2 R^-1/4 (Kurz-Fisher)
"""
import sys, re
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
_argv = sys.argv[1:]; sys.argv = sys.argv[:1]
import pool_width as pw

flags = dict(a[2:].split("=", 1) for a in _argv if a.startswith("--") and "=" in a)
cases = [Path(a).resolve() for a in _argv if not a.startswith("--")]
times = [float(t) for t in flags.get("t", "1,1.5,2").split(",")]
band = float(flags.get("band", "25")); back = float(flags.get("back", "12")) * 1e-3


def param(key, f):
    return float(re.search(r"^\s*" + key + r"\s+([-+0-9.eE]+)\s*;", f.read_text(), re.M).group(1))


def q(a):
    return np.percentile(a, [25, 50, 75]) if len(a) else (np.nan,) * 3


print(f"# front = metal, |T-TL| <= {band:g} K, within {back*1e3:g} mm behind the arc, dT/dx > 0; cr = U_S dT/dx; R = cr/G")
print(f"# {'case':38s} {'t':>4s} {'class':6s} {'n':>5s} {'cr K/s (q25 med q75)':>24s} {'G 1e4 K/m':>18s} {'R mm/s':>16s} {'G/R Ks/mm2':>10s}")
rows = {}
for c in cases:
    cp = c / "constant/caseParameters"
    us, x0 = param("travel_speed_m_s", cp), param("arc_x0_m", cp)
    tp = re.sub(r"/\*.*?\*/", "", re.sub(r"//[^\n]*", "", (c / "constant/transportProperties").read_text()), flags=re.S)
    TL = float(flags.get("tl", re.search(r"Tliquidus\s+([-+0-9.eE]+)\s*;", tp).group(1)))
    C = np.asarray(pw.read_field(c / "0/C"))
    xs, ix = np.unique(np.round(C[:, 0], 7), return_inverse=True)
    ys, iy = np.unique(np.round(C[:, 1], 7), return_inverse=True)
    zs, iz = np.unique(np.round(C[:, 2], 7), return_inverse=True)
    shape = (len(xs), len(ys), len(zs))
    for t in times:
        d = next((d for d in c.iterdir() if re.fullmatch(r"[0-9.eE+-]+", d.name) and abs(float(d.name) - t) < 1e-9), None)
        if d is None:
            continue
        T = np.zeros(shape); A = np.zeros(shape)
        T[ix, iy, iz] = pw.read_field(d / "T"); A[ix, iy, iz] = pw.read_field(d / "alpha.metal")
        gx, gy, gz = np.gradient(T, xs, ys, zs)
        G = np.sqrt(gx**2 + gy**2 + gz**2)
        X, Y, Z = np.meshgrid(xs, ys, zs, indexing="ij")
        xa = x0 + us * t
        f = (A > 0.5) & (np.abs(T - TL) <= band) & (X <= xa) & (X >= xa - back) & (gx > 0)
        cr = us * gx; R = cr / np.where(G > 0, G, np.nan)
        for cls, m in (("all", f), ("top", f & (Z >= -0.5e-3)), ("bottom", f & (Z < -0.5e-3)),
                       ("y>0", f & (Y > 1e-6)), ("y<0", f & (Y < -1e-6))):
            a_cr, a_G, a_R = cr[m], G[m], R[m]
            qc, qg, qr = q(a_cr), q(a_G / 1e4), q(a_R * 1e3)
            gr = np.median(a_G / np.maximum(a_R * 1e3, 1e-9)) / 1e3 if m.any() else np.nan   # K s / mm2
            rows[(c.name, t, cls)] = (m.sum(), qc[1], qg[1] * 1e4, qr[1], gr)
            print(f"  {c.name:38s} {t:4g} {cls:6s} {m.sum():5d} {qc[0]:7.0f} {qc[1]:7.0f} {qc[2]:7.0f} "
                  f"{qg[0]:5.2f} {qg[1]:5.2f} {qg[2]:5.2f} {qr[0]:5.2f} {qr[1]:5.2f} {qr[2]:5.2f} {gr:9.2f}")

if len(cases) == 2:
    a, b = cases[0].name, cases[1].name
    print(f"\n# {b} relative to {a} (medians), and implied RELATIVE grain-scale changes")
    print(f"#   t   class    cr      G      R     G/R   lambda2~cr^-1/3   lambda1~G^-1/2 R^-1/4")
    for t in times:
        for cls in ("all", "top", "bottom", "y>0", "y<0"):
            if (a, t, cls) in rows and (b, t, cls) in rows:
                ra, rb = rows[(a, t, cls)], rows[(b, t, cls)]
                rc, rg, rr, rgr = rb[1] / ra[1], rb[2] / ra[2], rb[3] / ra[3], rb[4] / ra[4]
                print(f"  {t:4g} {cls:6s} {100*(rc-1):+6.1f}% {100*(rg-1):+6.1f}% {100*(rr-1):+6.1f}% {100*(rgr-1):+6.1f}%"
                      f"   {100*(rc**(-1/3)-1):+6.1f}%          {100*(rg**-0.5*rr**-0.25-1):+6.1f}%")
