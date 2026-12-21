#!/usr/bin/env python3
"""Is there electromagnetic stirring in the melt pool? (user question, 2026-12-22)

    python3 tools/stirring_check.py CASEDIR [--tmax=T] [--rmax=MM]

An axial field Bz crossed with the radially spreading welding current (J_r) gives an
AZIMUTHAL Lorentz force F_theta = -J_r Bz about the arc axis, which should spin the pool.
Without a field the model is mirror-symmetric in y (x-only decomposition), so the pool's
mean azimuthal velocity about the arc axis is zero up to round-off: u_theta(x,-y) = -u_theta(x,y).
A non-zero mean is the stirring signature; its size relative to the mean horizontal speed
says how much of the flow is rotation.

Per write t: arc axis at x_a = arc_x0 + U_S t (caseParameters), y = 0.
  pool     metal fraction > 0.5 and T >= the metal's liquidus (as the ExaCA recorder)
  u_theta  (-y u_x + (x - x_a) u_y) / r ; positive = counter-clockwise seen from above (+z)
  <u_th>   mean over pool cells (uniform 0.5 mm core: unweighted mean = volume mean)
  <|u_h|>  mean horizontal speed;  swirl = <u_th> / <|u_h|>
  <u_y>    mean cross-track velocity (0 by mirror symmetry without a field)
  y-asym   (N(y>0) - N(y<0)) / N, pool cells off the centreline
  F_th     mean azimuthal Lorentz force (arcLorentz, which includes B_applied), N/m3
  near     the same restricted to r < rmax (default 3 mm) from the arc axis
Read-only.
"""
import sys, re, math
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
_argv = sys.argv[1:]; sys.argv = sys.argv[:1]
import pool_width as pw

flags = dict(a[2:].split("=", 1) for a in _argv if a.startswith("--") and "=" in a)
case = Path([a for a in _argv if not a.startswith("--")][0]).resolve()
tmax = float(flags.get("tmax", "inf")); rmax = float(flags.get("rmax", "3")) * 1e-3


def param(key, f):
    m = re.search(r"^\s*" + key + r"\s+([-+0-9.eE]+)\s*;", f.read_text(), re.M)
    return float(m.group(1))


cp = case / "constant/caseParameters"
x0, us = param("arc_x0_m", cp), param("travel_speed_m_s", cp)
tp = re.sub(r"/\*.*?\*/", "", re.sub(r"//[^\n]*", "", (case / "constant/transportProperties").read_text()), flags=re.S)
TL = float(re.search(r"Tliquidus\s+([-+0-9.eE]+)\s*;", tp).group(1))
C = np.asarray(pw.read_field(case / "0/C"))
x, y = C[:, 0], C[:, 1]
Bm = re.search(r"^\s*B_applied_T\s+\(([^)]*)\)", cp.read_text(), re.M)
print(f"# {case.name}: B_applied {Bm.group(1) if Bm else '0 0 0'} T; arc x0 {x0*1e3:.2f} mm, U_S {us*1e3:.2f} mm/s; pool = alpha>0.5 & T>={TL:g} K; near = r<{rmax*1e3:g} mm")
print("#    t     N   <u_th>  <|u_h|>  swirl    <u_y>  y-asym |  near: N  <u_th>  <|u_h|>  swirl   <F_th>   <|F_h|>   (m/s, N/m3)")
times = sorted((d for d in case.iterdir() if re.fullmatch(r"[0-9.eE+-]+", d.name) and 0 < float(d.name) <= tmax + 1e-9
                and ((d / "U").exists() or (d / "U.gz").exists())), key=lambda d: float(d.name))
for d in times:
    t = float(d.name)
    T = np.asarray(pw.read_field(d / "T")); A = np.asarray(pw.read_field(d / "alpha.metal"))
    U = np.asarray(pw.read_field(d / "U")); F = pw.read_field(d / "arcLorentz")
    F = np.asarray(F) if F is not None else np.zeros_like(U)
    xa = x0 + us * t
    dx = x - xa; r = np.hypot(dx, y) + 1e-12
    pool = (A > 0.5) & (T >= TL)
    uth = (-y * U[:, 0] + dx * U[:, 1]) / r
    fth = (-y * F[:, 0] + dx * F[:, 1]) / r
    uh = np.hypot(U[:, 0], U[:, 1]); fh = np.hypot(F[:, 0], F[:, 1])
    out = f"{t:6.2f} {pool.sum():5d}"
    if pool.sum():
        out += (f" {uth[pool].mean():+8.4f} {uh[pool].mean():8.4f} {uth[pool].mean()/uh[pool].mean():+6.3f}"
                f" {U[pool,1].mean():+8.4f} {((y[pool]>1e-6).sum()-(y[pool]<-1e-6).sum())/pool.sum():+7.3f}")
        nr = pool & (r < rmax)
        if nr.sum():
            out += (f" | {nr.sum():5d} {uth[nr].mean():+8.4f} {uh[nr].mean():8.4f} {uth[nr].mean()/uh[nr].mean():+6.3f}"
                    f" {fth[nr].mean():+9.3g} {fh[nr].mean():9.3g}")
    print(out, flush=True)
