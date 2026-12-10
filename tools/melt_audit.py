#!/usr/bin/env python3
"""Melting-efficiency audit: WHERE does the arc's heat go, bucket by bucket.

    cd <reconstructed case> && python3 ~/thesis/tools/melt_audit.py [--tfus=1745] [--t=0.5,0.6]

WHY (user, 2026-12-11). After the wire takes its enthalpy, I U eta - H_wire
(2406 W in option C: arc 1739.79 + cavity 666.50) is available to the plate.
The macrograph fuses 10.08 mm2 of plate; option C fuses 2.61 mm2 at 0.6 s. With
the energy audit closing to -0.29 % (option C), the stored energy can be split
into buckets and each compared with what the macrograph's geometry implies.

SAME DEFINITIONS AS tools/energy_audit.py (imported, LATENT=alpha):
  metal  alpha rho1 [H1(T) - H1(TRef)] + alpha rho1 L1 eps1   (two-branch cp integral)
  gas    (1 - alpha) rho2 cp2 (T - TRef)
  interface loss = [h_conv (T - TRef) + SB em (T^4 - TRef^4) + Qv] |grad alpha| damper V,
         here split into its convective and radiative parts.

BUCKETS at each write (J, change since t = 0; everything starts at TRef):
  plate = cells whose centre is below z = 0 (the original plate), deposit = above.
  plate latent          alpha rho1 L1 eps1, plate cells
  plate fused, sens.    sensible heat of plate cells now at T >= TFUS (fused zone)
  plate resolidified    sensible heat of plate cells that reached TFUS at an
                        earlier WRITE and are now below it (envelope; writes only,
                        so a lower bound on the melted volume)
  plate below fusion    sensible heat of every other plate cell, split by band
  deposit               sensible + latent of metal above z = 0
  gas                   argon sensible
  radiated / convected  time integrals (trapezoid over writes) of the two interface parts
  walls + in/out        from energy_audit.py's own columns (same trapezoids)
  residual              energy_audit.py's residual

MELTING RATE. The fused-zone envelope (plate cells that have reached TFUS at
any write) grows as the arc moves. Its growth over a window, divided by the
arc travel U dt, is the fused area being laid down (mm2, comparable to the
macrograph's 10.08), and rho * dV/dt * [H1(TFUS) - H1(TRef) + L1] is the power
spent bringing that plate to fusion (W, comparable to the macrograph's
rho * A_fus * U * same enthalpy).
"""
import os, re, sys
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
os.environ.setdefault("LATENT", "alpha")
import energy_audit as ea   # noqa: E402  (CASE = cwd, set at import)

flags = dict(a[2:].split("=", 1) for a in sys.argv[1:] if a.startswith("--") and "=" in a)
TFUS = float(flags.get("tfus", "1745"))
WANT = [float(x) for x in flags.get("t", "0.5,0.6").split(",")]
U_S = float(flags.get("us", "8.3e-3"))
MACRO_AFUS = 10.08e-6        # m2, setup doc sec. 17
MACRO_AABOVE = 13.43e-6
BANDS = [(300.0, 500.0), (500.0, 800.0), (800.0, 1200.0), (1200.0, 1585.0), (1585.0, TFUS)]


def main():
    CASE = ea.CASE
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
    TR, rho1, L1, rho2, cp2 = d["TRef"], d["rho1"], d["L1"], d["rho2"], d["cp2"][0]
    hfus = P1(TFUS) - P1(TR) + L1                      # J/kg to bring plate to TFUS, molten

    Sf, Cf, own, nei, patches = ea.mesh()
    nI = len(nei)
    V = ea.internal(ea.slurp(CASE/"0"/"V"), 1)
    n = len(V)
    C = np.stack([ea.internal(ea.slurp(CASE/"0"/c), n) for c in ("Cx", "Cy", "Cz")], axis=1)
    magSf = np.linalg.norm(Sf, axis=1)
    nf = Sf/magSf[:, None]
    o, nb = own[:nI], nei
    w = np.einsum("ij,ij->i", nf[:nI], C[nb] - Cf[:nI])/np.einsum("ij,ij->i", nf[:nI], C[nb] - C[o])
    below = C[:, 2] < 0.0

    times = sorted((float(p.name), p) for p in CASE.iterdir()
                   if p.is_dir() and re.fullmatch(r"[0-9.eE+-]+", p.name)
                   and ((p/"T").exists() or (p/"T.gz").exists()))
    Tenv = np.full(n, TR)
    rows = []
    prev = None
    cum_rad = cum_conv = 0.0
    for t, p in times:
        T = ea.internal(ea.slurp(p/"T"), n)
        a = np.clip(ea.internal(ea.slurp(p/"alpha.metal"), n), 0.0, 1.0)
        e1t = ea.slurp(p/"epsilon1")
        e1 = ea.internal(e1t, n) if e1t else np.zeros(n)
        Tenv = np.maximum(Tenv, np.where(a > 0.5, T, TR))
        sens = V*a*rho1*(P1(T) - P1(TR))
        lat = V*a*rho1*L1*e1
        gas = V*(1 - a)*rho2*cp2*(T - TR)
        fused = below & (T >= TFUS) & (a > 0.5)
        env = below & (Tenv >= TFUS)
        resol = env & ~fused
        rest = below & ~env
        sens_fus_to = V*a*rho1*(P1(np.minimum(T, TFUS)) - P1(TR))
        b = dict(
            plate_latent=lat[below].sum(),
            plate_fused_to_Tfus=sens_fus_to[fused].sum(),
            plate_fused_superheat=(sens - sens_fus_to)[fused].sum(),
            plate_resolidified=sens[resol].sum(),
            plate_below=sens[rest].sum(),
            deposit_sens=sens[~below].sum(),
            deposit_latent=lat[~below].sum(),
            gas=gas.sum(),
        )
        for lo, hi in BANDS:
            m = rest & (T >= lo) & (T < hi)
            b[f"band_{lo:g}_{hi:g}"] = sens[m].sum()
        b["E"] = sens.sum() + lat.sum() + gas.sum()
        b["V_env_mm3"] = (V*a)[env].sum()*1e9
        b["V_fused_mm3"] = (V*a)[fused].sum()*1e9
        # interface loss, split (same terms as energy_audit.py)
        atxt = ea.slurp(p/"alpha.metal")
        af_face = np.empty(len(own))
        af_face[:nI] = w*a[o] + (1 - w)*a[nb]
        for pname, (s, k) in patches.items():
            bv = ea.patch_value(atxt, pname, k)
            af_face[s:s+k] = bv if bv is not None else a[own[s:s+k]]
        G = np.zeros((n, 3))
        np.add.at(G, own, af_face[:, None]*Sf)
        np.add.at(G, nb, -af_face[:nI, None]*Sf[:nI])
        G /= V[:, None]
        magG = np.linalg.norm(G, axis=1)
        rho = a*rho1 + (1 - a)*rho2
        damper = 2*rho*(a*cp1(T) + (1 - a)*cp2)/(rho1*cp1(T) + rho2*cp2)
        em = e1*d["emL"] + (1 - e1)*d["emS"]
        P_rad = float(np.sum(ea.SB*em*(T**4 - TR**4)*magG*damper*V))
        P_conv = float(np.sum(d["hconv"]*(T - TR)*magG*damper*V))
        if prev is not None:
            dt = t - prev[0]
            cum_rad += 0.5*(P_rad + prev[1])*dt
            cum_conv += 0.5*(P_conv + prev[2])*dt
        prev = (t, P_rad, P_conv)
        b.update(t=t, P_rad=P_rad, P_conv=P_conv, cum_rad=cum_rad, cum_conv=cum_conv,
                 Tmax_plate=float(T[below & (a > 0.5)].max()))
        rows.append(b)
    return rows, dict(hfus=hfus, P1=P1, TR=TR, rho1=rho1, L1=L1)


def report(rows, k):
    byt = {round(r["t"], 6): r for r in rows}
    r0 = rows[0]
    hfus, rho1 = k["hfus"], k["rho1"]
    print(f"  case {ea.CASE.name}; fusion isotherm {TFUS:g} K; U_S {U_S*1e3:g} mm/s; LATENT=alpha")
    print(f"  enthalpy to bring plate from {k['TR']:g} K to {TFUS:g} K and melt it: "
          f"{hfus/1e3:.1f} kJ/kg (sensible {(hfus - k['L1'])/1e3:.1f} + latent {k['L1']/1e3:.1f})")
    keys = [("plate_latent", "plate: latent (eps1 L, all plate cells)"),
            ("plate_fused_to_Tfus", f"plate: fused zone (T >= {TFUS:g}), sensible up to {TFUS:g} K"),
            ("plate_fused_superheat", f"plate: fused zone, sensible above {TFUS:g} K"),
            ("plate_resolidified", "plate: melted earlier, now below fusion (sensible)"),
            ("plate_below", "plate: never fused (sensible), of which"),
            ] + [(f"band_{lo:g}_{hi:g}", f"    {lo:>6g}-{hi:<6g} K") for lo, hi in BANDS] + [
            ("deposit_sens", "deposit (z > 0): sensible"),
            ("deposit_latent", "deposit (z > 0): latent"),
            ("gas", "gas (argon) sensible"),
            ("cum_rad", "radiated (cumulative)"),
            ("cum_conv", "convected (cumulative)")]
    tw = [x for x in WANT if round(x, 6) in byt]
    print(f"\n  {'bucket':<52}" + "".join(f"{'J @ ' + format(x, 'g') + ' s':>12}" for x in tw)
          + (f"{'W over ' + format(tw[-2], 'g') + '-' + format(tw[-1], 'g'):>17}" if len(tw) >= 2 else ""))
    for key, lab in keys:
        vals = [byt[round(x, 6)][key] - (r0[key] if not key.startswith("cum") else 0.0) for x in tw]
        line = f"  {lab:<52}" + "".join(f"{v:12.2f}" for v in vals)
        if len(tw) >= 2:
            line += f"{(vals[-1] - vals[-2])/(tw[-1] - tw[-2]):17.1f}"
        print(line)
    tot = [byt[round(x, 6)]["E"] - r0["E"] + byt[round(x, 6)]["cum_rad"] + byt[round(x, 6)]["cum_conv"] for x in tw]
    print(f"  {'SUM (stored + radiated + convected)':<52}" + "".join(f"{v:12.2f}" for v in tot)
          + (f"{(tot[-1] - tot[-2])/(tw[-1] - tw[-2]):17.1f}" if len(tw) >= 2 else ""))
    print("\n  fused-zone envelope (plate cells that reached the isotherm at ANY write; lower bound)")
    print(f"  {'t':>5} {'V env mm3':>10} {'V fused now':>12} {'Tmax plate':>11} {'P_rad W':>8} {'P_conv W':>9}")
    for r in rows:
        print(f"  {r['t']:5.2f} {r['V_env_mm3']:10.2f} {r['V_fused_mm3']:12.2f} {r['Tmax_plate']:11.0f} "
              f"{r['P_rad']:8.2f} {r['P_conv']:9.2f}")
    print("\n  melting rate from the envelope growth, per window:")
    print(f"  {'window':>11} {'dV/dt mm3/s':>12} {'area laid mm2':>14} {'P_melt W':>9}")
    for a_, b_ in zip(rows[:-1], rows[1:]):
        dt = b_["t"] - a_["t"]
        if dt <= 0:
            continue
        dv = (b_["V_env_mm3"] - a_["V_env_mm3"])/dt
        print(f"  {a_['t']:5.2f}-{b_['t']:<5.2f} {dv:12.2f} {dv/(U_S*1e3):14.2f} {rho1*dv*1e-9*hfus:9.1f}")
    pm = rho1*MACRO_AFUS*U_S*hfus
    print(f"\n  MACROGRAPH (steady): A fus {MACRO_AFUS*1e6:.2f} mm2 x U {U_S*1e3:g} mm/s = "
          f"{MACRO_AFUS*U_S*1e9:.1f} mm3/s -> P_melt = rho A U h = {pm:.1f} W "
          f"(latent {rho1*MACRO_AFUS*U_S*k['L1']:.1f} W, sensible to {TFUS:g} K {pm - rho1*MACRO_AFUS*U_S*k['L1']:.1f} W)")


if __name__ == "__main__":
    rows, k = main()
    report(rows, k)
