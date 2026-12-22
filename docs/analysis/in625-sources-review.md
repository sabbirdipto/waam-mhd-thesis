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
