#!/usr/bin/env python3
"""Emit transportProperties for H13, AISI 1040, Ti-6Al-4V and Inconel 625.

    python3 materials/make_transport_ou.py      # writes transportProperties.H13,
                                                 #    .AISI1040, .Ti64, .IN625

Every value comes from docs/references/ou-tables-reference.md and carries a tag:
    [OU21]    Ou et al. 2021 Table 1 / Sec. 2.1
    [OU18]    Ou et al. 2018 Table 1, Erratum 1 (liquidus/solidus) applied
    [MUK18]   Mukherjee, Wei, De, DebRoy 2018, Comput. Mater. Sci. 150, 369,
              Table 1 (Ou 2021's ref [36]); itself from Mills 2002
    [SMC]     Special Metals, INCONEL alloy 625 datasheet, Tables 2-3
    [BORROWED-IN718]  an IN 718 value [MUK18] standing in for IN 625, which
              has no source in hand. Replace all in one pass when Mills
              arrives:  grep -n 'BORROWED-IN718\|ASSUMED' transportProperties.IN625
    [ASSUMED] no source at all; the assumption is stated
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


def two_branch(name, a):
    """cp as the solver now takes it: poly_cp_solid + poly_cp_liquid, blended
    by eL = (T-TS)/(TL-TS) clipped to [0,1] (createFields.H cpMetal). The
    source-given branches are written EXACTLY; only the mushy band is an
    interpolation, and the source convention there (piecewise_cp's linear
    ramp) differs from the solver's blend by the number reported here.
    Also re-runs the OLD single-polynomial selection, for comparison only."""
    cps, cpl, TS, TL = P(a["cps_c"]), a["cpl"], a["TS"], a["TL"]
    td = a.get("Td_check", T_D)
    tv = a.get("T_visit", T_D)
    rs, rl = cpf.branch_roots(cps.coef, [cpl], TS, TL)
    if rs or rl:
        raise SystemExit(f"{name}: cp branch root in its active range: solid {rs}, liquid {rl}")
    eL = lambda T: np.clip((T - TS)/(TL - TS), 0.0, 1.0)
    blend = lambda T: eL(T)*cpl + (1.0 - eL(T))*cps(T)
    ramp = piecewise_cp(TS, TL, cps, cpl)
    Tv = np.linspace(T_REF, tv, 400001)
    dev = np.abs(blend(Tv) - ramp(Tv))/ramp(Tv)
    integ = lambda f: np.trapezoid(f(np.linspace(T_REF, td, 400001)), np.linspace(T_REF, td, 400001))
    h_blend, h_ramp = integ(blend), integ(ramp)
    old = "none passes (refused)"
    try:
        import contextlib, io
        with contextlib.redirect_stdout(io.StringIO()):
            c, deg, rows = cpf.select(ramp, a.get("T_fit", T_FIT), td,
                                      lambda x, y, d: P.fit(x, y, d).convert().coef,
                                      Tref=T_REF, T_visit=a.get("T_visit"))
        r = [q for q in rows if q["deg"] == deg][0]
        old = f"degree {deg}, worst {100*r['max_local']:.2f}% at {r['T_local']:.0f} K"
    except SystemExit:
        # report the best that WOULD have been taken with the local limit off
        best = None
        for d in range(1, 8):
            p = P.fit(a.get("T_fit", T_FIT), ramp(a.get("T_fit", T_FIT)), d).convert()
            e = (np.abs(p(Tv) - ramp(Tv))/ramp(Tv)).max()
            best = e if best is None else min(best, e)
        old = f"none passes; best degree 1-7 is {100*best:.1f}% wrong locally"
    return cps, dict(dev=dev.max(), dev_at=Tv[dev.argmax()], td=td, tv=tv,
                     h_blend=h_blend, h_ramp=h_ramp, old=old)


def coeffs(p, n=8):
    c = list(p.coef) + [0.0]*(n - len(p.coef))
    return " ".join("0" if v == 0.0 else f"{v:.10e}" for v in c[:n])


def lin(*c):
    c = list(c)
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
        cps_c=(394.8, 0.2142), cpl=823.96, cp_src="[OU21] Table 1",
        dgdT=-0.43e-3, dgdT_src="[OU21] Table 1",
        deg=None),
    # Added 2026-12-08 (user): H13 with Ou's ENHANCED liquid k and viscosity,
    # the values Ou 2018 Table 1 lists and Ou's model runs with. Everything
    # else is the H13 entry above ([OU21] Table 1). Ou 2018 Table 1 gives the
    # enhanced pair as 304.0 W/m.K (x9.8 of its 31.0) and 105e-3 kg/m.s (x18.4
    # of 5.7e-3); Ou 2021 sec. 2.1 states x8 and x10 instead (-> 248 and 57e-3).
    # The two papers' FACTORS DISAGREE; 2018's printed values are used because
    # Fig. 7 is a 2018 figure. Pairs with darcy_A 1.6e11 (d = 10.9 um at
    # this viscosity, Carman-Kozeny).
    "H13enh": dict(
        title="H13 tool steel, Ou's ENHANCED liquid k and viscosity (Ou 2018 Table 1)",
        rho=7800.0, rho_src="[OU21] Table 1",
        mu=105e-3, mu_src="[OU18] Table 1 ENHANCED viscosity (molecular 5.7e-3, x18.4). "
                           "Ou 2021 sec. 2.1 says x10; the papers disagree, 2018 used",
        TS=1585.0, TL=1725.0, T_src="[OU21] Table 1 (Ou 2018 Table 1 prints them "
                                     "transposed, Erratum 1)",
        L=2.74e5, L_src="[OU21] Table 1",
        ks=(18.39, 7.52e-3), kl=304.0, k_src="[OU21] Table 1 solid (linear); liquid "
                                             "304.0 = [OU18] Table 1 ENHANCED (molecular "
                                             "31.0, x9.8; Ou 2021 says x8)",
        cps_c=(394.8, 0.2142), cpl=823.96, cp_src="[OU21] Table 1",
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
        cps_c=(696.3,), cpl=700.4, cp_src="[OU18] Table 1 (constants; "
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
        L=2.86e5, L_src="[OU21] Table 1. ERRATUM CANDIDATE: Ou's cited source "
                        "[MUK18] Table 1 prints 2.84e5 (-0.7%). Ou's value kept: it is "
                        "the model being replicated, and the difference is immaterial",
        ks=(1.57, 1.6e-2, -1.0e-6), kl=34.60,
        k_src="[OU21] Table 1 = [MUK18] for the solid, exact (quadratic). Liquid "
              "34.60 is [OU21] ONLY: [MUK18] gives no liquid values and Ou's other "
              "cited source [37] is a stainless-steel paper. Ou's x8 NOT applied",
        cps_c=(492.4, 2.5e-2, -4.18e-6), cpl=831.08,
        cp_src="[OU21] Table 1; solid = [MUK18]; liquid 831.08 is [OU21] ONLY (no "
               "liquid value in [MUK18]). Solid 525 at the solidus steps 58% to the "
               "liquid across 50 K: the case two-branch cp exists for",
        dgdT=-0.26e-3, dgdT_src="[OU21] Table 1",
        deg=None,
        # Ti pools run hotter than steel (Ou Table 4 peak ~2950 K is H13); fit
        # and judge the polynomial to 3500 K, just under Ti's ~3560 K boiling
        # point. Integral check to 3000 K: T_d is NOT published for Ti.
        # T_d = 2876 K (decided 2026-12-06: steel's 2673 K superheat over its
        # 1725 K liquidus, matched; a LOWER BOUND, Ti's resistivity is ~2x).
        T_fit=np.linspace(300.0, 3500.0, 32001), Td_check=2876.0, T_visit=3500.0,
        lim1="""| 1. ONE METAL PHASE. Ou 2021 names no substrate for its Ti-6Al-4V cases,
|    and the Fig. 7 experiments (Ayed et al. 2020) are not in hand. This file
|    assumes an all-Ti-6Al-4V domain (wire = plate). VERIFY the plate.""",
        lim3="""| 3. MAGNETIC PERMEABILITY. Ti-6Al-4V is paramagnetic: mu0 is right at all
|    temperatures (unlike the steels).""",
        chosen=dict(
            sigma=(1.5, "N/m [CHOSEN] Ou publishes only dgamma/dT. ~1.5 N/m is the "
                        "usual liquid Ti-6Al-4V value near the liquidus"),
            beta=(2.5e-5, "1/K [MUK18] Table 1, volumetric expansion (Ou 2021 gives "
                          "none)"),
            emS=(0.4, "[CHOSEN] Ou gives no emissivity. Generic Ti-alloy value; "
                      "radiation was ~1 W of ~1,800 W in the Al run"),
            emL=(0.3, "[CHOSEN] see emS"),
            sigma_e=(5.6e5, "S/m [CHOSEN] liquid Ti-6Al-4V, resistivity ~1.8 "
                            "micro-ohm.m. VERIFY against a source before Phase 3, "
                            "where it sets the induced currents"),
        ),
        vap=dict(Mm=0.04787, Lv_s="8.88e6", name="titanium", Tb=3560),
    ),
    # Rewritten 2026-12-22 (user: "just use values that are found in the papers").
    # Every value is printed in an IN625 paper in docs/references/papers/. Where
    # papers disagree, the tie-break is: a MEASUREMENT [KAS19] first; then a value
    # whose citation has NOT been shown false over one whose citation has (citation
    # trace: docs/analysis/in625-sources-review.md sec. 5). No melt value in any
    # paper in hand is a traceable measurement; that is limitation 1.
    "IN625": dict(
        title="Inconel 625 (values as printed in the IN625 papers in hand; 2026-12-22)",
        rho=8440.0, rho_src="[ARI19] T1, [ZHU21] T1 (one constant), = [GAN19] solid, "
                            "[PW85] T4, [SMC]. ONE constant: the solver holds one rho. "
                            "Measured [KAS19] T3: 8453 at 20 C -> 7914 at 1290 C (-6.4 %); "
                            "liquid 7640 [GAN19] is not in its cited source",
        mu=7.0e-3, mu_src="[GAN19] T1, molecular, no enhancement (no IN625 paper gives "
                          "one). Its cited source [PW85] covers 4-500 K and has no "
                          "viscosity: the value is unsourced (= Mills IN718 7.2e-3 at "
                          "1623 K). [ZHU21]'s polynomial is negative at its liquidus, unused",
        TS=1563.15, TL=1623.15, T_src="[GAN19] T1, [ARI19] T1 1563/1623 K; [SMC] 1290-1350 C. "
                                       "[KAS19] measured solidus 1295 C (1568 K)",
        L=2.27e5, L_src="[ARI19] T1 (cites Criales 2016, not in hand), = [ZHU21] T1. "
                        "[GAN19]'s 2.90e5 is NOT in its cited source (Capriccioli 2009 "
                        "has no IN625 latent heat): sensitivity value only",
        # [KAS19] Table 3 thermal conductivity 20-1290 C (to the solidus), linear fit,
        # worst 1.20 % (1043 K). No extrapolation needed.
        ks=(5.02801991, 1.743831e-02), kl=30.05,
        k_src="solid [KAS19] T3 MEASURED 20-1290 C, linear fit (worst 1.20 % at 1043 K); "
              "liquid 30.05 [ARI19] T1 = [ZHU21] T1 ([GAN19] 30.078 is Capriccioli's "
              "last SOLID row at 1250 C). No enhancement",
        # [KAS19] Table 3 heat capacity 20-1290 C: a quadratic, chosen over the
        # linear (7.0 %) because it lands on the measured solidus value (666.7 vs
        # 663, +0.6 %). Integral 293-1563 K exact (0.000 %); worst LOCAL 6.3 % at
        # 813 K, inside the measured 540-610 C step (+0.08 J/g K) that no
        # polynomial of degree 1-5 follows (best 5.3 %). Above the 2 % LOCAL_TOL of
        # cp_fit.py: disclosed, accepted because the enthalpy is exact.
        cps_c=(3.11519709e+02, 3.36665437e-01, -7.00287162e-05), cpl=735.0,
        cp_src="solid [KAS19] T3 MEASURED (DSC) 20-1290 C, quadratic: enthalpy exact, "
               "worst local 6.3 % in the 540-610 C step; liquid 735 [ARI19] T1 "
               "([ZHU21] prints 775, not in its cited [ARI19]; [GAN19] 709.25 is a solid value)",
        dgdT=-1.0e-4, dgdT_src="[ZHU21] T1 (not in its cited [ARI19]; possibly Criales "
                               "2016). [GAN19]'s -2e-5 is CALIBRATED to its laser data, unused",
        deg=None,
        lim1="""| 1. VALUES AS PRINTED IN THE IN625 PAPERS IN HAND (user, 2026-12-22).
|    Solid k, cp: MEASURED [KAS19]. Melt values (L, liquid k and cp, mu,
|    sigma, dgamma/dT, beta) are printed in IN625 modelling papers, but NONE
|    traces to an IN625 measurement: [GAN19]'s cited sources do not contain
|    L, rho_l, mu, sigma or beta, and [ZHU21]'s dgamma/dT is not in its cited
|    source. docs/analysis/in625-sources-review.md sec. 5. No enhancement of
|    liquid k or mu (no IN625 paper gives a factor). Tags: [KAS19] Kaschnitz
|    et al. 2019 IJT 40:27; [GAN19] Gan et al. 2019 IMMI; [ARI19] Arisoy et
|    al. 2019 OLT 109:278; [ZHU21] Zhu et al. 2021; [PW85] Pawel & Williams
|    ORNL/TM-9616; [SMC] Special Metals datasheet.""",
        lim3="""| 3. MAGNETIC PERMEABILITY. [SMC]: permeability 1.0006 at 200 Oe, Curie
|    point -196 C. Non-magnetic at all process temperatures: mu0 is right.""",
        chosen=dict(
            sigma=(1.8, "N/m [GAN19] T1 (cited [PW85] has no surface tension: "
                        "unsourced; = Mills IN718 1.84)"),
            beta=(5.0e-5, "1/K [GAN19] T1 (cited [PW85] stops at 500 K: unsourced). "
                          "[KAS19] solid density implies 5.4e-5"),
            emS=(0.4, "[GAN19] T1 (assumed equal to absorptivity). [ZHU21]'s 0.7 is "
                      "probably [ARI19]'s REFLECTIVITY 0.7 relabelled"),
            emL=(0.4, "[GAN19] T1, one value for both phases"),
            sigma_e=(6.7e5, "S/m [ZHU21] T1 LIQUID (melt carries the MHD, as the "
                            "steel/Al rule). Cross-check: Smith-Palmer with [KAS19] "
                            "A 0.94, B 5.0 and k_l 30.08 gives 6.72e5. Solid at the "
                            "solidus: 7.62e5 [KAS19] T3 (1.313 uOhm m)"),
        ),
        vap=dict(Mm=0.05869, Lv_s="6.43e6", name="nickel", Tb=3186),
        # Darcy (user 2026-12-22: "set darcy constant from wang"). Carman-Kozeny
        # 180*mu/d^2 with mu 7e-3 and d = 27 um, Wang 2021's no-field "dendritic
        # size". in625-sources-review.md sec. 7.
        darcy_txt=(
            "\n// Carman-Kozeny mushy-zone damping (user 2026-12-22: set from Wang 2021).\n"
            "//   darcy_A = 180*mu/d^2 = 180*7e-3/(27e-6)^2 = 1.728e9 N.s/m4\n"
            "//   d = 27 um: Wang et al. 2021 J. Manuf. Process. 64:10, NO-FIELD 'dendritic size',\n"
            "//   CMT-WAAM multi-layer block; the quantity is not defined in the paper\n"
            "//   (docs/analysis/in625-sources-review.md sec. 7). Yangfan 2019 top-region spacing\n"
            "//   30-40 um gives 1.4e9-7.9e8 (sensitivity). Wang's FIELD-ON 10 um stays the\n"
            "//   independent comparison. make_waam_case.py keeps this entry (refuses --darcy).\n"
            "darcy_A             1.728e9;\n"),
        lim5="""| 5. darcy_A IS SET here: 1.728e9 (Carman-Kozeny, d = 27 um from Wang 2021,
|    mu 7e-3; user 2026-12-22). See the entry at the bottom.""",
        T_fit=np.linspace(300.0, 3200.0, 29001), Td_check=2600.0, T_visit=3000.0,
    ),
}

# ---- values Ou does not publish, common to both steels ---------------------
# Each is a choice. None of them is a fitting knob: they are set once here and
# r_b is the only parameter fitted against Ou's macrographs.
CHOSEN = dict(
    # 2026-12-08: the user proposed 1.8 N/m (a negative dgamma/dT is the low-S
    # signature; low-S liquid steel is ~1.8-1.9 N/m), with the instruction to
    # prefer a SOURCED value if the references folder has one. It has two, both
    # cited by Ou 2018: Yang & DebRoy 1999 ([29]) Table IV gives 1.2 N/m for
    # HSLA-100, a low-alloy steel whose dgamma/dT is -0.43e-3 (Ou's H13 value
    # exactly) and which Y&D call low in surface-active elements (low S); Kumar
    # & Bhaduri 1995 ([30]) Table I gives 1.2 N/m for mild steel. Kept at 1.2,
    # now sourced. Neither cites a measurement for it. Sensitivity pair: 1.8
    # and 1.9 N/m (low-S liquid iron, the user's physical argument).
    sigma=(1.2, "N/m [Y&D99 Table IV, HSLA-100, low-S, same dgamma/dT -0.43e-3; "
                "K&B95 Table I, mild steel]; both cited by Ou 2018. Sensitivity "
                "1.8/1.9 N/m (low-S liquid iron); see make_transport_ou.py"),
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


_LIM5_DEFAULT = """| 5. darcy_A is NOT SET here, so the solver default 1e6 applies. Ou publishes
|    1.6e11. That is an open decision (CLAUDE.md); add  darcy_A 1.6e11;  at
|    top level to test it."""


def header(name, a, st):
    return f"""/*--------------------------------*- C++ -*----------------------------------*\\
| transportProperties -- {a['title']}
| Generated by materials/make_transport_ou.py. Do not hand-edit: regenerate.
|
| Tags: [OU21] Ou 2021 Table 1/Sec. 2.1   [OU18] Ou 2018 Table 1 (Erratum 1
| applied)   [CHOSEN] not published by Ou   [SWITCH] numerical switch
| [FIT] fitted from tagged data   [MUK18] Mukherjee et al. 2018, Comput.
| Mater. Sci. 150:369, Table 1 (Ou 2021 ref. [36])   [SMC] Special Metals
| INCONEL 625 datasheet   [BORROWED-IN718] IN718 value [MUK18] standing in
| [ASSUMED] no source; stated assumption. Source of every Ou number:
| docs/references/ou-tables-reference.md
|
| LIMITATIONS -- read before using.
|
{a.get('lim1', _LIM1_STEEL)}
|
| 2. cp is TWO-BRANCH (poly_cp_solid / poly_cp_liquid), as the source gives
|    solid and liquid separately, blended in the solver by the T-derived liquid fraction. Both branches
|    are the source's own expressions, EXACT outside the mushy band. Inside
|    it the solver's blend differs from a linear ramp by at most
|    {100*st['dev']:.2f}% (at {st['dev_at']:.0f} K); int cp dT {T_REF:.0f}-{st['td']:.0f} K: blend
|    {st['h_blend']/1e6:.5f} vs ramp {st['h_ramp']/1e6:.5f} MJ/kg. H_d is computed by
|    the solver from the SAME blend, so energy is conserved exactly. No
|    branch has a real root in its active range. REQUIRES the solver with
|    two-branch cp (28a5eb3 on); an older build stops on the missing
|    poly_cp. Old single-polynomial result: {st['old']}.
|
{a.get('lim3', _LIM3_STEEL)}
|
| 4. VAPORISATION IS OFF (Tvap switch). Ou 2021 includes vaporisation HEAT
|    LOSS (Langmuir, multicomponent) but ignores recoil pressure (assumption
|    3). This solver ties both to one factor, so Ou's combination -- loss on,
|    recoil off -- cannot be set from this dictionary. OPEN, not decided.
|
{a.get('lim5', _LIM5_DEFAULT)}
\\*---------------------------------------------------------------------------*/
"""


def body(name, a):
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

    // Two-branch cp, {a['cp_src']}. Blended by liquid
    // fraction in the solver (createFields.H cpMetal); header limitation 2.
    poly_cp_solid       ({lin(*a['cps_c'])});
    poly_cp_liquid      ({lin(a['cpl'], 0.0)});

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
{a.get('darcy_txt', '')}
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
        try:
            p, st = two_branch(name, a)
        except SystemExit as e:
            print(f"{name:9s} -> NOT WRITTEN: {e}")
            continue
        out = HERE / f"transportProperties.{name}"
        out.write_text(header(name, a, st) + body(name, a))
        h_tot = st["h_blend"] + a["L"]
        print(f"{name:9s} -> {out.name}")
        print(f"   two-branch cp: exact outside {a['TS']:.0f}-{a['TL']:.0f} K; blend vs ramp "
              f"{100*st['dev']:.2f}% worst (at {st['dev_at']:.0f} K)")
        print(f"   old single poly_cp: {st['old']}")
        print(f"   int cp dT {T_REF:.0f}->{st['td']:.0f} K: blend {st['h_blend']/1e6:.5f}, "
              f"ramp {st['h_ramp']/1e6:.5f} MJ/kg; with L {h_tot/1e6:.4f} MJ/kg")


if __name__ == "__main__":
    main()
