# IN625: review of the thesis partner's source summary (2026-12-22)

Input: "IN625 WAAM simulation — parameter sources and gaps" (Fahim, 2026-12-21, 12 pp.), copied to
`docs/references/papers/IN625-parameter-sources-Fahim-2026-12-21.pdf` (gitignored). Checked against
`materials/transportProperties.IN625` (PROVISIONAL), the solver, and the papers already in the repo
(Mills IN718 chapter = `IN 718.pdf`; Special Metals datasheet = `inconel-alloy-625.pdf`). Values below are
the summary's, NOT yet checked against the primary papers.

## 1. What changes in our property file (proposed, pending the papers)

| property | our file now | summary | source |
|---|---|---|---|
| solidus/liquidus | 1563.15/1623.15 K [SMC] | same | Gan T1, SMC, Kaschnitz |
| latent heat | 2.09e5 [BORROWED-IN718] | 2.90e5 (Weak; Zhu 2.27e5) | Gan T1 |
| viscosity | 5e-3 [BORROWED-IN718] | 7e-3 const (Mills IN718 0.196 exp(5848/T) mPa s = 7.2 at TL) | Gan T1 |
| dgamma/dT | -3.7e-4 [BORROWED-IN718] | -1.0e-4..-1.1e-4 (Gan's -2e-5 is laser-calibrated) | Zhu T1, Mills IN718 |
| surface tension | 1.8 [CHOSEN] | 1.8 | Gan T1 (Mills IN718 1.84) |
| beta | 4.8e-5 [BORROWED-IN718] | 5e-5 | Gan T1 |
| solid k, cp | SMC fits to 982/1093 C, extrapolated | Kaschnitz T3, measured to the solidus | Kaschnitz T3 |
| liquid k, cp | 31.9 / 734.5 [ASSUMED] | 30.1 / 709 | Gan T1 |
| density | 8440 (room T) | solid 8453 -> 7914 at 1290 C; liquid 7640 | Kaschnitz, Gan |
| sigma_e | 7.46e5 (solid, 1093 C) | solid 7.6e5, liquid 6.7e5 | Kaschnitz, Zhu |

The solver holds ONE constant rho and ONE sigma_e per phase: a value has to be chosen (decision).

## 2. Corrections to the summary

- Ou 2018 does NOT give the mushy constant: 1.6e11 is Ou 2021 sec. 2.1 (Ou 2018 cites Zhang/Mundra, no value).
- Our Ou validation is Fig. 7b (200 A / 22 V / 8.3 mm/s) with eta 0.77, not 0.67 / Fig. 6 / Fig. 8c.
- Seebeck coefficients are not used: the solver has no thermoelectric term (grep: none). TEMHD stays a limitation.

## 3. Problems found

**A. Heat budget at Wang 2021's CMT settings (decisive).** 105 A x 12.5 V = 1313 W. Wire 1.2 mm at 5 m/min:
0.795 g/s. Enthalpy to melt it (SMC solid cp, Gan liquid cp, L 2.09-2.90e5): 0.97-1.05 MJ/kg -> 769-833 W at the liquidus;
with superheat to 1900 / 2100 / 2571 K (Ou's 948 K superheat): 925-990 / 1038-1102 / 1304-1368 W. At eta 0.8 (1050 W) the
Ou surface flux I U eta - H_d is ~60 W at 1900 K and NEGATIVE above ~2050 K. Ou's subtractive heat-source model is not
usable with these averages as they stand. Possible reasons: CMT mean power (mean of u*i) exceeds mean U x mean I; CMT
droplets are cooler than GMA spray; the averages are display values. Needs Wang's paper (does it give power or a waveform?).
**B. Single bead vs wall.** Wang's results (dendrite 27 -> 10 um, wall outline) are from a multi-pass block; our model
deposits one bead on a plate. Scope decision.
**C. Substrate.** One metal phase in the solver (as all-H13): a Q345 substrate is not representable. IN625 substrate is
also what a wall's upper layers sit on.
**D. Field direction.** A transverse (horizontal) 20 mT field crosses the vertical welding current into a SIDEWAYS push,
not the rotation of the axial H13 case. Direction from Wang Fig. 7 to be confirmed.
**E. Darcy constant.** Now calculable: Wang's no-field dendrite size 27 um (Yangfan 30-40) with mu 7e-3 gives
C = 180 mu / d^2 = 1.7e9 N s m^-4 (molecular mu). Using the FIELD-OFF size for both runs keeps C a fixed model input.
**F. Enhancement factors** (Ou's k x10, mu x18 for H13): apply to IN625 or not.

## 4. Primary check of the three papers (2026-12-22; papers in `docs/references/papers/{kaschnitz2019,gan2019,zhu2021}.pdf`)

**Kaschnitz 2019 (Int. J. Thermophys. 40:27), Table 3: MEASURED, 20-1290 C, solid only.** cp (DSC) 0.419 -> 0.663 J/g K
(1290 C inter/extrapolated; kink 540-620 C, precipitation), rho 8453 -> 7914, diffusivity (laser flash), k 10.1 -> 32.3
(calculated), resistivity 1.265 -> 1.313 uOhm m (pulse heating, to the solidus 1295 C). Smith-Palmer A 0.94, B 5.0 W/m K.
NO liquid data. Volumetric expansion from its density: (8453/7914 - 1)/1270 K = 5.4e-5 /K.
**Gan 2019 (IMMI), Table 1: SECONDARY.** rho_s 8440 / rho_l 7640, cp_s 0.2441T + 338.39 (= the SMC fit in our file),
cp_l 709.25, k_s 0.0163T + 4.5847, k_l 30.078, L 290 kJ/kg (unit printed kJ/kg K, typo) all from Capriccioli & Frosi 2009
(an FE welding-procedure paper, not a measurement); Ts/Tl 1563/1623, mu 7e-3, beta 5e-5, gamma 1.8 from Pawel & Williams
(ORNL 1985 survey). dgamma/dT -2e-5 and absorptivity CALIBRATED (laser; do not use). Table 3 (KF/PDAS, from Ghosh 2017):
k 0.48, Gamma 3.65e-7 K m, dT0 60 K, D_l 3e-9, D_s 1e-12; KF lambda_p = A (dT0 D_l Gamma/k)^0.25 G^-0.5 R^-0.25 with A 0.98
calibrated on AM-Bench laser tracks. Its own Darcy term is 180 mu/delta^2 with delta = 1 um (laser PDAS), B 1e-3. Table 2
composition (headed IN718, typo): S 0.001 wt%.
**Zhu 2021 (Metals 11:1846), Table 1: SECONDARY** (Arisoy 2019, Criales 2016: both laser FE modelling papers). Ts/Tl
1528/1610 (differs from everyone else; not used), L 2.27e5, k_l 30.05, sigma_s 0.75e6, sigma_l 0.67e6, cp_s(Ts) 600,
cp_l(Tl) 775, dgamma/dT -1.0e-4, emissivity 0.7, Seebeck -10.95/-16 uV/K. Viscosity polynomial is NEGATIVE at 1610 K
(-0.033 Pa s): garbled, not used.
**Cross-checks:** Smith-Palmer with Kaschnitz's A, B and k_l 30.08 gives sigma_l = 6.72e5 S/m at 1623 K, the same as Zhu's
0.67e6 (two routes agree). Mills IN718: mu 0.196 exp(5848/T) mPa s = 7.2 at 1623 K (agrees with 7e-3); dH_fus 210 J/g
measured, 270 estimated; k_l 29.6; gamma 1.84.

## 5. Citation trace through the cited sources (2026-12-22; Capriccioli & Frosi 2009, Arisoy 2019, Pawel & Williams 1985, Ghosh 2017 added by the user)

**Result: no paper in hand contains a measured IN625 melt property.** Every solid-state value traces to one dataset; every
melt value (L, cp_l, k_l, rho_l, mu, gamma, dgamma/dT) is either unsupported by the paper it cites or an IN718 stand-in.

| value (who uses it) | cited source | what the source actually has |
|---|---|---|
| L 290 kJ/kg (Gan) | Capriccioli & Frosi 2009 [43] | **Not there.** IN625 Table 2 stops at 1523 K (1250 C), 40 K BELOW the 1563 K solidus; no IN625 latent heat anywhere (the latent-heat text is about AISI 316). Unsourced. |
| rho_l 7640 (Gan) | Capriccioli [43] | **Not there.** Density column ends at 1023 K (8083.8). Unsourced. |
| cp_l 709.25, k_l 30.078 (Gan) | Capriccioli [43] | The **last SOLID row** (1523 K: cp 709.25, k 30.078) held constant. Not liquid data. |
| cp_s 0.2441T+338.39, k_s 0.0163T+4.5847 (Gan) | Capriccioli [43] | Linear fits of Table 2 (cp 405.5 + 0.243 T[C]; Capriccioli's data are the ITER database). Our current `poly_cp_solid` (338.9384 + 0.2437364 T) is the same line. |
| Ts/Tl 1563/1623, mu 7e-3, beta 5e-5, gamma 1.8 (Gan) | Pawel & Williams 1985 [44] | **Not there.** ORNL/TM-9616 covers 4-500 K only (density 8440, cp, resistivity, k; Table 4). No solidus, liquidus, viscosity, surface tension. mu 7.2e-3 and gamma 1.84 are Mills' **IN718** values: Gan's are most likely IN718 stand-ins (inference). |
| L 227, cp_s 338.98+0.2437T, cp_l 735, k_s 5.331+0.015T, k_l 30.05 (Arisoy Table 1) | Criales, Arisoy & Ozel 2016 [5] | Not checked (paper not in hand). Arisoy's solid cp is again the Capriccioli line; k_s within ~3 % of it. |
| cp_l 775, dgamma/dT -1e-4, eps 0.7, sigma_e, Seebeck, mu poly (Zhu) | Arisoy 2019 [37], Criales 2016 [38] | **Arisoy has none of these** (its cp_l is 735, not 775; no dgamma/dT, mu, sigma_e, Seebeck). Arisoy lists **reflectivity 0.7**: Zhu's "emissivity 0.7" is probably that number relabelled (inference). Whatever remains must be in Criales 2016. |
| k 0.48, Gamma 3.65e-7, dT0 60, Dl 3e-9, Ds 1e-12 (Gan Table 3) | Ghosh 2017 [49] | Ghosh Table 2, "after Nie et al. 2014": a **Ni-5 wt% Nb binary standing in for IN718**, dT0 **57** K (Gan printed 60). Not IN625. |
| KF constant A 0.98 (Gan) | Kurz & Fisher via Ghosh | Ghosh writes KF as **4.3**(Gamma dT0 Dl/k)^0.25 G^-0.5 V^-0.25; 0.98 is Gan's calibration. |

**Consistency of the solid data:** Capriccioli/ITER (cp 709 J/kg K, k 30.1 at 1250 C) vs Kaschnitz MEASURED (cp 663, k 32.3 at
1290 C; solidus measured 1295 C = 1568 K, vs 1563 K used). Pawel & Williams (300 K): rho 8440, cp 440, resistivity 1.291 uOhm m
(Kaschnitz 1.265 at 20 C). Kaschnitz stays the solid source.

**Darcy spacing consequence** (G 5e4 K/m, R 4 mm/s, mu 7e-3): d = 10.5 um with A 0.98 (C = 1.1e10), 46 um with KF's 4.3
(C = 6.0e8). The KF constant alone moves C by 19x; dT0 57 vs 60 changes d by 1 %. The Darcy constant needs a decision on A.

**Papers that would actually close the gaps:**
1. Heugenhauser & Kaschnitz 2019, High Temp. High Press. 48(4):381-393, doi 10.32908/hthp.v48.726: **measured IN625 density,
   solid AND liquid, 150-1400 C** (Kaschnitz 2019 ref [12]). Settles rho_l and gives the expansion coefficient.
2. Criales, Arisoy & Ozel 2016, IJAMT 86:2653-2666: the end of the L 227 / cp_l / dgamma/dT chain.
3. Maglic et al. 1994 (calorimetric and transport properties of Zircaloy 2, Zircaloy 4 and Inconel 625): title only; may hold a
   measured enthalpy of fusion. Unverified.

## 6. Property file SET (user, 2026-12-22: "just use values that are found in the papers")

`materials/transportProperties.IN625`, regenerated by `materials/make_transport_ou.py` (the other four alloy files regenerate
byte-identical). No [BORROWED-IN718] or [ASSUMED] value is left. Tie-break where papers disagree: a MEASUREMENT (Kaschnitz)
first; then a value whose citation has NOT been shown false (sec. 5) over one whose citation has.

| property | value | source | was |
|---|---|---|---|
| Ts / Tl | 1563.15 / 1623.15 K | Gan T1, Arisoy T1, SMC (Kaschnitz measured Ts 1568 K) | same |
| rho (one constant) | 8440 | Arisoy, Zhu (one constant); Gan solid; Pawel & Williams; SMC | same |
| solid k | 5.0280 + 0.017438 T | Kaschnitz T3 MEASURED to the solidus, linear, worst 1.2 % | SMC fit extrapolated 308 K |
| liquid k | 30.05 | Arisoy T1 = Zhu T1 | 31.9 [ASSUMED] |
| solid cp | 311.52 + 0.33667 T - 7.0029e-5 T^2 | Kaschnitz T3 MEASURED, quadratic: enthalpy 293-1563 K exact, worst local 6.3 % inside the 540-610 C step (no degree 1-5 below 5.3 %; above cp_fit's 2 % LOCAL_TOL, disclosed); 666.7 at Ts vs 663 measured | SMC line (= Capriccioli) |
| liquid cp | 735 | Arisoy T1 | 734.5 [ASSUMED] |
| latent heat | 2.27e5 | Arisoy T1 = Zhu T1 (Gan's 2.90e5 not in its source: sensitivity) | 2.09e5 IN718 |
| viscosity | 7.0e-3, molecular | Gan T1 (unsourced in its citation; = Mills IN718) | 5e-3 IN718 |
| surface tension | 1.8 | Gan T1 (same caveat) | 1.8 [CHOSEN] |
| dgamma/dT | -1.0e-4 | Zhu T1 (Gan's -2e-5 is calibrated) | -3.7e-4 IN718 |
| beta | 5.0e-5 | Gan T1 | 4.8e-5 IN718 |
| sigma_e | 6.7e5 (liquid) | Zhu T1; Smith-Palmer with Kaschnitz gives 6.72e5 | 7.46e5 (solid, SMC) |
| emissivity | 0.4 / 0.4 | Gan T1 | 0.4 / 0.3 [CHOSEN] |
| enhancement of k_l, mu | NONE | no IN625 paper gives a factor | none |

Consequence: int cp dT 300 -> 2600 K = 1.461 MJ/kg, + L = 1.688 MJ/kg (the droplet-enthalpy scale).
**Not in this file, still open:** darcy_A (Carman-Kozeny needs the dendrite spacing: Kurz-Fisher constant 0.98 [Gan, calibrated]
or 4.3 [KF via Ghosh] moves C 19x, sec. 5), h_conv (process side; file keeps Ou's 8), and the process parameters (user).
Sensitivity candidates: L 2.90e5, rho 7914 (Kaschnitz at Ts), dgamma/dT -2e-5.

## 7. Measured WAAM IN625 dendrite spacings: Wang 2021 and Yangfan 2019 (2026-12-22, for the Darcy constant)

**Wang et al. 2021, J. Manuf. Process. 64:10-19** (CMT-WAAM, 105 A / 12.5 V / 4 mm/s = 328 J/mm nominal, 60 s dwell,
multi-layer block ~2 x 2 cm section, transverse 20 mT). Text: "the dendritic size under magnetic field condition is about
10 um, which is about 1/3 of that without the magnetic field (about 27 um)". **"Dendritic size" is not defined**: no
statistic, no count, no height in the block; "laser confocal microscope ... to quantitatively analyze the size of the
microstructure". Figure reading (Fig. 6c/d, 20 um bars = 113 px at 400 dpi, autocorrelation, LOW confidence): bright
streak period ~50 um (off) and ~19 um (on); secondary arms ~5-14 um (noisy). The on/off ratio 2.6 matches Wang's 2.7, so
the 27 um is most likely a primary-spacing-type measure (or half the streak period if trunks and boundaries both show as
streaks). Not resolvable from the figure.
**Yangfan et al. 2019, Surf. Coat. Technol.** (CMT-WAAM, 148 A / 14.6 V, 8-10 mm/s, 216-270 J/mm, 15-layer blocks, 400 C
interpass). "The dendritic crystal spacing of the TOP region is found to be 30-40 um", stated as coarsened by heat
accumulation; middle = cellular-dendritic, bottom (near substrate) = fine cellular, **no number for either**.

**Consequence for C = 180 mu/d^2 (mu 7e-3):** d 27-40 um -> C = 1.7e9 .. 7.9e8. Kurz-Fisher at the H13 field-off G, R:
4.3 (theory) -> 46 um, C 6.0e8; 0.98 (Gan, laser-calibrated) -> 10.5 um, C 1.1e10. **The measured WAAM spacings sit near the
theory constant and 3-4x above Gan's laser calibration.** Both are blocks, not single beads, and both are CMT (the user's
process is GMAW). If 27 um sets C, only Wang's field-on 10 um remains an independent comparison.

**DECIDED (user, 2026-12-22): IN625 darcy_A = 1.728e9 = 180 x 7e-3 / (27e-6)^2, from Wang 2021's no-field 27 um.** Written in
`materials/transportProperties.IN625` (generator `make_transport_ou.py`, with its source). `make_waam_case.py` now keeps a
materials-file darcy_A instead of adding its default Carman-Kozeny (d = 15 um); an explicit `--darcy` on such a material is
refused. Tested by scratch builds: IN625 -> one darcy_A 1.728e9; IN625 + `--darcy 1e9` -> refused; H13enh + `--darcy 1.6e11`
-> unchanged. Sensitivity partner if ever run: 7.9e8 (Yangfan 40 um). Comparison target left independent: Wang field-on 10 um.

## 8. Feasibility of Ou 7b's process (200 A / 22 V / 8.3 mm/s, wire 1.094e-7 m3/s) for IN625 (2026-12-22)

Computed from the two material files (H13enh check reproduces the accepted case's arc_Hd_W 1648.2 exactly).

| check | H13enh (accepted) | IN625 | verdict |
|---|---|---|---|
| H_d at T_d 2673 / 2571 K | 1648 / 1577 W | 1608 / 1539 W | PASS: surface flux 52.5 / 54.6 % of U I eta 3388 W; stays positive up to 2.1x the wire feed |
| Rosenthal solidus depth (conduction only, mean solid props, Q 3388 W) | 3.81 mm | 3.88 mm (+2 %) | PASS at 2.0 s: same conduction scale; H13's 2.0 s penetration 2.6-2.7 mm leaves ~1.3 mm on the 4 mm plate |
| Marangoni velocity scale (|dg/dT|)^(2/3) (rho mu)^(-1/3) | 1 | 0.91 | similar |
| liquid k / mu | 304 / 0.105 (Ou ENHANCED) | 30.05 / 7e-3 (molecular) | **MODEL CHANGE, not a material change** (below) |
| sigma_e | 7.7e5 | 6.7e5 | Joule +15 % of a small term; Lorentz unchanged (same J) |

**Issue 1, enhancement.** The accepted model runs Ou's enhanced liquid k (x9.8) and mu (x18.4); the IN625 file is molecular.
Running IN625 molecular changes the pool model at the same time as the material, so the acceptance does not transfer cleanly:
liquid conduction 10x lower (hotter pool, watch max T vs ~3000 K boiling, vaporisation is off), mu 15x lower (field-driven
flow less damped, Re ~20 -> ~360 at 0.1 m/s, 3 mm), smaller timesteps -> longer wall time; the field-on run's ~83 vCPU-h may
exceed the ~108 left. Applying Ou's factors to IN625 gives k_l 294, mu 0.129, and Carman-Kozeny at 27 um 3.2e10 (C scales with mu).
**Issue 2, wire burn-off.** IN625's resistivity is ~1.3 uOhm m from room temperature (Kaschnitz); steel's is several times lower
until hot. Stickout Joule heating at 200 A over 15 mm of 1.2 mm IN625 wire is ~0.68 kW against ~0.90 kW to melt the 7b wire
rate: a real constant-voltage GMAW source would likely draw LESS than 200 A at this feed (or burn more wire at 200 A). The model
takes I and wire feed independently, so it runs either way; the pair is a disclosed model condition unless an IN625 GMAW
current-vs-feed chart (1.2 mm ERNiCrMo-3) confirms it. Inference, not a measurement.
**Minor:** K&B droplet radius/velocity are steel values at 200 A (IN625's surface tension 1.8 vs 1.2 N/m would give larger
drops); droplets enter as time-averaged pressure, so only the momentum flux is affected.

## 9. DECIDED (user, 2026-12-22)

- **No enhancement** of IN625 liquid k or mu (sec. 8 option b): molecular k_l 30.05, mu 7e-3, darcy_A 1.728e9 as filed. Disclosed
  as a MODEL change relative to the accepted H13 model (Ou's x9.8 / x18.4), not only a material change. Watch: max T vs ~3000 K
  (vaporisation off), wall time, and the cloud budget for the field-on run (~108 vCPU-h left; H13 field-on cost 83).
- **Field-on run: axial 50 mT, the same direction as the H13 field-on run** (`--bfield 0,0,0.05`).
- Process: Ou 7b (200 A / 22 V / 8.3 mm/s, 7b wire volume), eta 0.77, r_b 2.0 mm, to 2.0 s, Phase 3 model, ExaCA recorder.
- Still open: droplet temperature (2673 K as accepted, or 2571 K = same 948 K superheat, the Ti precedent).

## 10. Search for an IN625 paper with full process parameters AND droplet temperature (2026-12-22): NONE FOUND

Web searches (IN625/ERNiCrMo-3 GMAW droplet temperature; calorimetry; pyrometry; WAAM IN625 CFD) found no IN625 or nickel-wire
droplet-temperature measurement. Closest items:
- **Le, Tashiro, ..., Mendez, Welding Journal 2026, doi 10.29391/2026.105.014** (read): calorimetric droplet temperatures, 1.2 mm
  ER70S-6 solid wire, pure Ar 20 L/min, CTWD 20 mm, 210-290 A, 27.0-30.5 V (arc length 6 +- 1 mm): **GMAW average 2294 C = 2567 K**
  (MCAW 1900-2145 C). Steel, not IN625; 2567 K at ~210-290 A is 106 K below Ou's 2673 K (405 A extrapolation), and its
  superheat over ER70S-6's ~1790 K liquidus (~775 K) would put IN625 at ~2400 K (inference). Travel speed not relevant (water-
  cooled cathode).
- McIntosh 2017 MSc (U. Alberta): calorimetry of Ni/WC tubular wires (not checked; not IN625 solid wire).
- A Welding in the World 2026 paper on IN625 WAAM overhang CFD (doi 10.1007/s40194-026-02601-0): paywalled, inputs unknown.
- A WAAM GMAW weld-pool model (ResearchGate 322745311) assumes T_d 2500 K; alloy not confirmed.
Conclusion: the IN625 droplet temperature can only be set by a rule; candidates 2673 K (accepted H13 value), 2571 K (same 948 K
superheat, Ti precedent), ~2400 K (Le et al. measured steel superheat). Spread 2400-2673 K moves ~190 W of 3388 W between the
droplet and surface paths; the total heat input is unchanged.

**Addendum (2026-12-22): Haelsig, Kusch & Mayr 2015 (Weld World 59:191, IN HAND, `haelsig.pdf`, the eta 0.77 source) MEASURES
droplet temperature** (pipe-electrode + droplet calorimeter; G3Si1 steel, PULSED GMAW, 15 L/min Ar, CTWD 10 mm, drop height 70 mm).
Fig. 10 (read from the printed labels): d = 1.2 mm: 2403 / 2442 / 2508 C at 4 / 6 / 8 m/min = 2676 / 2715 / 2781 K; d = 1.0 mm:
2502 / 2570 / 2622 C. Fig. 12 (1.0 mm, 6 m/min): 2368-2537 C over CTWD 9-24 mm (+150 K from 9 to 18 mm: stick-out resistive
heating; falls beyond 18 mm). Abstract: 2350-2700 C overall; droplets contribute only in a minor manner to penetration.
**Ou 7b's wire feed is 5.8 m/min of 1.2 mm wire -> Haelsig ~2715 K; Ou's 2673 K is 40 K below it and 106 K above Le et al.'s
2567 K (continuous GMAW, 1.2 mm, CTWD 20 mm, pure Ar).** Measured steel GMAW droplets at this wire size and feed: 2567-2781 K.
Both are steel. For IN625, the higher wire resistivity adds stick-out heating, which Haelsig's CTWD result shows RAISES droplet
temperature (inference: IN625 droplets no colder than steel's at the same feed).
Other droplet-temperature literature found (not read): Soderstrom, Scott & Mendez 2011 WJ (calorimetry, steel; minimum at the
globular-spray transition); McIntosh, Chapuis & Mendez 2016 WJ (Ar-CO2 blends lower T_d); Scott 2011 / McIntosh 2017 MSc theses
(U. Alberta; Ni/WC tubular wires); Nakata et al. (two-colour pyrometry, steel); Wilhelm/Goett/Schoepp/Uhrlandt (pulsed GMAW,
argon-iron, enthalpy and temperature); Tichelaar et al. 1977 (Ou's 2673 K, via Yang & DebRoy). None is IN625.

**Second search (2026-12-25, user: "a published value of droplet temperature from an established IN625 WAAM paper"): STILL NONE VERIFIED.**
No measured IN625/nickel-wire value found. Unread candidates that model an IN625 arc pool with droplets (publisher pages refused automated
access; the user must open them): He et al., Weld. World 2026 (10.1007/s40194-026-02601-0; WAAM overhangs). ~~Xue et al., J. Mater. Res.
Technol. 2023, 25:6356 (IN625 CMT overlay on X65 pipe)~~ READ 2026-12-25 (user's copy): purely experimental, no simulation, NO droplet temperature. OpenWAAM (arXiv 2612.12145)
has IN718 but prints no droplet temperature.
Yu 2026 condition vs Haelsig's: same 1.2 mm wire, CTWD 10 mm, argon; feed 3.24 m/min vs his lowest 4 m/min = 2676 K (steel, pulsed).
For Yu's feed H_d changes ~0.38 W/K: 2567-2781 K gives ~858-939 W (898 at 2673) of 1940 W; the total heat is unchanged.

## 11. IN625 Phase 3 pair LAUNCHED (user 2026-12-22)

"okay rebuild. start the field on run on cloudHPC and field off run on this pc." T_d 2673 K kept (sec. 10 addendum).

| run | case | where | started |
|---|---|---|---|
| FIELD OFF | `cases/ou-steel/ou7b-IN625-eta0p77-rb2-p3-exaca` | local, 6 ranks, simple (6 1 1), binary p3f2935e2 | ~13:50 +06 |
| FIELD ON (axial Bz +50 mT, same direction as H13) | `cases/ou-steel/ou7b-IN625-eta0p77-rb2-p3-Bz50mT-exaca` -> bundle `cases/ou-steel/cloud/ou7b-cloud-IN625-p3-exaca-Bz50mT` | cloudHPC job **96361**, 8 vCPU highcore regular, solver compiled there from f2935e2 | 07:41 UTC (13:41 +06) |

Both: `make_waam_case.py --ou 7b --material IN625 --eta 0.77 --rb 0.002 --phase3 --exaca --end 2.0 [--bfield 0,0,0.05]`.
Checks before launch: vs the H13 field-off case every non-material file is identical (mesh, schemes incl. upwind, solver
settings, initial fields, process, controls); the differing lines are exactly the material set (sec. 6), darcy_A 1.728e9,
H_d 1608.3 / arc 1779.74 W, recorder TL 1623.15 K. Field on vs off: B_applied_T only (diff verified). Cloud bundle vs the
96254 bundle (H13 field on, ran clean): identical solver archive, mesh, 0/ fields and decomposition; differences = the
material/TL/H_d lines only; all dictionaries parse (foamDictionary -expand). Local log confirms: two-branch kappa/cp, Phase 3
current solve (sigma 6.7e5 / 0.67), B (0 0 0), recorder TL 1623.15 K, power target 1779.74 W.
Cloud estimate 85.2 vCPU-h (step time calibrated on 96254's 82.97 vCPU-h); account ~108 vCPU-h before submit. RISK: IN625's
molecular viscosity (7e-3 vs H13's enhanced 0.105) may shrink Courant-limited steps once the pool forms; then the job costs
more and could exhaust the account before 2.0 s (writes every 0.1 s survive). Watch the step rate after ~0.3 s on the local twin.
As for H13, platform/decomposition differ between the pair (noise floor unknown, disclosed). NOT a validation pair; watch max T
vs ~3000 K (vaporisation off). Post-processing: `bead_trajectory.py --iso=1563.15`.

**FIELD-OFF RUN INTERRUPTED AND RESUMED (2026-12-24).** The PC went down at 04:42 on 23 Dec with the local run at t = 1.2573 s
(no solver error in the log). Resumed (user) from the 1.2 s save at 18:25 on 24 Dec with `tools/resume_on_grid.sh` (same binary p3f2935e2;
1.2 s is on the write grid, so writes stay at 0.1 s multiples). Restart check at t = 1.20127 s vs the original log: metal volume
fraction identical to 10 digits, interface Courant max to ~2e-6 relative; droplet state restored.
- Log and `events_p*_from0.csv` trimmed back to 1.2 s (37 later events cut, they are re-recorded; 305 kept = the log's count). Originals
  in the case's `backup-before-restart-1p2/`.
- **ExaCA consequence:** the recorder does not save its state. The 1325 cells molten or cooling at 1.2 s lose their history: those
  still above TL re-record with tm = -1 (tl, cr, G valid) and `tools/export_exaca.py` DROPS them; those between TL and TL-10 K at the
  restart are lost. Rebuild tm from the saved fields before exporting, or disclose the gap.

**INTERRUPTED AND RESUMED A SECOND TIME (2026-12-24).** The PC went down uncleanly at ~23:07 (Windows event 41, as on 23 Dec; cause unknown)
with the run at t = 1.5316 s, no solver error at the end of the log. Resumed (user) from the 1.5 s save at 23:12, same script and binary.
Restart check at t = 1.5005 s vs the original log: metal volume fraction identical to 10 digits, T initial residual equal to ~3e-5 relative;
droplet state restored (58 droplets).
- Log and `events_p*_from1.2.csv` trimmed back to 1.5 s (34 later events cut, 154 kept = the log's count). Originals in `backup-before-restart-1p5/`.
- **Second ExaCA gap:** the 1469 cells molten or cooling at 1.5 s lose their history, with the same consequence as at 1.2 s above.

## 12. IN625 FIELD ON (cloud 96361) at 2.0 s: clean run, NO STEADY BEAD (2026-12-24)

Downloaded by the thesis partner (the API answers our key with 403 "A technical problem has occurred"; a fake key gets "Unauthorized").
Unpacked to `cases/ou-steel/ou7b-cloud-IN625-p3-exaca-Bz50mT`. Reached 2.0 s, `End`, no FATAL; 20 writes; ClockTime 50770 s x 8 vCPU =
112.8 vCPU-h (estimate 85.2; ~108 were left: exhausted credit is a likely, UNCONFIRMED cause of the 403). Material identical to the local
field-off case; caseParameters differ only in B_applied_T. Max metal T at the writes 2717 K (< 3000 K).

**Deposit drains backward** (`tools/deposit_ax.py`, `results/ou7b-IN625-p3-Bz50mT.deposit_ax.txt`), the 7b run 1 failure pattern:
- pool 19 mm long (x -5.25..13.75), 988 liquid cells at 2.0 s and still growing (515 cells in H13 field off at 1.0 s, 414 at 2.0 s);
- A(x) 21.1-21.4 mm2 at x -6..-2, 10.6 at x 2..4, 0.6-2.3 at x 6..12, against 13.2 fed. H13 field on at 2.0 s: 14.8-16.2 over x -4..4;
- window x 2.75-3.75: surface width 11.55 mm, crown 1.28, penetration 1.44 (1563 K envelope). The window is still partly liquid: not a bead result.
**[SUPERSEDED by sec. 13: from 0.8 to 1.5 s the field-off run does NOT gouge and drains far less]** **Not caused by the field alone:** at 0.8 s the field-off run shows the same form (pool x -7.25..3.25; A 10.5-10.8 at x -6..-2, 5.7 at x 0..2)
against field on (pool x -7.75..3.75; A 11.2 / 9.6, 4.1). HYPOTHESIS, untested: molecular mu 7e-3 and k 30 (H13enh: 0.105 and 304) and
darcy_A 1.7e9 (1.6e11) let the pool stay long and flow. H13 with molecular properties (7b run 1) also drained.
**Stirring:** clockwise at every write, <u_theta> -0.06..-0.20 m/s, swirl -0.32..-0.89, F_theta ~-1e5 N/m3.
**ExaCA export** (`results/exaca_ou7b-cloud-IN625-p3-exaca-Bz50mT/`): 1322 events in 1270 cells; 1295 cells still open at 2.0 s, no steady stretch.
Not usable as a steady-bead input. Field effect on G/R: only after the field-off run ends.

## 13. Why no steady bead? Cause analysis (user, 2026-12-24; `tools/steady_bead_check.py`, `results/ou7b-IN625-steady_bead_check.txt`)

Existing runs only, no new simulation. LAG = centroid of the net added metal behind that of an evenly laid bead. TWO separate problems:

**(1) The pool is too long: heat + material, not the field.** Pool behind the arc at 1.5 s: field on 13.2, field off 13.2 mm, both still
growing; H13enh 6.7 (6.4 at 2.0 s, settled).
- H13enh is not solid sooner: metal above the SOLIDUS reaches 15.4 mm at 2.0 s (IN625 on 17.9). H13's rear 9 mm is MUSH, held by
  darcy_A 1.6e11 over a 140 K range; IN625's range is 60 K, so its rear 17 mm is free LIQUID.
- Liquid k, one-variable pair at 0.6 s (`cavC` 304 vs `cavC-klam` 30.96, both H13, mu enhanced): pool 5.7 -> 7.2 mm, lag 0.13 -> 0.42.
  k 170.6 (R3) at 2.0 s: pool 9.4 vs 6.4 (that comparison also differs in the Phase 3 model).
- Rosenthal estimate (inference; Q 3388 W, 8.3 mm/s, 408 J/mm) to the solidus: IN625 ~18 mm (thick plate) to ~34 mm (4 mm thin plate);
  a long pool is what this heat input should give in IN625 on a 4 mm near-adiabatic plate.
**(2) The deposit is swept out from under the arc: mainly the FIELD.** Same mesh, material, process:

| t (s) | lag on / off (mm) | gouge below plate top on / off (mm3) |
|---|---|---|
| 0.6 | 1.10 / 1.23 | 0 / 0 |
| 1.0 | 2.76 / 1.49 | 1.9 / 0 |
| 1.5 | 4.13 / 1.72 | 9.6 / 0 |
| 2.0 | 5.63 / (pending) | 14.2 / (pending) |

- Surface 1 mm behind the arc at 1.5 s (|y| < 2): on -0.39 mm, off +0.74. On is lower on y<0 (-0.45 vs +0.18), the swirl's side.
- Swirl 0.14-0.20 m/s at r 1-4 mm: 0.5 rho u^2 = 79-169 Pa = 1.0-2.0 mm of metal, the size of the ~1.1 mm dip. H13 with the same field:
  0.07 m/s, 0.24 mm, no gouge (mu 0.105 vs 0.007, 15x). Supported by magnitude, not proven by a controlled run.
- Off/on also differ in platform and rank count; a monotonic 2.4 mm divergence is not expected from that.
**Warning:** AISI 1040 with molecular properties and NO field also failed: lag 2.38 at 1.5 s, 3.91 at 2.0, 8.47 at 3.0 (gouge 28.8 mm3).
IN625 field off is milder at 1.5 s (1.72, no gouge) but its pool is still growing: it may fail later. Not separable from data in hand:
viscosity vs darcy_A, and the arc + droplet pressure (500 + 222 Pa peaks, identical in all these runs, so not the DIFFERENCE).

## 14. IN625 FIELD OFF at 2.0 s: no gouge, mild drainage, pool NOT settled (2026-12-25)

Local run finished 05:41 on 25 Dec (solver exit 0, `End`, no FATAL; reconstructed, 20 writes). Files `results/ou7b-IN625-p3-off.*`,
`ou7b-IN625-p3-off-vs-on.front_gr.txt`, `ou7b-IN625-steady_bead_check.txt`. Max metal T at the 1.6-2.0 s writes 2713 K (< 3000 K).

| at 2.0 s | field off | field on (50 mT) | H13 field off |
|---|---|---|---|
| liquid pool behind the arc (mm) | 15.4 (1.8 s: 14.7) | 16.9 | 6.4 |
| lag of the deposit (mm) | 2.40 | 5.63 | 1.74 |
| gouge below the plate top (mm3) | 0 | 14.2 | 0 |
| A(x) at x -4..-2 / 2..4 (mm2; fed 13.2) | 15.5 / 12.8 | 21.4 / 10.6 | - |
| surface width / crown, x 2.75-3.75 (mm) | 11.04 / 1.66 | 11.55 / 1.28 | - |
| penetration, 1563 K envelope (mm) | 1.75 | 1.44 | - |

- **Sec. 13 cause (2) holds to 2.0 s:** gouging occurs only with the field on; lag 2.3x larger with it. (Platform/rank count also differ.)
- **Cause (1) holds too:** the field-off pool still lengthens (13.2 -> 15.4 mm over 1.5-2.0 s), though liquid volume is flat since 1.7 s
  (165-170 mm3) and the lag flat since 1.8 s (2.34-2.41). Window x 2..4 is still liquid: not a finished bead section, and later drainage
  (as 1040_molec at 3 s) is not excluded. Milder than 1040_molec at 2.0 s (lag 3.91, gouge 3.4).
- **Stirring:** off <u_th> ~0 (|swirl| <= 0.03 over 1.6-2.0 s), <|u_h|> 0.08-0.09 m/s; on -0.06..-0.08 and 0.16-0.18 m/s (~2x).
- **Front G/R, off vs on:** changes swing in sign between 1.0, 1.5 and 2.0 s (G -2 / -27 / -3 %, R -20 / +15 / +15 %). Neither pool is
  steady: NOT a field effect on grain to quote.
- ExaCA: recorder restarted at 1.2 and 1.5 s (sec. 11); 1645 cells still open at 2.0 s. Not exported.

## 15. PROPOSED: IN625 pair on Yu et al. 2026's process (2026-12-25; NOT built, NOT confirmed by the user yet)

Yu 2026 (Weld. World 70:5495, 10.1007/s40194-026-02408-z) Table 3: 140 A, 18 V, 35 cm/min (5.833 mm/s), wire 324 cm/min (54 mm/s), 1.2 mm wire,
torch-to-work 10 mm, 90 deg, Ar 18 L/min, 10 mm low-carbon steel plate; weaving, 18 layers; field 80 G transverse for the characterised wall (E6).
Its text and table disagree: height +15.3 % claimed, +12.2 % from Table 4 (E5), +9.4 % (E6); roughness is HIGHER with every field; no grain size.
Derived: wire volume 6.107e-8 m3/s, A_d 10.47 mm2; U I eta 1940.4 W = H_d 897.9 + arc 1042.5 (eta 0.77, T_d 2673 K).
Droplet (K&B chain of droplet-model-derivation.md, which reproduces its H13 200 A row 0.873 / 0.575): 140 A, gamma 1.8, rho 8440, L_a 5 mm ->
R 0.962 mm, v 0.469 m/s, 16.4 Hz, impact pressure 83 Pa. v_detach is negative (taken as 0: I* = 213 A, globular); PIT radius used as for Ou 150 A,
the force-balance (SFBT) radius would be ~1.64 mm. gamma 1.2 instead of 1.8 gives 0.938 / 0.472.
Open: transverse 8 mT with +y (J down x B +y = push toward +x, forward); 3 s; no gas jet; self-field slab length substrate_L_m for a 10 mm plate.

## 16. Yu 2026 FIELD OFF: launched (user 2026-12-25: "run 2s field off first")

Case `cases/ou-steel/yu26-IN625-eta0p77-rb2-p3-exaca`, local 6 ranks (6 1 1), binary p3f2935e2:
`make_waam_case.py --ou yu26 --material IN625 --eta 0.77 --rb 0.002 --phase3 --exaca --plate 10 --zfine 5 --end 2.0 --case <dir>`.
Inputs as sec. 15; 224,000 cells (112 x 50 x 40), 0.5 mm to z -5 then graded to 1.26 mm at -10; substrate_L_m 0.010 (self-field slab = plate).
Diff against the 7b IN625 field-off case: process, droplet, plate and recorder lines only; material, schemes, solver settings identical.
2.0 s = 11.7 mm of track: a HEALTH CHECK, not a bead result. Stop if gouged or draining; resume to 3 s if healthy but still growing.
Field on (8 mT transverse) is not built; it waits for this result.

**Recorder fixed** (`tools/exacaRecorder.template`): its six state fields are written at every save and restored on restart. Test on a scratch
copy of the 7b IN625 field-off run from 1.9 s, 100 steps straight through vs resumed at the save: exaState identical in every cell
(1416 open), tm/tl equal to 5e-6; T differs by at most 8e-4 relative (ordinary restart divergence). No event completed in the test window, so
the CSV writing itself was not re-exercised (unchanged code). After a crash, events completed after the restart time must still be cut from the old CSVs.

## 17. Yu 2026 FIELD ON: launched on Modal (user, 2026-12-26 00:00)

Case `cases/ou-steel/yu26-IN625-eta0p77-rb2-p3-By8mT-exaca`: 8 mT transverse (+y, pushes the metal forward), to 2.0 s. Inputs differ from the
field-off partner only in `B_applied_T`. Started before the partner finished (healthy at 0.6 s: pool 4.8 mm, no gouge, 2077 K), because the
Modal credit expires 31 Dec. Runner `tools/modal_run.py` (resumable; stops itself at $20 by its own count).

Platform: openfoam2506 2506.260127-1 on Ubuntu 22.04 and the SAME solver binary file as the local PC, 6 ranks (6 1 1).
Test (1000 steps, killed after the first save and resumed): iteration counts equal to the local field-off run at the steps compared, T initial
residuals equal to 2e-7 relative or better; 0.164-0.174 s/step against 0.405 locally. Resume restored the recorder state. LIMIT: the
test ends at 0.009 s, before melting and the first droplet, so neither the platform match nor the Modal resume is shown with liquid metal.

## 18. Yu 2026 FIELD OFF at 2.0 s: healthy, not steady (2026-12-26 19:50)

Clean finish (End, no FATAL, 30.8 h; 506 ExaCA events). Files `results/yu26-IN625-off.*`.
- Health: no gouge at any save, max metal T 2071 K at 2.0 s (2223 K at 1.6 s), metal above the plate 119.4 of 122.1 mm3 fed (surface moved by
  a few mm3 of melt flow/shape; not a closure test). Deposit lag 1.52 mm.
- NOT STEADY: the pool behind the arc grows 7.1 / 7.8 / 8.4 / 9.1 / 10.3 / 10.9 mm at 1.0 / 1.2 / 1.4 / 1.6 / 1.8 / 2.0 s, about 0.4 mm per 0.1 s,
  with no clear slowing. Liquid volume does slow: 69-73 mm3 over 1.6-2.0 s.
- Section: 10.2-11.5 mm2 at x = -3 since 1.6 s, around the wire-feed value 10.47. Surface width 9.73 mm, crown 1.66 mm (x 0.25-1.25, a section
  still partly liquid), fusion depth 1.20 mm and width 5.86 mm at 1563 K (depth flat since 0.7 s).
- Against the 7b-settings IN625 field-off run at 2.0 s: pool 10.9 vs 15.4 mm, liquid 73 vs 165 mm3, lag 1.52 vs 2.40 mm.
- Pool speed (liquid, volume mean) 91-110 mm/s over 1.2-2.0 s; <Ux> swings between -33 and +36 mm/s from save to save.
Field-on partner (Modal) was at 1.94 s; the pair comparison follows.

## 19. Yu 2026 PAIR at 2.0 s: 8 mT transverse makes almost no difference (2026-12-26 21:00)

Field on finished on Modal (End, no FATAL, one interruption resumed from 0.5 s, $6.78 by our count). Files `results/yu26-IN625-*`.
Same metric and planes for both; one pair, different machines, noise floor NOT measured (no repeat run).

| at 2.0 s | off | on (8 mT, +y) |
|---|---|---|
| pool behind arc, mm | 10.9 | 10.9 |
| liquid, mm3 | 73 | 70 |
| deposit lag, mm | 1.52 | 1.35 |
| bead surface width / crown, mm (x 0.25-1.25) | 9.73 / 1.66 | 9.97 / 1.56 |
| fusion width / depth at 1563 K, mm (envelope) | 5.86 / 1.20 | 5.87 / 1.19 |
| gouge, mm3 | 0 | 0 |
| max metal T, K | 2071 | 2098 |

- Pool speed, mean over 1.0-2.0 s (11 saves): 102.1 off, 102.4 on mm/s; paired difference +0.3 +- 2.6. <Ux> +3.3 +- 2.4 mm/s (forward, not resolved).
- ONE consistent effect: the deposit lag is smaller with the field at every one of the 9 saves compared from 0.8 s (mean 1.18 -> 0.99 mm, -16 %), the sign
  expected of a forward push. It is 0.19 mm, below one cell (it is a centroid measure), and too small to change the pool length.
- ExaCA recorder, all events (506 / 498), medians on vs off: G +4 %, R -5 %, cooling rate +1 %, G/R +1 %. Events from 1.0 s: G +2 %, R -7 %, G/R +5 %.
  G/R does not fall, so nothing here points to grain refinement. The front snapshots (front_gr.py) scatter by +-30 % with changing sign: not usable.
- Pool still lengthening in both (7.1 / 6.6 at 1.0 s, 10.9 / 10.9 at 2.0 s): neither is a finished bead.
- Why weak (estimate, not measured): peak J x B about 4.5e4 N/m3 for J = I/(2 pi r_b^2) and 8 mT, about half the metal's weight and falling with depth;
  8 mT is also close to the arc's own field at r = 2-3 mm (order 10 mT).
- Yu Table 4 (18-layer WOVEN wall, real arc): wall height +9.4 % at 8 mT (E6), +12.2 % at 9 mT (E5); thickness -13.7 / -15.6 %; roughness +40 / +37 %. The model has no field effect on the arc itself (deflection, shape,
  droplet transfer), so it cannot show any effect that acts through the arc. Do not claim the pair contradicts Yu.

**Direct comparison with Yu E1/E6 (8 mT), 2026-12-26.** Height: Yu +9.4 %, ours -6 % (1.66 -> 1.56 mm). Thickness/width: Yu -13.7 %, ours +2.5 %. Opposite
signs, but ours are single-section differences of 0.1-0.24 mm with no noise floor: no trend claimed. ABSOLUTE sizes are not comparable: height x effective
thickness / 18 layers = 52.2 mm2 of metal per layer (E1), 49.3 (E6), against 10.47 mm2 for a straight pass at Table 3's feed and travel speed, a factor of ~5.
So 35 cm/min must be the speed along the WEAVE path (inference; the paper gives no weave width, pitch or frequency), and Yu's wall gets ~5x our metal and arc
energy per mm of wall. Yu attributes the changes to stronger pool convection without measuring it; our pool speed does not change (+0.3 +- 2.6 of 102 mm/s).

**Yu's field and travel directions, read from Figs. 1-2 (2026-12-26).** Fig. 1: N magnet left, S right, field arrows along the drawn +Y; +Z up. So B = +Y in
Yu's axes, the same LABEL as ours (0 +0.008 0). Fig. 2 ("Depositional Route"): the torch REVERSES every layer (layer 1 toward the drawn +X, layer 2 back, ...).
With fixed magnets the J x B push is therefore forward on alternate layers and backward on the others: our +y run stands for only half of Yu's layers; the other
half is our -y case (not run). Which layers are which is not certain: Fig. 2's axes (X right, Y toward the viewer, Z up) are LEFT-handed, and neither the
wire polarity nor the current direction is stated. Taken literally with the current down, the odd layers (1, 3, ...) are pushed backward. The route drawing
shows no weave although the text says "weaving deposition strategy"; the factor ~5 in metal per mm stays an inference about the weave.

**Hypothesis (user, 2026-12-26): a forward push (+y) gives a lower bead, a backward push (-y) a taller one.** +y tested on the pair
(`tools/bead_push_check.py`, `results/yu26-IN625-off-vs-on.bead_push.txt`, saves 1.8 / 1.9 / 2.0 s): SUPPORTED in sign, small. Around and ahead of the arc
(x +2..+8) deposit area +13 / +9 / +7 %; mid-bead (x -2..+2) height -3.9 / -4.8 / -3.3 %, area -2 / -4 / -2 %. Width at h > 0.2 mm unchanged (9.0 mm, one-cell
resolution). PREDICTION for -y, written before any -y run: less metal ahead of the arc, larger lag, taller mid-bead. Limit: once steady, metal per mm is
fixed by feed / travel speed (10.47 mm2), so a taller bead must be a narrower one, or the extra height is a transient pile at the start.

**Report and ExaCA export (2026-12-26).** Means over x -2..+2 at 1.8 / 1.9 / 2.0 s: height 1.59 -> 1.52 mm (-4 %), toe width at z = 0 9.67 -> 9.96 mm (+3 %),
lower AND wider at every one of the three saves (this replaces "width unchanged": that was the h > 0.2 mm cell count). Main flow in both runs is a longitudinal
loop on the centreline: surface backward ~100 mm/s, down at 6-9 mm behind the arc, bottom forward 74 / 82 mm/s. Same-cell (389) median ratios on/off: G 1.008
[0.992, 1.022], R 0.983 [0.930, 1.025], cr 0.970 [0.937, 1.001], G/R 1.011 [0.955, 1.044]: no change resolved. ExaCA files: `results/exaca_yu26-IN625-*`
(506 / 498 events; pool still liquid over most of the bead, no steady window). `export_exaca.py` has the 224,000-cell mesh core. PDF and partner zip are local only.

**DECISION (user, 2026-12-26): no 50 mT for IN625, "too high".** Further IN625 field runs stay within Yu's tested range (8-15 mT). The sideways 50 mT runs
proposed in chat are dropped; none was started. The finished 50 mT AXIAL IN625 run (7b settings, sec. 14) is unaffected but is not the reference for this pair.

## 20. Search for an IN625 single-bead paper to compare with (user, 2026-12-26): one usable-with-caveats, best leads unread

Wanted: single straight IN625 bead, continuous-arc GMAW, current + voltage + travel + wire feed, measured width + height + penetration.
Test applied to every table: bead area vs wire fed (pi d^2/4 x feed / travel).
- **Kumar, Maji, Shrivastava 2023** (IJPEM 24:1483, 10.1007/s12541-023-00827-2; in hand). GMAW, 1.0 mm wire, pure Ar, mild steel 130 x 60 x 10 mm, 27 single
  beads (Table 10: width, height, area). NO penetration. Current NOT printed ("constant"); eta*I = 82-88 A back-solves from its own additive-efficiency column, so
  NET POWER is recoverable but I (arc pressure, Lorentz) is not. Bead area is only 20-99 % of the wire fed (median about 40 %), depending on voltage and
  gas flow; the paper does not explain the loss. Closest to closing: run 2 (28 V, 4 m/min, 200 mm/min) 99 %: 8.15 x 2.90 mm, 15.57 mm2; run 20 (28 V, 6, 250)
  88 %: 6.48 x 3.87 mm. Choosing them BECAUSE they close is a selection. Fig. 4b scale bar gives ~6.7 mm width (rough reading) where Table 6 prints 11.89 mm.
- **Sci Rep 2026** (s41598-026-58840-0): CMT, so not comparable with a continuous arc (the Ayed reason). Has I, U, travel, feed, W, H, penetration (geometry values
  read through a fetch summary, not checked). Area is 38-51 % of the wire fed on five rows checked.
- **Gurol 2023** (10.1007/s12666-022-02797-x): GMAW 160 A / 22 V / 15 mm/s, straight 60-pass wall 8 x 88 mm; no wire feed, no single bead, no penetration.
- UNREAD (sites refuse automated access; the user must download): (1) "Investigating Inconel 625: Mechanical and Microstructural Changes Under Wire-Arc AM"
  (ten single bead-on-plate conditions with penetration, per a search summary); (2) "Welding Parameters for Inconel 625 Overlay on Carbon Steel using GMAW"
  (spray, 240 A / 26 V / 230 mm/min, per a search summary); (3) Rajak & Kumar, Rapid Prototyping J. 2026 (robotic GMAW single beads).
No condition chosen, nothing built.

## 21. IN625 arc deposition WITH a magnetic field: what exists (user, 2026-12-26)

Four found; none reports a single bead with and without the field (the two unread ones: unknown).
- **Yu et al. 2026** (GMAW, 8-9 mT etc., in hand): already our condition. Walls, not beads.
- **Wang et al. 2021** (J. Manuf. Process. 64:10, in hand): CMT, 105 A / 12.5 V / 4 mm/s, 1.2 mm wire 5 m/min, 20 mT transverse, Q345 10 mm plate, 80Ar/20CO2.
  Multi-pass block about 100 x 20 x 20 mm. Section 3.8125 -> 4.0625 cm2 with field (+6.6 %), flatter top. Its single-layer trials only chose parameters: no bead sizes.
  **Cannot be run in our model as is**: wire 9.42e-8 m3/s at our fixed T_d 2673 K carries 1386 W, more than eta I V = 1011 W (0.77) or 1129 W (0.86), so the arc
  power would be negative. Also 20 mT is above the 8-15 mT limit (user).
- **Yu & Lee 2026** (10.1177/13621718261421662): GMAW + cold wire + static field, 316L/IN625 graded. UNREAD (403).
- **Zhang, Di, Li, Ba, Jiang 2022** (JMEPEG 31:9703): electromagnetic stirring (frequency varied), IN625/HSLA graded. UNREAD; DOI not recorded.

## 22. Backward-push run (By = -8 mT) launched on Modal (user, 2026-12-26)

`yu26-IN625-eta0p77-rb2-p3-Bym8mT-exaca`: inputs identical to the +8 mT case except `B_applied_T (0 -0.008 0)` (diff checked before launch). To 2.0 s, cap $12.
Prediction already on record before this run (sec. 19, "PREDICTION for -y"): less metal ahead of the arc, larger lag, taller mid-bead.
Read with the same measures as the pair at 2.0 s (off / +8 mT): lag 1.18 / 0.99 mm, height 1.59 / 1.52, surface width 9.67 / 9.96, metal around/ahead 4.34 / 4.75 mm2.
A mirror-image result (opposite sign, similar size) supports a real field effect; same-sign changes in both field runs would point to run-to-run scatter.

## 23. 15 mT BACKWARD push (By = -15 mT) launched locally (user, 2026-12-26: "no use -y")

`yu26-IN625-eta0p77-rb2-p3-Bym15mT-exaca`, 6 ranks, to 2.0 s, ~31 h. Inputs identical to the field-off case except `B_applied_T (0 -0.015 0)` (diff checked).
A +15 mT twin was started first (direction guessed by Claude) and stopped at 0.001 s; no result.
Series: off / -8 (Modal) / -15 mT backward, plus +8 mT forward.
Prediction before any backward result: opposite signs to the +8 mT run; if linear and antisymmetric in B (x -1.875 of its changes), height about +8 %,
surface width about -6 %, metal around/ahead about -18 %, lag about +30 %. Changes at -15 mT no larger than at -8 mT would point to scatter or saturation.
