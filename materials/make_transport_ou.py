#!/usr/bin/env python3
"""Emit transportProperties for the Ou alloys: H13, AISI 1040 and Ti-6Al-4V.

    python3 materials/make_transport_ou.py      # writes transportProperties.H13,
                                                 #    .AISI1040 and .Ti64

Every value comes from docs/references/ou-tables-reference.md and carries a tag:
    [OU21]    Ou et al. 2021 Table 1 / Sec. 2.1
    [OU18]    Ou et al. 2018 Table 1, Erratum 1 (liquidus/solidus) applied
    [CHOSEN]  not published by Ou; our value, with the reason beside it
    [SWITCH]  a numerical switch, not a property
    [FIT]     fitted here from tagged data; fit error printed below and in the file

THE SOLVER HAS ONE METAL PHASE (phases (metal gas)). Ou deposits H13 wire on an
AISI 1040 plate; this solver cannot hold both. Each file below is a whole-domain
material. Which one a case uses is a decision, not a default -- the case
generator refuses an Ou case until it is made (tools/make_waam_case.py,
OU_MATERIAL).

Polynomials are fitted here, not typed, so the dictionary and the property
tables cannot drift apart (same rule as make_transport.py).
"""
import numpy as np
from numpy.polynomial import Polynomial as P
from pathlib import Path

HERE = Path(__file__).resolve().parent
T_FIT = np.linspace(300.0, 3000.0, 27001)   # covers the 2673 K droplet; the
T_CHECK = np.linspace(250.0, 3500.0, 3251)  # fit is checked well past both ends
T_D = 2673.0                                 # droplet temperature (CLAUDE.md, decided)
T_REF = 300.0                                # solver TRef: the H_d lower bound


def piecewise_cp(TS, TL, cps, cpl):
    """Solid branch to TS, linear ramp across the mushy range, liquid from TL.
    The ramp integrates to the trapezoid 0.5*(cps(TS)+cpl)*(TL-TS) -- the
    mushy-range sensible heat used by tools/hd_budget.py."""
    def f(T):
        T = np.asarray(T, float)
        ramp = cps(TS) + (cpl - cps(TS))*(T - TS)/(TL - TS)
        return np.where(T <= TS, cps(T), np.where(T >= TL, cpl, ramp))
    return f


import importlib.util as _ilu
_s = _ilu.spec_from_file_location("cpf", HERE / "cp_fit.py")
cpf = _ilu.module_from_spec(_s); _s.loader.exec_module(cpf)


def fit_cp(f, name, a=None):
    # Degree chosen under HARD constraints (materials/cp_fit.py): no real root
    # below 5000 K, int cp dT TRef -> T_D within 0.1%, lowest degree passing.
    # Until 2026-12-06 H13 used degree 6, which crosses zero at 4009 K.
    a = a or {}
    t_fit = a.get("T_fit", T_FIT)
    td = a.get("Td_check", T_D)
    tv = a.get("T_visit")
    c, deg, rows = cpf.select(f, t_fit, td, lambda x, y, d: P.fit(x, y, d).convert().coef,
                              Tref=T_REF, T_visit=tv)
    print(cpf.table(rows, name, T_REF, td, tv, deg))
    p = P(c)
    y = f(t_fit)
    rel = np.abs(p(t_fit) - y)/y
    H = lambda a, b: np.trapezoid(f(np.linspace(a, b, 200001)), np.linspace(a, b, 200001))
    Hp = lambda a, b: p.integ()(b) - p.integ()(a)
    h_exact, h_poly = H(T_REF, td), Hp(T_REF, td)
    cmin, cmax = p(T_CHECK).min(), p(T_CHECK).max()
    # First temperature above 3000 K where the fit reaches zero: cp < 0
    # beyond it, and with vaporisation off nothing caps T. Monitor max(T).
    r = [z.real for z in p.roots() if abs(z.imag) < 1e-9 and z.real > t_fit[-1]]
    troot = min(r) if r else float("inf")
    if cmin <= 0:
        raise SystemExit(f"cp fit goes non-positive ({cmin:.0f}) inside 250-3500 K")
    stats = dict(deg=deg, max_rel=rel.max(), T_at=t_fit[rel.argmax()], td=td,
                 t_hi=t_fit[-1],
                 h_exact=h_exact, h_poly=h_poly, cmin=cmin, cmax=cmax, troot=troot)
    return p, stats


def coeffs(p, n=8):
    c = list(p.coef) + [0.0]*(n - len(p.coef))
    return " ".join("0" if v == 0.0 else f"{v:.10e}" for v in c[:n])


def lin(a, b, *more):
    c = [a, b, *more]
    return " ".join(f"{v:.6e}" for v in c) + " 0"*(8 - len(c))


# ============================================================ the two alloys
ALLOYS = {
    "H13": dict(
        title="H13 tool steel (Ou 2018/2021 wire)",
        rho=7800.0, rho_src="[OU21] Table 1",
        mu=5.7e-3, mu_src="[OU21] Table 1, molecular. Ou multiplies by 10 as a "
                          "turbulence surrogate; NOT applied (we resolve the flow)",
        TS=1585.0, TL=1725.0, T_src="[OU21] Table 1 (Ou 2018 Table 1 prints them "
                                     "transposed, Erratum 1)",
        L=2.74e5, L_src="[OU21] Table 1",
        ks=(18.39, 7.52e-3), kl=30.96, k_src="[OU21] Table 1, exact (linear solid, "
                                             "constant liquid). Ou's x8 liquid "
                                             "enhancement NOT applied",
        cps=lambda T: 394.8 + 0.2142*T, cpl=823.96, cp_src="[OU21] Table 1",
        dgdT=-0.43e-3, dgdT_src="[OU21] Table 1",
        deg=None),
    "AISI1040": dict(
        title="AISI 1040 plain-carbon steel (Ou 2018 substrate)",
        rho=7290.0, rho_src="[OU18] Table 1",
        mu=6.4e-3, mu_src="[OU18] Table 1, molecular. Ou's enhanced 29.6e-3 NOT applied",
        TS=1745.0, TL=1800.0, T_src="[OU18] Table 1 WITH ERRATUM 1: the table prints "
                                     "liquidus 1745 / solidus 1800, which is impossible",
        L=2.7e5, L_src="[CHOSEN] NOT PUBLISHED by Ou. ~2.7e5 J/kg is the usual value "
                       "for a 0.4%C plain-carbon steel. Ours, not Ou's",
        ks=(25.3, 0.0), kl=34.0, k_src="[OU18] Table 1, constants. Ou's enhanced 253 "
                                       "NOT applied",
        cps=lambda T: 696.3 + 0.0*T, cpl=700.4, cp_src="[OU18] Table 1 (constants; "
                                                       "Ou gives no T-dependence)",
        dgdT=-0.40e-3, dgdT_src="[OU18] Table 1",
        deg=None),
    # Added 2026-12-06. Ou 2021 Table 1 ONLY (2018 has no Ti). Ou 2021 names
    # no substrate for its Ti cases and publishes no droplet temperature.
    "Ti64": dict(
        title="Ti-6Al-4V (Ou 2021 Table 1)",
        rho=4000.0, rho_src="[OU21] Table 1. Close to the LIQUID density; the "
                            "room-temperature solid is ~4400. Taken as published",
        mu=4.0e-3, mu_src="[OU21] Table 1, molecular. Ou's x10 NOT applied",
        TS=1878.0, TL=1928.0, T_src="[OU21] Table 1",
        L=2.86e5, L_src="[OU21] Table 1",
        ks=(1.57, 1.6e-2, -1.0e-6), kl=34.60,
        k_src="[OU21] Table 1, exact (quadratic solid, constant liquid). Ou's x8 "
              "liquid enhancement NOT applied",
        cps=lambda T: 492.4 + 2.5e-2*T - 4.18e-6*T**2, cpl=831.08,
        cp_src="[OU21] Table 1. The solid polynomial gives ~500 J/kg.K at 300 K "
               "and 525 at the solidus, then a 58% step to 831 across the 50 K "
               "mushy range; taken as published",
        dgdT=-0.26e-3, dgdT_src="[OU21] Table 1",
        deg=None,
        # Ti pools run hotter than steel (Ou Table 4 peak ~2950 K is H13); fit
        # and judge the polynomial to 3500 K, just under Ti's ~3560 K boiling
        # point. Integral check to 3000 K: T_d is NOT published for Ti.
        T_fit=np.linspace(300.0, 3500.0, 32001), Td_check=3000.0, T_visit=3500.0,
        lim1="""| 1. ONE METAL PHASE. Ou 2021 names no substrate for its Ti-6Al-4V cases,
|    and the Fig. 7 experiments (Ayed et al. 2020) are not in hand. This file
|    assumes an all-Ti-6Al-4V domain (wire = plate). VERIFY the plate.""",
        lim3="""| 3. MAGNETIC PERMEABILITY. Ti-6Al-4V is paramagnetic: mu0 is right at all
|    temperatures (unlike the steels).""",
        chosen=dict(
            sigma=(1.5, "N/m [CHOSEN] Ou publishes only dgamma/dT. ~1.5 N/m is the "
                        "usual liquid Ti-6Al-4V value near the liquidus"),
            beta=(5.0e-5, "1/K [CHOSEN] Ou never gives beta. A generic liquid-metal "
                          "volumetric expansion; buoyancy is minor (Ou: 'to a much "
                          "lesser extent')"),
            emS=(0.4, "[CHOSEN] Ou gives no emissivity. Generic Ti-alloy value; "
                      "radiation was ~1 W of ~1,800 W in the Al run"),
            emL=(0.3, "[CHOSEN] see emS"),
            sigma_e=(5.6e5, "S/m [CHOSEN] liquid Ti-6Al-4V, resistivity ~1.8 "
                            "micro-ohm.m. VERIFY against a source before Phase 3, "
                            "where it sets the induced currents"),
        ),
        vap=dict(Mm=0.04787, Lv_s="8.88e6", name="titanium", Tb=3560),
    ),
}

# ---- values Ou does not publish, common to both steels ---------------------
# Each is a choice. None of them is a fitting knob: they are set once here and
# r_b is the only parameter fitted against Ou's macrographs.
CHOSEN = dict(
    sigma=(1.2, "N/m [CHOSEN] Ou publishes only dgamma/dT. 1.2 N/m is a typical "
                "liquid-steel value, the same one used for the cavity-depth "
                "estimate in ou-tables-reference.md"),
    beta=(1.0e-4, "1/K [CHOSEN] Ou's Eq. 2 has rho*g*beta*(T-TL) but never gives "
                  "beta. 1e-4 is a typical liquid-steel volumetric expansion. "
                  "Buoyancy is a minor force here (Ou: 'to a much lesser extent')"),
    emS=(0.4, "[CHOSEN] Ou lists epsilon in the 2021 symbol table but gives no "
              "value. 0.4/0.1 are the upstream laserbeamFoam steel tutorial's"),
    emL=(0.1, "[CHOSEN] see emS"),
    sigma_e=(7.7e5, "S/m [CHOSEN] liquid steel, ~7.7e5. Liquidus value by the same "
                    "rule as the Al file (the melt carries the MHD). Unused while "
                    "electromagnetics is false; matters in Phase 3"),
    h_conv=(8.0, "W/m2.K [OU21] Sec. 2.1, metal-gas surface (natural convection). "
                 "Ou's 80 inside the arc radius and 8.4 on the domain boundary are "
                 "NOT representable by this single key"),
)


_LIM1_STEEL = """| 1. ONE METAL PHASE. Ou deposits H13 wire on an AISI 1040 plate. This solver
|    has phases (metal gas), so a case is all-H13 or all-1040. Their liquidus
|    differs by 75 K (1725 vs 1800), which moves the fusion line."""
_LIM3_STEEL = """| 3. MAGNETIC PERMEABILITY. Both steels are FERROMAGNETIC below the Curie
|    point (~1040 K). mu0 below is right for the melt and the hot solid only.
|    Irrelevant while electromagnetics is false; Phase 3 must deal with it."""


def header(name, a, st):
    return f"""/*--------------------------------*- C++ -*----------------------------------*\\
| transportProperties -- {a['title']}
| Generated by materials/make_transport_ou.py. Do not hand-edit: regenerate.
|
| Tags: [OU21] Ou 2021 Table 1/Sec. 2.1   [OU18] Ou 2018 Table 1 (Erratum 1
| applied)   [CHOSEN] not published by Ou   [SWITCH] numerical switch
| [FIT] fitted from tagged data. Source of every Ou number:
| docs/references/ou-tables-reference.md
|
| LIMITATIONS -- read before using.
|
{a.get('lim1', _LIM1_STEEL)}
|
| 2. poly_cp is ONE polynomial, and Ou's Cp is piecewise with a kink at the
|    liquidus. Degree-{st['deg']} fit, 300-{st['t_hi']:.0f} K: worst local error
|    {100*st['max_rel']:.2f}% at {st['T_at']:.0f} K. The quantity that matters for the energy
|    balance is the integral: int cp dT over {T_REF:.0f}-{st['td']:.0f} K is
|    {st['h_poly']/1e6:.5f} MJ/kg against {st['h_exact']/1e6:.5f} exact
|    ({100*(st['h_poly']/st['h_exact']-1):+.3f}%). The droplet enthalpy H_d is
|    computed by the solver from THIS polynomial, so energy is conserved
|    exactly against what the solver integrates, whatever the fit error.
|    Degree chosen by materials/cp_fit.py under HARD constraints: no real
|    root below 5000 K (cp < 0 makes T fall as energy is added; with
|    vaporisation off nothing caps T), integral error < 0.1%, then best
|    accuracy over 300-{a.get('T_visit', T_D):.0f} K, lower degree if within 10%. First zero above {st['t_hi']:.0f} K: {('%.0f K' % st['troot']) if st['troot'] < 1e30 else 'none'}.
|
{a.get('lim3', _LIM3_STEEL)}
|
| 4. VAPORISATION IS OFF (Tvap switch). Ou 2021 includes vaporisation HEAT
|    LOSS (Langmuir, multicomponent) but ignores recoil pressure (assumption
|    3). This solver ties both to one factor, so Ou's combination -- loss on,
|    recoil off -- cannot be set from this dictionary. OPEN, not decided.
|
| 5. darcy_A is NOT SET here, so the solver default 1e6 applies. Ou publishes
|    1.6e11. That is an open decision (CLAUDE.md); add  darcy_A 1.6e11;  at
|    top level to test it.
\\*---------------------------------------------------------------------------*/
"""


def body(name, a, p_cp):
    C = {**CHOSEN, **a.get("chosen", {})}
    ks = a["ks"]
    ks0 = ks[0]
    ksT = lambda T: sum(c*T**i for i, c in enumerate(ks))
    V = a.get("vap", dict(Mm=0.05585, Lv_s="6.09e6", name="iron", Tb=3134))
    # Fallback single poly_kappa for an unpatched solver: a fit across the step.
    kf = lambda T: np.where(T <= a["TS"], ksT(T),
                            np.where(T >= a["TL"], a["kl"],
                                     ksT(a["TS"]) + (a["kl"] - ksT(a["TS"]))
                                     *(T - a["TS"])/(a["TL"] - a["TS"])))
    tf = a.get("T_fit", T_FIT)
    pk = P.fit(tf, kf(tf), 5).convert()
    return f"""FoamFile
{{
    version     2.0;
    format      ascii;
    class       dictionary;
    location    "constant";
    object      transportProperties;
}}
// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

interfaceTrackingScheme isoAdvector;

electromagnetics    false;     // the case generator rewrites this line

phases (metal gas);

metal
{{
    transportModel  Newtonian;

    // mu/rho = {a['mu']:g}/{a['rho']:g}. {a['mu_src']}.
    nu              {a['mu']/a['rho']:.6e};

    rho             {a['rho']:g};      // kg/m3 {a['rho_src']}

    // {a['T_src']}
    Tsolidus        {a['TS']:g};
    Tliquidus       {a['TL']:g};
    LatentHeat      {a['L']:g};   // J/kg {a['L_src']}
    beta            {C['beta'][0]:g};   // {C['beta'][1]}

    // {a['k_src']}. Blended by liquid fraction in updateKappaCp.H.
    poly_kappa_solid    ({lin(*ks)});
    poly_kappa_liquid   ({lin(a['kl'], 0.0)});
    // Fallback for an unpatched solver only (single fit across the step).
    poly_kappa      ({coeffs(pk)});

    // [FIT] to the piecewise {a['cp_src']}: solid branch to Tsolidus, linear
    // across the mushy range, liquid constant above Tliquidus. See header,
    // limitation 2, for the fit error.
    poly_cp         ({coeffs(p_cp)});

    Elec_conductivity   {C['sigma_e'][0]:g};   // {C['sigma_e'][1]}
    Mag_permitivity     1.25664e-6;  // mu0 -- see header, limitation 3
}}

gas
{{
    transportModel  Newtonian;

    // argon at 300 K, 1 atm: mu 2.23e-5 Pa.s, rho 1.6228 kg/m3 (as the Al file)
    nu              {2.23e-5/1.6228:.5e};
    rho             1.6228;

    Tsolidus        1.0;    // dummy: gas always "liquid"
    Tliquidus       10.0;
    LatentHeat      1;
    beta            3.33e-3;

    poly_kappa      ({lin(0.0084, 3.10e-5)});
    poly_cp         (520.3 0 0 0 0 0 0 0);

    // Filled by the case generator as 1e-6 x the metal value above.
    Elec_conductivity   @sigma_e_gas@;
    Mag_permitivity     1.25664e-6;
}}

sigma               {C['sigma'][0]:g};    // {C['sigma'][1]}
Marangoni_Constant  {a['dgdT']:g};   // N/m.K {a['dgdT_src']}

p0                  101300;

// Vaporisation OFF -- see header, limitation 4. Tvap is a SWITCH here. The
// {V['name']} values for Mm and LatentHeatVap are kept so that setting Tvap to the
// real ~{V['Tb']} K restores a physical (if not Ou's) evaporation model. Do NOT zero
// LatentHeatVap to disable it (it sits inside the pVap exponent).
Tvap                1.0e6;      // K    [SWITCH]
Mm                  {V['Mm']:g};    // kg/mol  {V['name']}
LatentHeatVap       {V['Lv_s']};     // J/kg    {V['name']}

emS                 {C['emS'][0]:g};        // {C['emS'][1]}
emL                 {C['emL'][0]:g};        // {C['emL'][1]}

h_conv_Wm2K         {C['h_conv'][0]:g};        // {C['h_conv'][1]}

// Solver ambient AND the lower bound of the droplet enthalpy H_d. Ou's gas
// boundary is 298 K [OU21]; 2 K x ~460 J/kg.K is ~1 kJ/kg of ~2 MJ/kg.
TRef                TRef [0 0 0 1 0 0 0] {T_REF:g};

// ************************************************************************* //
"""


def main():
    for name, a in ALLOYS.items():
        f = piecewise_cp(a["TS"], a["TL"], a["cps"], a["cpl"])
        try:
            p, st = fit_cp(f, name, a)
        except SystemExit as e:
            # Refusal is per alloy, so one unrepresentable cp does not block
            # regenerating the others. Ti64 (2026-12-06): Ou's solid cp is
            # 525 J/kg.K at the solidus and the liquid 831, a 58% step across
            # 50 K; every degree 1-7 is 25-30% wrong at the solidus. See
            # docs/analysis/ti64-start.md.
            print(f"{name:9s} -> NOT WRITTEN: {e}")
            continue
        out = HERE / f"transportProperties.{name}"
        out.write_text(header(name, a, st) + body(name, a, p))
        h_tot = st["h_poly"] + a["L"]
        print(f"{name:9s} -> {out.name}")
        print(f"   poly_cp deg {st['deg']}: worst {100*st['max_rel']:.2f}% at "
              f"{st['T_at']:.0f} K; cp range {st['cmin']:.0f}-{st['cmax']:.0f} over 250-3500 K; "
              f"first zero above 3000 K: {('%.0f K' % st['troot']) if st['troot'] < 1e30 else 'none'}")
        print(f"   int cp dT {T_REF:.0f}->{st['td']:.0f} K: poly {st['h_poly']/1e6:.5f}, "
              f"exact {st['h_exact']/1e6:.5f} MJ/kg "
              f"({100*(st['h_poly']/st['h_exact']-1):+.3f}%)")
        print(f"   droplet enthalpy at {st['td']:.0f} K (int cp + L): {h_tot/1e6:.4f} MJ/kg")


if __name__ == "__main__":
    main()
