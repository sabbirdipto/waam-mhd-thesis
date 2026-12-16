#!/usr/bin/env python3
"""V2 checks for sec. 23.22.3, SCHEME C (mass enters at the liquidus behind a pool gate; cavity = H_d - mdot*h(T_liq)).
usage: v2check.py CASE [pinned|tracking|discrete]   (reconstructed writes + 0/Cx,Cy,Cz,V needed)"""
import re, sys, math
from pathlib import Path
sys.path.insert(0, "/home/sabbirdipto/thesis/tools")
import pool_width as pw
import numpy as np

case = Path(sys.argv[1]).resolve(); mode = sys.argv[2]
HD = 1648.208783
cx, cy, cz, V = (np.array(pw.read_field(case/"0"/n)) for n in ("Cx", "Cy", "Cz", "V"))
n = len(cx)
times = sorted((float(d.name), d) for d in case.iterdir()
               if d.is_dir() and re.fullmatch(r"\d+(\.\d+)?", d.name) and (d/"T").exists() and float(d.name) >= 2.0)
log = (case/"log.laserbeamFoam").read_text()
mC = re.search(r"Scheme C: h\(T_liq = ([0-9.e+-]+) K\) = ([0-9.e+-]+) J/kg.*?mass at the liquidus ([0-9.e+-]+) W; cylinder H_d - that = ([0-9.e+-]+) - ([0-9.e+-]+) = ([0-9.e+-]+) W", log)
if mC:
    TLIQ, HLIQ, PLIQ, PC = float(mC.group(1)), float(mC.group(2)), float(mC.group(3)), float(mC.group(6))
    print(f"scheme C (log): h(T_liq {TLIQ:g} K) = {HLIQ:.3f} J/kg; mass at T_liq {PLIQ:.6f} W; cylinder {PC:.6f} W; "
          f"sum {PLIQ+PC:.6f} vs H_d {HD} W (rel {(PLIQ+PC)/HD-1:+.2e})")
else:
    TLIQ, HLIQ, PLIQ, PC = None, None, None, HD
print(f"=== {case.name} ({mode}); writes {[t for t, _ in times]}")

# columns (x, y) sorted by z
key = np.round(cx*1e7).astype(np.int64)*100000 + np.round(cy*1e7).astype(np.int64)
cols = {}
for i in np.argsort(cz, kind="stable"):
    cols.setdefault(key[i], []).append(i)
dz = 0.5e-3

def field(d, name):
    f = d/name
    if not f.exists():
        return None
    v = pw.read_field(f)
    return np.array(v*n if len(v) == 1 else v, float)

a0 = field(times[0][1], "alpha.metal")
M0 = float(np.sum(a0*V))
for t, d in times:
    a = field(d, "alpha.metal"); T = field(d, "T"); q = field(d, "cavitySource"); s = field(d, "dropletMassSink")
    bad = [nm for nm, f in (("alpha", a), ("T", T), ("cav", q), ("sink", s)) if f is not None and not np.all(np.isfinite(f))]
    line = f"t {t:.3f}: alpha [{a.min():.3e}, {a.max():.12f}]  NaN/inf in {bad or 'none'}"
    dM = float(np.sum(a*V)) - M0
    line += f"  dSum(alpha V) {dM*1e9:.4f} mm3"
    if q is not None:
        P = float(np.sum(q*V)); line += f"  cavity field {P:.6f} W ({100*(P/PC-1):+.2e} % of the cylinder power {PC:.4f})"
    print(line)
    if q is not None and t > 2.0 + 1e-9:
        on = q > 0
        zc = cz[on]; xc = cx[on]
        w = q[on]*V[on]
        cen = (np.sum(w*xc)/np.sum(w), np.sum(w*cz[on])/np.sum(w))
        m = re.findall(r"^Time = ([0-9.e+-]+)$", log, re.M)
        axis = (-0.005 + 0.0083*t)
        print(f"     slab cells {on.sum()}, z of cell centres {zc.min()*1e3:.3f} .. {zc.max()*1e3:.3f} mm, "
              f"centroid x {cen[0]*1e3:.4f} mm (axis {axis*1e3:.4f}, offset {(cen[0]-axis)*1e3:+.4f}), z {cen[1]*1e3:.4f} mm, "
              f"metal fraction of the slab (q-weighted alpha) {np.sum(w*a[on])/np.sum(w):.6f}")
        # free surface per slab column vs slab top
        gaps, tops = [], []
        for k, c in cols.items():
            qc = q[c]
            if not np.any(qc > 0):
                continue
            zs = None
            for i in c:
                if a[i] < 0.5:
                    zs = (cz[i] - dz/2) + max(a[i], 0.0)*dz; break
            jj = [i for i in c if q[i] > 0]
            top = cz[jj[-1]] + dz/2; bot = cz[jj[0]] - dz/2
            gaps.append((zs if zs is not None else float("nan")) - top); tops.append((top, bot, zs))
        g = np.array(gaps)
        print(f"     per slab column: free surface z_s minus top face of the highest heated cell: "
              f"{np.nanmin(g)*1e3:+.3f} .. {np.nanmax(g)*1e3:+.3f} mm (tracking: within one cell, |gap| < 0.5; "
              f"pinned: top face 0 mm, gap = deposit height above the plate); "
              f"z_s range {np.nanmin([x[2] for x in tops])*1e3:.3f} .. {np.nanmax([x[2] for x in tops])*1e3:.3f} mm")
    if s is not None and t > 2.0 + 1e-9:
        on = s != 0
        print(f"     correction sink field at this write: {float(np.sum(s*V)):.4f} W in {on.sum()} cells")
        if on.any() and TLIQ:
            ax = -0.005 + 0.0083*t; dxa = (cx[on]-ax)*1e3; Tc = T[on]
            print(f"     receiving cells: ahead of the arc {np.mean(dxa>0)*100:.0f} %; T {Tc.min():.1f} .. {Tc.max():.1f} K; "
                  f"below T_liq {np.sum(Tc<TLIQ)} cells; x {dxa.min():+.2f} .. {dxa.max():+.2f} mm from the axis")

# log checks
cav = re.findall(r"^Cavity: ([0-9.e+-]+) W of ([0-9.e+-]+) W;.*?closure ([0-9.e+-]+), undelivered ([0-9.e+-]+) J", log, re.M | re.S)
cav = re.findall(r"^Cavity: ([0-9.e+-]+) W of ([0-9.e+-]+) W;", log, re.M)
clo = re.findall(r"closure ([0-9.e+-]+), undelivered ([0-9.e+-]+) J", log)
if cav:
    dev = max(abs(float(a)/PC - 1) for a, b in cav)
    print(f"log: {len(cav)} cavity lines, max |delivered/P_cyl - 1| = {dev:.2e}; closures {[c[0] for c in clo]}; undelivered {[c[1] for c in clo][-1]} J")
st = re.findall(r"step correction ([0-9.e+-]+) J \(carried at T_cell ([0-9.e+-]+) J, at T_liq ([0-9.e+-]+) J\), sink field ([0-9.e+-]+) J \(diff ([0-9.e+-]+) J\)", log)
if st:
    print("log: step correction vs sink field (J): " + "; ".join(f"{a} / {d} (diff {e}; at T_cell {b}, at T_liq {c})" for a, b, c, d, e in st))
co = re.findall(r"carry-over: steps ([0-9.e+-]+), placed none ([0-9.e+-]+), placed part ([0-9.e+-]+), volume placed late ([0-9.e+-]+) mm\^3 \(([0-9.e+-]+) % of placed\), max owed ([0-9.e+-]+) mm\^3", log)
fp = re.findall(r"molten footprint ([0-9.e+-]+) mm\^2 of the disc's ([0-9.e+-]+)", log)
for c, f in zip(co, fp):
    print(f"log carry-over: steps {c[0]}, none {c[1]}, part {c[2]}, late {c[3]} mm3 ({c[4]} % of placed), max owed {c[5]} mm3; molten footprint {f[0]} of {f[1]} mm2")
vol = re.findall(r"cumulative placed ([0-9.e+-]+) mm\^3; this run: placed \+ owed change ([0-9.e+-]+) mm\^3 vs Vdot\*\(t - t0\) ([0-9.e+-]+) mm\^3.*?placed alone ([0-9.e+-]+) mm\^3; crust: below solidus ([0-9.e+-]+) %, below liquidus ([0-9.e+-]+) %", log)
tt = re.findall(r"^Droplet mass TA: t=([0-9.e+-]+)", log, re.M)
for tv, v in zip(tt, vol):
    print(f"log t {float(tv):.5f}: placed+owed change {v[1]} vs Vdot*(t-t0) {v[2]} mm3 (rel {float(v[1])/float(v[2])-1:+.2e}); "
          f"placed this run {v[3]} mm3; crust below solidus {float(v[4]):.2f} %, below liquidus {float(v[5]):.2f} %")
en = re.findall(r"Droplet mass TA energy: carried ([0-9.e+-]+) J sink ([0-9.e+-]+) J gas ([0-9.e+-]+) J", log)
if en:
    c, k, g = map(float, en[-1])
    print(f"log: cumulative carried at T_cell {c:.6f} J, correction sink {k:.6f} J, net {c-k:.6f} J, argon destroyed {g:.6f} J")
    if vol and HLIQ:
        pl = float(re.findall(r"cumulative placed ([0-9.e+-]+) mm", log)[-1])*1e-9
        print(f"     net vs rho1*h(T_liq)*placed = {7800*HLIQ*pl:.6f} J (rel {(c-k)/(7800*HLIQ*pl)-1:+.2e}): the new metal carries exactly h(T_liq)")
cl = re.findall(r"scheme C: mass at T_liq ([0-9.e+-]+) W \(this run, placed\) \+ cylinder ([0-9.e+-]+) W = ([0-9.e+-]+) W vs H_d ([0-9.e+-]+) W \(rel ([0-9.e+-]+)\); due rate ([0-9.e+-]+) W", log)
if cl:
    a = cl[-1]
    print(f"log closure (placed this run, includes the inherited owed volume): {a[0]} + {a[1]} = {a[2]} vs H_d {a[3]} (rel {a[4]}); due rate {a[5]} W + cylinder = {float(a[5])+float(a[1]):.6f} W")
    if vol:
        v = vol[-1]; span_v = float(v[2])*1e-9
        tvals = re.findall(r"^Droplet mass TA: t=([0-9.e+-]+)", log, re.M)
        dt_run = float(tvals[-1]) - 2.0
        Pd = 7800*HLIQ*float(v[1])*1e-9/dt_run
        print(f"     supplied this run (placed + owed change {v[1]} mm3 over {dt_run:.5f} s): {Pd:.6f} W + cylinder {float(a[1]):.6f} = {Pd+float(a[1]):.6f} W (rel {(Pd+float(a[1]))/HD-1:+.2e} vs H_d)")
print("FATAL lines:", log.count("FATAL"), " nan in log:", len(re.findall(r"\bnan\b", log, re.I)))
