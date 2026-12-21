# STATUS — start here

**As of 2026-12-12 23:45 (+06); bars and target bounds corrected 2026-12-13 01:13 (+06).** This file records the current state only. History, derivations and
pre-registrations are in `docs/analysis/ou-fig7-validation-setup.md` (sec. 23.x) and
`docs/references/ou-errata.md`. Every number below was checked against the case, material, solver or
results file named beside it, and was not copied from chat. Where the request that commissioned this
file was wrong, the correction is marked **[CORRECTED]**.

Thesis: the effect of magnetic fields on melt-pool flow and microstructure in GMAW-based WAAM. The current
work is the no-field baseline: validating against Ou et al. 2018 (IJHMT 127) Fig. 7b, steel, 200 A / 22 V /
8.3 mm/s.

---

## 1. Model structure

**Solver.** OpenFOAM v2506 (ESI) with the vendored laserbeamFoam, `src/lbf-com/applications/solvers/laserbeamFoam`,
binary built from **4a019a1** (`SOLVER_COMMIT` in each case).
- Two-phase VOF (metal / argon), interface advected with **isoAdvector**
  (`interfaceTrackingScheme isoAdvector`).
- Incompressible PIMPLE with **`momentumPredictor no`** and `nOuterCorrectors 1` (`system/fvSolution:128-129`).
  Surface-pressure terms enter through `phig` in `pEqn.H`; body forces enter through the `UEqn` matrix.
- **Temperature-form energy equation** (`TEqn.H`) with mixture ρ·cp.
- One metal phase: the model is **all-H13**. The experiment deposits H13 wire on an AISI 1040 plate.

**Sub-models.**

| sub-model | form in the code | source / status |
|---|---|---|
| arc heat | surface Gaussian Jh = (I·U·η − H_d)/(2π r_b²)·exp(−r²/2r_b²) (`updateArcSource.H:82`). Weight max(−∂α/∂z, 0), i.e. **projected area**, so A/V = 1/dz | Ou 2021 Eq. 6. The projected-area reading follows Ou's symbol list ("top-surface area of control volume") |
| droplets | discrete spheres carrying **mass and enthalpy** (R 0.873 mm, T_d 2673 K), placed 0.5 mm above existing metal. **Momentum is time-averaged** as a pressure ṁ·v/(πr²)·exp(…) (`droplet_momentum pressure`) | Ou 2018 Eq. 9 in its momentum-flux form (the printed form omits the droplet volume). R and v are from K&B 1995 at 200 A; Ou's 0.3 mm droplet would occupy zero cells |
| droplet enthalpy H_d | **accounting identity**: the solver computes H_d from the droplets it injects (∫cp dT from T_ref to T_d plus L, two-branch blend), so I·U·η is conserved exactly. `arc_Hd_W` is a check value only | staged-integral decision of 2026-12-06 |
| phase change | enthalpy–porosity, with the liquid fraction iterated inside `TEqn.H` (Voller–Prakash form). The update gain is guarded at 0.9/(1 + cp·ΔT_m/L_eff) (`readControls.H:44`) | Voller & Prakash. **Two-branch cp**: `poly_cp_solid` / `poly_cp_liquid` blended by liquid fraction |
| Marangoni | ε·(dγ/dT)·(∇T − n̂(n̂·∇T))·\|∇α\| (`UEqn.H:29-30`) | dγ/dT −0.43e-3 N/m·K, Ou 2021 Table 1 |
| buoyancy | Boussinesq, ρ_k = 1 − max(α·ε·β·(T − T_sol), 0) (`updateProps.H:24`): gated by α and liquid fraction | β 1e-4 [CHOSEN]; Ou never gives β |
| mushy drag | Carman–Kozeny DC = C(1−ε_m)²/(ε_m³ + b) on the **metal-weighted** fraction ε_m = 1 − α(1−ε) (`UEqn.H:12-18`) | C = `darcy_A` 1.6e11, Ou 2021 sec. 2.1 |
| arc pressure | μ0 I²/(8π σ_p²)·exp(−r²/2σ_p²), σ_p = r_b, ungated (`updateArcPressure.H`). Peak 222.2 Pa at r_b 3.0; integral μ0 I²/4 = 12.57 mN | Ou 2021 Eq. 8 with two typos fixed (Erratum 12) |
| Lorentz | analytic arc-current body force, σ_j = √2·r_b, current slab L = 4 mm (`updateArcLorentz.H`). MHD solve off (`electromagnetics false`) | Zhao 2021 Eqs. 22-24 in their DERIVED form (the radial/axial transposition and Eq. 23's factor 2 corrected) |
| losses | radiation εσ(T⁴ − T_ref⁴), ε blended emS 0.4 / emL 0.1. Convection h 8 W/m²K on the metal–gas surface. Walls (bottom, far field, plate ends) h 8.4 W/m²K to 300 K. Inlet/outlet are inletOutlet 300 K | h values from Ou 2021 sec. 2.1. Ou's h 80 inside the arc radius cannot be set with one key. ε is [CHOSEN] (upstream tutorial) |
| vaporisation | **OFF** (`Tvap 1e6`, a switch) | Ou has the evaporative loss without recoil. The solver ties the two together |

---

## 2. Parameter values (from `cases/ou-steel/ou7b-H13enh-rb3-prod`, the running case)

```
process   I 200 A, U 22 V, eta 0.77 FIXED (not a parameter), U_S 8.3 mm/s
          arc x0 -5 mm; endTime 3.614 s -> track -5 .. +25 mm = 30 mm; midpoint x = +10
          wire 1.2 mm dia (r 0.6); volume rate 1.09394e-7 m3/s = A_d 13.18 mm2 x U_S
            -> feed 96.7 mm/s (Ou 2018 Table 2 says 68 for Fig. 7; the macrograph deposit says ~97)
          droplets R 0.873 mm (2.787 mm3), v 0.575 m/s, 39.3 Hz (computed: rate / volume)
          T_d 2673 K FIXED
          r_b = THE one free parameter: 3.0 mm in the running case (production was 2.0)
            sigma_p = r_b = 3.0 mm; sigma_j = sqrt(2) r_b = 4.24264 mm
power     I U eta = 3388.00 W = 1739.79 arc surface + 1648.21 H_d   (solver startup print: 1739.791217 / 1648.208783)
          H_d = 981.71 wire heating to the liquidus incl. latent heat + 666.50 superheat 1725 -> 2673 K
            (mdot 8.5327e-4 kg/s; superheat 823.96 x 948 J/kg)
material  H13enh (materials/transportProperties.H13enh, generated by materials/make_transport_ou.py):
          rho 7800; Tsol/Tliq 1585/1725 K; L 274 kJ/kg; sigma 1.2 N/m; dgamma/dT -0.43e-3 N/m.K
          k_sol 18.39 + 7.52e-3 T; k_liq 304 ENHANCED; cp_sol 394.8 + 0.2142 T, cp_liq 823.96 (two-branch)
          mu 0.105 Pa.s ENHANCED (nu 1.346154e-5); darcy_A 1.6e11; beta 1e-4
          argon: rho 1.6228, mu 2.23e-5, cp 520.3
mesh      112 x 50 x 32 = 179,200 cells. Domain FACES x -20..+40, y -15..+15, z -4..+12 mm
          (cell centres x -19.54..39.52, y +-14.52, z -3.75..11.75). Core 0.5 mm in x -12..33, y -6..6,
          graded outside it; z uniform 0.5 mm. Plate 60 x 30 x 4 mm (z -4..0). Decomposition simple (6 1 1).
measure   fit isotherm 1585 K (H13 solidus); 1745 K reported alongside, never fitted.
          ENVELOPES (cell-wise max T over all writes). Fixed midpoint x = +10, mean of planes
          9.25/9.75/10.25/10.75; time rule as a null condition; the along-bead range is always disclosed
          (sec. 23.16, section_shape.py --midpoint)
```

**[CORRECTED] mesh extents.** The request gave "x −19.8..39.8, y ±14.5". The domain is x −20..+40 and
y ±15 mm at the faces (`system/blockMeshDict`). The cell centres run x −19.54..39.52 and y ±14.52. The
cells are 0.5 mm only in the core and are graded outside it.

**Enhanced, borrowed and chosen values: source and known problem.**

| value | source | known problem |
|---|---|---|
| k_liq **304** ENHANCED | Ou 2018 Table 1 (molecular 31.0, ×9.8) | Ou 2021 sec. 2.1 says "×8", which would give 248. In the same 2018 table, 1040 is ×7.4 (253/34.0) and ER70S-6 ×8.0 (283.3/35.4) |
| μ **0.105** ENHANCED | Ou 2018 Table 1 (molecular 5.7e-3, **×18.4**) | **An outlier.** The other two steels in the same table are **×4.63**: AISI 1040 29.6e-3/6.4e-3 and ER70S-6 26.4e-3/5.7e-3 (checked against the PDF; the request's figure is right). Ou 2021 says "×10", which would give 0.057. The papers disagree, and 2018 is used because Fig. 7 is a 2018 figure. A misprint cannot be ruled out, and no source settles it |
| darcy_A 1.6e11 | Ou 2021 sec. 2.1 (C) | Carman–Kozeny at μ 0.105 gives d = 10.9 µm, which is plausible. At the molecular μ it would be 2.5 µm |
| σ 1.2 N/m | Y&D 1999 Table IV (HSLA-100, same dγ/dT); K&B 1995 | not Ou's value; sensitivity 1.8 / 1.9 |
| β 1e-4 /K | [CHOSEN] | Ou gives none. Buoyancy is minor |
| emissivity 0.4 / 0.1 | [CHOSEN], upstream laserbeamFoam tutorial | Ou lists ε but gives no value |
| T_d 2673 K | Y&D 1999, from a Tichelaar measurement at 405 A, streaming transfer | extrapolated to 200 A globular; NOT free |
| R_d 0.873 mm, v 0.575 m/s | K&B 1995 model at 200 A (`droplet-model-derivation.md`) | v is not validated. It enters only through the pressure |
| A_d 13.18 mm² | 7b macrograph, middle of 13.06–13.30 | implies a feed of 96.7 mm/s against Table 2's 68 (Erratum 5 family) |
| η 0.77 | Häelsig 2015 / Ou 2021 | Ou 2018 itself used 0.67 (unsupported by its citation, Erratum 8) |
| all-H13 | one metal phase | the plate is 1040 in the experiment (liquidus 1725 vs 1800 K) |

---

## 3. Findings

### 3.1 Completed runs at the sec. 23.16 midpoint (x = 10, planes 9.25–10.75, envelopes)

Targets come from the 7b macrograph (sec. 23.6). Bars are Ou's own computed-section errors; PASS means
|error| < bar. The fill factor is A/(w·d).

> **BARS RE-DERIVED 2026-12-13 01:13 (+06)** (sec. 23.6; Project erratum P3). The old bars came from
> sec. 8.1's mis-measurement of Ou's computed crown and penetration. New bar = (Erratum 7 computed) /
> (macrograph) − 1: width ~~4.2~~ **3.2**, penetration ~~20.4~~ **11.4**, crown ~~25.7~~ **2.5**,
> deposit ~~14.7~~ **13.9**, fused area **25** (unchanged), d/w ~~15.5~~ **7.9 %**.
> - Every bar tightened or stayed the same.
> - **No previous decision is reversed.** Both completed runs had already failed sec. 23.11's "two or
>   more miss" rule, so the gate conclusion is unchanged; the correction only deepens the misses.
> - **Targets marked LB are LOWER BOUNDS (Erratum 18):** the 7b macrograph's visible field ends at a flat
>   edge 2.81 mm down, not at the fusion line. Penetration 2.80, d/w 0.394, fused area 10.08 and the
>   fill factor 0.507 are therefore lower bounds; for the fill factor, the true value is ≤ 0.507. The
>   targets themselves are unchanged (`tools/section_shape.py` untouched), so the runs stay comparable.
> - Written BEFORE the r_b 3.0 run's 2.0 s checkpoint. From that case, only the live watcher's 0.1–0.9 s
>   rows had been read (one value is quoted in sec. 4). At 0.9 s the arc was at x = 2.47 mm, short of
>   the x = 10 plane. No midpoint, checkpoint or end number existed, and none informed the correction.

| metric | target | bar | **r_b 2.0, η 0.77** (prod, 3.614 s) | **r_b 2.0, η 0.67** (cloud 95411, 3.6 s) | **run 1, all-1040** (r_b 2.0, η 0.77, 3.6 s; gate 1745 K) |
|---|---|---|---|---|---|
| width mm | 7.10 | ~~4.2~~ 3.2 % | 7.801, +9.9 % **FAIL** | 6.772, −4.6 % **FAIL** | 6.865, −3.3 % **FAIL** (was pass) |
| penetration mm | 2.80 LB | ~~20.4~~ 11.4 % | 3.237, +15.6 % **FAIL** (was pass) | 2.017, −28.0 % **FAIL** | 1.627, −41.9 % **FAIL** |
| fused area mm² (DISCLOSED, not a criterion since 2026-12-13 01:41) | 10.08 LB | ~~25 %~~ — | 16.185, +60.6 % | 9.984, −0.9 % | 7.863, −22.0 % |
| crown mm (envelope) | 2.76 | ~~25.7~~ 2.5 % | 2.810, +1.8 % pass | 2.983, +8.1 % **FAIL** (was pass) | 3.080, +11.6 % **FAIL** (was pass) |
| deposit area mm² (envelope) | 13.43 | ~~14.7~~ 13.9 % | 13.368, −0.5 % pass | 13.378, −0.4 % pass | 9.512, −29.2 % **FAIL** |
| d/w | 0.394 LB | ~~15.5~~ 7.9 % (0.363–0.425) | 0.415, +5.2 % pass | 0.298, −24.5 % **FAIL** | 0.237, −39.9 % **FAIL** |
| fill factor (disclosed, never a criterion) | **0.507** (true ≤ 0.507, Erratum 18) | — | **0.641** | **0.731** | **0.704** |
| fused area along the bead (final planes) | | | 11.57–16.67 (rising) | 8.22–10.16 | 3.05–10.85 |
| crown vs crownE | | | +1.7 %, so deposit provisional | +0.9 % | 0 % |
| misses (5 criteria) | | | ~~2~~ ~~3~~ **2** | ~~3~~ **4** | ~~3~~ **5** |

Files: `results/ou7b-H13enh-prod.midpoint.t3p614.txt`, `results/ou7b-cloud-eta0p67.midpoint.t3p6.txt`,
`results/ou7b-AISI1040-rb2.midpoint.t3p6.txt`.

- **The η 0.67 run's official result** is its pre-registered sec. 23.9 plane (x = 13.75): w −4.5 %, d −27.0 %,
  d/w −23.6 % MISS, which triggers "two or more miss: do not proceed to Phase 3" (sec. 23.17). The midpoint
  shows the same three misses. Under the 2026-12-13 bars both give four (crown +7.4 % / +8.1 % now fails 2.5 %).
- **The η 0.77 run** has no sec. 23.9 interval (null). The midpoint is the replacement rule.
- **[CORRECTED] Run 1 had never been measured at the midpoint.** Its only width readings were live,
  non-steady values (sec. 9). The column above was computed for this file, with its own solidus 1745 K
  as the gate. **Treat it as context, not a result.**
  - It is not a steady bead: the deposit drained backward into a ~30 mm² hump at the track start, which
    is why the deposit area at x = 10 is −29 %. Crown varies 28.6 % within the window.
  - Its inputs differ from production: molecular k and μ, darcy_A 5.12e9, all-1040.
  - Its width "pass" (now a fail under the 2026-12-13 bars: −3.3 % vs 3.2 %) was never evidence about the current model.

### 3.2 Mechanistic results

- **r_b CANNOT FIT 7b. The pre-registered falsification test has FIRED** (sec. 23.21, 2026-12-13).
  - At the same 2.0 s and plane (x = 3.25), r_b 2.0 → 3.0 moves width only 7.738 → 7.607 (−1.7 %,
    elasticity −0.042), and depth 2.590 → 1.909 (−26.3 %, −0.752).
  - The swept widths, 7.607-7.738, do not overlap the window 6.873-7.327 at all. This is MEASURED.
  - Closing the width gap by r_b alone would need about 9 mm (projected), outside both [1, 3] and 2-4 mm.
  - `ou-feasibility-check.md` step 5 (2026-12-06) has fired. The r_b line is CLOSED and the r_b 3.0 run
    is not resumed.
  - Sec. 23.6's conclusion stands again: a PHYSICS change that raises d/w is needed, not a parameter fit.
  - **The 0.6 s screen is RETIRED.** It overstated the width response 5.5×.

- **Melting scales steeply with the melting budget.** η 0.77 → 0.67 cuts the budget (surface flux plus
  droplet superheat) from 2406.3 to 1966.3 W (×0.817). Fused area falls ×0.605 at x = 13.25, i.e.
  A ~ budget^n with **n = 2.5**: 2.3 on the x = 8.75 basis, **2.4 at the midpoint** (16.185 → 9.984).
  **[CORRECTED scope]** This is ONE pair of runs, not a measured law. The pre-registered expectation was
  n = 0.64–1.37.
- **η is a depth lever.** At the midpoint, η 0.77 → 0.67 cuts depth 37.7 % (3.237 → 2.017) but width only
  13.2 % (7.801 → 6.772). d/w falls 0.415 → 0.298.
- **Larger r_b narrows and shallows; it does not widen** (0.6 s sweep, r_b 1.3 / 2.0 / 3.0, live contours,
  not envelopes). w@1585 is 7.501 / 7.444 / 6.753 and A fus@1585 is 10.26 / 8.34 / 6.26. The
  conduction-based correction rule (sec. 7.2) is falsified (sec. 23.3). Total power is fixed, so the peak
  flux falls 2.25× from 2.0 to 3.0 mm (69.2 → 30.8 MW/m²), and the peak arc pressure falls 2.25×
  (σ_p = r_b). The sweep cannot separate the two.
- **[CORRECTED] "Convection-dominated, Pe ≈ 200" does not hold for this model.**
  - The 200 is a 2026-12-07 estimate (sec. 7.2) made for AISI 1040 at its molecular liquid k.
  - Recomputed from production's 3.6 s fields: liquid metal T > 1725 K has |U| mean 0.065, p95 0.157 and
    max 0.197 m/s, and the half-width is 2.75 mm.
  - With the k_liq 304 the model actually uses (α = 4.73e-5 m²/s), **Pe = 4 (mean), 9 (p95), 11 (max)**.
  - Even at the molecular k 31 it would be 37 / 90 / 113.
  - The enhanced conductivity exists to stand in for convective mixing, and it pulls the pool back
    towards conduction-like behaviour.
  - What survives: the sweep's direction (w, d and A all fall with r_b), and the measured fact that the
    conduction rule's prediction was wrong. The Marangoni-spreading explanation remains an untested
    hypothesis (sec. 23.18 already says so). It should no longer be argued from Pe ≈ 200.
- **The 4 mm plate's underside gets hot.** The bottom cell (z −3.75 mm) 9 mm behind the arc reaches
  **1577 K** at 3.6 s, 8 K under the solidus (sec. 23.13).
  - The domain is effectively adiabatic: 84 J leaves of 12,228 J in, and 7 J through the walls.
  - Heat accumulates in the wake, and the fused area keeps rising along the bead.
  - Ou's underside condition is unpublished (Erratum 17), so 4 mm adiabatic is the LOWER end of a bracket.
  - The 25 mm run is the upper end. At 0.8 s it ran cooler at depth with a 2.5 % smaller fused area, as
    pre-registered (sec. 23.15).
- **The invariant failure is the shape.** The fill factor A/(w·d) is **0.64–0.73 in every run** against the
  macrograph's **0.507**. The model's fusion zone is fuller, rounder-bottomed, than the photographed one,
  whatever η or the plate does. It can have the right width, depth or area, but not all three at once.
  - **η 0.67's fused-area pass is compensating errors.** w·d is 31 % small ((6.772 × 2.017)/(7.10 × 2.80) =
    0.687) and the fill factor is 44 % large (0.731/0.507 = 1.442). The product, 0.991, lands on target.
  - Erratum 18 (2026-12-13): the macrograph's 0.507 is an upper limit on its true fill factor, so the
    shape gap is AT LEAST this large.
- **Energy residual −2.9 %** at 2.0 s on production (`energy_audit.py`, LATENT alpha); the η 0.67 run gives
  −3.22 %. The cause is unproven. The deposit mass is right (`deposit_area.py`); its distribution was the
  run 1 failure.

---

## 4. Running and parked

| case | state | started | ETA / resume |
|---|---|---|---|
| `cases/ou-steel/ou7b-H13enh-rb3-prod` (**r_b 3.0, η 0.77**, the fit run, sec. 23.18) | **STOPPED at 2.00662 s by the 2.0 s stop rule** (2026-12-13 08:40): residual −2.41 % outside −3.5..−2.5 % (a systematic offset from 0.2 s on, not an event; A above 19.17 and lag +1.81 pass; sec. 23.18) | 2026-12-12 15:39:41 | resume is the USER's call. The stop is off-grid, so use `tools/restart_aligned.sh` and restore `stopAt endTime`. About 14 h to 3.614 s |
| `cases/ou-steel/ou7b-H13enh-rb2-plate25` (25 mm substrate, sec. 23.14) | **PARKED** at 1.0 s (clean stopAt nextWrite, reconstructed 0.1–1.0) | 2026-12-12 01:49 | resume only after validation. Restore `stopAt endTime` (copy in `system/controlDict.before-stop`) and restart from 1.0. 1.0 is on the write grid, so no alignment stage is needed (`tools/restart_aligned.sh` handles it if in doubt). About 36 h remaining at 13.8 h per simulated second |
| `cases/ou-steel/ou7b-H13enh-rb2-prod` (r_b 2.0, η 0.77) | finished, 3.614 s | | reference |
| `cases/ou-steel/ou7b-H13enh-{k170,ta-pinned,ta-tracking}` (sec. 23.22 R3/R1/R2) | **R3 DONE** 2026-12-17 20:35 (sec. 23.22.4: k_liq LIVE, ff 0.689 -> 0.717 +4.1 %, depth -21.5 %, width +0.5 %; ff borderline and still drifting, depth robust); **R1 DONE** 2026-12-18 12:11 (2.0 s clean; ff 0.646, -6.2 % vs production, depth +23 %; residual -0.74 %; write-up with R2 in 23.22.6); **R2 DONE** 2026-12-19 03:40 (2.0 s clean; ff 0.6695, -2.85 % vs production: NOT LIVE, borderline; depth +11.0 %; residual -1.06 %; max T 1966 K). **CHOICE (sec. 23.22.6): R2 tracking** (2 definite misses each, width and crown; sum |e|/bar 8.583 vs R1 9.096). **R2 EXTENDED to 3.614 s, DONE 16:03 Dec 19 (sec. 23.22.7): NOT VALIDATED** (midpoint, 23.6 bars: misses literal 4 / bound-aware 2, width +9.7 %, crown +7.2 %; deposit +0.9 % pass; penetration CLIPPED at the plate bottom, >= 3.75 mm: the 1585 K envelope reaches z -3.75 over x 6.75-19.25; production 2 / 1). WORSE than production at the midpoint (sum |e|/bar 11.76 vs 5.89) and vs Ou's computed section; residual -1.46 % (best to date) | | gate finalised (23.24: 2+ misses = do not proceed); penetration at 1585 K (23.26); OVERSHOOT IS A MISS (23.28, user): production 2 misses (width +11.3 %, penetration +15.6 %), R2 4, eta 0.67 3 -> NO run proceeds; the 25 mm plate run (23.14) is the only way to separate pool depth from plate saturation |
| `cases/ou-steel/ou7b-R4-rb{1p5,2p5,3p5,2p0}` (sec. 23.23 R4, REPLICATION FIT of Ou's 7b model: η 0.67, wf 112.3 mm/s, `droplet_mass none` = cylinder carries all of H_d 1913.6 W, arc AND droplet pressure OFF, r_b 1.5/2.5/3.5 TUNED; never 'validated') | **DROPPED 2026-12-19 01:29 (user), before any R4 run started** (sec. 23.23.7): waiter PID 37308 stopped; inputs, solver switches (5f9bbf3) and tools kept, unused; the Erratum 19 test stays untested ; **REINSTATED 2026-12-19 ~12:40 (user) as ONE run, `ou7b-R4-rb2p0`, r_b 2.0 FIXED, no fit (sec. 23.23.8)**: QUEUED (`tools/queue_2323b.sh`, PID 312333) behind R2's extension; launches only if R2 reaches 3.614; **RAN 16:03 Dec 19, STOPPED by the user 22:21 at t = 0.80745 s** (stopAt writeNow; clean; reconstructed) for the Zhao run. Resume: restore `system/controlDict.before-stop`, then `tools/restart_aligned.sh` (off-grid stop) | | R4 rb2p0 ~16:10 Dec 19 -> ~09:00 Dec 20 (16-17 h); predictions P1-P3 vs R1 and the width-gated Erratum 19 test (23.23.8) |
| `cases/ou-steel/ou7b-cloud-eta0p67` (η 0.67, cloud 95411) | finished, 3.6 s, downloaded | | reference |
| `cases/zhao-al/zhao-spsl-a6-rb2` (**run 1, AMENDMENT 6: + marangoni_mushy on; upwind latent advection, free-surface h 80, watchdog binary prod4a019a1tw; RUNNING from t = 0 since 01:02 Dec 21**); `cases/zhao-al/zhao-spsl-a5-rb2` (AMENDMENT 5, mushy Marangoni off, stopped at 0.30 s, superseded); `cases/zhao-al/zhao-spsl-gasopen-rb2` (open ceiling, AMENDMENT 4, **CRASHED at 0.9104 s**, root cause `crash-root-cause-latent-scheme.md`, superseded); `cases/zhao-al/zhao-spsl-gas-rb2` (**closed ceiling, CRASHED at 1.0435 s, no result**: production + Zhao Eq. 28 gas jet, AMENDMENT 3; supersedes the no-gas stub `zhao-spsl-prod`, stopped at 0.029 s) and `cases/zhao-al/zhao-spsl-prod` (**Zhao 2021 SPSL with the PRODUCTION model**, a transfer test, nothing tuned; `docs/analysis/zhao-production-transfer.md`) | **BUILT 2026-12-19, NOT RUN** (`make_waam_case.py --zhao`; 107,800 cells; binary 4a019a1 on its own PATH). Al-5Mg plain k/μ, η 0.77 (901 W surface), r_b 2.0, darcy_A 1e9 (CK, 15 µm), droplets 1.105 mm / 1506 K / 0.711 m/s, h 80 walls, arc −10 -> +30 mm over 2.0 s | | runs only AFTER R4 and with the user's approval (`tools/queue_zhao.sh`); ~15-25 h. Pass = Zhao Table 5 SPSL experiment height 1.80 (x = +10) AND length 43.28, plus (AMENDMENT 1, before the run) Fig. 18a bead width at the plate surface 7.23 and penetration 1.0 at 815 K, all within 15 %. AMENDMENT 2: r_b calibrated on penetration (1.0-3.0 mm, max 3 runs), width/height/length predicted |

**r_b 3.0 run.**
- Watchers:
  - live → `results/ou7b-H13enh-rb3.watch-live.txt`;
  - final → `.watch-final.txt`;
  - `tools/stop_guard.sh` → `.stop-guard.txt`.
- Stop rules:
  - A above > 20 mm² at any write (live max so far 14.33 at 0.9 s);
  - at 2.0 s, residual outside −3.5..−2.5 % or deposit centroid lag > 2.5 mm.
- Pre-registered prediction (user): w 7.077, d 2.584, A 12.15, d/w 0.365, fill factor 0.664.
- Alternative η-transfer projection: d −36 %, d/w −35 % (two misses).
- End report: the sec. 23.16 midpoint with all six metrics, fill factor, along-bead range and crown vs
  crownE; the sec. 23.9 plane as a supplementary check.

**Cloud.** 265.5 of 300 vCPU-h used; **34.5 left**, less than a quarter of one 3.6 s run (~132). Every
submission needs the user's explicit confirmation.

Solver runs are sequential, never concurrent, on this machine.

---

## 5. Phases and the target

The phase numbering below follows CLAUDE.md's current plan. Older documents (Phase 1 Plate2D,
`phase2-materials-and-scaling.md`, "Phase 6") use an earlier numbering.

1. **Model build and verification**, done. Ou surface Gaussian, droplets with H_d as an identity,
   two-branch cp, projected-area CSF, arc pressure and Lorentz, H13enh materials.
2. **Validation against Ou 2018 Fig. 7**, IN PROGRESS. Fit r_b on **7b**, then **predict 7a (5 mm/s) and
   7c (11.7 mm/s)** with r_b fixed.
   - Target: the 7b macrograph.
     - ~~width 7.10 ± 0.12 mm at the 0.25 mm plane (the 1585 K fit isotherm)~~ **BEAD WIDTH AT THE PLATE SURFACE, 7.42 mm, bar 3.2 %
       (user 2026-12-19, sec. 23.27; `tools/bead_toe.py`); d/w target 0.3774 (surface width)**;
     - penetration 2.80 ± 0.20 (a LOWER BOUND, Erratum 18);
     - crown 2.76 ± 0.05;
     - deposit area 13.43 mm²;
     - fused area 10.08 ± 0.35 mm² (lower bound);
     - d/w 0.394 (lower bound).
   - **Acceptance** (pre-registered, sec. 23.6): the error is smaller than Ou's own computed section's on
     EVERY metric (bars ~~4.2 / 20.4 / 25.7 / 14.7 / 25 / 15.5 %~~ **3.2 / 11.4 / 2.5 / 13.9 / 7.9 %**,
     re-derived 2026-12-13, sec. 23.6, Project erratum P3), at 1585 K, on a converged run.
   - **Five metrics: width, penetration, crown, deposit area, d/w.** Fused area and fill factor were
     dropped as criteria on 2026-12-13 01:41 (user). The decision was made after the results were
     seen, and is recorded so in sec. 23.6. Both are still reported.
3. **Phase 3, THE CONTRIBUTION: inject the welding current so an applied field does real work.**
   - laserbeamFoam's MTHD as shipped has motional EMF only: about **1e4 N/m³**, below gravity.
   - A real welding current gives about **5e5 N/m³**, roughly 20× gravity. **That ~50× is the result.**
   - These magnitudes were derived for the Al-5Mg 135 A case (`phase2-materials-and-scaling.md`). They
     have not been recomputed for steel at 200 A.
   - Steel is ferromagnetic below ~1040 K, and the material file uses μ0 throughout.
   - **ALL PHASE 3 GATING DROPPED (user 2026-12-21 ~23:00; setup doc after sec. 23.29), incl. the Zhao η 0.86 sequence.
     NEXT: ExaCA export of the Ou 7b Phase 3 pair (22 Dec) for the thesis partner, then IN625 runs.**
   - **SUPERVISOR DECISION 2026-12-21 (user report, sec. 23.29): production is satisfactory to move on to Phase 3.** It
     overrides the gate below for production; production stays NOT "validated" (2 documented misses: width +11.3 %,
     penetration +15.6 %). The Phase 3 pair (cloud 96254 / local `ou7b-H13enh-eta0p77-rb2-p3-exaca`) is the Phase 3 study.
   - Gate: **FINALISED 2026-12-19 (user, sec. 23.24): 0 misses = validated; 1 miss = proceed to Phase 3 with the miss documented
     (never "validated"); 2 or more = do not proceed.** Decided after results were seen. The Erratum 18 bound reading
     (literal vs bound-aware) is still OPEN; it no longer decides any run (below).
   - **~~PENETRATION COUNTED AT 1725 K~~ REVERSED the same day (user, sec. 23.26): penetration is read at 1585 K again; all five
     metrics at the solidus. Production: 2 literal / 1 bound-aware misses; the bound reading (OPEN) decides it.** Superseded text:
     ~~PENETRATION COUNTED AT 1725 K, the liquidus (user, 2026-12-19, sec. 23.25)~~; width and d/w stay at 1585 K. Midpoint liquidus
     depth: production 1.347 (−51.9 %), R2 1.546 (−44.8 %), η 0.67 1.200 (−57.1 %), all definite misses. **No completed run passes
     the gate**: production 2 misses (width, penetration), R2 3, η 0.67 4. The bar (11.4 %) comes from Ou's SOLIDUS contour, so
     the comparison is not like-for-like (disclosed).
4. **Microstructure (ExaCA).** The field's effect must reach grain structure, not only velocity.
   - ExaCA needs temperature data at its own µm cell size, and the resampler does not exist.
   - ExaCA ships coefficients for IN625, SS316 variants and AlSi10Mg, but **none for H13 or 1040**.

**[CORRECTED] stale target in CLAUDE.md.** The "Facts" entry gives the 7b width as "7.42 ± 0.10". That is
the width at the plate surface. The fit target is **7.10 ± 0.12 at the 0.25 mm plane**, where `w fuse` is
measured (setup doc sec. 8.4).

---

## 6. Open decisions and blockers (live only)

0. **DECIDED 2026-12-19 (user): the model stays ALL-H13, as Ou simulated it; no two-material (1040 plate + H13 deposit)
   model.** Proposed by Claude the same day to address the macrograph's fusion line lying in 1040 (melting from ~1745 K)
   while the model plate melts from 1585 K; rejected. That offset stays a disclosed limitation (setup doc sec. 23.1).

0a. **DECIDED 2026-12-19 (user): run the PRODUCTION model on Zhao 2021 SPSL** as a transfer test (reopens "do not frame
   against Zhao" for this one run; the Zhao replication stays closed). User choices: η 0.77, Zhao's plain Al-5Mg liquid k/μ,
   darcy_A Carman-Kozeny 1e9, bars Zhao's 15 %. Claude's settings disclosed in `docs/analysis/zhao-production-transfer.md`.
   Not a Phase 3 gate; does not change the Ou 7b verdict.

1. ~~**What follows the r_b 3.0 result.**~~ **DECIDED 2026-12-13: the r_b line is closed** (sec. 23.21).
   The r_b 3.0 run stays stopped. Next, in order (user):
   - time-averaged droplet mass and enthalpy (proposal stage);
   - a pre-registered 7b baseline on that formulation, to 2.0 s;
   - the Ou 2021 μ/k pair against it.
   - The μ/k cases with the CURRENT droplet treatment (an earlier plan, labelled sec. 23.20 but never
     written into the setup doc) are SUPERSEDED.
   - The energy guard is now one-sided (Project erratum P4).
   - ~~Whether the **shape** (fill factor against 0.507) becomes an acceptance metric is undecided.~~
     DECIDED 2026-12-13 01:41 (user): fused area and fill factor are NOT criteria, only disclosed.
     Consequence: a pass on the five metrics can still have the wrong shape (fill factor 0.64-0.73).
2. **The shape failure's mechanism.** It is unresolved. Candidates:
   - **Cavity source.** cavC-pinned raised d/w by +0.065 at 0.6 s (0.300 vs 0.235). The criterion stays
     undecided until a converged pinned run exists. Option C is designed in `cavity-source-design.md` but
     not implemented, and it needs a separate `droplet_T_inject_K`.
   - **The enhanced-μ outlier.** μ is ×18.4 where the table's other steels are ×4.63 (sec. 2).
   - **Underside / plate.**
   - None is decided.
3. **Enhanced viscosity, ×18.4 (2018) or ×10 (2021, 0.057).** This is a known problem with no decision.
   It is a property choice, not a fitting knob: change it only by a pre-registered decision.
4. **Underside condition** (Erratum 17). The bracket is 4 mm adiabatic below and 25 mm above, and the
   25 mm run is parked. Its resumption, as a sensitivity after validation, is pending.
5. **7a / 7c measurability.**
   - The sec. 23.16 time rule could not be verified for 7a: the scalings give 7.1–19.5 mm, straddling
     15 mm.
   - 7c fails it under same-delay scaling (16.6 mm).
   - The midpoint rule may be invalid for 7c. Decide before those runs.
6. **[2026-12-13] Time-averaged droplet mass IMPLEMENTED (solver ce5ab3c, `droplet_mass timeAveraged`, cavity carries
   all of H_d, Ou Erratum 19); R1/R2/R3 pre-registered in setup doc sec. 23.22 but NOT launched.** V1 bit-identical;
   V2 passes every numerical check; the crust check FAILED (sec. 23.22.2). Open: the footprint fix (gate to
   T >= T_liquidus, Ou 2021's own rule) -- the user's call. R1/R2 also need a slab-aligned manual decomposition
   (`tools/slab_decomposition.py`): simple (6 1 1) splits columns on this mesh.
   Earlier text: **Droplet mass and enthalpy time-averaging** (code gap). It is NOW FIRST IN LINE (user,
   2026-12-13). Momentum is averaged; mass and enthalpy are discrete. A proposal is awaiting approval;
   nothing is implemented. See `ou-configured-baseline.md` for what "following Ou" means here.
7. **Vaporisation** is OFF. Ou has the loss without recoil, which the solver cannot set separately. Watch
   max T against ~3134 K.
8. **Energy residual about −3 %**, cause unproven (the temperature-form TEqn with mixture cp at the
   interface is the suspect).
9. **Mesh sensitivity at 0.25 mm** with r_b unchanged needs the remote PC (~16× wall time). Do not
   silently recalibrate.
10. **Phase 3 / ExaCA alloy after the steel validation.** Not re-decided since the Ti/IN625 plan was
    superseded on 2026-12-07; no ExaCA coefficients exist for the steel.
11. **Cloud budget**: 34.5 vCPU-h, not enough for another full run.
12. Housekeeping: confirm the Erratum 6 numbering (`ou-errata.md:69`).

**2026-12-21: ALL completed Ou steel runs (39 cases) had `marangoni_mushy` OFF** (upstream's zero below
the liquidus; the edge band where width is read). Disclosed limitation, ou-fig7-validation-setup.md sec. 24.
Every case built from now on has it ON (user rule). No Ou re-run queued.

