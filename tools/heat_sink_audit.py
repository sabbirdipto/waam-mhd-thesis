#!/usr/bin/env python3
"""Heat-sink audit of a finished Ou-steel run (setup doc sec. 23.13). READ-ONLY.

    cd <case>; python3 ~/thesis/tools/heat_sink_audit.py [--x0=-5] [--U=8.3]

QUESTION (user, 2026-12-12). The 1585 K fused-area envelope never plateaus along the
track while the deposit does. Is the (small, near-adiabatic) substrate saturating and
preheating itself?

WHAT IT PRINTS
  1. PRE-ARC plate temperature: at every write, T at (x_arc + 5 mm, y = 0, z = -2 mm),
     trilinear in the cell-centre grid, i.e. the plate 5 mm ahead of the arc. The plane
     it belongs to is x = x_arc + 5, so it is the temperature of plane x "when the arc
     was 5 mm short of it". Also at z = -0.25 / -3.75 mm and the y-mean of the plate
     (z < 0) at that x, the background the arc is about to meet.
  2. BOUNDARY REACH: per write, max and area-mean T of each wall patch (plate and gas
     parts of farField separately; plateEnds x-min / x-max separately; substrateBottom),
     cumulative energy through each patch (h (T_face - Ta) |Sf| for walls; argon
     advection + conduction + metal enthalpy for inlet/outlet, exactly as energy_audit);
     plate mass fraction above 310 K; sqrt(alpha t).
  3. LEDGER at the last write: inputs, stored energy split into plate cells (z < 0) ever
     melted (cell-wise envelope >= 1585 K) / never melted, deposit (metal at z >= 0) and
     gas; interface losses split convection / radiation / evaporation; each patch;
     residual. Mean temperature rise of the never-melted plate per write.
The stored energy and every loss term are energy_audit.py's own definitions (imported),
so the total residual must reproduce energy_audit's: that is the verification.
"""
import math, os, re, sys
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import energy_audit as ea                                   # noqa: E402

flags = dict(a[2:].split("=", 1) for a in sys.argv[1:] if a.startswith("--") and "=" in a)
X0 = float(flags.get("x0", "-5")) * 1e-3
U = float(flags.get("U", "8.3")) * 1e-3
TFUS = float(flags.get("tfus", "1585"))
CASE = ea.CASE


def main():
    d, walls = ea.read_props()
    cS, cL, Ts, Tl = d["cp1"]
    cS, cL = np.polynomial.Polynomial(cS), np.polynomial.Polynomial(cL)

    def cp1(T):
        eL = np.clip((np.asarray(T, float) - Ts)/(Tl - Ts), 0.0, 1.0)
        return eL*cL(T) + (1.0 - eL)*cS(T)
    Tg = np.arange(100.0, 6000.0, 0.05)
    cg = cp1(Tg)
    Ig = np.concatenate([[0.0], np.cumsum(0.5*(cg[1:] + cg[:-1])*np.diff(Tg))])
    P1 = lambda T: np.interp(T, Tg, Ig)
    cp2, TR = d["cp2"][0], d["TRef"]
    Sf, Cf, own, nei, patches = ea.mesh()
    nI = len(nei)
    z0 = CASE/"0"
    V = ea.internal(ea.slurp(z0/"V"), 1)
    n = len(V)
    C = np.stack([ea.internal(ea.slurp(z0/c), n) for c in ("Cx", "Cy", "Cz")], axis=1)
    magSf = np.linalg.norm(Sf, axis=1)
    nf = Sf/magSf[:, None]
    o, nb = own[:nI], nei
    wgt = np.einsum("ij,ij->i", nf[:nI], C[nb] - Cf[:nI]) / np.einsum("ij,ij->i", nf[:nI], C[nb] - C[o])
    # structured index (blockMesh hex, graded): unique centre coordinates per axis
    ax = [np.unique(np.round(C[:, i], 7)) for i in range(3)]
    idx = [np.searchsorted(ax[i], np.round(C[:, i], 7)) for i in range(3)]
    shape = tuple(len(a) for a in ax)
    assert shape[0]*shape[1]*shape[2] == n, f"not a structured grid: {shape} vs {n}"

    def grid(f):
        g = np.empty(shape)
        g[idx[0], idx[1], idx[2]] = f
        return g

    def tri(g, x, y, z):
        out = 0.0
        ws = []
        for i, v in enumerate((x, y, z)):
            a = ax[i]
            k = int(np.clip(np.searchsorted(a, v) - 1, 0, len(a) - 2))
            f = float(np.clip((v - a[k])/(a[k + 1] - a[k]), 0.0, 1.0))
            ws.append(((k, 1 - f), (k + 1, f)))
        for (i, wi) in ws[0]:
            for (j, wj) in ws[1]:
                for (k, wk) in ws[2]:
                    out += wi*wj*wk*g[i, j, k]
        return out

    plate = C[:, 2] < 0.0
    times = sorted((float(p.name), p) for p in CASE.iterdir()
                   if p.is_dir() and re.fullmatch(r"[0-9.]+", p.name)
                   and ((p/"T").exists() or (p/"T.gz").exists()))
    print(f"  case {CASE.name}: {len(times)} writes {times[0][0]:g}..{times[-1][0]:g} s; grid {shape} = {n} cells")
    print(f"  domain x {ax[0][0]*1e3 - 0.25:.2f}..{ax[0][-1]*1e3 + 0.25:.2f} mm (centres {ax[0][0]*1e3:.3f}..{ax[0][-1]*1e3:.3f}), "
          f"y {ax[1][0]*1e3:.3f}..{ax[1][-1]*1e3:.3f}, z {ax[2][0]*1e3:.3f}..{ax[2][-1]*1e3:.3f} (cell centres)")
    Vp = float(np.sum(V[plate]))
    print(f"  plate (z < 0) volume {Vp*1e9:.1f} mm3 = {Vp*d['rho1']:.4f} kg at rho {d['rho1']:g}")
    # wall/patch face masks
    pmask = {}
    for wname in patches:
        s, k = patches[wname]
        zf = Cf[s:s+k, 2]
        xf = Cf[s:s+k, 0]
        if wname == "farField":
            pmask["farField plate"] = (wname, zf < 0)
            pmask["farField gas"] = (wname, zf >= 0)
        elif wname == "plateEnds":
            pmask["plateEnds x-min"] = (wname, xf < 0)
            pmask["plateEnds x-max"] = (wname, xf > 0)
        else:
            pmask[wname] = (wname, np.ones(k, bool))

    Tenv = np.full(n, -1.0)
    pre, bnd, wake = [], [], []
    WAKE = ((6, 0, -2), (9, 0, -2), (12, 0, -2), (9, 0, -3.75), (9, 6, -2), (9, 9, -2), (9, 12, -2))
    cum = {}
    prev = None
    cum_arc = 0.0
    E0 = None
    for t, p in times:
        Ttxt = ea.slurp(p/"T")
        T = ea.internal(Ttxt, n)
        a = np.clip(ea.internal(ea.slurp(p/"alpha.metal"), n), 0.0, 1.0)
        e1t = ea.slurp(p/"epsilon1")
        e1 = ea.internal(e1t, n) if e1t else np.zeros(n)
        Tenv = np.maximum(Tenv, np.where(a > 0.5, T, -1.0))
        rho = a*d["rho1"] + (1 - a)*d["rho2"]
        lat = a*d["rho1"]*d["L1"]*e1                                   # LATENT=alpha
        emet = V*(a*d["rho1"]*(P1(T) - P1(TR)) + lat)
        egas = V*(1 - a)*d["rho2"]*cp2*(T - TR)
        E = float(np.sum(emet + egas))
        if E0 is None:
            E0 = E
        # ---- 1. pre-arc samples
        xa = X0 + U*t
        g = grid(T)
        xs = xa + 5e-3
        Tm2 = tri(g, xs, 0.0, -2e-3)
        Ts0 = tri(g, xs, 0.0, -0.25e-3)
        Tbot = tri(g, xs, 0.0, -3.75e-3)
        # y-mean of the plate at x_s (z < 0, metal), the background
        ix = int(np.clip(np.searchsorted(ax[0], xs) - 1, 0, shape[0] - 2))
        fx = (xs - ax[0][ix])/(ax[0][ix + 1] - ax[0][ix])
        gV = grid(V)
        kz = ax[2] < 0
        Tsec = []
        for ii in (ix, ix + 1):
            Tsec.append(float(np.sum((g[ii][:, kz]*gV[ii][:, kz]))/np.sum(gV[ii][:, kz])))
        Tymean = (1 - fx)*Tsec[0] + fx*Tsec[1]
        Tside = tri(g, xa, 12e-3, -2e-3)
        pre.append((t, xa*1e3, xs*1e3, Tm2, Ts0, Tbot, Tymean, Tside))
        # 1b (diagnostic, not in the rule): the WAKE in the arc's frame, where the depth
        # envelope is set (depth peaks ~6-9 mm behind the arc, sec. 23.12)
        wake.append((t, xa*1e3) + tuple(tri(g, xa - db*1e-3, yb*1e-3, zb*1e-3)
                                         for db, yb, zb in WAKE))
        # ---- 2. boundary patches
        row = {}
        for lab, (wname, m) in pmask.items():
            s, k = patches[wname]
            Tb = ea.patch_value(Ttxt, wname, k)
            if Tb is None:
                Tb = T[own[s:s+k]]
            A = magSf[s:s+k][m]
            row[lab] = (float(np.max(Tb[m])) if m.any() else float("nan"),
                        float(np.sum(Tb[m]*A)/np.sum(A)) if m.any() else float("nan"))
        # power through each patch
        Pp = {}
        for wname, (h, Ta) in walls.items():
            s, k = patches[wname]
            Tb = ea.patch_value(Ttxt, wname, k)
            q = h*(Tb - Ta)*magSf[s:s+k]
            for lab, (wn, m) in pmask.items():
                if wn == wname:
                    Pp[lab] = float(np.sum(q[m]))
        ftxt = ea.slurp(p/"phi")
        ktxt = ea.slurp(p/"kappa")
        kap = ea.internal(ktxt, n) if ktxt else None
        for pname in ("inlet", "outlet"):
            s, k = patches[pname]
            oc = own[s:s+k]
            Tb = ea.patch_value(Ttxt, pname, k)
            q = np.zeros(k)
            if ftxt:
                ph = ea.patch_value(ftxt, pname, k)
                q += ph*d["rho2"]*cp2*(Tb - TR)
                php = np.maximum(ph, 0.0)
                hm = (P1(T[oc]) - P1(TR)) + d["L1"]*np.where(a[oc] > 0.05, e1[oc], 0.0)
                q += php*a[oc]*d["rho1"]*hm
            if kap is not None:
                dn = np.abs(np.einsum("ij,ij->i", nf[s:s+k], Cf[s:s+k] - C[oc]))
                q += kap[oc]*(T[oc] - Tb)/dn*magSf[s:s+k]
            Pp[pname] = float(np.sum(q))
        # interface: convection / radiation / evaporation, energy_audit's exact terms
        atxt = ea.slurp(p/"alpha.metal")
        af = np.empty(len(own))
        af[:nI] = wgt*a[o] + (1 - wgt)*a[nb]
        for pname, (s, k) in patches.items():
            bv = ea.patch_value(atxt, pname, k)
            af[s:s+k] = bv if bv is not None else a[own[s:s+k]]
        G = np.zeros((n, 3))
        np.add.at(G, own, af[:, None]*Sf)
        np.add.at(G, nb, -af[:nI, None]*Sf[:nI])
        G /= V[:, None]
        mg = np.linalg.norm(G, axis=1)
        cpm = a*cp1(T) + (1 - a)*cp2
        damp = 2*rho*cpm/(d["rho1"]*cp1(T) + d["rho2"]*cp2)
        em = e1*d["emL"] + (1 - e1)*d["emS"]
        qv = ea.slurp(p/"Qv")
        Qv = ea.internal(qv, n) if qv else 0.0
        Pp["iface convection"] = float(np.sum(d["hconv"]*(T - TR)*mg*damp*V))
        Pp["iface radiation"] = float(np.sum(ea.SB*em*(T**4 - TR**4)*mg*damp*V))
        Pp["iface evaporation"] = float(np.sum(Qv*mg*damp*V)) if qv else 0.0
        arcf = ea.slurp(p/"arcSource")
        P_arc = float(np.sum(ea.internal(arcf, n)*V)) if arcf else float("nan")
        if prev is not None:
            dt = t - prev[0]
            pa0 = prev[1] if math.isfinite(prev[1]) else P_arc
            cum_arc += 0.5*(P_arc + pa0)*dt
            for kk, v in Pp.items():
                cum[kk] = cum.get(kk, 0.0) + 0.5*(v + prev[2].get(kk, v))*dt
        else:
            for kk in Pp:
                cum[kk] = 0.0
        prev = (t, P_arc, Pp)
        # plate mass fraction above 310 K; never-melted plate mean T
        mp = V*a*d["rho1"]
        pl = plate & (a > 0.5)
        frac310 = float(np.sum(mp[pl & (T > 310.0)])/np.sum(mp[pl]))
        bnd.append((t, row, dict(Pp), dict(cum), frac310, cum_arc, E - E0))
        last = dict(t=t, T=T, a=a, emet=emet, egas=egas, E=E)
    # ---------------------------------------------------------------- output
    print("\n  1. PRE-ARC PLATE TEMPERATURE: at each write, the plate 5 mm AHEAD of the arc (= plane x when the arc "
          "was 5 mm short of it)")
    print(f"  {'t':>6} {'x_arc':>7} {'x plane':>8} {'T z-2':>7} {'T z-.25':>8} {'T z-3.75':>9} {'T y-mean':>9} "
          f"{'T side':>7}")
    print(f"  {'s':>6} {'mm':>7} {'mm':>8} {'K':>7} {'K':>8} {'K':>9} {'K':>9} {'K':>7}")
    for t, xa, xs, a1, a2, a3, a4, a5 in pre:
        print(f"  {t:6.3f} {xa:7.2f} {xs:8.2f} {a1:7.1f} {a2:8.1f} {a3:9.1f} {a4:9.1f} {a5:7.1f}")
    print("  T y-mean: volume mean of the plate cross-section (z < 0) at that x; T side: at the ARC's x, "
          "y = 12 mm, z = -2 mm")
    print("\n  1b. WAKE (diagnostic, outside the decision rule): T in the arc's frame at (d mm behind, y, z)")
    print("  " + f"{'t':>6} {'x_arc':>7} " + " ".join(f"{f'{db}b y{yb} z{zb}':>14}" for db, yb, zb in WAKE))
    for r in wake:
        if abs(r[0]*10 - round(r[0]*10)) < 1e-6 or r[0] == wake[-1][0]:
            print("  " + f"{r[0]:6.3f} {r[1]:7.2f} " + " ".join(f"{v:14.1f}" for v in r[2:]))
    print("\n  2. BOUNDARY PATCHES: max / area-mean face T (K)")
    labs = list(bnd[0][1].keys())
    print("  " + f"{'t':>6} " + " ".join(f"{l[:16]:>17}" for l in labs) + f" {'plate>310K':>10}")
    for t, row, Pp, cm, f310, ca, dE in bnd:
        print("  " + f"{t:6.3f} " + " ".join(f"{row[l][0]:8.1f}/{row[l][1]:8.1f}" for l in labs) + f" {100*f310:9.1f}%")
    print("\n  2b. POWER through each patch (W, + = leaving) and CUMULATIVE energy (J)")
    keys = list(bnd[-1][2].keys())
    print("  " + f"{'t':>6} " + " ".join(f"{k[:14]:>15}" for k in keys))
    for t, row, Pp, cm, f310, ca, dE in bnd:
        if abs(t*10 - round(t*10)) < 1e-6 or t == bnd[-1][0]:
            print("  " + f"{t:6.3f} " + " ".join(f"{Pp[k]:7.2f}/{cm[k]:7.1f}" for k in keys))
    # ---- 3. ledger
    t, T, a = last["t"], last["T"], last["a"]
    drops = ea.droplet_energy_log()
    Jd = drops[-1][1] if drops else 0.0
    for td, cj in drops:
        if td <= t + 1e-12:
            Jd = cj
    ca = bnd[-1][5]
    cm = bnd[-1][3]
    cin = ca + Jd
    melted = plate & (Tenv >= TFUS)
    never = plate & (Tenv < TFUS) & (Tenv >= 0)
    dep = (~plate)
    E_pm = float(np.sum(last["emet"][melted]))
    E_pn = float(np.sum(last["emet"][never]))
    E_dep = float(np.sum(last["emet"][dep]))
    E_gas = float(np.sum(last["egas"]))
    E_rest = float(np.sum(last["emet"][plate & ~melted & ~never]))
    # E0 reference: initial stored energy (plate at TRef -> ~0)
    dE = bnd[-1][6]
    lost = sum(cm.values())
    res = dE - (cin - lost)
    print(f"\n  3. ENERGY LEDGER at t = {t:g} s (stored relative to TRef {TR:g} K; t = 0 stored = {E0:.2f} J)")
    print(f"     IN   arc (arcSource, integrated)      {ca:10.1f} J")
    print(f"          droplets (log, solver's own H)   {Jd:10.1f} J")
    print(f"          total                            {cin:10.1f} J   (I U eta x t = {200*22*0.77*t:.1f} J nominal)")
    print(f"     STORED plate ever melted (env >= {TFUS:g}) {E_pm:9.1f} J  in {np.sum(V[melted])*1e9:8.1f} mm3")
    print(f"            plate never melted             {E_pn:10.1f} J  in {np.sum(V[never])*1e9:8.1f} mm3")
    if E_rest:
        print(f"            plate cells never metal        {E_rest:10.1f} J")
    print(f"            deposit (metal, z >= 0)        {E_dep:10.1f} J")
    print(f"            gas                            {E_gas:10.1f} J")
    print(f"            change since t = 0             {dE:10.1f} J")
    for k in keys:
        print(f"     OUT  {k:<32} {cm[k]:10.1f} J")
    print(f"          total out                        {lost:10.1f} J")
    print(f"     RESIDUAL dE - (in - out)              {res:10.1f} J = {100*res/cin:.2f} % of input "
          f"(energy_audit's definition)")
    # never-melted plate mean T rise, history needs per-write T: recompute cheaply
    print(f"\n  never-melted plate (envelope < {TFUS:g} K at t = {t:g}): mass-mean T rise per write")
    mp = V*d["rho1"]
    for tt, p in times:
        if abs(tt*10 - round(tt*10)) < 1e-6 or tt == times[-1][0] or tt in (1.0, 2.0, 3.0):
            Tt = ea.internal(ea.slurp(p/"T"), n)
            mT = float(np.sum(mp[never]*Tt[never])/np.sum(mp[never]))
            print(f"    t {tt:6.3f}  mean T {mT:7.1f} K  rise {mT - 300:6.1f} K")
    # diffusion length
    tp = (CASE/"constant"/"transportProperties").read_text()
    kS = np.polynomial.Polynomial(np.array(re.search(r"poly_kappa_solid\s*\(([^)]*)\)", tp).group(1).split(), float))
    for Tk in (300.0, 600.0, 900.0, 1200.0):
        k = float(kS(Tk))
        al = k/(d["rho1"]*float(cp1(Tk)))
        print(f"  alpha(H13 solid, {Tk:g} K) = {k:.2f}/({d['rho1']:g} x {float(cp1(Tk)):.0f}) = {al:.3e} m2/s; "
              f"sqrt(alpha t) at {t:g} s = {1e3*math.sqrt(al*t):.2f} mm, 2 sqrt(alpha t) = {2e3*math.sqrt(al*t):.2f} mm")


if __name__ == "__main__":
    main()
