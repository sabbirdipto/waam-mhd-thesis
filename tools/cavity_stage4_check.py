#!/usr/bin/env python3
"""Stage 4 field checks, per write time, for one or more cases (option C vs smoke5).

  st4check.py CASE [CASE ...]     (each needs 0/C and 0/V from postProcess)

Per write: max T; metal ABOVE the original plate top (z > 0, alpha > 0.5) -- the
deposit, where injected 1725 K metal lives -- its volume, min T, the volume that is
MUSHY (eps1 < 0.99, i.e. Darcy-damped: at 1.6e11 even 1 % solid gives ~5 mm/s
terminal) and mean |U| in it; liquid volume (eps1 > 0.5, alpha > 0.5) anywhere;
cavitySource integral and centroid where present.
H13: Tsolidus 1585, Tliquidus 1725 (= droplet_T_inject_K: the injected spheres sit
exactly at the liquidus edge).
"""
import gzip, re, sys
import numpy as np
from pathlib import Path

def rd(p):
    p = Path(p)
    if not p.exists():
        p = Path(str(p) + ".gz")
        if not p.exists():
            return None
    t = (gzip.open(p).read() if p.suffix == ".gz" else p.read_bytes()).decode()
    m = re.search(r"internalField\s+nonuniform\s+List<(\w+)>\s*\n?(\d+)\s*\n?\(", t)
    if not m:
        m2 = re.search(r"internalField\s+uniform\s+([^;]+);", t)
        return ("uniform", m2.group(1)) if m2 else None
    n = int(m.group(2)); body = t[m.end():]
    if m.group(1) == "vector":
        v = re.findall(r"\(([^()]+)\)", body)[:n]
        return np.array([list(map(float, s.split())) for s in v])
    return np.array(body.split(")")[0].split(), float)[:n]

for case in map(Path, sys.argv[1:]):
    C = rd(case / "0/C"); V = rd(case / "0/V")
    print(f"\n=== {case.name}")
    print(f"  {'t':>5} {'Tmax':>6} | {'dep mm3':>7} {'Tmin dep':>8} {'mush mm3':>8} {'mush%':>6} "
          f"{'|U| mush':>8} {'|U| dep':>8} | {'liq mm3':>7} | {'cav W':>7} {'cav z mm':>8} {'cav x mm':>8}")
    times = sorted((float(p.name), p) for p in case.iterdir()
                   if re.fullmatch(r"[0-9.]+(e-?[0-9]+)?", p.name) and float(p.name) > 0)
    for t, p in times:
        T = rd(p / "T"); a = rd(p / "alpha.metal"); e = rd(p / "epsilon1"); U = rd(p / "U")
        if any(not isinstance(x, np.ndarray) for x in (T, a, e, U)):
            continue
        dep = (a > 0.5) & (C[:, 2] > 0.0)
        mush = dep & (e < 0.99)
        Um = np.linalg.norm(U, axis=1)
        vd, vm = V[dep].sum()*1e9, V[mush].sum()*1e9
        liq = (a > 0.5) & (e > 0.5)
        q = rd(p / "cavitySource")
        if isinstance(q, np.ndarray) and q.sum() > 0:
            w = q*V; cav = f"{w.sum():7.2f} {np.sum(w*C[:,2])/w.sum()*1e3:8.3f} {np.sum(w*C[:,0])/w.sum()*1e3:8.3f}"
        else:
            cav = f"{'-':>7} {'-':>8} {'-':>8}"
        print(f"  {t:5.2f} {T.max():6.0f} | {vd:7.2f} {T[dep].min() if dep.any() else 0:8.0f} {vm:8.2f} "
              f"{100*vm/vd if vd else 0:6.1f} {Um[mush].mean()*1e3 if mush.any() else 0:8.2f} "
              f"{Um[dep].mean()*1e3 if dep.any() else 0:8.2f} | {V[liq].sum()*1e9:7.2f} | {cav}")
    print("  (|U| in mm/s; dep = metal above z = 0; mush = dep with eps1 < 0.99)")
