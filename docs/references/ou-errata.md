# Ou 2018 / Ou 2021: errata register

**This is the single list.** Each entry gives the statement, the evidence,
what we do about it, and where the full working lives. New errata are added
HERE first and referenced from elsewhere. The errata set is a thesis result
in its own right (user, 2026-12-06), alongside the Zhao 2021 finding.

- **Ou 2018:** W. Ou et al., Int. J. Heat Mass Transfer 127 (2018)
  1084-1094.
- **Ou 2021:** W. Ou, G.L. Knapp, T. Mukherjee et al., Int. J. Heat Mass
  Transfer 167 (2021) 120835.

| # | paper | where | kind | consequence |
|---|---|---|---|---|
| 1 | 2018 | Table 1 | liquidus/solidus transposed | fixed: 1040 is TL 1800 / TS 1745 K |
| 2 | 2021 | Table 1 | wire feed unit "m/s" is mm/s | fixed |
| 3 | 2021 | Sec. 2.1 | h_c units missing K⁻¹ | fixed |
| 4 | 2021 | Eq. 9 | impact pressure dimensionally wrong (missing droplet volume) | momentum-flux form implemented |
| 5 | 2018 | Table 2 | fixed 63 mm/s wire feed holds for Fig. 8a only | per-condition feed from macrographs |
| 6 | 2018 | Figs. 7a/8c, Table 2 | one experiment, three wire feeds | as 5 |
| 7 | 2018 | Figs. 7-8 | computed sections do not match its own macrographs | target the experiment, not Ou's computed width |
| 8 | 2018 | Table 1 | η = 0.67 not supported by its citation | Ti uses 0.77 (0.70/0.86); 0.67 kept only for parked steel |
| 9 | 2021 | Table 1 | Ti liquid cp and k in neither cited source | kept as Ou's model values, provenance gap stated |
| 10 | 2018 | Figs. 7-8 | photo and plot halves drawn at different scales; the photo looks ~16% wider | read each half on its own scale; never the plot axes for the photo |
| 11 | 2018 | Table 2, Fig. 7 | simulations on a 320×360×17 mm substrate, experiments on 250×150×4 mm AISI 1040; computed contour is H13's 1585 K solidus | our cases match the EXPERIMENT (4 mm AISI 1040); isotherm choice open |
| 12 | 2021 | Eq. 8 | arc pressure printed as mu_m*eta^2/(8*pi*sigma_b): eta for I, sigma_b unsquared (N/m, not Pa) | implemented as mu0*I^2/(8*pi*sigma_b^2), dimensionally forced |
| 13 | 2021 | Table 1, Assumption 2 | droplet r_d 0.3 mm / 4.5 m/s are SPRAY-regime values applied at a globular current, per Ou's own cited K&B (globular 200-250 A, spray > 250 A) | inherit nothing from Ou 2021's droplets; K&B radius/velocity kept (0.873 mm, 0.575 m/s) |
| 14 | 2018 | App. A, Eq. A4 | h_e = h_c - x + a stated unconditionally; omits K&B's floor (cavity depth 0 when x > h_c, so h_e = a) | h_e = a at our condition (x >> h_c); incomplete, not wrong |
| 15 | 2018 | App. A, Eqs. A7-A10 | A10 is not its cited source's Eq. [1] (factor ~2 in h_c); A7 p = rho*g*h_c conflicts with A8's 1/2 | no effect here (x >> h_c either way); recorded |
| 16 | 2018 (and 2021 Fig. 6) | Sec. 3, Figs. 6-8 | the section location is never stated, for the macrographs or the computed sections; Ou 2021 Fig. 6 cuts its simulated [15] deposit at the arc's own position after 2.3 s, at 4.3 mm/s, which is none of Ou 2018's speeds | fixed geometric midpoint x = +10 mm (setup doc sec. 23.16); the location is an unresolved comparison uncertainty |
| 17 | 2018 | Sec. 3, Sec. 2.4 | the experiment's underside/support condition is never stated (only a 'workbench'); the boundary conditions cover the top surface and symmetry plane only | bracketed: 4 mm near-adiabatic (h 8.4) vs 25 mm plate (setup doc secs. 23.13-23.14) |
| 18 | 2018 | Fig. 7b | the macrograph does not show the fusion line: the visible metal ends at a FLAT edge 2.81 mm down | 7b penetration 2.80, d/w 0.394, fused area 10.08 and fill factor 0.507 are LOWER BOUNDS (fill factor: true value <= 0.507) |
| 19 | 2018, 2021 | 2018 secs. 2.2-2.3 and App. A; 2021 sec. 2.2 | the enthalpy of the added wire volume is never stated; S_V = H_d (A2 counts from T_a) conserves energy only if that volume enters at T_a | SCHEME C (2026-12-17): time-averaged mass enters at the LIQUIDUS into molten cells only, cylinder = H_d − ṁ h(T_liq) (setup doc sec. 23.22.3); the mass-at-T_a scheme of 2026-12-13 copied this erratum's error and was dropped. The 29.0 % consequence is an UNVERIFIED INFERENCE and an UPPER BOUND; penetration's sign is established in 7a/8b/8c only, and crown is sign-stable too |
| 20 | 2018 | Table 2 vs Figs. 7-8 | the printed wire feeds disagree with Ou's OWN plotted computed deposits, and not uniformly: 7c's 143 mm/s gives 13.82 vs 13.80 mm² (+0.2 %), 7a's 68 gives 15.38 vs 27.70 (−44.5 %); Ou 2018 prints no feed for 7b, whose plotted 15.30 mm² implies 112.3 mm/s (Ou 2021 Table 3's 203.7 mm/s at 7b's 200 A / 22 V / 8.3 mm/s gives 27.76 mm², = 7a's plotted 27.7) | basis of R4's 112.3 mm/s (setup doc sec. 23.23); cross-ref. 5, 6 |

---

## 1. Liquidus and solidus transposed (Ou 2018 Table 1)

All three alloys print the solidus above the liquidus. Three independent
checks confirm the transposition: Ou 2018's own text (1585 / 1725 K for
H13), Ou 2021 Table 1, and the Eq. 12 range of 140 K. AISI 1040 is
therefore TL 1800, TS 1745 K. Full text:
`ou-tables-reference.md`, "ERRATUM 1".

## 2. Wire feed unit (Ou 2021 Table 1)

"Feeding rate (m/s)", 86.7 and 64.9. Table 3 gives the same numbers as
WFS (mm/s). Full text: `ou-tables-reference.md`, "ERRATUM 2".

## 3. Convection coefficient units (Ou 2021 Sec. 2.1)

The values are printed as W m⁻². The missing factor is K⁻¹. Full text:
`ou-tables-reference.md`, "ERRATUM 3".

## 4. Droplet impact pressure (Ou 2021 Eq. 9)

As printed it has units kg m⁻⁴ s⁻². It is a pressure only if f_d is a
volumetric rate, i.e. mass rate × velocity / area. The momentum-flux form is
implemented (`df32077`). Full text: `ou-tables-reference.md`, "ERRATUM 4".

## 5. Wire feed per condition (Ou 2018 Table 2, Fig. 8)

Table 2 gives one wire feed, 63 mm/s, for all three Fig. 8 conditions. The
macrograph deposit areas give 8a 60-62, 8b 89-108 and 8c 94-100 mm/s. Two
independent readings agree. Full text: `../analysis/ou-fig8-deposit-areas.md`,
`../analysis/ou-feasibility-check.md`.

## 6. One experiment, three wire feeds (Ou 2018 Figs. 7a/8c, Table 2)

*Number assigned 2026-12-06 when this register was built. The finding was
already in CLAUDE.md, unnumbered, and no document used "Erratum 6". Confirm
or renumber.*

Fig. 7a and Fig. 8c are the same photograph with the same computed contour:
one experiment, 200 A / 22 V / 5 mm/s. Table 2 gives it three different wire
feeds: 83 mm/s (Figs. 3-5), 68 (Fig. 7) and 63 (Fig. 8). None of them
matches the 94-100 mm/s that its measured deposit implies (Erratum 5).

## 7. Computed sections against Ou's own macrographs (Ou 2018 Figs. 7-8)

At 200 A / 5 mm/s (Fig. 7a = 8c), the computed deposit is 9.50 mm wide at
the substrate against 6.88 mm photographed (+38%), and the area is +22-31%.
Computed penetration exceeds the photographed fusion line in all six panels.
Ou says only "agreed well". Full text:
`../analysis/ou-erratum7-computed-vs-experimental.md`, `tools/ou_plot_vs_photo.py`.

## 8. Arc efficiency 0.67 not supported by its citation (Ou 2018 Table 1)

**Statement.** The Table 1 caption reads: "Arc efficiencies are estimated
following Haelsig et al. [44]". It gives 0.67 for AISI 1040 and H13 and 0.82
for ER70S-6. **0.67 is below every plate (effective) efficiency Häelsig
measured.** The citation does not support the value.

**Evidence.** Häelsig, Kusch, Mayr, Weld. World 59 (2015) 191-199:
- Fig. 3 means are short arc 0.85, pulsed 0.77, spray 0.70. The lowest
  plotted point is ≈0.69 (spray, ≥ 10 m/min, figure reading).
- Over Ou's 100-200 A, Häelsig's η_eff is 0.77-0.86.
- The only Häelsig values near 0.67 are the pure-Ar pipe-electrode
  "accumulated" efficiencies, which average 0.69. Häelsig says that method
  under-reads against plate calorimetry (0.73).
- Häelsig studies steel only, with material not a variable. Yet Ou assigns
  0.67 and 0.82 to different steels from the same citation, 0.15 apart, with
  no stated reason.
- Ou 2021 then uses 0.77 for H13 and Ti with no citation.

**Consequence.**
- Ti: η = 0.77, sensitivity 0.70 and 0.86 (Häelsig's band).
- The parked steel validation would keep 0.67 as Ou's own value, flagged.

Full text: `../analysis/eta-haelsig-decision.md`.

## 9. Ti-6Al-4V liquid cp and k in neither cited source (Ou 2021 Table 1)

**Statement.** Ou 2021 Table 1 is captioned "[36,37]". It gives the Ti
liquid specific heat as 831.08 J/kg·K and the liquid thermal conductivity
as 34.60 W/m·K. **Neither value appears in either cited source.**
- [36] Mukherjee et al. 2018, Table 1, stops at the solidus by its own
  caption ("T ... ranging from ambient to the solidus temperature").
- [37] Mills et al. 2004, ISIJ Int., is a stainless-steel paper.

**Evidence and companion discrepancy.** Every other Ti entry matches
Mukherjee's Table 1 to the printed digit except the latent heat: Ou prints
2.86e5, Mukherjee 2.84e5 (−0.7%). That difference is immaterial: 0.1% of the
droplet enthalpy.

**Why it matters.** The liquid cp is what makes Ti's 58% cp step across the
50 K mushy range. Under the two-branch cp it is written exactly, so its
correctness is now purely a sourcing question. It may come from Mills 2002,
which is Mukherjee's own source (inference; Mills 2002 not yet in hand; it
is coming from the supervisor and should settle this).

**Consequence.** Kept as Ou's model values, tagged `[OU21]`, with the gap
stated in `materials/transportProperties.Ti64`. Ou's L (2.86e5) is kept as
well. Full text: `../analysis/mukherjee-crosscheck-ti64-in625.md`.

## 10. The two halves of Figs. 7-8 are drawn at different scales (Ou 2018)

**Statement.** Each panel puts a computed half (left, plotted on Width/Depth
axes) beside a macrograph (right, with a scale bar). The two halves are not
drawn at the same scale. In Fig. 7b, at a render where the photo's 3 mm bar is
**137.7 px/mm**, the plot axes are **118.5 px/mm horizontal and 130.6 px/mm
vertical**. The figure itself is therefore anisotropic, and the photo half is
drawn **16% wider** (137.7/118.5 = 1.162) than the computed half per mm of
width.

**Consequence for the reader.** The figure visually suggests that the
experiment is WIDER than the calculation. Measured on each half's own scale,
the calculation is the wider one: 7.73 against 7.42 mm, **+4.2%**
(`../analysis/ou-fig7-validation-setup.md` sec. 8.1).

**Evidence.** The same anisotropy was found independently at the native
300 ppi extraction: 55.7 px/mm width and 63.5 px/mm depth on the axes,
against 64-67 px/mm on the photo scale bars, i.e. a photo drawn 15-20% wide
(`tools/ou_plot_vs_photo.py`, `../analysis/ou-erratum7-computed-vs-experimental.md`).
Two resolutions give the same ratio.

**What we do.** Lengths on the photo half are read from its scale bar ONLY.
Lengths on the plot half are read from its own fitted axes ONLY. Panels are
never compared by eye.

## 11. Fig. 7 was simulated on a different substrate than the experiment (Ou 2018 Table 2)

**Statement.** Table 2 ("The WAAM process variables used in experiments and
simulations") gives, verbatim:
- **Experiment row:** substrate **250 × 150 × 4 mm**. Sec. 3 confirms the
  material: "single-track builds using H13 tool steel wire are deposited on a
  250 mm × 150 mm × 4 mm AISI 1040 steel substrate".
- **Simulation rows for Figs. 3-8, 10-12:** substrate **320 × 360 × 17 mm**.
  The Fig. 7 row is 200 A / 22 V / 5-11.7 mm/s / 68-143 mm/s / 1.2 mm /
  320 × 360 × 17.
- **Figs. 9a-b:** 400 × 340 × 10 mm.

The Fig. 7 caption describes the computed half as the "H13 deposit" with
"the red region bounded by the solidus temperature (1585 K) isotherm". That
is H13's solidus (H13: TL 1725 / TS 1585 K, Erratum 1). The paper never states
the simulated substrate's material.

**Consequence.**
- Every computed-versus-macrograph comparison in Figs. 7-8 sets a simulation
  on a 17 mm plate against an experiment on a 4 mm plate.
- A 4 mm plate saturates thermally and a 17 mm plate does not.
  **Inference:** the 4 mm experiment should run the HOTTER of the two, which
  makes Ou's over-prediction of its own experiment (Erratum 7) harder to
  explain by plate thickness, not easier.
- The computed contour uses H13's 1585 K solidus inside the substrate, where
  the real plate (AISI 1040) starts to melt only at 1745 K. **Inference:**
  this is a plausible contributor to Ou's +20% penetration over-prediction.
- The axis reading "plate surface at depth 17.010 mm" (sec. 8.1 of the setup
  doc) is this 17 mm simulated substrate.

**What we do.** Our MESH_V2 cases use a 4 mm AISI 1040 substrate. That
matches the EXPERIMENT, which is the fit target. It does not match Ou's
simulation, which is not the fit target. Which isotherm to compare against
the 7.42 mm macrograph width is OPEN (setup doc sec. 8.2). A user decision
is needed before the 7b plateau verdict.

## 12. Arc pressure equation: two typos (Ou 2021 Eq. 8)

**Statement.** Ou 2021 prints the arc pressure, verbatim, as

    P_A = mu_m * eta^2 / (8 pi sigma_b) * exp(-(x_b^2 + y_b^2) / (2 sigma_b^2))

The prefactor has two typos:
- **eta for I.** η is the arc efficiency everywhere else in the paper
  (Table 1, the heat source). A pressure from the arc's self-field scales as
  the current squared.
- **sigma_b unsquared.** μ_m·I²/(8π σ_b) has units of N/m, not Pa.

**Dimensional consistency forces** P_A = μ_m I²/(8π σ_b²)·exp(−r²/(2σ_b²)).
This is Zhao 2021 Eq. 25 and what `updateArcPressure.H` implements: 500 Pa
peak at 200 A and σ_b = 2 mm. Its surface integral is 2πσ_b²·P0 = μ0 I²/4,
i.e. 12.57 mN at 200 A.

**Our own comment error, fixed alongside (2026-12-08).** The solver and
generator comments claimed the integral was μ0I²/(4π) = 4.00 mN, which is
π× too small. Only the comments were wrong; the code was always right.
(`ou-fig7-validation-setup.md` sec. 10.1 had read the comment as a code
error; corrected there.)

## 13. Ou 2021's droplets are spray-regime values at a globular current (Ou 2021 Table 1)

**Statement.** Ou 2021 Table 1 gives, for H13 and Ti-6Al-4V alike, "Droplet radius (m)
0.3e-3 (estimated)" and "Droplet velocity (m/s) 4.5 (estimated)"; Assumption 2 says they
are "the same as droplet parameters from previous work [15-18]". No frequency is printed.

**Evidence: Ou's own cited source.** Ou 2018 cites Kumar & Bhaduri 1995 ([30]) for the
droplet velocity (Assumption 3) and for the cavity source. K&B 1995 p. 611, verbatim:
"At higher currents (200 to 250 A), spherical droplets of approximately the same size as
wire detach under the influence of electromagnetic and gravity forces. This metal
transfer is termed as globular. There is a transition to the spray transfer mode at
currents greater than 250 A." Fig. 7b is 200 A: **globular**. A 0.3 mm droplet from a
1.2 mm wire (r_w 0.6 mm) is half the wire radius, and its frequency, by Ou 2018 Eq. A13
(D = pi r_w^2 w_f / (pi a^3/6)), is:

| wire feed | source | D at r_d 0.3 mm |
|---|---|---|
| 64.9 mm/s | Ou 2021 Table 1 (H13) | 649 Hz |
| 96.7 mm/s | our 7b condition (A_d 13.18 mm^2 x 8.3 mm/s) | **967 Hz** |
| 203.7 mm/s | Ou 2021 Table 3, "Fig. 6 (H13)", 200 A / 22 V / 8.3 mm/s | 2037 Hz |

Hundreds of Hz with sub-wire droplets is spray transfer. At the K&B radius (0.873 mm)
our condition gives 39.25 Hz: globular. So **Ou 2018 Assumption 3 ("metal transfer mode
is assumed to be globular-type") is correct at 200 A**, although its stated reason
("Because the arc current ... is higher than 100 A") is looser than K&B's 200-250 A band;
**Ou 2021's droplet parameters contradict it**.

**Finger penetration.** K&B p. 611: "It is this spray type of metal transfer mechanism
that is said to be the cause behind the so-called finger penetration in the GMA welding
process"; the transition to finger penetration is "nearly 250 A for a 0.6-mm-radius
wire" (p. 621). The 7b macrograph shows a bowl (d/w 0.394), not a finger. INFERENCE:
consistent with 200 A being below transition. Ou 2021's droplets would, with K&B Eqs.
[1]-[2], keep the cavity OPEN (h - s > 0; h_eff ~3.5 mm at 649 Hz): a deep finger-type
source at a current where the paper it cites says there is no finger.

**What we do.** This upgrades the earlier caution in `droplet-model-derivation.md` sec. 7
("630 Hz from a 1.2 mm wire is spray transfer, not the globular mode Ou's Assumption 3
asserts") from an inference to a sourced erratum. Inherit nothing from Ou 2021's droplets;
the K&B radius and velocity stay (setup doc sec. 2 table). Verified by a blind re-reading
(2026-12-10). Working: `docs/analysis/cavity-source-design.md` sec. 1.

## 14. The cavity-height floor is missing (Ou 2018 Eq. A4)

**Statement.** Ou 2018 Appendix A, verbatim: "(A4) h_e = h_c - x + a, where x is the
distance traveled by the center of mass of the cylinder, a is the droplet diameter and
h_c is the height of the cavity", with x from (A12), x = (h_c + 2 gamma/(a rho g))
{1 - cos[(g/h_c)^(1/2) t]}, "where t is the time that is inverse to the droplet frequency".
No condition, floor or max(., 0) is stated.

**Evidence.** K&B 1995 (Ou's [30]) state the floor, in prose only: p. 617, "the time
duration (1/D) between the impingement of two successive drops may be sufficient for s to
exceed h. In this situation, the heat source height depends only on the drop radius";
p. 619, "When s exceeds h, so that the effective depth of cylindrical cavity is zero, the
height of the heat source depends on the drop radius only"; p. 618, for SFBT "the droplet
transfer frequency is low enough for s to always exceed h". Their Table IV obeys it
(height = radius = 2 R_d whenever s > h).

**Our condition** (a = 1.746 mm, v_d 0.575 m/s, D 39.25 Hz, t' 25.48 ms, rho 7800,
gamma 1.2): x = s = 15.8 mm (Ou A10/A12) or 36.0 mm (K&B Eqs. [1]-[2]) against h_c =
0.27 / 0.53 mm; s first equals h after 0.9 / 1.8 ms of the 25.5 ms interval. The cavity
refills completely between droplets. Literal A4 gives h_e = -13.8 mm (Ou's forms) or
-33.8 mm (K&B's) -- a negative volume. **With the floor, h_e = a = 1.746 mm.** Same at
gamma 1.8.

**What we do.** h_e = a. Ou's appendix is **incomplete, not wrong** (user, 2026-12-10):
the floor exists in its source and Ou simply does not restate it.

## 15. Ou 2018's cavity height is not its source's equation (Eqs. A7-A10)

**Statement (found by the blind check of 2026-12-10).** Ou 2018 A10, transcribed from the
render: h_c = -2 gamma/(a rho g) + sqrt[(2 gamma/(a rho g))^2 + a v_d^2/(6 g)], no leading
1/2. K&B Eq. [1], which Ou cites: h = (1/2){-2 gamma/(a rho g) + sqrt[(2 gamma/(a rho g))^2
+ 4 a v_d^2/(6 g)]}. A10 is the correct root of Ou's own A8 = A9 with m = rho pi a^3/6
(h^2 + (4 gamma/(a rho g)) h - a v^2/(6g) = 0); K&B's [1] solves the same with HALF the
surface-work term. h differs by ~2x: 0.271 vs 0.530 mm at our condition (gamma 1.2).
Separately, A7 writes p = rho g h_c (a constant), but A8's 1/2 requires p = rho g H.
Neither form reproduces K&B's own Table IV h_eff from its Table I constants (rows 3/4/5/
9/10: table 1.47/3.54/5.66/2.53/5.10 mm; K&B [1] 2.46/4.59/7.31/3.70/6.46; Ou A10
0.88/2.36/3.94/1.14/3.36).

**What we do.** Nothing changes at 7b: s >> h under either form, so h_e = a (Erratum 14).
It would matter for any condition where the cavity stays open. The user's own working
(h 0.27 mm, s 15.9 mm) used Ou's A10/A12 form.

---

## 16. The section location is never stated (Ou 2018 Figs. 6-8; Ou 2021 Fig. 6)

**Statement (checked against the PDFs with pdftotext, 2026-12-12).**
- Ou 2018 sec. 3 describes grinding, polishing and etching the samples. Neither it nor the
  captions of Figs. 6-8 say where along the 120 mm tracks the macrographs were cut, or where the
  computed sections were taken.
- Ou 2018's only "mid-length" is Fig. 9's temperature monitor in the simulation.
- Ou 2021 Fig. 6 re-simulates "H13 Steel single-track deposit [15]", where [15] = Ou 2018. It takes
  "the simulation cross-section ... after 2.3 s of deposition. At travel speed 4.3 mm/s, the
  x-location is 9.89 mm from the starting position" (4.3 x 2.3 = 9.89: the arc's own position).
  4.3 mm/s is none of Ou 2018's travel speeds (5, 8.3, 11.7; its Fig. 6 is 11.7).
- Ou 2021 Fig. 7 (Ti) does state "mid-length of the track".

**Consequence.** Where along the bead a model section should be compared with Fig. 7 is not
specified. Our 4 mm run's 1585 K fused area varies 11.57-16.67 mm² along the final planes
(+44 %), so the location is an unresolved comparison uncertainty of that size.

**What we do.** A fixed geometric midpoint, x = +10 mm, the same for all three Fig. 7 conditions,
pre-registered before use (setup doc sec. 23.16). The along-bead range is always quoted with it.

---

## 17. The experiment's underside condition is never stated (Ou 2018 sec. 3)

**Statement (PDFs re-read 2026-12-12; setup doc sec. 23.14).**
- Ou 2018 sec. 3 gives the substrate (250 x 150 x 4 mm AISI 1040) and a robot "combined with control
  box, workbench and wire feed system". It says nothing about clamping, backing or contact.
- Sec. 2.4's boundary conditions cover the top surface and the symmetry plane only.
- Ou 2021's h = 8.4 W/m²K applies to its simulated plate, not to the coupon.

**What we do.** Bracket it: 4 mm near-adiabatic (h 8.4, the lower end) against a 25 mm plate (the
upper end), setup doc secs. 23.13-23.14.

---

## 18. Fig. 7b's macrograph does not show the fusion line (Ou 2018 Fig. 7b)

**Recorded 2026-12-13 01:13 (+06), user.** The evidence below is the user's measurement from a clean
per-panel image of Fig. 7b, at 66.0 px/mm (3 mm scale bar, 198 px). It is recorded as the user's: no
file in the repository holds the image or the measurement. The 7a and 7c depths it reproduces are
Erratum 7's own values (`../analysis/ou-erratum7-computed-vs-experimental.md`: 7a 2.81, 7c 2.0).

**Evidence.**
- The visible metal ends at a **FLAT horizontal boundary 2.81 mm below the plate surface**. It is
  constant to ±0.02 mm across the whole exposed width and is cut off only by the "3mm" inset.
- The grey level below it is 58-68, the same as the dark field above the bead.
- By contrast, 7a has a real fusion line at 2.81 mm with metal below it (grey 112), and 7c has one at
  2.00 mm (a dip to 93, recovering to 102-146). Both reproduce Erratum 7's values exactly.
- A fusion line is deepest at the centreline and curves up towards the toe. This boundary is flat:
  it is the edge of the photograph's visible field (crop or mount), not the fusion line.

**Consequence.**
- **7b's experimental penetration, 2.80 mm, is a LOWER BOUND, not a measurement.**
- Penetration 2.80, d/w 0.394 and fused area 10.08 mm² are therefore all LOWER BOUNDS.
- So is the macrograph fill factor A/(w d) = 0.507, in the sense that the **true fill factor is
  <= 0.507**. A deeper true fusion zone adds depth faster than area: the hidden part is the narrow
  bottom of the bowl.
- Ou's own +11.4 % penetration over-prediction at 7b (setup doc sec. 23.6) is likewise an UPPER
  bound on Ou's error.
- The model's targets stay as they are (user, 2026-12-13: `tools/section_shape.py` unchanged, so
  tonight's report stays comparable). The bound is disclosed beside them.

**Cross-references.**
- **Erratum 7's TABLE** records 7b as "2.80 ±0.15", a measurement, and flags only 7c ("low") and 8a
  ("lower bound").
- **Erratum 7's own per-panel NOTE** did flag the ambiguity: the 7b fusion zone "ends on a dark band
  at row 1164. That band could be unaffected substrate (the reading adopted here) or the mount.
  Confidence: medium." Its verdict nonetheless lists 7b among the panels "where that line is clear".
  The two disagree, and this erratum resolves the band as the field edge.
- Setup doc sec. 17's 416-point macrograph trace "closes at d = 2.8 mm" at this same edge, so the
  sec. 17 fused area (10.08) is closed by the field edge, not by a fusion line.

## 19. The enthalpy of the added wire volume is never stated (Ou 2018 secs. 2.2-2.3, App. A; Ou 2021 sec. 2.2)

Adopted 2026-12-13 (user).

**Statement.** Neither paper says what heat the deposited wire volume carries when it joins the domain.
Ou's droplet source S_V = H_d / (π h_e r_e²) (2018 Eq. A1) uses H_d = ρ π r_w² w_f [C_P (T_d − T_a) + ΔH]
(Eq. A2), i.e. ALL the droplet's enthalpy above the ambient T_a. **That conserves energy only if the added
volume itself enters at T_a.** If the volume entered at any higher temperature, its enthalpy above T_a
would be counted twice: once in S_V, and once in the metal itself.

**What each paper says (checked against the text, 2026-12-13).**
- **Ou 2018: CONFIRMED by the text.**
  - Sec. 2.2: "The surface of the deposit is assumed to be flat during the calculation of the temperature
    and velocity fields. After the calculation, the free surface profile of the deposit is estimated by
    minimizing the total surface energy ... Finally, the grids are adjusted to fit the surface profile, and
    the temperature and velocity fields are then reassigned in the fitted grid system."
  - Eq. 1 is ∂(ρu_i)/∂x_i = 0, with no mass source. Eq. 3 is steady in the arc frame (ρU_S ∂h/∂x), with
    sources S_L and S_V only.
  - The volume constraint (Eqs. 7 and 10) appears only in the surface-profile calculation of sec. 2.5.
- **Ou 2018: my INFERENCE, not stated.** That no wire volume enters the thermal domain at all. Three
  points leave it open:
  - Fig. 1's caption says the domain consists of "molten pool, substrate and deposit".
  - The text does not say whether the flat-topped domain holds a deposit layer.
  - The text does not say whether the surface fit is iterated with the thermal solve, as in its ref. [31],
    Zhang et al. "Finally" reads as one pass, but that is a reading.
- **Ou 2021 (transient, height function): NOT STATED.** Sec. 2.2: "the volume addition rate from the wire is
  averaged over time rather than considering individual droplets", and "Surface height change occurs only
  on cells in the molten pool".
  - Eq. 3 is ρ∇·u = 0. Eq. 5 carries S_V "described in detail in our previous paper [15]", i.e. 2018's H_d.
  - The only rule given for scalars on cells that change is the adaptive-mesh one: "Linear interpolation is
    used for generating the values of scalars on the new mesh". If newly metal cells took an interpolated
    local T, about ṁ·h(T_local) ≈ 1.1 kW at 7b would be created on top of S_V. The paper neither says so
    nor rules it out.

**Consequence: an INFERENCE, to be verified; not a finding.** It assumes the reading above, that no volume
enters Ou 2018's thermal solve.
- Then no new metal absorbs the 981.71 W of H_d that, in a model with a real deposit, brings the wire from
  T_a to the liquidus (solid sensible 654.24 + mushy 93.67 + latent 233.80 W;
  `cavity-source-design.md` sec. 6).
- That heat goes into the substrate instead: **981.71 / 3388.00 W = 29.0 % of I U η** at 7b.
- **It is an UPPER BOUND on the extra substrate heating, not the extra itself.** In a model with a real
  deposit, the deposit metal holds that enthalpy near the pool and returns part of it to the substrate by
  conduction behind the arc. The extra heat under the arc is therefore less than 29.0 %.
- If the reading holds, this extra heat would push Ou's computed penetration deeper. The evidence for it is
  WEAK. Erratum 7's computed penetration exceeds the photographed fusion line in every panel (0.26-0.69 mm),
  but two corrections (user-accepted 2026-12-17) limit what that shows:
  - **Penetration is not unique: crown is sign-stable too.** Computed height (crown) is BELOW the
    photograph in all six as well: 7a 3.68/3.79, 7b 2.69/2.72, 7c 2.79/3.04, 8a 2.72/3.20,
    8b 3.19/≥3.28, 8c 3.68/3.84. Width and deposit area do change sign (7c −2 %, 8b −4 %; 8b area −3 to
    −20 %).
    A sign-stable penetration error is therefore not a signature peculiar to this mechanism.
  - **The penetration sign is ESTABLISHED in only three panels: 7a, 8b and 8c.** In 7b, 7c and 8a the
    photographed value is a LOWER bound (Erratum 18 for 7b's 2.80; 7c's 2.0 is marked "(low)", 8a's 1.3
    "(low, lower bound)"), so the computed value exceeding it is merely CONSISTENT with an overprediction,
    not evidence of one. "All six panels" must not be quoted.
- The 29.0 % stays an UNVERIFIED INFERENCE and an UPPER BOUND.
- The crown pattern fits a surface obtained by a post-hoc 2D minimisation (Eqs. 6-10) that never takes part
  in the heat flow. That is CONSISTENT with the reading; it does not demonstrate it.

**What we do (setup doc sec. 23.22.3, SCHEME C, user 2026-12-17).** We do NOT copy Ou's S_V = H_d
bookkeeping. Our code DOES add the wire volume, so copying it would force that volume to enter at T_a. That is
this erratum's own error turned into a model input: cold metal created on the pool. The first implementation
(2026-12-13, mass at T_a via a sink −ρ δV h(T_cell)/dt, cylinder = all of H_d) did exactly that, and V2 found
22-23 % of the wire placed below the solidus (setup doc sec. 23.22.2).
- **The scheme now used:** the time-averaged mass enters AT THE LIQUIDUS, ṁ h(T_liq), only into molten-pool
  cells (Ou 2021's own rule).
- **The cylinder** carries the rest, H_d − ṁ h(T_liq). The code computes this from the case's own cp and L.
- **The sum** is exactly H_d.
- **Ou 2018's flat surface** (no deposit thermal mass) is NOT reproduced: our deposit is real.

(2026-12-13 text, superseded: "The time-averaged mass enters at T_a ... The cylinder carries all of H_d,
1648.21 W.")


## 20. The printed wire feeds disagree with Ou's own plotted computed deposits (Ou 2018 Table 2, Figs. 7-8)

Recorded 2026-12-18 (user). Cross-references: Errata 5 (Fig. 8's single 63 mm/s), 6 (one experiment, three feeds),
7 (the plotted computed areas used here).

**Statement.** Ou 2018 Eq. 8 ties the deposit to the feed: A_d = π r_w² w_f / U_S (full section; r_w = 0.6 mm,
π r_w² = 1.13097 mm²). Ou's computed sections are therefore fixed by the feed Ou says he used. Table 2 gives the
Fig. 7 row as "68-143 mm/s" for 5-11.7 mm/s, with no value for 8.3 mm/s. Against the computed areas plotted in
Figs. 7-8 (Erratum 7's table, 300 ppi):

| panel | printed feed, speed | A_d from the feed | plotted computed A_d | feed / plot − 1 | feed the plot implies |
|---|---|---|---|---|---|
| **7a** | 68 mm/s at 5 mm/s | 15.38 mm² | 27.70 mm² | **−44.5 %** | 122.5 mm/s |
| **7c** | 143 mm/s at 11.7 mm/s | 13.82 mm² | 13.80 mm² | **+0.2 %** | 142.8 mm/s |
| **7b** | **none printed** | — | 15.30 mm² | — | **112.3 mm/s** |

So the 143 end of Table 2's range is sound and the 68 end is not.

**Ou 2021 DOES print a feed for 7b's condition (found 2026-12-18 while writing this entry; checked with pdftotext).**
Ou 2021 Table 3, row "Fig. 6 (H13)": 200 A / 22 V / **8.3 mm/s / 203.7 mm/s**, single track, and the Fig. 6 caption
calls it a "Validation of deposit shapes and sizes for H13 Steel single-track deposit [15]" (= Ou 2018). So "Ou prints
no feed for 7b" holds for Ou 2018 only. That feed gives π r_w² × 203.7 / 8.3 = **27.76 mm²**, 1.81× 7b's plotted
computed 15.30 and 2.07× its macrograph's 13.43, but EQUAL to 7a/8c's plotted computed 27.7 mm² (at 5 mm/s that area
needs 122.5 mm/s; at 8.3 mm/s, 203.4). The same caption puts the section "at travel speed 4.3 mm/s" (Erratum 16),
contradicting its own table's 8.3. INFERENCE, not checked against Ou 2021's Fig. 6 image: Ou 2021's "H13 validation"
row reproduces the 7a computed deposit under 7b's travel speed. It cannot be the feed behind Ou 2018's 7b computed
section, which it overshoots by 81 %, so it does not change the choice below.

*Same check on Fig. 8's single 63 mm/s at 5 mm/s (14.25 mm²), added by Claude from Erratum 7's table:* 8a 14.2 (+0.4 %,
sound), 8b 19.6 (−27.3 %), 8c 27.75 (−48.6 %). The 7a = 8c experiment's three printed feeds (83, 68, 63; Erratum 6)
give 18.77 / 15.38 / 14.25 mm² against the 27.7 plotted: none of them is the feed of the plotted computation, which
implies ~122.5 mm/s. The pattern is the same as Erratum 5's from the MACROGRAPHS (8b 89-108, 8c 94-100 mm/s): the
printed low feeds belong to the low-current or high-speed conditions only.

**Consequence.** For 7a/8c and 7b the feed behind Ou's own computed section is not the one printed. Any replication of
Ou's computed sections must take the feed from the plotted deposit, not from Table 2.

**What we do.** R4 (setup doc sec. 23.23), the replication fit of Ou's 7b model, uses **112.3 mm/s**, inverted from
Ou's plotted 15.30 mm² (corroborated at 112.9 by carrying 7a's 68 mm/s to 8.3 mm/s at constant A_d). It is
self-consistent with Ou's computed section (set A), and +16 % in H_d above what the 7b macrograph's ~96.7 mm/s
implies, which is pre-registered as the set-B bias.

---

# Project errata (ours, not Ou's)

Errors in this project's own tooling or decisions, recorded with the same care as Ou's.

## P1. The production tripwire tested the wrong isotherm with a single-sample threshold (2026-12-11)

**What happened.** `tools/watch_wfuse.sh` live mode: "w fuse @1745 K < 5.5 mm at t = 1.5 s ->
stopAt writeNow". It fired on the all-H13 production run (`ou7b-H13enh-rb2-prod`) at w fuse =
4.639 mm and stopped it at 1.50208 s of 3.0.

**Two independent faults.**
1. **Wrong isotherm.** 1745 K is AISI 1040's solidus. The run is all-H13 (solidus 1585,
   liquidus 1725 K, from 2026-12-08), which puts 1745 K 20 K ABOVE the metal's liquidus:
   inside the pool, not on its boundary. The real fusion boundary, w@1585, was 7.68-7.78 mm from
   1.0 s on, near-converged and healthy.
2. **A single-sample threshold on a noisy metric.** w fuse @1745 moved -0.456 mm between the 1.4
   and 1.5 s writes and +0.290 mm in the next 2.08 ms. It was below 5.5 mm at every write of the
   run (max 5.095), so a test at any write after 0.2 s would have fired.

**Origin.** The tripwire was set on 2026-12-10 for this H13 run. Its 5.5 mm was calibrated on
run 1's 6.77 mm at 1.5 s, and run 1 was all-AISI-1040, where 1745 K WAS the metal's solidus and
the test was a correct fusion-boundary test. Keeping the isotherm at 1745 K was a decision (setup
doc sec. 8.3, since superseded by sec. 23.1). Carrying a threshold calibrated on another material
into the H13 run was an oversight.

**Fix.** The fit isotherm is now 1585 K (setup doc sec. 23.1). The tripwire is disabled by
default, and the restart is gated by a checkpoint at 2.0 s on several observables (setup doc
sec. 23.4).

## P2. `adjustableRunTime` does NOT protect the write grid across a restart (2026-12-11)

CLAUDE.md said: "`writeControl runTime` counts from `startTime`, so after a restart the write
grid is offset ... Use `adjustableRunTime`." That is only half right. Tested on ESI v2506
(laserbeamFoam, scratch case):
- a restart from t = 0.001 with `adjustableRunTime`, writeInterval 0.0003, wrote **0.0013 and
  0.0016**, not 0.0012 and 0.0015;
- so adjustableRunTime ALSO counts from the restart time, and differs from runTime only in
  adjusting deltaT to land on its own grid;
- a restart from a time ON the grid is unaffected; one from an off-grid time (a writeNow stop,
  e.g. 1.50208 s) offsets every later write.

**Fix (tested):** restart in two stages.
1. Set writeInterval = (next grid point - restart time) and endTime = that grid point. The run
   writes exactly there.
2. Restart from the grid point with the original writeInterval. The grid is realigned.

On the scratch case: stage 1 wrote 0.0018; stage 2 wrote 0.0021 and 0.0024.
`tools/restart_aligned.sh` does both stages.

## P3. Sec. 8.1 mis-measured Ou's computed 7b crown and penetration (2026-12-08; caught 2026-12-13)

**What happened.** Setup doc sec. 8.1 (2026-12-08) re-measured Ou's computed 7b half against the plot
axes (118.5 / 130.6 px/mm) and got:

| | sec. 8.1 | true (Erratum 7, independently confirmed) | sec. 8.1 error |
|---|---|---|---|
| crown | 3.47 mm | 2.69 | **+29 %** |
| penetration | 3.37 mm | 3.12 | **+8 %** |
| width (surface) | 7.73 mm | 7.66 | +0.9 % |
| deposit area | 15.40 mm² | 15.30 | +0.7 % |

Erratum 7 (native 300 ppi extraction) already held the true values. An independent remeasurement from
clean per-panel figure images (user, 2026-12-13) reproduced Erratum 7 within 1.1 % on all twelve Fig. 7
computed quantities and the macrograph half within 2 %. Sec. 8.1 was the outlier.

**Probable cause of the penetration error (INFERENCE).** 3.37 matches Erratum 7's 1300 K contour depth
for 7b, 3.36 (the bracketed value in its penetration column: the bottom of Ou's GREEN region), not the
1585 K solidus edge of the red region, 3.12. Sec. 8.1 most likely traced the wrong contour. The
crown's 3.47 has no such match.

**Where it propagated.**
- **The pre-registered sec. 23.6 bars, for three metrics:** penetration 20.4 %, crown 25.7 % and d/w
  15.5 % (the band 0.335-0.453).
- Width and deposit area moved slightly (4.2 -> 3.2 %, 14.7 -> 13.9 %).
- Sec. 8.6's hypothesis arithmetic (0.57 mm gap, G 2.8e5).
- Sec. 17's "Ou's own d/w 0.436".
- CLAUDE.md and STATUS.md's quoted bars.

**Fix (2026-12-13 01:13 +06).** All of these are corrected in place, with the old values struck through
(setup doc secs. 8.1, 8.6, 17, 23.6). Every bar tightened or stayed the same. No completed run's gate
conclusion changes: both already failed "two or more miss".

**Lesson (for the habits list).** A derived bar inherits every error in the measurement it came from.
A bar should cite the SPECIFIC measurement it was derived from, and be re-derived whenever that
measurement is revised. When two measurements of one quantity exist in the project, compare them
before either feeds a pre-registered number. Here, sec. 8.1 itself noted "Erratum 7 gave 7.66 / 15.3
for the same curve", but did not compare the crown or the penetration.

## P4. The 2.0 s energy guard was two-sided, so it stopped a run for conserving energy BETTER (2026-12-13)

**What happened.**
- The 2.0 s stop rule (setup doc sec. 23.18; `tools/stop_guard.sh`) was specified as a TWO-SIDED band on
  the energy residual: res/in between −3.5 and −2.5 %, centred on the r_b 2.0 run's −2.93 %.
- The r_b 3.0 run read **−2.41 %** and was stopped at 2.00662 s (2026-12-13 08:40). That is 0.09 points
  outside the band, **on the side of BETTER energy conservation**.
- It had been outside the band from 0.2 s onward: −2.17 % at 0.2 s, drifting smoothly to −2.41 %, with
  no write-to-write change above 0.04 points after 0.3 s. So for that run the band never worked as a drift
  detector. It only measured the distance from another run's level.

**What it actually detected was real physics, not a fault.** The flatter source runs cooler: max T in
metal at 2.0 s was 1849 K against 1931 K at r_b 2.0. So the run loses less at the metal-gas interface,
where the residual is suspected to arise (CLAUDE.md, energy). That link is an inference.

**A guard whose violation indicates better conservation is not a guard.** Any future run with different
transport properties or source shape will sit at a different residual level, which is why the two-sided
form cannot stand.

**Fix (2026-12-13), `tools/stop_guard.sh`.** The rule is now ONE-SIDED, evaluated at CHECK_T. It trips
only if:
- res/in is WORSE (more negative) than R_LO = −3.5 %; or
- res/in JUMPS between consecutive writes by more than JUMP_MAX = 0.3 points at t >= JUMP_TMIN = 0.3 s.
  The start-up legitimately moves up to ~0.5.

R_HI is removed; if it is set, it is ignored with a message.

**Calibration of the jump threshold**, from the full residual histories (`residual_jump`, as in the
script):

| run | largest jump at t >= 0.3 s | jump at start-up |
|---|---|---|
| production | 0.110 | 0.410 |
| r_b 3.0 | 0.040 | 0.470 |
| eta 0.67 | 0.120 | 4.45 |

A synthetic 0.5-point step at 1.5 s trips the rule. Under the new rule, −2.41 % passes and −3.6 % trips.

**Status.** This is a RUN-HEALTH diagnostic, NOT an acceptance criterion. No bar, target or isotherm is
touched. It does not change sec. 23.21: the r_b 3.0 run is not resumed because r_b is falsified, not
because of this stop.
