#!/usr/bin/env python3
"""R4 stage-1 r_b fit (setup doc sec. 23.23.3-23.23.4, PRE-REGISTERED 2026-12-18; written
before any R4 run existed).

    python3 tools/r4_fit.py [--t=2.0] TRAJ_rb1p5 TRAJ_rb2p5 TRAJ_rb3p5

Each TRAJ is a bead_trajectory.py output for one bracket run with the surface columns
(automatic for droplet_mass none), i.e. results/ou7b-2323-R4-rb*.traj.txt. The row at
t (default 2.0 s; the 23.21 window, planes 2.75/3.25/3.75 at that time) is read from each.
r_b of each run is taken from its case's caseParameters (the '# case' header line).

Fitting rule (fixed in 23.23.3):
  primary      piecewise-linear in r_b between the two runs that straddle the target;
  sensitivity  the quadratic through all three; |primary - quadratic| = interpolation unc.;
  target +-    mapped to r_b through the local (primary) slope;
  non-monotonic -> every crossing; outside the three runs' range -> 'outside [1.5, 3.5]',
  NO number (nothing is extrapolated; stage 1 stops there).
  Penetration 2.80 and fused area 10.08 (set B) are LOWER BOUNDS (Erratum 18): with the
  metric FALLING in r_b, the fitted r_b is an UPPER BOUND, labelled '<='; if the metric
  RISES with r_b the bound flips to '>=' and that is printed.
Erratum 19 test (23.23.4): penetration interpolated at the WIDTH-fitted r_b (primary: set A
surface 7.66; secondary: set B 7.42 surface, 7.10 at 0.25 mm); CONSISTENT WITH Ou's over-
prediction if d > 3.00, NOT CONSISTENT if d < 2.80, INDETERMINATE between.
Crown and deposit area are NOT comparable (no deposit exists): never reported.
"""
import re
import sys
from pathlib import Path

import numpy as np

flags = dict(a[2:].split("=", 1) for a in sys.argv[1:] if a.startswith("--") and "=" in a)
files = [Path(a) for a in sys.argv[1:] if not a.startswith("--")]
TQ = float(flags.get("t", "2.0"))
CASES = Path(__file__).resolve().parent.parent/"cases"/"ou-steel"

runs = []
for f in files:
    txt = f.read_text()
    case = re.search(r"^# case (\S+);", txt, re.M).group(1)
    cp = (CASES/case/"constant"/"caseParameters").read_text()
    rb = float(re.search(r"^\s*arc_rb_m\s+([-+0-9.eE]+)\s*;", cp, re.M).group(1))*1e3
    row = None
    for ln in txt.splitlines():
        p = ln.split()
        if ln.startswith("  ") and len(p) >= 15 and abs(float(p[0]) - TQ) < 1e-6:
            row = p
    if row is None:
        sys.exit(f"{f}: no row at t = {TQ}")
    # t arcx win1 .. win2 mm w d Afus crownE AabE d/w ff w0.75 w_surf offset
    tail = [float(v) for v in row[-10:]]   # the last 10 tokens (the window may be 1 or 2 tokens)
    w, d, A, w2, ws, off = tail[0], tail[1], tail[2], tail[7], tail[8], tail[9]
    runs.append(dict(case=case, rb=rb, w=w, ws=ws, off=off, d=d, A=A, w2=w2))
runs.sort(key=lambda r: r["rb"])
rb = np.array([r["rb"] for r in runs])
print(f"# R4 stage-1 fit at t = {TQ:g} s, window planes 2.75/3.25/3.75, 1585 K envelope")
print(f"# {'case':16s} {'r_b':>5} {'w0.25':>7} {'w0.75':>7} {'w_surf':>7} {'offset':>7} {'d':>7} {'A fus':>7}")
for r in runs:
    print(f"  {r['case']:16s} {r['rb']:5.2f} {r['w']:7.3f} {r['w2']:7.3f} {r['ws']:7.3f} {r['off']:7.3f} {r['d']:7.3f} {r['A']:7.3f}")
print("# crown and deposit area: NOT COMPARABLE (droplet_mass none: no deposit exists)\n")


def fit(key, target, unc):
    y = np.array([r[key] for r in runs])
    if np.any(~np.isfinite(y)):
        return dict(txt="not clean (surface width nan in a run)", val=None)
    out = []
    for i in range(len(rb) - 1):
        y0, y1 = y[i], y[i + 1]
        if (y0 - target)*(y1 - target) <= 0 and y0 != y1:
            s = (y1 - y0)/(rb[i + 1] - rb[i])
            x = rb[i] + (target - y0)/s
            out.append((x, s))
    if not out:
        falling = y[0] > y[-1]
        need_bigger = (target < min(y)) == falling   # falling metric + target below all -> larger r_b
        side = "above" if need_bigger else "below"
        lo, hi = min(y), max(y)
        return dict(txt=f"OUTSIDE [{rb[0]:g}, {rb[-1]:g}] (runs span {lo:.3f}-{hi:.3f}, target {target:g}; "
                        f"the fit lies {side} the bracket); NO number", val=None, side=side, falling=falling)
    c = np.polyfit(rb, y, 2)
    res = []
    for x, s in out:
        roots = np.roots([c[0], c[1], c[2] - target])
        roots = [z.real for z in roots if abs(z.imag) < 1e-9 and rb[0] - 0.5 <= z.real <= rb[-1] + 0.5]
        q = min(roots, key=lambda z: abs(z - x)) if roots else float("nan")
        res.append(dict(x=x, slope=s, quad=q, interp=abs(q - x), targ=abs(unc/s)))
    return dict(val=res, rising=res[0]["slope"] > 0)


TARGETS = [  # set, metric label, key, target, +-, plane, bound?
    ("A", "width", "ws", 7.66, 0.05, "surface (extrap.)", False),
    ("A", "penetration", "d", 3.12, 0.05, "-", False),
    ("A", "fused area", "A", 12.60, 0.44, "-", False),
    ("B", "width", "ws", 7.42, 0.10, "surface (extrap.)", False),
    ("B", "width", "w", 7.10, 0.12, "0.25 mm plane", False),
    ("B", "penetration", "d", 2.80, 0.20, "-", True),
    ("B", "fused area", "A", 10.08, 0.35, "-", True),
]
fits = {}
print(f"# {'set':3} {'metric':12} {'target':>8} {'plane':18} fitted r_b (mm)")
for st, lab, key, tg, un, plane, bound in TARGETS:
    f = fit(key, tg, un)
    fits[(st, lab, plane)] = f
    if f["val"] is None:
        cell = f["txt"]
        if bound and "side" in f:
            # lower-bound target: the r_b bound is '<= x' (falling metric) or '>= x' (rising)
            if f["falling"]:
                cell += ("   [BOUND r_b <= (a value above 3.5): EVERY bracket r_b satisfies it]" if f["side"] == "above"
                         else "   [BOUND r_b <= (a value below 1.5): NO bracket r_b satisfies it]")
            else:
                cell += ("   [BOUND r_b >= (a value below 1.5): EVERY bracket r_b satisfies it]" if f["side"] == "below"
                         else "   [BOUND r_b >= (a value above 3.5): NO bracket r_b satisfies it]")
    else:
        cells = []
        for v in f["val"]:
            mark = ""
            if bound:
                mark = "<= " if v["slope"] < 0 else ">= "
            cells.append(f"{mark}{v['x']:.3f} (+-{v['targ']:.3f} target, +-{v['interp']:.3f} interp.; "
                         f"quadratic {v['quad']:.3f}; slope {v['slope']:+.3f}/mm)")
        cell = " | ".join(cells) + ("   [UPPER/LOWER BOUND: target is a lower bound, Erratum 18]" if bound else "")
    print(f"  {st:3} {lab:12} {tg:8.2f} {plane:18} {cell}")


def d_at(x):
    y = np.array([r["d"] for r in runs])
    return float(np.interp(x, rb, y)), float(np.polyval(np.polyfit(rb, y, 2), x))


print("\n# Erratum 19 test: penetration at the WIDTH-fitted r_b (CONSISTENT if d > 3.00; NOT if d < 2.80)")
for key, name in ((("A", "width", "surface (extrap.)"), "PRIMARY set A 7.66 surface"),
                  (("B", "width", "surface (extrap.)"), "secondary set B 7.42 surface"),
                  (("B", "width", "0.25 mm plane"), "secondary set B 7.10 at 0.25 mm")):
    f = fits[key]
    if f["val"] is None:
        print(f"  {name}: width fit unavailable ({f['txt']}); test NOT READ")
        continue
    for v in f["val"]:
        d, dq = d_at(v["x"])
        verdict = ("CONSISTENT WITH" if d > 3.00 else "NOT CONSISTENT WITH" if d < 2.80 else "INDETERMINATE vs")
        print(f"  {name}: r_b {v['x']:.3f} -> d {d:.3f} mm (quadratic {dq:.3f}); vs macrograph 2.80 (LB) "
              f"{(d/2.80 - 1)*100:+.1f} %, vs Ou 3.12 {(d/3.12 - 1)*100:+.1f} %: {verdict} Ou's over-prediction")
print("\n# Limits: 7b's 2.80 is a LOWER BOUND, so R4 can only be CONSISTENT with an over-prediction; R4 has no mass-added "
      "twin, so the melting surplus is not separated from solver, mesh, plate and single material. Set-B fits carry the "
      "+16.1 % H_d bias (112.3 vs ~96.7 mm/s; a 265.4 W surface-to-cylinder partition shift), not measured in stage 1.")
