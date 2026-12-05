"""Ou 2018 Fig. 8 energy budget: surface-flux numerator Jh_tot = I*V*eta - Hd.

Hd = rho*pi*rw^2*wf*[Cp*(Td - Ta) + dH]          (Ou 2018 Eq. A2)

Wire feed per condition is MEASURED from the Fig. 8 macrographs
(docs/analysis/ou-fig8-deposit-areas.md, Erratum 5), not Table 2's 63 mm/s.

Droplet temperature: Ou 2018 Assumption 3 says Td "is calculated based on net
heat balance [29]", but [29] (Yang & DebRoy 1999) calculates no Td. It adopts
"about 2673 K", carrying 2050 kJ/kg, from a MEASUREMENT (its ref. 35,
Tichelaar et al., IIW Doc. 212-411-77) at 405 A / 31 V / 1.6 mm wire /
streaming transfer. That single value is the default here.

    python3 tools/hd_budget.py              # Td = 2673 K (Y&D), measured wf
    python3 tools/hd_budget.py --sweep      # the earlier 2300/2500/2800 K sweep at 63 mm/s
"""
import math, sys

rho, rw, Ta = 7800.0, 0.6e-3, 298.0
TS, TL, dH, Cpl = 1585.0, 1725.0, 2.74e5, 823.96      # H13, Ou 2021 Table 1
def Cps(T): return 394.8 + 0.2142*T                    # 2021 solid polynomial

def h_staged(Td):   # integrate solid -> mushy -> liquid, plus latent
    hs = 0.5*(Cps(Ta)+Cps(TS))*(TS-Ta)                 # trapezoid, Cps is linear so exact
    # Sensible heat across the mushy range TS -> TL. Omitted before 2026-12-06
    # (caught by a blind check): ~0.109 MJ/kg. Cp there is not published; the
    # mean of the solid Cp at TS and the liquid Cp is used (chosen).
    hm = 0.5*(Cps(TS)+Cpl)*(TL-TS)
    return hs + hm + dH + Cpl*(Td-TL)
def h_single(Td):   # Ou's printed single-Cp form, using liquid Cp
    return Cpl*(Td-Ta) + dH
H_YD = 2.050e6      # J/kg, Y&D's stated droplet energy at 2673 K (their HSLA steel)

TD_YD = 2673.0
# (I, V, wf_lo, wf_hi) -- wf in mm/s from the measured deposit areas
CONDS = (("8a", 100, 18, 60.0, 62.0),
         ("8b", 150, 20, 89.0, 108.0),
         ("8c", 200, 22, 94.0, 100.0))

def mdot(wf_mm_s): return rho*math.pi*rw**2*wf_mm_s*1e-3

def sweep():
    m = mdot(63.0)
    print(f"mass rate at wf=63 mm/s: {m*1e3:.3f} g/s\n")
    print(f"{'Td':>6} {'h staged':>10} {'h single':>10} {'Hd staged':>10} {'Hd single':>10}")
    for Td in (2300, 2500, 2800):
        print(f"{Td:6} {h_staged(Td)/1e6:9.3f}M {h_single(Td)/1e6:9.3f}M "
              f"{m*h_staged(Td):9.0f}W {m*h_single(Td):9.0f}W")

def main():
    if "--sweep" in sys.argv:
        return sweep()
    Td = TD_YD
    readings = (("staged Cp", h_staged(Td)), ("single Cp (literal A2)", h_single(Td)),
                ("Y&D 2050 kJ/kg direct", H_YD))
    print(f"Td = {Td:.0f} K (Yang & DebRoy 1999, adopted from a measurement; NOT calculated)")
    for lbl, h in readings:
        print(f"  droplet heat content, {lbl:24s}: {h/1e6:.3f} MJ/kg")
    print()
    for eta in (0.67, 0.77):
        print(f"eta = {eta}")
        print(f"  {'':4s} {'net I*V*eta':>11s} {'wf mm/s':>9s} | " +
              " | ".join(f"{lbl:^26s}" for lbl, _ in readings))
        for name, I, V, wlo, whi in CONDS:
            net = I*V*eta
            cells = []
            for _, h in readings:
                j_hi = net - mdot(wlo)*h          # low wf -> small Hd -> large Jh
                j_lo = net - mdot(whi)*h
                if wlo == whi:
                    cells.append(f"{j_hi:+6.0f} W ({100*j_hi/net:+4.0f}%)      ")
                else:
                    cells.append(f"{j_lo:+5.0f}..{j_hi:+5.0f} W ({100*j_lo/net:+3.0f}..{100*j_hi/net:+3.0f}%)")
            print(f"  {name:4s} {net:9.0f} W {wlo:4.0f}-{whi:<4.0f} | " + " | ".join(cells))
        print()

if __name__ == "__main__":
    main()
