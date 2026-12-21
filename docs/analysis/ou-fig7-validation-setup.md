# Ou 2018 Fig. 7 validation: setup, decisions, droplet gap, pre-registration

**Date:** 2026-12-07. **Supersedes** the Ti-6Al-4V plan in `ti64-start.md`
as the validation route. The Ou steel validation is UNPARKED.

## 1. Why Fig. 7, and why steel (user, 2026-12-07)

- **Ti is dropped as the validation alloy.** Ayed et al. 2020, the only Ti
  experiment Ou uses, ran **CMT**. CMT is contact transfer with an
  intermittent arc, so validating a DC model against it would mean switching
  off the terms that make it a DC model.
- **Ou 2018's experiments are DC MIG/MAG on a Panasonic source**, the same
  process family as this solver.
- **Fig. 7 is one current at three travel speeds:** (a) 5, (b) 8.3,
  (c) 11.7 mm/s, all at 200 A / 22 V (Ou 2018 Table 2 and the Fig. 7
  caption). `r_b` is fitted on 7a and then PREDICTS 7b and 7c at the same
  arc.
- **7a IS 8c.** It is the same photograph and the same computed contour
  (`ou-fig8-deposit-areas.md`). It therefore carries 8c's measured
  A_d = 21.2–22.7 mm².
- **7b and 7c need their own A_d.** Table 2 collapses their wire feeds into
  "68–143 mm/s", so the feed has to come from the macrographs (sec. 6).

## 2. Decisions (user, 2026-12-07)

| item | decision | note |
|---|---|---|
| material | **AISI1040** baseline, **H13** sensitivity | The primary target is width at the substrate line, set by the substrate solidus (1745 K). All-H13 would melt it 160 K early (1585 K). One metal phase, so the H13 run bounds the one-phase error. |
| A_d pick | **mid** | a CHOSEN point within the measured range, not a measured value |
| η | **0.77**, sensitivity **0.70 / 0.86** | Häelsig's measured η_eff band for steel GMAW; Ou's 0.67 sits below all of it (Erratum 8) |
| droplet momentum | **pressure** (Ou Eq. 9, momentum-flux form) | time-averages the MOMENTUM only (sec. 3) |
| droplet R, v | **K&B: 0.873 mm, 0.575 m/s** at 200 A | `droplet-model-derivation.md` sec. 5. Ou's 0.3 mm cannot deposit on this mesh (sec. 3) |
| darcy_A | **Carman–Kozeny 5.12e9** | 180·μ/d², μ = 6.4e-3 Pa·s (AISI 1040), d = 15 µm, the same d as the Al decision. Ou's 1.6e11 would imply d = 2.7 µm |
| arc forces | **Lorentz + arc pressure, ONE column radius = r_b, no gas jet** | Ou has no gas phase. Pressure and Lorentz MOVE when r_b is fitted, and both scale as I²: 2.2× Zhao's 135 A at 200 A |
| h_c | **8 W/m²K** on the free surface (`h_conv_Wm2K`) | Ou 2021 uses 8 (natural) and 80 within the arc radius (forced, shielding gas). The solver takes ONE value, so the radial variation cannot be reproduced without a code change. Second-order: convective loss was ~24 W in case A |
| walls | **h = 8.4 W/m²K** on substrateBottom, farField, plateEnds | Ou 2021 domain boundary. The y and x faces truncate Ou's 250 × 150 mm plate; they are not its edges |

### One column radius: the conventions differ

The three distributions are written in different conventions, so "the same
radius" has to mean the same Gaussian σ:

| term | solver form | key |
|---|---|---|
| heat | exp(−r²/(2·r_b²)) | `arc_rb_m` = r_b |
| pressure | exp(−r²/(2·σ_p²)) | `sigma_p_m` = r_b |
| current | exp(−r²/σ_j²) | `sigma_j_m` = √2·r_b |

At r_b = 2 mm:
- the arc-pressure peak is 500 Pa;
- its surface integral is μ0·I²/(4π) = 4.0 mN.

### Arc-pressure height gate removed

`arc_p_zmax_m` is set to the domain top.
- The Al cases' 3 mm gate would cut the pressure off a 3.8 mm crown.
- No fixed z can separate crown from droplet, because droplets spawn 0.5 mm
  above the crown. This is the same reason `arc_q_zmax_m` was abandoned.

**Cost: some momentum is counted twice.**
- An airborne droplet is under the pressure for roughly 4–10 ms of each
  25 ms cycle.
- 500 Pa on πR² = 2.39 mm² gives about 1.2 mN, against a weight of 0.2 mN.
- It reaches the pool at about 0.26 m/s instead of about 0.1 m/s.
- That adds a momentum of about 5e-6 N·s per droplet, which at 39 Hz is
  about 0.2 mN. That is about 5% of the 4 mN arc force, on top of the Eq. 9
  pressure, which already carries the droplet momentum.

### The Lorentz force acts only in the substrate slab

`updateArcLorentz.H` applies the Lorentz force for z0 − L ≤ z ≤ z0 only.
The deposit above z = 0 gets none. This is unchanged from C1; recorded
here.

## 3. Step 3: the droplet time-averaging gap — VERIFIED, and what it means

**Verified in code (`updateDropletSource.H`, solver `28a5eb3`).**
- `droplet_momentum pressure` only skips the impulse body force. The
  momentum then goes through `updateDropletPressure.H` as Eq. 9.
- **Mass and enthalpy still arrive as discrete spheres.**
  - Every cell whose CENTRE lies inside a sphere of `droplet_radius_m` is set
    to α = 1 and T = T_d, at both time levels.
  - The centre is at (torch x, 0, z_top + standoff + R). z_top is the highest
    metal cell centre within R of the axis.
  - The volume owed is carried between spheres, so the MEAN mass rate is
    exact.
- The gap recorded in `45fc8cd` stands. No time-averaged mass/enthalpy
  source exists.

**At 7a (A_d 21.95 mm², 5 mm/s):** V̇ = 109.75 mm³/s, which is a wire feed
of 97.0 mm/s. The two candidate droplets behave very differently.

### (i) Ou 2021's 0.3 mm droplet deposits NOTHING on this mesh, ever

- z_top is a cell-centre height, so the sphere centre sits at
  z_top + 0.5 + 0.3 = z_top + 0.8 mm.
- The nearest centre layers are 0.3 mm and 0.2 mm away in z.
  - The first is inside only if it is exactly aligned in plan.
  - The second needs a plan distance ≤ √(0.3² − 0.2²) = 0.224 mm.
- On the full domain y = 0 is a cell FACE, so the nearest centres are at
  |y| = 0.25 mm > 0.224.
- So every spawn catches zero cells. Every step is a blocked retry, and the
  owed volume grows without bound.
- H_d (1541 W, 45% of I·U·η) is still subtracted from the arc.
- The run would then have neither deposit nor droplet heat. This is a
  geometric certainty, not a resolution degradation.

### (ii) The K&B 0.873 mm droplet works mechanically

- Sphere volume 2.787 mm³ ≈ 22 cells.
- f = 39.4 Hz, a period of 25.4 ms.
- 39.1 J per droplet (1541 W / 39.4 Hz).
- **Spacing 5/39.4 = 0.127 mm**, a quarter of a cell.

What sub-cell spacing means for discrete spheres:

1. **It is not a resolution failure.** Each sphere is resolved, and the
   carry keeps the mass and enthalpy rates exact. Along x the deposition is
   continuous at mesh scale: about 8 droplets per 1 mm, roughly 80 per
   10 mm of pool. The pool sees a near-continuous supply, pulsed at 39 Hz
   in 39 J lumps.
2. **The heat goes to a different place from Ou's.**
   - Ou adds the droplet heat S_V in a cylindrical CAVITY inside the pool,
     down to the depth h_c of 2018 Eq. A10. This is a sub-surface volumetric
     source.
   - Here it arrives as 2673 K metal ON TOP of the crown, at the axis, in a
     1.75 mm sphere.
   - This is a model difference, not a numerical one. It mainly affects
     PENETRATION, which Ou itself attributes to its droplet assumptions
     (Ou 2021 Sec. 4.2) and which is a soft target here.
   - Width at the substrate line, the primary target, is less exposed. But a
     fitted r_b will absorb whatever part of it does reach width.
3. **Momentum is mostly time-averaged.** In pressure mode the sphere is
   born at rest. It gains the small extra momentum described in sec. 2 while
   it falls.
4. **Airborne interception.** While a droplet falls it shadows πR² of the
   arc at the axis. At r_b = 2 mm that is 1 − exp(−R²/2r_b²) = 9.1% of the
   surface power, for about 16% of each cycle, so about 1.5% time-averaged.
   The energy lands in the pool with the droplet, so it is conserved.

**Conclusion.** The validation can run on discrete K&B spheres. What it
cannot claim is Ou's droplet-heat distribution. Building a time-averaged
mass/enthalpy source (wire volume rate at T_d over the arc footprint, with
H_d still an identity) would close the difference. It is NOT built, and it
is not needed for the run to be valid as a model of its own.

## 4. PRE-REGISTRATION of r_b — written 2026-12-07, BEFORE any fitted run

r_b is σ in Ou 2018 Eq. 4, Jh ∝ exp(−r²/(2·r_b²)). It is the solver's
`arc_rb_m`.

**Registered range: σ ∈ [1, 3] mm (user, 2026-12-07).** The test is whether
the value fitted on 7a lands inside it.

- An earlier statement, "2–4 mm from GMAW arc-flux measurements at
  100–200 A", is WITHDRAWN. It was given without a convention and cannot be
  sourced tightly enough to pre-register.

**Upper bound, 3 mm.** A source that deposits most of its heat outside the
metal it melted is not physical. The width of the photographed 8c/7a
section at the substrate line is 6.88 mm, a half-width of 3.44 mm
(`ou-erratum7-computed-vs-experimental.md`; blind 6.94).
- The fraction of a surface Gaussian's power inside radius a is
  1 − exp(−a²/(2σ²)).
- It is 50% at σ = 3.44/√(2 ln 2) = **2.92 mm**, which gives the 3 mm bound.
- **Consistency note (added by Claude, for the user to check).** The stated
  reasoning also invokes "95% of the power within 2.45σ". That criterion
  gives σ ≤ 3.44/2.45 = **1.40 mm**, not 3. The registered 3 mm follows from
  the 50% ("most of its heat") criterion, not the 95% one. Under the 95%
  criterion the first run (2.0 mm) would lie outside the range.
- The bound also uses the fitting target's own width, which makes it a
  plausibility bound rather than an independent one.

**Lower bound, 1 mm.** Below this the source is narrower than the Goldak
transverse profile that produced comparable pools in our own cases.
- **Consistency note.** Goldak b = 4 mm corresponds to σ = b/√6 = 1.633 mm.
  So "narrower than Goldak" literally gives 1.63 mm. The registered 1 mm is
  looser than its stated reasoning.

**First run: r_b = 2.0 mm.**
- Energy-equivalence to Goldak's b = 4 mm gives σ = 1.633 mm, but that
  anchor is 135 A on aluminium.
- Arc radius grows roughly as I^0.3–0.5. From 135 to 200 A that scales it by
  1.13–1.22, giving 1.84–1.99 mm.

**Fit target (proposed; to be confirmed before the second run).**
- **Primary: fused width at the substrate line** (z = 0) on a quasi-steady
  plane, 6.88 ± 0.15 mm.
- **Checks, not targets:**
  - deposit area, which mass conservation fixes;
  - crown height, 3.74–3.84 mm;
  - penetration, soft (Ou Sec. 4.2).

**Predictions.** 7b and 7c are run with the fitted r_b unchanged and every
other input fixed. The only differences are the travel speed and their
measured A_d.

## 5. New mesh (MESH_V2) and the 7a case

`tools/make_waam_case.py --ou 7a` (the generator now takes
`--ou/--eta/--material/--rb/--ad/--end/--case`).

**Domain.**
- x[−20, +40] mm, fine [−12, +33] mm.
- y ±15 mm, fine ±6 mm.
- z[−4, +12] mm, uniform 0.5 mm.
- 112 × 50 × 32 = **179,200 cells**, 2.03× case A.

**Blocks and patches.**
- Two blocks are stacked at z = 0.
- The substrate's x-ends are the WALL patch `plateEnds` (800 faces).
- `outlet` keeps only the gas above them (2400 faces).

**Track.**
- The arc runs −5 → +25 mm.
- The generator fixes the TRACK (30 mm), not the time, so endTime is 6.0 s
  at 5 mm/s, 3.614 s at 8.3 and 2.564 s at 11.7.
- Both x-ends are 15 mm beyond the arc: 5 r_b at the registered upper
  bound.

**Energy.**
- H_d = 7290 × 1.0975e-7 × 1.9260 MJ/kg = **1541.0 W**. This is the
  two-branch ∫cp dT from 300 to 2673 K, 1.6560 MJ/kg, plus L = 0.27 MJ/kg
  ([CHOSEN], unpublished for 1040).
- Surface power is 3388 − 1541 = **1847.0 W** (54.5% of net).
- The solver recomputes H_d and accepted the value.

**Two generator bugs found and fixed while building.**
1. `_metal_props` read only `poly_cp`. It crashed on every two-branch file,
   so the steel H_d path had never run from the generator. It now
   integrates exactly as `cpMetalIntegral` does: solid and liquid pieces
   analytic, the mushy blend by 5-point Gauss–Legendre.
2. A case directory under `cases/` whose name starts with 1–9 is IGNORED
   whole by `.gitignore` (`**/[1-9][0-9]*/`, meant for time directories).
   The steel cases therefore live in `cases/ou-steel/`.

**Cost.** 0.26 s/step on 6 ranks at dt = 1e-5 (the capillary limit is
~8e-6 s at 0.5 mm). A 6 s run is ~600k steps, so **≈ 45–60 h**.

**One claim from the task statement does not match our measurement.** The
task says the Fig. 7a bead is ~4.8 mm tall. Our measurements are 3.84 mm
(reading 1) and 3.74 mm (blind) (`ou-fig8-deposit-areas.md`). The +12 mm
headroom is ample either way.

## 6. Fig. 7b / 7c deposit areas — MEASURED 2026-12-07

**Method.** `tools/macrograph_area.py` (panels 7b and 7c added), with a
blind re-measurement by an agent given only the PDF. The blind reader's
scripts are in the session scratchpad, not the repo.

**Scale bars.** Both readings use the half-max ends. The first pass used
threshold-run lengths, which were 1–2 px short.

| panel | bar | px/mm |
|---|---|---|
| 7b | 612.3–819.6 = 207.3 px | 69.1 |
| 7c | 619.0–824.1 = 205.1 px | 68.4 |

Blind: 207.3 and 205.2 px.

**Substrate line.**
- 7b: the first light row right of the toe, 972–975 across x 750–810; 973
  adopted. Blind 971.2 ± 1.5.
- 7c: the last black row, 1677–1679; 1679 adopted. Blind 1678.4 ± 1.5.

| | reading 1 (outer) | blind outer / face-only / best | **adopted A_d** (mm²) | **implied wf** (mm/s) | height (mm) | base width (mm) |
|---|---|---|---|---|---|---|
| 7b, 8.3 mm/s | 13.27 | 13.30 / 13.06 / 13.18 ± 0.27 | **13.06 – 13.30** | **95.8 – 97.6** | 2.74 / 2.72 | 7.35 / 7.34–7.37 |
| 7c, 11.7 mm/s | 13.40 | 13.26 / 12.65 / 12.96 ± 0.37 | **12.65 – 13.40** | **130.9 – 138.6** | 3.07 / 3.01–3.04 | 6.51 / 6.39 face, 6.48 outer |

Implied wf = A_d · U_S / (π · 0.6²).

- **Table 2's single "68–143 mm/s" Fig. 7 entry hides two feeds.** 7b (and
  7a under the outer reading) is about 97 mm/s; 7c is about 135 mm/s.
  Neither is 68.
- **7c plate tilt** (blind). The plate line drops from row 1675.3 near the
  toe to 1679.7 at the edge. If that tilt were real and carried back to the
  centreline, the area would fall by about 0.5 mm². It is not in the range,
  since there is no evidence of photo rotation.
- **Shared systematic: the centreline.** One pixel of crop offset moves the
  full area by 0.067 mm² (7b) and 0.076 mm² (7c).

### A new disagreement on 7a (= 8c): the crown band

**What the blind reader sees.**
- A thick band of about 30 px (0.45 mm) between the polished face and the
  background ON THE CROWN of 7a.
- It is lilac-grey with specular glints against the olive face.
- It thins to a 3–5 px rim on the flank, which is how a free surface behind
  the cut plane, seen slightly from above, would project.

**Its measurement, excluding the band.**
- **19.8 ± 0.5 mm²**: face-only 19.49, band removed but rim kept 20.04.
- Crown height **3.27 mm** to the face (3.71 to the band's outer edge).
- Base width 6.83 mm, which is unaffected.

**What this changes.**
- The adopted 7a/8c range (21.2–22.7) came from reading 1's outer outline
  and an earlier blind face-only value. The earlier reader drew the face
  boundary at a thin highlight and kept this band.
- If the band is not section, 7a's A_d is 19.5–20.0. Then wf is 86–88 mm/s,
  not 94–100, and H_d is about 1.40 kW, not 1.54. That adds about +150 W
  (+8%) of surface power, and the crown target becomes about 3.3 mm, not
  3.8.
- The fit target, width at the substrate line, is NOT affected (6.83–6.88).

**Not decided here.** The 7a run launched at the user-specified 21.2–22.7.

## 7. The fit moves to 7b (user, 2026-12-07)

**7a was stopped at t = 0.0412 s.** Its partial output is not a result. 7a
and 7c become PREDICTIONS with the fitted r_b. **r_b = 2.0 mm and the
registered σ ∈ [1, 3] mm are unchanged:** they were set before any result
and do not move because the target condition changed.

**Why 7b.**
- All three conditions run at 200 A / 22 V, so I·U·η = 3388 W in each. Only
  the wire feed differs, and it sets how much H_d removes.
- 7b shares 7a's ~97 mm/s feed, so its surface fraction is 54.7% against
  54.5%.
- But its A_d is measured far tighter.

Like-for-like half-range uncertainty:

| | A_d | surface power | (full range) |
|---|---|---|---|
| 7a | ±3.42% | ±2.85% | (5.70%) |
| 7b | ±0.91% | ±0.76% | (1.51%) |
| 7c | ±2.88% | ±4.93% | (9.87%) |

7c leaves only 36.8% of the arc as surface flux. The request compared 7a's
full range (~5.4–5.7%) with 7b's half-range (0.8%). The like-for-like gain
is 3.8×, not ~7×, and the choice stands. 7a also carries the crown-band
question in sec. 6.

**Cost.** 361k steps, 25–33 h.

**Target.** Width at the substrate line: 7.35 mm (reading 1), 7.34–7.37
(blind), ±0.05 mm.

**Thermal margin.** L²/α for 4 mm of AISI 1040 is 3.2 s, against 3.614 s
simulated. The plateau of `w fuse max` over the last 0.5 s (writes at
3.1–3.6 s) has to be CHECKED, not assumed. There is also an interim report
at t = 1.2–1.5 s.

### 7.1 Interim reading, 7b at r_b = 2.0 mm (2026-12-07 16:33)

`results/ou7b-rb2.watch-interim.txt`, `pool_width.py` on the reconstructed
1.2–1.5 s writes; the solver was untouched. `w fuse max` is the width above
the solidus in the top substrate layer (z = −0.25 mm), max over x-planes:

| t (s) | w fuse max (mm) | x fuse (mm) | w liq max (mm) |
|---|---|---|---|
| 1.2 | 5.944 | 2.75 | 4.983 |
| 1.3 | 6.633 | 3.25 | 5.771 |
| 1.4 | 6.666 | 4.25 | 6.034 |
| 1.5 | 6.773 | 4.25 | 6.275 |

At 1.5 s the reading is 0.58 mm (7.9%) under the 7.35 mm target and still
rising, though more slowly (+0.69 mm, then +0.03, then +0.11 per 0.1 s).
This is a TRANSIENT reading at 42% of the simulated time (thermal diffusion
time 3.2 s). It is not a fit result, and r_b stays at 2.0 mm until the
final plateau check. Read only as: the right neighbourhood, not off by a
factor.

### 7.2 PRE-REGISTERED r_b correction rule — committed 2026-12-07 18:34 (116af4e), BEFORE the plateau is known

> **FALSIFIED 2026-12-11 (sec. 23.3):** the cloud sweep measured d ln w / d ln r_b < 0 at both isotherms. The secant fallback below is the correction route; the fit is ON HOLD.

Rule set by the user, with the arithmetic checked here. At the time of
writing, 7b is at t ≈ 1.7 s of 3.614 s. The plateau verdict
(`watch_wfuse.sh final`) does not exist yet.

**Model (threshold crossing).** The surface Gaussian, integrated along the
travel direction, gives energy per unit area at transverse position y that is
proportional to (P_s/V)/(√(2π)·r_b) · exp(−y²/(2r_b²)). The fused edge sits
where this equals a fixed threshold. Solving for that edge:

    y_m = r_b · sqrt(−2 ln(C·r_b)),   w = 2·y_m,   C = √(2π)·V·e_crit / P_s

**Calibration.** At r_b = 2.0 mm, w = 6.773 mm (the interim reading at
t = 1.5 s), so y_m = 3.3865 mm. Then C·r_b = exp(−(y_m/r_b)²/2) = 0.23846,
which gives **C = 0.1192 mm⁻¹**. Writing u = −ln(C·r_b) gives u = 1.4335.

**Linearised rule.** d ln w / d ln r_b = 1 − 1/(2u) = 0.651, so

    dr_b / r_b = 1.54 · dw / w

The user stated the coefficient as **1.6**. The model as calibrated gives
**1.54** (1/0.6512 = 1.536). The 4% difference moves the first iterate by
0.01 mm.

**First iterate, if the plateau holds at 6.77 mm.** The target is 7.35 mm, so
dw/w = +8.52%:

| route | r_b |
|---|---|
| linearised, 1.54 | 2.262 mm |
| linearised, 1.6 (as stated) | 2.273 mm |
| exact inversion of the model | 2.275 mm |
| **adopted (exact, rounded)** | **2.28 mm** |

If the plateau lands somewhere other than 6.77 mm, C is recalibrated from the
plateau value, C = exp(−(w_p/(2r_b))²/2)/r_b, and the same inversion gives the
iterate. The value 2.28 belongs to w_p = 6.77 only.

**Acceptance band.** |w_sim − 7.35| ≤ 0.35 mm, compared on the plateaued
w fuse max. This band is a model-agreement tolerance of ±4.8%. It is not
the ±0.05 mm measurement band of the target. Under this model it
corresponds to r_b of about 2.11–2.46 mm.

**Secant fallback.** If the corrected run also falls outside the band, the
next iterate comes from the two runs actually made, not from the model:

    r_{n+1} = r_n + (7.35 − w_n) · (r_n − r_{n−1}) / (w_n − w_{n−1})

**Limits of the rule — stated plainly.**
- **The model is conduction-only.** It assumes the fused edge sits where
  conducted surface energy crosses a fixed threshold. The pool is not
  conduction-dominated: the melt-pool Péclet number is about 200 (Marangoni
  velocity times pool half-width over the liquid diffusivity). The pool also
  shows this directly. At t = 1.5 s the top substrate layer is nearly
  isothermal inside the pool (1814–1880 K from the centre out to
  y = 2.75 mm) and then falls 180 K across one cell at the edge (sec. 7.3),
  which is a convection-mixed pool, not a conduction profile. A mixed pool
  moves its edge less per unit change in source radius, so the true
  sensitivity of w to r_b may be lower than 0.65. That would mean 2.28 mm
  under-corrects.
- **2.28 mm is an ITERATE, not an answer.** The fitted r_b is whatever value
  brings the plateaued w within the band. Fitting cost is counted in runs,
  each about 30–35 h.

**Two conditions the rule does not cover (flagged here, not decided).**
1. **If the final verdict is not PLATEAUED** (STILL CLIMBING or
   INDETERMINATE), there is no plateau value to correct from. Nothing here
   says what happens then. Proposal: make no correction until the user
   decides.
2. **The pre-registered range is σ ∈ [1, 3] mm (sec. 4).** A secant iterate
   outside it is the falsification result, to be reported as such. Proposal:
   it is not a run to make in order to rescue the fit.

### 7.3 Mushy-zone resolution at 0.5 mm (measured on 7b, t = 1.5 s)

The request said "w_liq and w_fuse differ by 0.50 mm = one cell" and the
physical mushy width is "~0.55 mm at ~1e5 K/m". Measured on the saved state
(top substrate layer, z = −0.25 mm, +y side), the picture is narrower than
either number suggests.

| plane x | cell centres at y = 2.75 / 3.25 / 3.75 mm | 1800 K at | 1745 K at | mushy rim, one side |
|---|---|---|---|---|
| 4.25 mm (w fuse plane) | 1813.5 / **1793.8** / 1613.8 K | 3.093 mm | 3.386 mm | 0.29 mm |
| 4.75 mm (w liq plane) | 1816.8 / **1793.8** / 1606.9 K | 3.115 mm | 3.381 mm | 0.27 mm |

- **The comparison mixed two planes.** The 0.50 mm figure (6.773 − 6.275)
  takes w fuse max and w liq max from different planes (x = 4.25 and
  4.75 mm). On one plane the difference is 6.773 − 6.247 = 0.53 mm across the
  pool, so about **0.26–0.29 mm per side**.
- **Exactly ONE cell per side is mushy** (1793.8 K, between the 1745 K
  solidus and the 1800 K liquidus). The rim's position within that cell is
  set by linear interpolation, not resolved.
- **The edge gradient is 3.6–3.7e5 K/m, not 1e5.** Across the edge the
  temperature falls 180 K in one cell. One pair inward it is only
  4–5e4 K/m. At the simulated edge gradient the physical mushy width,
  ΔT/G = 55 K / 3.6e5 K/m, is **0.15 mm, about 0.3 cells**. At 1e5 K/m it
  would be 0.55 mm. In either case it is **under-resolved at 0.5 mm, not
  marginally resolved**. The 0.5 mm spacing is too coarse to say which
  gradient is real.

**Consequences.**
- **For the fused-width comparison this is harmless.** w fuse is the
  solidus contour. Its error is the interpolation error inside one cell,
  about ±0.25 mm in w at worst, with the same sign in every run on this mesh.
  That is inside the ±0.35 mm acceptance band, and it shifts r_b only as a
  mesh dependence. CLAUDE.md already requires that dependence to be reported
  as a 0.25 mm sensitivity, not recalibrated away.
- **For G and R it is NOT harmless.** G at the solidus depends on which pair
  of cells is differenced: two adjacent pairs give 4e4 and 3.6e5 K/m, a
  factor of 9. G and R = V·cos θ extracted at 0.5 mm are not quantities this
  mesh determines, and ExaCA consumes exactly those.
  **ExaCA coupling therefore needs a finer mesh than validation does.** It is
  flagged for Phase 3 in `exaca-inputs-irf.md` sec. 5.

**Correction (2026-12-08): the H13 mushy range.** The request quoted a
physical mushy width of about 0.55 mm from ΔT = 55 K, which is AISI 1040's
range (1745-1800 K). The measurement above is right for THIS run: 7b's single
metal phase is AISI 1040, so 55 K is the range the solver resolves. But
Fig. 7's deposit is H13, with liquidus 1725 and solidus 1585 K, so
**ΔT = 140 K**. For H13:
- at the simulated edge gradient, 140 K / 3.6e5 K/m = **0.39 mm, about 0.8 cells**;
- at 1e5 K/m it would be 1.4 mm, about 3 cells.

So an H13 run would still put the mushy band under one cell at the gradients
this mesh produces. The conclusions stand: harmless for a fused-width
contour, not harmless for G and R, and ExaCA needs a finer mesh. The ExaCA
note's ~0.05 mm figure was sized on 55 K. For H13's 140 K, a few cells across
0.39 mm is about 0.1 mm.

### 7.4 The t = 0.5–0.9 s timestep collapse — diagnosed (2026-12-07)

**Method.** The 0.1–1.0 s writes were reconstructed (U, alpha.metal and T
only) into a SCRATCH case that symlinks the running case's
`processor*/constant/system/0`. Nothing was written into the running case.
`tools/gas_velocity_probe.py` was then extended with a metal class, so it now
reports the maximum speed and the 99th percentile for metal (α > 0.95),
interface (0.05–0.95) and bulk gas (α < 0.05), and lists the 12 fastest
cells.

**Which limit bit.** The log shows the mesh Courant number at its 0.1
ceiling throughout 0.15–0.9 s. The interface Courant number stayed at
0.05–0.07, except for brief touches of 0.10–0.125 at t ≈ 0.35, 0.5, 0.75
and 1.05. So the fastest cells are mostly NOT interface cells. The writes
confirm it exactly:
- t = 0.7 s: dt = 6.77e-6 s, implying U = 0.1 × 0.5 mm / dt = 7.38 m/s.
  The fastest cell holds 7.44 m/s.
- t = 0.6 s: implied 7.04 m/s, measured 6.94 m/s.

The ~11 m/s implied by the minimum dt (4.6e-6 s at t ≈ 0.75–0.85) falls
between writes.

| t (s) | metal max / p99 (m/s) | interface max / p99 | bulk gas max / p99 | fastest cell |
|---|---|---|---|---|
| 0.4 | 0.26 / 0.00 | 0.83 / 0.36 | **5.09** / 0.46 | gas, (−5.75, −5.25, 0.75) mm |
| 0.5 | 0.25 / 0.00 | 0.41 / 0.32 | **4.53** / 0.49 | gas, (−4.75, −6.24, 0.75) |
| 0.6 | 0.36 / 0.00 | 0.73 / 0.39 | **6.94** / 0.58 | gas, (−4.75, −5.25, 1.25) |
| 0.7 | 0.76 / 0.00 | 0.94 / 0.62 | **7.44** / 0.59 | gas, (−4.75, −5.25, 1.25) |
| 0.8 | 0.66 / 0.06 | 0.78 / 0.58 | **3.93** / 0.63 | gas, (−3.75, −5.75, 1.25) |
| 0.9 | 0.30 / 0.06 | 0.35 / 0.32 | **4.69** / 0.51 | gas, (−5.25, −5.25, 1.25) |
| 1.0 | 0.33 / 0.08 | 0.80 / 0.33 | 3.80 / 0.54 | gas, (−5.25, −5.75, 0.75) |

**Where the speed is.**
- **It is in BULK GAS (α ≤ 0.001), not in metal or at the interface.** Metal
  never exceeds 0.76 m/s and interface cells never exceed 0.94 m/s.
- **It is one localised feature.** All 12 fastest cells over the window sit
  at x ≈ −4.75 mm, y = −5.25 to −7.8 mm and z = 0.75–1.25 mm. That is the
  START end of the bead (the arc started at x = −5 mm), 5–6 mm behind the
  arc, off-axis on the −y side, just above the plate. The flow is a jet down
  onto the plate (U = (0.05, 0.02, −7.44) m/s at z = 1.25 mm) that turns
  outward along −y (U_y = −7.25 m/s at y = −6.24 mm, z = 0.75 mm).
- **It sits over a frozen metal overhang with gas trapped under it.** In the
  column at (−4.75, −5.25) mm, α = 1.00 / 1.00 / **0.07** / **0.55** / 0.00
  at z = −0.75 / −0.25 / 0.25 / 0.75 / 1.25 mm. Metal sits above a gas
  pocket, and that metal is static (Darcy-locked, T < solidus). At the
  mirror position (+5.25 mm) the column reads 0.10 / 0.09 with no overhang,
  and the gas there moves at 0.6–1.6 m/s.
- **There is no physical driver for 7 m/s of gas.** There is no gas jet, and
  the arc pressure 6 mm from the arc is exp(−36/8) ≈ 1% of its peak.
  **Inference, not proven:** this is a parasitic current. The CSF
  surface-tension force acts in gas cells next to a sharply curved, frozen
  interface, at gas density, while the metal side cannot respond because
  Darcy holds it.
- **Why it stopped near t = 0.9 s:** not established. At 1.0 s the same spot
  still carries 3.8 m/s.

**What it costs and what it does not.**
- **Cost:** about 12% more steps over the run so far (12,761 extra by
  t = 1.05 s).
- **Physics:** the gas is about 1/7000 of the metal's density, so its
  momentum against the metal is negligible. The jet does carry heat from
  1300 K gas onto the frozen flange at the bead start, but that is 11 mm
  behind the w fuse plane and outside the measurement.
- **Effect on the fit target:** none expected. The fit target is the
  steady-state width, 3–4 mm behind the arc, at t > 3 s.

**Side finding: y-symmetry is broken from early on, and cannot serve as a
diagnostic in this run.**
- The mesh is mirror-symmetric to 1e-11 m, the ASCII precision, and every
  droplet spawns at y = 0. Even so, the maximum |α(y) − α(−y)| is already
  0.30 at t = 0.1 s, 0.77 at 0.2 s and 0.6–0.85 thereafter. The maximum
  |ΔT| between mirror cells is 0.65–2.1 kK.
- The x-only decomposition keeps the arithmetic mirror-consistent, but it
  does not stop round-off from being amplified by unstable droplet impacts.
  The overhang above exists on one side only.
- Consequence: `w fuse max` takes the full extent across ±y, so it averages
  the two sides. A one-sided feature at the pool edge would show up as a
  difference between half-widths. pool_width.py does not currently report
  that difference.

## 8. Fig. 7b re-measured (user, 2026-12-08), and the isotherm question

### 8.1 Measurements

**Macrograph (experimental half).** Measured against its own 3 mm scale bar
at 137.7 px/mm. This is a higher-resolution render than the 69.1 px/mm of
sec. 6.

| quantity | value |
|---|---|
| fused width at the original plate surface | **7.42 ± 0.10 mm** |
| penetration below that surface | **2.80 ± 0.20 mm** |
| deposit area above the plate | **13.43 mm²** |
| crown height (added 2026-12-10, sec. 17) | **2.76 ± 0.05 mm** |
| fused area below the plate (added 2026-12-10, sec. 17) | **10.08 ± 0.35 mm²** |

**Ou's calculated half.** Measured against the plot axes: 118.5 px/mm
horizontal and 130.6 px/mm vertical, with the plate surface at depth
17.010 mm. The red region is T ≥ 1585 K, the H13 solidus.

| quantity | computed | macrograph | computed / macrograph − 1 |
|---|---|---|---|
| width at the plate surface | ~~7.73~~ **7.66** mm | 7.42 | ~~+4.2%~~ **+3.2%** |
| penetration | ~~3.37~~ **3.12** mm | 2.80 | ~~+20.4%~~ **+11.4%** |
| crown height | ~~3.47~~ **2.69** mm | 2.76 (sec. 17) | **−2.5%** |
| deposit area | ~~15.40~~ **15.30** mm² | 13.43 | ~~+14.7%~~ **+13.9%** |

> **CORRECTED 2026-12-13 01:13 (+06), user.** The computed column is replaced by Erratum 7's values
> (`ou-erratum7-computed-vs-experimental.md`, 7b row: native 300 ppi pdfimages extraction). An
> independent remeasurement from clean per-panel figure images (user, 2026-12-13) reproduced
> Erratum 7 within 1.1 % on all twelve Fig. 7 computed quantities. This section's own 2026-12-08
> values were a MIS-MEASUREMENT of the same curve: crown +29 %, penetration +8 % (Project erratum P3,
> `ou-errata.md`). **Adopted source rule:** the computed half comes from Erratum 7; the macrograph half
> comes from this section and sec. 17 (the 137.7 px/mm re-measurement). Each half uses its best source.
> Penetration 2.80 is a LOWER BOUND (Erratum 18), so the +11.4 % is an upper bound on Ou's error.

**THE FIT TARGETS ARE THE MACROGRAPH VALUES, NOT OU'S COMPUTED CURVE.** Ou
over-predicts its own experiment by +4.2% in width, +20% in penetration and
+15% in deposit area. A target taken from the curve would fit the model to
Ou's model error. (User, 2026-12-08.)

**Cross-checks against earlier readings.**
- **Width:** 7.42 ± 0.10 agrees with sec. 6's 7.35 (blind 7.34–7.37) and with
  Erratum 7's 7.30 ± 0.15. That is three readings, two of them independent,
  spanning 0.12 mm.
- **Area:** 13.43 mm² sits 1% above the top of sec. 6's adopted range
  (13.06–13.30). It agrees within about 1%, not inside the range. It gives
  wf = A·U_S/(π r_w²) = **98.6 mm/s**, against the adopted 95.8–97.6 (and
  Erratum 7's 13.1 ± 0.6, i.e. about 96).
- **Conclusion:** the ~97 mm/s wire feed (95.8–98.6) is now confirmed by two
  methods, and 7b's deposit area is consistent to within about 1%.
- **Computed side:** Erratum 7 gave 7.66 / 15.3 for the same curve; these
  give 7.73 / 15.40.

**Not changed (the running case was not touched).** The pre-registered FIT
TARGET line in the 7b `PROVENANCE.txt` still reads 7.35 ± 0.05. The rule in
sec. 7.2 is calibrated against 7.35. The two readings agree within the new
±0.10, so the first iterate would barely move: under the same model,
7.42 gives r_b ≈ 2.31 mm, against 2.28 for 7.35. **Whether the target
becomes 7.42 ± 0.10 must be decided and written down BEFORE the plateau
verdict (expected about 15:30, 2026-12-08)**, not after.

### 8.2 Which isotherm `w fuse` uses (read from `tools/pool_width.py`)

- **`w fuse` is the SOLIDUS contour.** `width(ys, Ts, TSOL)`: the full
  transverse extent where T ≥ Tsolidus, located by linear interpolation
  between cell centres.
- **`w liq` is the LIQUIDUS contour.** `width(..., TLIQ)`.
- **Both levels come from the case's own `constant/transportProperties`,
  metal block.** For 7b that is **Tsolidus 1745 K and Tliquidus 1800 K**
  (AISI 1040). It is NOT H13's 1585 / 1725 K.
- **Where it is measured:** the top substrate cell layer (centres at
  z = −0.25 mm, half a cell below the original plate surface), taking the
  maximum over x-planes at one instant.

**The isotherm choice alone moves the answer by more than the whole fit
gap.** On the same 7b states:

| t (s) | T ≥ 1745 K (AISI 1040 solidus) | T ≥ 1585 K (H13 solidus) |
|---|---|---|
| 1.4 | 6.666 mm | 7.537 mm |
| 1.5 | 6.773 mm | 7.644 mm |

At t = 1.5 s, the 1745 K contour is 0.65 mm UNDER 7.42, so r_b should grow.
The 1585 K contour is 0.22 mm OVER, and still climbing, so r_b should shrink.
**The two isotherms point the correction in opposite directions.**

**The case for each (to be decided, not decided here).**
- **1745 K.** The macrograph is H13 wire on an AISI 1040 plate: Ou 2018
  sec. 3 ("deposited on a 250 mm × 150 mm × 4 mm AISI 1040 steel
  substrate") and the Table 2 "Experiment" row (250 × 150 × 4). The etched
  fusion line at the plate surface is where the PLATE melted, which starts at
  the 1040 solidus. This is the reasoning behind the 2026-12-07 decision
  (sec. 2: "width at the substrate line is set by the substrate's solidus at
  1745 K, and all-H13 would melt it 160 K early").
- **1585 K.** Ou's red region is bounded by 1585 K (Fig. 7 caption), so a
  1585 K contour matches Ou's convention. But it reproduces Ou's
  convention, not the plate's physics. A 1585 K contour drawn into a 1040
  plate marks metal 160 K below that plate's melting onset. That is a
  plausible part of why Ou's penetration is 20% too deep (inference).
- **Caveats on the 1585 K number.** It comes from a run whose single metal
  phase is AISI 1040, with latent heat and mushy behaviour between 1745 and
  1800 K. A 1585 K isotherm in that run is not what an H13 run would produce.
  An all-H13 run (the planned H13 sensitivity case) is the consistent way to
  get a 1585 K width.

**Also noted, not acted on.** The first deposit layer (z = +0.25 mm) is much
wider at 1745 K: 8.1–8.5 mm against 6.7 mm in the top substrate layer. Hot
deposit metal lies over plate that the solver has not melted. The plate
surface (z = 0) is a cell face, so the "width at the plate surface" falls
between two layers that differ by 1.3–1.8 mm. The top substrate layer is the
consistent, conservative choice, but it carries a systematic offset from the
photograph's definition that has not been quantified.

### 8.3 DECIDED: the isotherm is 1745 K (user, 2026-12-08, before the plateau verdict)

> **SUPERSEDED 2026-12-11 (user): the fit isotherm is 1585 K, sec. 23.1.** 1745 K is still reported alongside.

**Compare the AISI 1040 solidus, 1745 K.** The macrograph's fusion line is
where the AISI 1040 plate melted, and 1040's solidus is 1745 K. 1585 K is
H13's solidus. In a 1040 plate it is a heat-affected-zone contour (metal
heated 160 K short of melting), not a fusion boundary. `w fuse` already uses
1745 K, because it reads Tsolidus from the case. Nothing in the tooling
changes. The 1585 K width (sec. 8.2) is NOT a fit quantity. It is used only
in the penetration test of sec. 8.6.

### 8.4 REVISED targets (user, 2026-12-08), committed BEFORE the 7b plateau verdict

**Method (user).** Gradient edge detection on the macrograph's clean band,
depth d = 0.116–0.269 mm below the plate surface. A linear fit of half-width
against depth gives:

    half-width(d) = −0.606·d + 3.699   (mm)

| plane | full width | status |
|---|---|---|
| plate surface, d = 0 (extrapolated 0.116 mm beyond the band) | **7.40 ± 0.12 mm** | reported separately; NOT the comparison value |
| **d = 0.25 mm, the plane `w fuse` measures (top plate cell centres)** | **7.10 ± 0.12 mm** | **THE FIT TARGET** |

The extrapolated half-width 3.699 mm at d = 0 matches the independently
measured toe at 3.71 mm, to 0.3%.

**Why this changes the target.** Earlier targets (7.35, then 7.42) were
widths AT the plate surface. `w fuse` is measured at the top plate cell
centres, 0.25 mm BELOW the surface. Matching plane to plane removes a
0.30 mm systematic offset (2 × 0.606 × 0.25 = 0.303 mm) that would otherwise
have pushed r_b up.

**Acceptance band: 6.82–7.38 mm**, i.e. 7.10 ± 0.28, ±3.9%. It replaces
|w − 7.35| ≤ 0.35 from sec. 7.2. That is narrower in absolute terms, set
before the verdict.

**First iterate, if a correction is needed: r_b = 2.15 mm** (exact inversion
2.152; linearised 1.54 rule 2.148). It replaces 2.28 (target 7.35) and 2.31
(7.42). Same model and calibration as sec. 7.2: C = 0.1192 mm⁻¹ from
6.773 mm at r_b = 2.0. The band maps to r_b ≈ 2.02–2.29 mm under this model.
If the plateau differs from 6.773, C is recalibrated from the plateau value
(sec. 7.2), and 2.15 applies only to a 6.773 plateau.

**Note, not a prediction.** The transient 1.5 s reading, 6.773 mm, is
already only 0.05 mm under the lower edge of the band, and it was still
climbing then. Under the revised target, "no correction needed" is a live
outcome.

**Other macrograph targets (checks, not fitted):**
- **penetration 2.80 ± 0.20 mm** below the plate surface;
- **bead width 0.25 mm ABOVE the plate = 7.00 mm**;
- **deposit area 13.43 mm²** (sec. 8.1).

**Case record updated.** The 7b `PROVENANCE.txt` now carries the
machine-readable line `VALIDATION TARGET: w_fuse_max 7.10 mm, range
6.98-7.22 mm`, which `pool_width.py` prefers over the old FIT TARGET text,
plus a dated revision block. The original 7.35 text is kept and marked
superseded, not erased. Only that text file changed; the solver was not
touched.

### 8.5 OPEN ITEM, separate from r_b: the deposit-layer shape mismatch (user, 2026-12-08)

- **The first deposit layer is too wide.** At z = +0.25 mm, in deposit
  cells, the 1745 K extent is 8.1–8.5 mm (t = 1.4–1.5 s). The macrograph's
  bead at 0.25 mm above the plate is 7.00 mm. That is **16–21% too wide**
  above the plate, while the plate layer runs about 5% narrow below it.
- **r_b cannot fix this.** It moves both widths in the same direction, so it
  cannot produce opposite errors above and below the plate. This is a SHAPE
  error. Candidates: surface tension, wetting (contact behaviour at the toe)
  or arc pressure.
- **Rule: r_b is fitted on the plate-layer width ONLY.** The deposit-layer
  number does not enter the fit.
- **Measurement caveat (to resolve when this item is worked).** The
  8.1–8.5 mm figure is a TEMPERATURE extent (deposit cells at or above
  1745 K) at one instant near the pool. The macrograph's 7.00 mm is the
  solidified bead's GEOMETRIC width. The like-for-like simulated number is
  the α.metal extent at z = +0.25 mm, well behind the pool, on the final
  state. That number is at least as large as the hot extent wherever the hot
  extent is measured, so the sign of the mismatch should survive. Its size
  needs the geometric measurement.

### 8.6 Penetration test of the single-material explanation (user, 2026-12-08) — PENDING the final states

**Hypothesis (user).** Ou contours H13's 1585 K inside a 1040 plate that
melts at 1745 K. The depth between the two isotherms is about 160 K / G,
where G is the thermal gradient at the pool bottom. Ou over-predicts
penetration by ~~3.37 − 2.80 = 0.57 mm, so the hypothesis requires
G ≈ 160 / 0.57 mm = 2.8e5 K/m~~ **3.12 − 2.80 = 0.32 mm, so the hypothesis
requires G ≥ 160 / 0.32 mm = 5.0e5 K/m.**

> **CORRECTED 2026-12-13 01:13 (+06):** Ou's computed penetration is 3.12, not 3.37 (sec. 8.1 note,
> Project erratum P3).
> - The required G is a **LOWER bound**. 2.80 is a lower bound on the experimental penetration
>   (Erratum 18), so the true gap is AT MOST 0.32 mm.
> - The required gradient is about 1.8× the old 2.8e5. That moves the explanation **towards** the
>   model, not away from it: sec. 9.5 measured G = 8.1e5 K/m at the pool bottom, i.e. an isotherm
>   offset of 0.20 mm.
> - Against the old 0.57 mm gap that was about a third. Against a gap of at most 0.32 mm it is
>   **at least ~63 %**.
> - The single-material simplification is therefore a LARGER share of Ou's excess than sec. 9.5
>   concluded. Sec. 9.5's caveats (sub-cell separation, 4 mm vs 17 mm plate) still apply.
> - (The user's draft said "harder to sustain". The direction was corrected before writing, and
>   the user approved the correction.)

**Test.** On the final 7b states, measure the maximum depth below z = 0 at
1745 K and at 1585 K, the difference, and G at the bottom. Then check
whether 160/G accounts for 0.57 mm.

**Caveats, stated in advance:**
- z cells are 0.5 mm, so a 0.57 mm separation spans about one cell, and
  depth is interpolated between centres.
- Our plate is 4 mm. Ou's simulated plate is 17 mm (Erratum 11), which
  changes G at the bottom.

## 9. 7b run 1 (r_b = 2.0 mm) OUTCOME — 2026-12-08: no steady bead; NOT usable for the fit

The run finished cleanly at t = 3.614 s: 381,688 steps in 38.9 h, with no
FATAL errors. The last write is at 3.60 s, because the 0.02 s write grid does
not hit 3.614. Watcher report: `results/ou7b-rb2.watch-final.txt`.

### 9.1 The plateau verdict: STILL CLIMBING

Over 3.10–3.60 s (26 writes), `w fuse max` went from 4.87 to 6.12 mm. The
slope is +3.40 ± 0.20 mm/s, i.e. +1.70 ± 0.10 mm per 0.5 s. The series is
not a plateau and not a slow approach:

| t (s) | 1.5 | 2.0 | 2.2 | 2.4 | 2.6 | 2.8 | 3.0 | 3.3 | 3.6 |
|---|---|---|---|---|---|---|---|---|---|
| w fuse (mm) | 6.77 | 6.91 | 6.84 | 6.58 | 5.68 | 4.46 | 4.54 | 5.15 | 6.12 |

The width rose to 6.91 mm at 2.0 s, collapsed to about 4.5 mm by 2.8 s, and
was recovering at the end. Under the pre-registered rule (sec. 7.2, proposal
1) there is NO plateau value, so there is no r_b correction.

### 9.2 Why: the deposit runs BACKWARD and piles up at the start of the track

Metal cross-section area above z = 0 along x, from α.metal·V per x-plane
(`0/V`):

| x (mm) | −3.25 | −1.25 | 2.25 | 6.25 | 10.25 | 14.25 | 18.25 | 22.25 | arc |
|---|---|---|---|---|---|---|---|---|---|
| t = 2.0, A (mm²) | 19.3 | 19.9 | 13.9 | 5.8 | 0.9 | 0.2 | — | — | 11.6 |
| t = 3.6, A (mm²) | **27.8** | **29.8** | 25.5 | 15.4 | 9.7 | 2.6 | 1.3 | 0.3 | 24.9 |

The macrograph's steady deposit is **13.43 mm²**.

- **A hump at the start.** By t = 3.6 s the deposit is a hump 5.25 mm tall
  and about 30 mm² in section at x = −4 to +1 mm. That is 2.2× the steady
  section, near the arc's start point (x = −5).
- **A trough under the arc.** The plate itself is gouged under and just
  behind the arc. Up to 6.6 mm² of the original plate section is empty, with
  the centreline metal surface down to z = −1.75 mm at t = 2.7 s, and
  −1.25 mm at t = 3.6 s. Droplet spawn centres fell from z = 1.62 mm
  (t < 1.2 s) to 0.12 mm (t > 2.4 s), following the metal down.
- **The pool is too long and drains backward.** The liquid metal (T ≥ 1800 K)
  stretches 17–18 mm behind the arc: −4.75 → 12.75 mm at t = 2.0 s, and
  8.25 → 26.25 mm at t = 3.6 s. It holds 58–94 mm³. Its volume-mean U_x is
  −0.017 m/s (2.0 s), −0.045 (2.4 s) and −0.024 (3.6 s), i.e. 2–5× the
  travel speed, pointed BACKWARD.

  Deposited metal stays liquid and flows back toward the start, where it
  freezes into the hump. This is a humping-type defect: a bead that never
  reaches a steady cross-section.

### 9.3 The width measurement fails in the trough

Inside the trough the top plate layer (z = −0.25 mm) is gas across
|y| ≲ 2.25 mm. `pool_width.py` walks outward from the hottest METAL cell and
stops at the first gas cell (`edge()`), so in a trough it does not measure a
fused width. **The 2.3–3.6 s `w fuse` values are artefact-afflicted as well as
non-steady.** Neither the verdict nor any number in that window enters a fit.

### 9.4 What this means for r_b

- **A change of r_b to 2.15 mm would not address this.** The failure is the
  missing steady bead, not the width of a steady pool.
- **The 7b fit is blocked** until the backward drainage is understood.
- **The 6.6–6.9 mm widths at 1.4–2.2 s were already inside the developing
  humping**: at t = 2.0 s the start hump was 19.9 mm² against 13.4. They are
  not a clean steady-state reading either.
- **Lesson:** the interim check measured width only. Deposit section A(x)
  must be checked alongside it in every future run.

**Candidate causes (UNTESTED; listed, not ranked):**
- Marangoni drive. dγ/dT = −4e-4 N/m·K (Ou Table 1) pulls surface liquid
  from the hot arc region toward the cooler rear, along a 17 mm pool.
- Too much heat for the pool to freeze behind the arc. The liquid pool is
  long, and AISI 1040 is used for the whole deposit.
- The ungated arc pressure plus the droplet momentum pressure, about
  160 + 190 Pa at their peaks, under the arc.
- Gravity drainage down the slope of the growing hump.

The saved fields can support a force ledger on the rear pool at t = 2.0–2.4 s
(Marangoni shear against pressure gradient against gravity) without a new
run.

### 9.5 Penetration test (sec. 8.6) on the final states — answered, with caveats

`tools/penetration.py`, 26 writes over 3.10–3.60 s, same-column comparison:

| quantity | value |
|---|---|
| depth at 1745 K (fusion) | **2.13 mm** mean (2.02–2.19) |
| depth at 1585 K | 2.55 mm |
| difference between the isotherms, same column | **0.21 mm** (0.14–0.33) |
| G at the pool bottom (160 K / that difference) | **8.1e5 K/m** (4.8e5–1.2e6) |
| 160 K / G | **0.20 mm** |

The hypothesis needed G ≈ 2.8e5 K/m to give 0.57 mm. Our pool-bottom
gradient is about 3× steeper, so **in this model the single-material
simplification accounts for about 0.2 mm of Ou's 0.57 mm excess, roughly a
third, not all of it.**

**Caveats.**
- 0.21 mm is under half a 0.5 mm cell, so both depths are interpolated
  between the same or adjacent cell pairs.
- The late states are the gouged-trough geometry of sec. 9.2, not a steady
  pool.
- Our plate is 4 mm. Ou's simulated plate is 17 mm (Erratum 11), which
  would make the bottom gradient steeper still and the effect smaller.

**Penetration at 1745 K is 2.13 mm against the macrograph's 2.80 ± 0.20:
24% shallow,** in a run whose bead geometry is itself wrong.

## 10. Input corrections before any new run (user, 2026-12-08), and the smoke test

### 10.1 Inputs: current (7b run 1) → new (smoke case `ou7b-H13enh-rb2-smoke`)

| quantity | file : key | 7b run 1 | smoke | source |
|---|---|---|---|---|
| material | `constant/transportProperties` metal block | AISI 1040 | **H13 (H13enh)** | user |
| liquid k | `poly_kappa_liquid` | 34.0 (1040, molecular) | **304.0** | Ou 2018 Table 1, enhanced |
| viscosity | `nu` (= μ/ρ) | 6.4e-3/7290 = 8.78e-7 | **0.105/7800 = 1.346e-5** | Ou 2018 Table 1, enhanced |
| solid k | `poly_kappa_solid` | 25.3 | **18.39 + 7.52e-3 T** | Ou 2021 Table 1 |
| cp solid / liquid | `poly_cp_solid` / `_liquid` | 696.3 / 700.4 | **394.8 + 0.2142 T / 823.96** | Ou 2021 Table 1 |
| latent heat | `LatentHeat` | 2.70e5 [CHOSEN] | **2.74e5** | Ou 2021 Table 1 |
| density | `rho` | 7290 | **7800** | Ou 2021 Table 1 |
| TS / TL | `Tsolidus` / `Tliquidus` | 1745 / 1800 | **1585 / 1725** | Ou 2021 Table 1 |
| dγ/dT | `Marangoni_Constant` | −4.0e-4 | **−4.3e-4** | Ou 2021 Table 1 |
| Darcy | `darcy_A` (top level) | **5.12e9** (not 1e6) | **1.6e11** | Ou 2021 sec. 2.1 |
| H_d (solver-computed) | `arc_Hd_W` (check value) | 1536.0 W | **1648.2 W** | H13 enthalpy |
| surface arc power | `arc_power_W` | 1852.0 W | **1739.8 W** | 3388 − H_d |
| droplet R_d, v | `caseParameters`: `droplet_radius_m`, `droplet_v_impact_m_s` | 0.873 mm, 0.575 m/s | unchanged | K&B at 200 A, H13 |
| η | `arc_eta` | 0.77 | **unchanged** (user) | — |

**Corrections to the request's stated "current" values.**
- **Darcy was 5.12e9, not 1e6.** 7b run 1 already used Carman–Kozeny at
  d = 15 µm and the molecular viscosity. The "flows freely until about 89%
  solid at 1e6" mechanism did not apply to run 1: its drag was 5120× that.
  The new 1.6e11 is 31× run 1's value.
- **The droplet was already K&B at 200 A for H13: 0.873 mm and 0.575 m/s**
  (`droplet-model-derivation.md` sec. 5, row "Ou 200 A H13"). The 0.9 → 0.711
  m/s and 1.105 mm figures belong to the Al-5Mg 135 A (Zhao) case, where K&B
  gives 0.917 mm and 0.711 m/s. Nothing changed for steel.
- **The two papers' enhancement factors disagree.** Ou 2018 Table 1 (H13):
  k 31.0 → 304.0 (×9.8), μ 5.7e-3 → 105e-3 (×18.4). Ou 2021 sec. 2.1:
  "k ×8, viscosity ×10", which would give 248 and 57e-3. For AISI 1040,
  2018 gives ×7.4 and ×4.6. Both papers say enhanced values are used, but
  the factors are not the same. 2018's printed values are used here,
  because Fig. 7 is a 2018 figure. The Carman–Kozeny cross-check holds:
  1.6e11 at μ = 0.105 gives d = 10.9 µm, against 2.5 µm at the laminar μ.

**Arc efficiency, both ways (NOT changed; user).** I·U = 4400 W.

| η | I·U·η | surface flux, H13 (H_d 1648.2 W) | surface flux, AISI 1040 (H_d 1536.0 W) |
|---|---|---|---|
| 0.77 (running) | 3388 W | **1739.8 W** | 1852.0 W |
| 0.67 (Ou 2018, the validated experiments) | 2948 W | **1299.8 W** (−25%) | 1412.0 W |

**CORRECTION (2026-12-08, later the same day):** the arc-pressure item
below is WRONG about the code. The solver's μ0I²/(8πσ²) is Ou 2021 Eq. 8
with its two printed typos fixed (Erratum 12), so it matches Ou. Only the
COMMENT's stated force (μ0I²/(4π) = 4.0 mN) was wrong. The true integral is
μ0I²/4 = 12.57 mN, and the comments are now fixed. The "Ou 2018 implies
159 Pa" reading was an inference from Ou 2018's prose, and Ou 2021's equation
overrides it.

**Found during the audit, NOT changed (for the full input audit).**
- **Arc pressure is π× its stated force.** `updateArcPressure.H` uses
  P = μ0I²/(8πσ_p²)·exp(−r²/2σ_p²), Zhao Eq. 25 as printed. At 200 A and
  σ_p = 2 mm the peak is **500 Pa**. Its surface integral is
  2πσ_p²·P0 = μ0I²/4 = **12.6 mN**. The code comment claims μ0I²/(4π),
  which is 4.0 mN. A Gaussian carrying the total arc force μ0I²/(4π) peaks at
  μ0I²/(8π²σ_p²) = **159 Pa**. Ou 2018 sec. 2.5 describes the arc pressure as
  the "total arc force … assumed to have Gaussian distribution", i.e. the
  159 Pa form.
  - **Correction to sec. 9.2:** "about 160 + 190 Pa" there quoted 159 Pa,
    the force-normalised value. The solver applies 500 Pa.
  - This candidate cause of the trough is also present in the smoke case.
  - Ou also does not put arc pressure into the momentum equation. Its free
    surface comes from a static energy minimisation (Ou 2018 sec. 2.5).
- **A unit trap in the generator.** `--rb` is in metres. A first smoke
  build with `--rb 2.0` had r_b = 2 m, caught before launch by the case
  diff. The generator now refuses r_b outside 0.2–20 mm. The stray,
  never-run directory `cases/ou-steel/ou7b-H13enh-smoke` is left in place,
  pending the user's go-ahead to remove it.

### 10.2 Domain geometry

| | ours (MESH_V2) | Ou 2018 simulation (Table 2) | Ou 2018 experiment (Table 2, sec. 3) |
|---|---|---|---|
| domain x × y × z | 60 × 30 × 16 mm: x −20..40, y ±15, z −4..12 | 320 × 360 × 17 mm substrate | — |
| plate (metal) | **60 × 30 × 4 mm** | 17 mm thick | **250 × 150 × 4 mm** AISI 1040 |
| track | 30 mm: arc x −5 → +25 | — | 120 mm long builds |
| arc start → upstream plate end (`plateEnds`, x = −20) | **15 mm** | — | — |
| arc end → downstream plate end (x = 40) | 15 mm | — | — |

**The domain is 60 mm long; the 30 mm is the TRACK.**
- In run 1 the liquid reached x = −7.25 mm. That is 2.25 mm behind the arc
  START and 12.75 mm short of the plate end. The pool did not reach the
  boundary.
- **It did reach the START OF THE BEAD**, and drained into it. That is the
  geometric interaction that matters: the backflow piled up against the
  bead's cold start, not against the wall.

**The plate itself is small.**
- **Area:** 60 × 30 mm against the experiment's 250 × 150 mm, 1/21 of it.
- **Thickness:** matched at 4 mm.
- **Why that may not matter much:** the thermal diffusion length
  sqrt(α t) ≈ 4 mm over 3.6 s is much shorter than the 15 mm to the y walls
  or the x ends, so lateral truncation should be a second-order effect over
  this run time. That is an estimate, not a test.

### 10.3 Tooling (committed `c39e286`)

- **`pool_width.py`.** A top-plate-layer cell that is no longer metal held
  plate metal at t = 0, so it was melted and displaced. It now counts as
  FUSED (VOID), with the edge at the cell face. A `trough` column reports the
  widest void run.
  - Run 1, re-measured: unchanged up to 2.0 s (6.773 at 1.5 s).
  - In the trough window (2.6–3.0 s) w fuse is **6.00 mm**, against 4.5 from
    the old code, with troughs 5–6 mm wide. Still not a plateau.
- **`deposit_area.py`** (new): A(x) at stations, the emptied plate section,
  pool length and rear end, liquid-mean Ux, and the deposit centroid against
  a uniform bead. On run 1 the centroid lag is +0.94 mm at 0.6 s, +3.73 at
  2.0 s and +8.15 at 3.6 s, and deposit volume closes (402 against 394 mm³).
  `watch_wfuse.sh` interim and final now run it.

### 10.4 Smoke test (0.6 s) — RUNNING, launched 2026-12-08 ~16:20

Case `ou7b-H13enh-rb2-smoke`, mpirun PID 114701; no errors at the first
check. It runs at 0.243 s/step, about 4 h for 0.6 s (not 2). The detached
watcher writes `results/ou7b-H13enh-smoke.watch-final.txt`.

**Gate (user):** pool length 5–7 mm; no backward drift; A(x) roughly
uniform. **Run 1 at 0.6 s FAILS it:** pool 10.0 mm, liquid Ux −0.011 m/s,
centroid lag 0.94 mm.

**At 0.6 s the arc has moved only 5 mm.** "A(x) roughly uniform" can only be
judged over a 5 mm track that includes the start transient, so pool length
and drift are the discriminating checks.

**Instruction (user, 2026-12-08):** stop and report when it finishes,
regardless of the gate. The long H13 run is NOT launched; a full input audit
comes first.


## 11. Decisions before the smoke relaunch (user, 2026-12-08)

### 11.1 Changed or fixed

- **Surface tension: requested 1.2 → 1.8 N/m; KEPT AT 1.2, now sourced.**
  - The request's argument: a negative dγ/dT (−4.3e-4) is the low-sulphur
    signature, and low-S liquid steel is about 1.8–1.9 N/m, so 1.2 would be
    inconsistent. The request also said to prefer a sourced value from the
    references folder if one exists.
  - **Two exist, both cited by Ou 2018:**
    - **Yang & DebRoy 1999 ([29]) Table IV: 1.2 N/m for HSLA-100.** That is a
      low-alloy steel with dγ/dT = −0.43e-3, exactly Ou's H13 value. Y&D
      explicitly attribute the negative coefficient to "a very low
      concentration of surface active elements (e.g., low sulfur…)". The
      source itself pairs −0.43e-3 with 1.2 N/m.
    - **Kumar & Bhaduri 1995 ([30]) Table I: 1.2 N/m for mild steel.** It is
      also the γ in our K&B droplet derivation, so R_d = 0.873 mm is
      consistent with it.
  - Neither cites a measurement for 1.2 N/m.
  - Kept at 1.2 and re-tagged `[Y&D99 Table IV; K&B95 Table I]` in all three
    steel files (`make_transport_ou.py` CHOSEN.sigma; values unchanged, only
    the comment). **Sensitivity pair: 1.8 and 1.9 N/m** (the user's low-S
    physical argument).
  - Note: changing γ would also move the K&B droplet radius, which uses the
    same γ.
  - **Consequence: the relaunched smoke test has the SAME physical inputs as
    the stopped one.** The relaunch carries the tooling changes only.
- **Measurement isotherm is an explicit parameter.**
  - `pool_width.py`: `--iso`, else the `isotherm <K> K` field of the
    VALIDATION TARGET line, else the case solidus.
  - The second isotherm (`--iso2` / `also <K> K`) gets its own column, every
    time.
  - New Ou cases write `isotherm 1745 K, also 1585 K`.
  - `penetration.py` takes the same two levels.
  - The watcher's final report now includes penetration and max T.
- **Arc pressure comment fixed** in the solver (comment only; the binary
  built from 28a5eb3 is functionally identical, so no rebuild) and in the
  generator. Erratum 12 logged.

### 11.2 NOT changed — decisions recorded

| item | value kept | reason (user) |
|---|---|---|
| arc efficiency | **0.77** | Ou 2018 cites Häelsig for 0.67, but Häelsig measures 0.70–0.86 for steel GMAW, so 0.67 is below every measured value. **0.67 is the sensitivity case** (surface 1299.8 W, sec. 10.1). |
| vaporisation | **off** (Tvap 1e6) | pending a max-temperature measurement. Turn it on if max T approaches 3134 K (iron boils). Max T is now in every watcher report. |
| mesh | **0.5 mm** | — |
| enhancement factors | **Ou 2018's ×9.8 (k) and ×18.4 (μ)** | not Ou 2021's ×8 / ×10 |
| σ_b (arc pressure radius) | **= r_b** | one column radius |

### 11.3 Smoke test: baseline and the user's predictions

Run 1 (AISI 1040, molecular μ and k, darcy 5.12e9) at t = 0.6 s, measured
with the current tools:

| quantity | run 1 at 0.6 s | predicted (user) |
|---|---|---|
| pool length (T ≥ case liquidus) | 10.0 mm | 4–6 mm (liquid k ×8.9 cuts the Péclet elongation) |
| liquid-mean Ux | −0.0109 m/s | ≈ −0.0007 m/s (μ ×16.4, Marangoni u ∝ 1/μ) |
| deposit centroid lag | +0.94 mm | — |
| w @ 1745 K / w @ 1585 K | 5.941 / 7.114 mm | — |
| penetration @ 1745 / 1585 K | 0.752 / 0.962 mm | — |
| max T anywhere (in metal) | 2502 K (2426 K) | vaporisation matters near 3134 K |

**Note on the Ux prediction (scaling, not a result).** u ∝ 1/μ is the
viscous-dominated (Stokes) Marangoni scale. For a thin Marangoni boundary
layer the surface velocity scales as (dγ/dT·ΔT/L)^(2/3)/(ρμ)^(1/3). Under that
scale, μ ×16.4 cuts u by only about 2.5×. The two scalings bracket the
expected change.

## 12. Smoke2 slowdown DIAGNOSED (2026-12-08): a clamped 2-cycle in an interface cell, created by the alpha1 > 0.05 solidus switch

Smoke2 (`ou7b-H13enh-rb2-smoke2`, stopped at t = 0.0982 s) hit
`maxTempCorrector 150` on 4497 of 9823 steps, in episodes starting at
t = 0.0324 s (steps 3242-3410, 3719-5684, 7306-7730, 7890-...). The run before
it (AISI 1040, run 1) never did. Diagnostic case `ou7b-H13enh-epsdiag`
(smoke2's inputs unchanged; solver 19b90eb with the off-by-default
`epsilonDiag*` instrumentation; 100 steps from t = 0.040 s, every 10th printed)
reproduced smoke2's episode boundaries step for step. Records:
`results/ou7b-H13enh-epsdiag.EPSDIAG.txt`.

**The cell.** The max residual sits in ONE cell at all 10 sampled steps: proc 1
cell 7936, (x, y, z) = (-3.75, -0.25, +0.25) mm, i.e. the first cell above the
plate top, next to the symmetry plane, 0.92 mm AHEAD of the arc centre
(x_arc = -4.67 mm at 0.040 s; r/r_b = 0.48). alpha1 = 0.063-0.065 (93.5 %
argon), |grad alpha| 1010 /m: a **metal-gas interface cell in the CSF band**,
in the mushy range (T 1714-1720 K, eps 0.83-1). 8 cells exceed the 1e-4
tolerance at each sampled step; this one always holds the max.

**The cycle (exact period 2, the clamp is one end):**

| pass | eps in | Tcorr | T after solve | T - Tcorr | eps unclamped | eps out | TRHS (W/m3) |
|---|---|---|---|---|---|---|---|
| odd  | 0.8427 | 1702.98 | 1719.72 | +16.74 | 1.0947 | **1 (clamped)** | -5.73e10 (latent release) |
| even | 1      | 1725.00 | 1714.56 | -10.44 | 0.8427 | 0.8427 | +8.72e10 (latent sink) |

(step 4000; every other sampled step is the same to 3 figures, residual
creeping 0.157 -> 0.171 as alpha1 falls.)

**Mixed properties at the cell:** cp 540 (volume-weighted, 0.065 x 824 +
0.935 x 520), L 17 933 J/kg (alpha_filtered x 274 000), **TSolidus 1585 /
TLiquidus 1725 — the PURE-METAL range**, because `updateProps.H:24-30` sets
the metal solidus/liquidus outright for any alpha1 > 0.05 while L stays
alpha-weighted. So cp/L = 0.0301 /K, 14x the bulk-metal 0.00301, and
cp*dTm/L = 4.22 > 3. Voller gain 1 - 0.5(1 + 4.22) = **-1.61**; measured from
the passes (dT/deps = -32.8 K included) -1.60. The oscillation grows until the
eps <= 1 clamp truncates it into a fixed 2-cycle.

**Terms at the cell (W/m3, odd / even pass):** storage +2.84e10 / -1.15e11;
conduction (lap) -3.69e10 / -3.54e10 (heat leaving into the plate); **arc
+8.06e9 both passes**; convection 7e7; radiation +1.65e7 / -2.2e7; h_conv
-9.9e5; Qv ~1.6 (Tvap off); laser 0; Joule 0; **latent -TRHS +5.73e10 /
-8.72e10**. The balance closes (odd pass: 0.806e10 - 3.69e10 + 5.73e10 =
2.84e10).

**Answers.** Not the arc: its flux is constant across passes and is ~1/10 of
the latent swing. Not a droplet: droplets have no source term (they overwrite
fields at spawn); the nearest event was droplet 1, 14.5 ms earlier and 1 mm
away. Not heat dumped faster than the step can absorb: the cell is only
+16.7 / -10.4 K from its Tcorr, not ~118 K (that inversion assumed bulk-metal
cp/L; the cell's cp/L is 10x larger). **The driver is the corrector's own
latent feedback** (TRHS swinging by 1.45e11 W/m3 per flip), made unstable
because the cell carries a 140 K mushy range with 6.5 % of the latent heat.

**Why H13 and not AISI 1040.** Instability needs cp*dTm/L > 3, i.e.
alpha1 < 0.093 for H13 (dTm 140 K) but < 0.036 for 1040 (dTm 55 K). Only
alpha1 > 0.05 gets the metal range, so H13 has an unstable window
**0.05 < alpha1 < 0.093** and 1040 has none (at alpha1 0.05: H13 gain -2.24,
1040 -0.58). Below 0.05 the mixed range (~9 + 131 alpha1 K) keeps it stable
until alpha_filtered = 0, where cells clamp at once. The earlier argument that
the wider range converges FASTER is right for bulk metal (gain 0.30 vs 0.43)
and wrong for interface cells only because of the 0.05 switch.

**Status:** diagnosed, NOT fixed. No physical input, maxTempCorrector or
epsilonRelaxation changed. In this window the latent heat of ~8 interface cells
is unconverged each step (it ends at whichever end of the cycle pass 151 lands
on).

## 13. Latent-heat fix (solver 7928529, user 2026-12-09) and its verification

**Change.** `TEqn.H` uses the metal's `LatentHeat1` in BOTH the TRHS source and
the epsilon1 update (`Leff`). TRHS multiplies by the MIXTURE rho
(createFields.H:70), so the alpha-weighted `LatentHeat` (updateProps.H:99)
applied alpha twice: ~alpha^2 rho1 L1 instead of alpha rho1 L1. Uses of the
mixed field before the change: createFields.H:972 (declared, NO_WRITE),
updateProps.H:99 (assigned), TEqn.H TRHS and epsilon1 update, and the sec. 12
diagnostic print. Nothing else (the droplet block and H_d already use
LatentHeat1; `compressibleLaserbeamFoam` is a separate solver). Plus a GUARD:
rel = min(epsilonRelaxation, 0.9/(1 + cp dTm/L)) per cell, logged as
`EPSGUARD`. Switches `latentHeatMixed` (old form) and `epsilonRelGuard`
(default on) in MELTING, for verification only.

**Verification 1: corrector, on the t = 0.040 s state** (`cases/ou-steel/epsverify/`,
restarts of `ou7b-H13enh-epsdiag`, all from the same state):

| run | form | tolerance / cap | passes per step | guard |
|---|---|---|---|---|
| old100 | mixed, guard off | 1e-4 / 150 | 151 x 100 (all capped) | off |
| new100 | metal | 1e-4 / 150 | 4 (x89), 5-7 (x10), 10 (x1); 0.35 s/step | never binds, beta max 0.4165 |
| ref100 | metal | 1e-6 / 500 | 8 (x94), 11-25 (x6) | never binds |
| new1 / ref1 / old1 | 1 step | 1e-4 / 1e-9 (cap 3000; floors at ~1e-7..1e-6, T-solver round-off) / old | 6 / 3001 / 151 | - |

At the diagnosed cell the max residual falls x0.367 per pass (predicted gain
+0.36). The guard's beta max is the bulk-metal value (H13 cp_l x 140/274000 =
0.42), so no other large-beta region exists in this window.

**Same answer as the long-pass reference.** One step: new1 vs ref1 max |d eps|
2.4e-5 (interface), 4.2e-8 (bulk), max |dT| 0.033 K. 100 steps: new100 vs
ref100 max |d eps| 9.4e-5 bulk, 3.0e-3 in 4 interface cells (trajectories
separate over 100 steps), max |dT| 0.46 K.

**Old vs new.** One step: identical in bulk (|d eps| 8e-8, |dT| 1e-3 K); 4
interface cells in 0.05 < alpha1 < 0.093 differ by up to 0.085 in eps and 6.6 K
(the cycling cell: old 0.9049 = an end of its cycle, new 0.9902). After 100 steps
68 cells differ by > 10 K, ALL with alpha1 <= 0.063, at the bead toe
(y +-1.75..2.25 mm, z 0.25-1.25 mm, x -7.75..-1.75).

**NEW FINDING: the alpha1 = 0.05 switch flips eps at constant T, and the fix
makes each flip 20x larger.** The four worst cells sit at alpha1 =
0.05000 +- 1e-5 in every run (deposit toe, 95 % argon, ~1070 K, SOLID).
Crossing 0.05 moves TSolidus between 1585 K (metal) and ~80 K (mixed dummy),
so eps jumps 0 <-> 1 with no melting. The latent exchanged per flip is
L/cp_mix: old form 0.05 x 274000/535 = ~26 K; new form 274000/535 = ~512 K.
Measured at 0.041 s: cells at 1064-1113 K at 0.040 s end at 1480 / 1488 K
(flipped 1 -> 0, release) or 656 / 677 K (flipped 0 -> 1, absorption) in the
fixed solver, vs 1039-1088 K in the old one; alpha differs between runs by
only ~1e-5. Energetically small (~0.01 J per flip, rho_mix cp dT V) and it
balances in the solver's own bookkeeping, but it is NOT "where the alpha^2 term
was wrong": the old form under-weighted the same unphysical flip. The cause is
the hard 0.05 switch (updateProps.H:24-30), pre-existing in every case.
OPEN: not changed (user: nothing else changes).

**Verification 2: energy audit of run 1** (`tools/energy_audit.py` adapted:
two-branch cp blend = cpMetal(), `initial/`, the `plateEnds` wall,
`LATENT=mixed|metal`; first audit of any Ou steel case). At 3.60 s:
residual **-3.39 %** (LATENT=mixed, what run 1's solver released) vs
**-3.11 %** (LATENT=metal): +34 J of 12 164 J input. The direction predicted,
small. This only re-books states the old solver produced; the direct test is
the audit of smoke3, which runs with the fix. Note run 1 starts at -3.4 %, not
case A's -8.35 % (Al). `results/ou7b-rb2.energy_audit.LATENT-{mixed,metal}.txt`.

**Smoke3** (`ou7b-H13enh-rb2-smoke3`, smoke2's inputs identical, solver 7928529)
launched 2026-12-09 00:42. Run 1's baseline is not like-for-like: different
solver (latent form) and different material (AISI 1040, k 31, mu 5.7e-3,
Darcy 5.12e9 vs H13 enhanced, Darcy 1.6e11).

## 14. Smoke3 (solver 7928529) DIED at t = 0.5353 s; the alpha = 0.05 switch cannot simply be deleted (2026-12-10)

**Outcome.** SIGFPE in `Foam::pow` inside TEqn's corrector at t = 0.5353 s
(writes 0-0.5 s survive, reconstructed). A restart from 0.5 s died the same
way at 0.52284 s (not bit-identical, so a different step): the failure is
reproducible. A pow with exponent 0.5 on a negative base, i.e. Qv's
pow(2 pi Mm R T, 0.5) with T < 0 in some cell. The restart's diagnostic window
(from 0.5352 s) opened too late to name the cell. In the restart no eps flip
preceded the crash (first-pass max residual 0.011). Likely cause, NOT
confirmed: 7928529 put the FULL L1 into near-gas cells (the old alpha_filtered
weight was zero below alpha 0.01); latent absorbed when metal enters a cell is
then set against a heat capacity that can be ~2000x smaller than steel's.

**Against the absolute targets, at 0.5 s (last write; report
`results/ou7b-H13enh-smoke3.watch-final.txt`):** pool 8.0 mm (cell-inclusive,
target 5-7); liquid Ux -0.0065 m/s and centroid lag 0.03 -> 0.70 mm growing
(net backward transport); A(x) 9.46 / 6.94 mm2 at x -4.25 / -2.25 (bead only
4.2 mm long, still filling, uniformity not assessable); w fuse @1745 K 3.32 mm,
@1585 K 6.72 mm, STILL CLIMBING (PROVISIONAL: the toe cells on the switch sit
where width is measured); penetration 0.66 mm @1745 K, 1.50 @1585 (target
2.80); max T 2016 K (far from 3134: vaporisation not needed yet). Energy
audit (LATENT=metal): -3.86 % at 0.5 s (run 1, old solver/1040: -4.68 % at
0.5 s). eps flips (first-pass change > 0.5) are routine in BOTH solvers:
run 1 39 572 of 50 360 steps to 0.5 s, smoke3 27 902 of 53 530; what changed
is the energy per flip. Run 1 is not like-for-like (latent form AND material).

**Why the switch cannot just be deleted (user's step 1, not applied).** Gas
cells get eps = 1 ONLY through the switch (dummy gas range 1-10 K). eps feeds
three momentum terms that are NOT alpha-gated:
- Darcy, `UEqn.H:12-14`: DC = A (1-eps)^2/(eps^3 + b), `fvm::Sp(DC, U)` in
  EVERY cell. With the metal's 1585/1725 K everywhere, all argon below 1585 K
  (nearly the whole gas region) gets eps -> 0 and DC = A/b = 1.6e11/b: the gas
  is immobilised. The guard does not prevent it: where it binds the increment
  becomes 0.9 (T - Tcorr)/dTm, so eps relaxes to the T-implied value rather
  than freezing.
- Buoyancy, `updateProps.H:16`: rhok = 1 - max(eps beta (T - TSolidus), 0).
  Today cold argon has rhok ~ 0.004 (eps 1, TSolidus ~1 K, beta2 3.33e-3); after
  deletion it becomes 1. Small next to the metal's density jump.
- Marangoni, `UEqn.H:26`: eps |grad alpha|. Dilute interface cells (alpha < 0.05)
  currently get eps = 1 (full Marangoni) even when cold; after deletion, 0 when
  cold. Physically better.
The alpha-gated latent form is straightforward: isoAdvection::getRhoPhi is
exactly (rho1 - rho2) dVf/dt + rho2 phi, so the metal volume flux is
(rhoPhi - rho2 phi)/(rho1 - rho2) for isoAdvector, MULES (Euler) and
subcycling alike. Effective L in the eps update for exact consistency with
rhoCp = rho_mix cp: L_eff = alpha rho1 L1 / rho_mix. Then beta = cp dTm/L_eff
exceeds 0.8 (guard binds) below alpha ~ 0.4 for H13, not only at small alpha.
AWAITING the user's decision on the Darcy gate before any of this is built.

**Watcher fixes (tools/watch_wfuse.sh):** waits for the solver log; detects
death by signal as well as FOAM FATAL (smoke3's SIGFPE was missed, so the
report said "Allrun finished"); on a death, waits up to 30 min for Allrun's
reconstruction and prints a RUN DIED banner; and `tee /dev/stderr` reopened
the output file O_TRUNC, which ERASED every line before pool_width's output
(header, finish line, any death banner) in every final report to date.
Now truncate-once, append thereafter.

## 15. Phase-change package (solvers 9d7685f + 99589cc, user 2026-12-10) and its verification

**Built as one piece** (user: splitting it is what crashed smoke3):
(a) the alpha1 > 0.05 solidus switch deleted, metal 1585/1725 K in every cell
including the initial fields; (b) Darcy on eps_m = 1 - alpha1(1 - eps), the
powder-path mask too; (c) latent source L1 rho1 [ddt(alpha1, eps) +
div(alphaPhi, eps)], alphaPhi = (rhoPhi - rho2 phi)/(rho1 - rho2) (exact:
isoAdvection::getRhoPhi = (rho1 - rho2) dVf/dt + rho2 phi); (d) eps update on
L_eff = alpha1 rho1 L1/rho_mix (exact consistency with rhoCp = rho cp), guard
written as k = 0.9 cp/(L_eff + cp dTm) where it binds (finite at L_eff = 0);
(e) rhok = 1 - max(alpha1 eps beta1 (T - TSolidus), 0) (today's hot argon at
2000 K had rhok = 1 - 3.33e-3 x 1999 = -5.66; Ou 2021: gas stationary);
(f) energy_audit LATENT=alpha (alpha rho1 L1 eps). Every other eps consumer
stays on plain eps (sec. 14 list). latentHeatMixed switch removed.
**99589cc** adds the eps coefficient on BOUNDARY faces: 9d7685f had k = 0
there, freezing boundary eps (see below).

**Guard threshold: sec. 14 was WRONG by three orders.** It used L_eff = alpha L1
and dropped rho_mix. With L_eff = alpha rho1 L1/rho_mix (H13, T 1655 K):

| alpha1 | alpha rho1/rho_mix | L_eff (J/kg) | cp_mix | beta | rel |
|---|---|---|---|---|---|
| 1 | 1.000 | 274 000 | 787 | 0.40 | 0.5 |
| 0.4 | 0.9997 | 273 915 | 627 | 0.32 | 0.5 |
| 0.05 | 0.996 | 272 921 | 534 | 0.27 | 0.5 |
| 1e-3 | 0.828 | 226 851 | 521 | 0.32 | 0.5 |
| 1.2e-4 | 0.366 | 100 236 | 520 | 0.73 | 0.5 |
| 1e-4 | 0.325 | 88 952 | 520 | 0.82 | 0.495 |
| 1e-5 | 0.046 | 12 566 | 520 | 5.8 | 0.13 |

The guard binds only below alpha1 ~ 1.04e-4 (trace metal, alpha rho1 ~ rho2):
a safety net, not a throttle. Measured: ~134 240 bound cells/step (pure gas),
largest bound alpha1 1.04e-4, ZERO bound cell-steps with alpha1 > 1e-3,
unbound beta max 0.62-0.80.

**The same table corrects the crash explanation.** alpha-gating barely scales
the latent heat (alpha rho1/rho_mix = 0.83 at alpha 1e-3, 0.98 at 0.01): a
dilute cell's heat capacity is also mostly its metal, so dT/deps ~ -L1/cp_mix
(~ -500 K) down to alpha ~ 1e-3. What removes the crash is that eps is now
CONSISTENT with T in every cell (switch deleted: cold dilute and gas cells hold
eps = 0, not the dummy-range 1), so metal moving between cells no longer
"melts" at constant T. alpha-gating matters only for trace metal.

**Verification (restarts, with eps re-initialised from T).** States written by
the OLD solver carry eps = 1 in alpha1 <= 0.05 cells; in each restart copy
those were set to clamp((T - 1585)/140, 0, 1) (`reinit_eps.py`; 42 / 68
metal-bearing cells with alpha > 1e-4, the rest pure gas). alpha1 > 0.05 cells
were already on the metal range, so their converged eps already equals that.
`cases/ou-steel/epsverify3/` (solver 99589cc; epsverify2 = 9d7685f, identical
for these two):
- 100 steps from 0.040 s: **5 passes** (x99, 7 x1) vs the old 151; long-pass
  reference (tol 1e-6) 9 (x99), 12 (x1). Same answer: bulk max |d eps| 3.0e-5,
  max |dT| 0.004 K; overall max |dT| 0.16 K (2 interface cells |d eps| ~1e-3).
- **Bead-toe cells stop flipping.** 48077 / 48071 / 47174 / 47069 cross
  alpha1 = 0.05 and cool smoothly (1064 -> 1045, 1077 -> 1057, 1113 -> 1085,
  1091 -> 1062 K over 1 ms), eps = 0 throughout; 7928529 had sent them to
  1480 / 1488 / 677 / 656 K.
- **Crash state passes.** Restart from smoke3's 0.5 s state (which crashed twice,
  at 0.5353 and 0.52284 s) runs to 0.54 s, no death, 3-6 passes/step; T min 300 K,
  no cell below 290 K, max T 2682 K (an airborne droplet, 2673 K).
- **Boundary-eps bug found here and fixed (99589cc).** Under 9d7685f the same
  restart ran to 0.54 s but one trace-metal cell (alpha 1.5e-4) beside the open
  x-min patch cooled 275 -> 66 K over 20 ms: eps on the open inlet/outlet faces
  was frozen at the old solver's 1, and div(alphaPhi, eps) carried it out with
  the metal (melting sink against argon's heat capacity). With boundary faces
  updated: no sub-ambient cell. Smoke4 (9d7685f) was stopped 3 min in for this.
- **Energy audit of run 1, LATENT=alpha: -3.18 %** at 3.6 s (mixed -3.39 %,
  metal -3.11 %). The -3.11 % was flattered: the audit takes eps = 0 at t = 0
  (not written yet) while run 1's gas holds eps = 1 afterwards, so the metal
  form books rho2 L1 V_gas = 1.6228 x 270 000 x 2.16e-5 = 9.46 J of spurious
  latent in the argon (metal - alpha = 9.25 J at 3.6 s). Like-for-like:
  -3.39 -> -3.18 %. Run 1 is old-solver data; the direct test is smoke5's audit.
- Sub-ambient cells ARE present in smoke3's own state (7928529): spatter frozen
  at the domain ceiling at 247-273 K at 0.5 s, 182 K at 0.3 s. Run 1 (28a5eb3)
  never went below 300 K.

**Watcher:** the death regex added in sec. 14 matched the startup banner
"trapFpe: Floating point exception trapping enabled" in every log; now only
`Signal: Floating point exception`, `exited on signal`, FOAM FATAL.

**Smoke5** (`ou7b-H13enh-rb2-smoke5`, inputs identical to smoke2-4, solver
99589cc) launched 2026-12-10 02:52, 0.25 s/step, ETA ~07:05.

**Noted for the next round, NOT acted on (user):** drainage improved only 1.7x
(Ux -0.011 -> -0.0065 m/s) where the 16.4x viscosity change predicted ~10x, so
the backward flow is not viscosity-limited. Leading suspect: arc pressure (Ou
2021: "the most important factor that controls the deposit geometry");
sigma_b = r_b is OUR assumption, Ou never publishes sigma_b.

## 16. Smoke5 (solver 99589cc, inputs = smoke2-4) to 0.6 s: result vs the ABSOLUTE targets

Ran 02:52 -> 07:58 2026-12-10 (5.06 h, ~0.30 s/step), **no death**, no cell
below 300 K at any write. Report `results/ou7b-H13enh-smoke5.watch-final.txt`,
audit `results/ou7b-H13enh-smoke5.energy_audit.LATENT-alpha.txt`.

| quantity | target | smoke5 0.5 s | smoke5 0.6 s | smoke3 0.5 s (7928529) |
|---|---|---|---|---|
| pool length (T >= 1725 K) | 5-7 mm | 8.0 | **8.5, growing** | 8.0 |
| liquid mean Ux (U_S +0.0083) | ~0 | -0.0094 | -0.0083 | -0.0065 |
| centroid lag vs uniform bead | not growing | 0.14 | 0.29 | 0.70, growing |
| A(x) at -4.25 / -2.25 mm | A_d 13.06-13.30 (macro 13.43) | 9.17 / 8.09 | **10.28 / 10.38** | 9.46 / 6.94 |
| w fuse @1745 K | 7.10 (6.98-7.22) | 3.73 | **3.77 (-47 %), STILL CLIMBING** | 3.32 |
| w @1585 K | (reported) | 6.98 | 7.44 | 6.72 |
| penetration @1745 / @1585 | 2.80 +- 0.20 | 0.74 / 1.44 | **0.77 / 1.59** | 0.66 / 1.50 |
| max T | < 3134 K | 1993 | 2070 | 2016 |
| energy residual | 0 | -2.75 % | **-2.80 %** | -3.86 % (LATENT=metal) |

Reading:
- **The start hump is gone at this stage.** A(x) is now flat between the two
  stations (10.28 / 10.38) where smoke3 had a 36 % step (9.46 / 6.94), and the
  centroid lag stays at 0.0-0.3 mm instead of growing to 0.70. Both stations
  are still inside the pool (rear end 5.7 mm behind the arc), so A is not
  final; it is 77 % of A_d and filling.
- **Ux is still net backward** at about -U_S, and the per-write mean flips
  sign (+0.013, -0.011, +0.004, -0.003, -0.009, -0.008): noisy, not a trend.
  The pool is 8.5 mm and still lengthening, above the 5-7 mm target.
  Arc pressure remains the suspect for the next round (sec. 15, user note).
- **Width and penetration are far short and still climbing**: w fuse 53 % of
  target, penetration 28 % of target at the 1745 K isotherm. w fuse rose only
  0.035 mm over the last 0.1 s, but the plateau check says CLIMBING over 0.5 s.
  Not a fit point; r_b not iterated.
- **Energy: -2.80 % at 0.6 s**, the best closure to date (smoke3 -3.86 %
  at 0.5 s, run 1 -3.18 % at 3.6 s; neither like-for-like). The in/out column
  (open patches) fell from 20 W at 0.1 s in smoke3 to 0.00-0.15 W.
- **Corrector:** 59 991 steps; 98 % in 3-7 passes, 1-18 otherwise, but **4
  steps hit the 150 cap** (0.05826, 0.05828, 0.08234, 0.14224 s). Residual is
  the per-pass |d eps| after clamping: at 0.05826 it sits at 0.214 for 147
  passes (a 2-cycle in one cell, by its constancy), at 0.08234 it grows 1 %
  per pass (0.114 -> 0.120), at 0.14224 it cycles with period 3 (0.016, 0.0016,
  0.018). Mean residual ~1e-6 to 1e-7: one cell each time. The run stepped
  past each with no sub-ambient or NaN cell. NOT diagnosed: no write near
  those times; the epsdiag instrumentation would locate the cell in a restart
  from 0 (~30 min to 0.0583 s).

## 17. Two more macrograph observables, and the shape ratios (user, 2026-12-10)

**Corrected macrograph measurements (user).** Re-measured with continuity-
tracked gradient edge detection (416 boundary points, closing at d = 2.8 mm).
The earlier 9.53 mm2 sub-plate fused area was a luminance-threshold trace that
pulled the boundary inward near the toe: 5.8 % low.

| quantity | value |
|---|---|
| crown height above the plate | **2.76 ± 0.05 mm** (apex at the centreline, profile monotone outward) |
| fused area below the plate | **10.08 ± 0.35 mm²** (was 9.53) |
| dilution = A_below / (A_above + A_below) | **42.9 %** (10.08 / 23.51; was 41.5 %) |
| depth / width | **0.394** (2.80 / 7.10) |
| Ou's computed sub-plate fused area vs macrograph | **+25 %** (was +32 %) |

Both Ou pairs imply the same computed area, about 12.6 mm2 (9.53 x 1.32 =
12.58; 10.08 x 1.25 = 12.60): the correction is in the macrograph, not in the
reading of Ou's curve. The crown is the observable most directly tied to the
droplet model, the current leading suspect for the aspect-ratio problem.

**Tool: `tools/section_shape.py`**, now in `watch_wfuse.sh final`. Per x-plane:
crown (max over y of the plate-connected equivalent metal thickness above
z = 0; airborne metal excluded), area above (integral of that profile; equals
deposit_area's sum(alpha V)/dx to 0.01 mm2 when nothing is airborne), fused
area below z = 0 at each isotherm (column depth, interpolated as in
penetration.py, integrated over y; a plain cell count agrees to within its
0.25 mm2 quantum: 2.50 vs 2.25, 8.50 vs 8.34). Headline values are maxima
over planes (the width convention); **d/w and dilution are taken in ONE plane,
never mixed across planes**. T is INSTANTANEOUS, like w fuse and penetration:
the solver writes no peak-temperature field; the `env` column (max over saved
writes) is a lower bound on the peak.

### Smoke5 at 0.6 s, all five observables and both ratios
(`results/ou7b-H13enh-smoke5.section_shape.txt`)

| observable | macrograph | smoke5 0.6 s | plane x (mm) | vs target |
|---|---|---|---|---|
| fused width @1745 | 7.10 | 3.77 | -0.25 | -47 % |
| (width @1585) | | 7.44 | -1.75 | |
| penetration @1745 | 2.80 ± 0.20 | 0.77 | -0.25 | -73 % |
| (penetration @1585) | | 1.59 | -1.75 | |
| crown height | 2.76 ± 0.05 | 2.08 | -3.75 | -25 % |
| deposit area above | 13.43 | 11.34 | -3.25 | -16 % |
| fused area below @1745 | 10.08 ± 0.35 | 2.25 | -0.25 | -78 % |
| (fused area below @1585) | | 8.34 | -1.75 | |
| **d/w @1745, one plane** | **0.394** | **0.18-0.23** (0.204 at -0.25) | each fused plane | **-48 %** |
| d/w @1585, one plane | | 0.196-0.213 | each plane | |
| **dilution @1745, one plane** | **42.9 %** | **<= 32 %** (see below) | -0.25 | |
| dilution @1585, one plane | | 40-47 % (47.4 at -1.75) | | |

**d/w is the clean result: about 0.20, half the macrograph's 0.394, and it
has NOT moved while the pool grew.** From the watcher's maxima: 0.209, 0.184,
0.188, 0.197, 0.204 at 0.2-0.6 s @1745, and 0.197-0.213 @1585, while the
width roughly doubled (1.9 -> 3.8 mm @1745). Per plane at 0.6 s it is
0.18-0.23 across every fused plane, at both isotherms. A ratio that holds
constant through a doubling of size is not a transient: **the pool is about
half as deep as it should be for its width.** (Ou's own computed contour:
~~3.37 / 7.73 = 0.436~~ **3.12 / 7.66 = 0.407**; corrected 2026-12-13 01:13 (+06) from Erratum 7, Project
erratum P3.)

**Dilution is low, and the deficit is the fused area, not the deposit.** At
1745 K no plane at 0.6 s has more than 2.25 mm2 fused (22 % of target), while
the deposit is at 84 %. The single plane with the most fusion (x = -0.25,
under the arc) gives 32.0 %, but its deposit (4.79 mm2) is still arriving, so
32 % is an UPPER bound on that plane's eventual dilution; with the bead's full
11.34 mm2 it would be 16.6 %. The early planes (x <= -2.75) have resolidified
below 1745 K at the plate, and their envelope peak was only 0.3-1.3 mm2: the
start transient fused them shallowly. At 1585 K (H13's solidus: a HAZ contour
in a 1040 plate, Ou's computed isotherm) dilution is 40-47 %, near the
target, which is the same 160 K isotherm gap that separates the widths
(sec. 8.2).

**Crown and deposit area are NOT final.** The liquid pool spans x -5.75 to
+2.25 mm at 0.6 s: every plane of the bead is still liquid, so the crown is a
pool-surface shape, not a frozen bead. For the record, crown / sqrt(A above)
in its plane is 0.62 (x -3.75: 2.083 / sqrt 11.12) against the macrograph's
0.75 (2.76 / sqrt 13.43): a flatter section than measured, -17 %. This ratio
is ours, not a user target.

## 18. The stuck corrector steps diagnosed (epsdiag2, 2026-12-10): bounded, benign

`cases/ou-steel/ou7b-H13enh-epsdiag2`: smoke5 inputs from 0 to 0.0825 s, solver
4a019a1 (99589cc physics; epsdiag now prints EVERY pass of a step > 20 passes),
epsdiag every step from 0.0582 s. The trajectory is not bit-identical to smoke5
(the stuck steps fell at 0.05825, 0.0583, 0.08239 s instead of 0.05826, 0.05828,
0.08234), but the same events recur and all three were caught, every pass.

**The cell is PURE ARGON that metal has just left.** In all three:

| step | cell (proc 1) | x, y, z (mm) | alpha1 now / old | T / T_old (K) | eps_old | k (guard) | pass 146-151 |
|---|---|---|---|---|---|---|---|
| 0.05825 | 9867 | -6.25, +1.75, 1.25 | 1.2e-19 / 2.16e-3 | 1690 <-> 1742 / 1708 | 0.881 | 0.00643 | 2-cycle, d eps +-0.2204, eps 1.000 <-> 0.780 |
| 0.0583 | 9740 | -6.25, -1.75, 1.25 | 4.7e-19 / 2.19e-3 | 1689 <-> 1743 / 1708 | 0.880 | 0.00643 | 2-cycle, d eps +-0.2314, eps 1.000 <-> 0.769 |
| 0.08239 | 9873 | -3.25, +1.75, 1.25 | 2.2e-19 / 5.7e-4 | 1712.8 <-> 1714.0 / 1701 | 0.832 | 0.00643 | 2-cycle, d eps +-0.0073, not converging |

The mirror pair at y = +-1.75 mm, the same x and z, is the y-symmetric
partner of the same event. The cells sit 1.25 mm above the plate, at the top of
the bead behind the arc (x -6.25 is the bead start; -3.25 is 3 mm behind the
arc at 0.082 s). Passes 1-3 (1-4) are a different cell directly above
(z 1.75, alpha 2e-3, eps 0 -> 0.82), which converges normally; the stuck cell
then holds the max residual for the remaining 147-148 passes.

**Sources reaching it:** none external. arc 0 (8.5e-10 at 0.08239), Joule 0,
laser 0, Qv ~1e-5, radiation/convection 1e2-1e3 W/m3 (gradAlphaDamper 4e-4 to
1.3e-2). The cycle is entirely storage (3.3e10 W/m3) against TRHS (-3.3e10 W/m3)
-- i.e. the latent term itself -- with conduction and convection at 1e8.

**Mechanism: the eps coefficient misses the flux part of the latent source.**
The update uses L_eff = alpha1 rho1 L1/rho_mix with the END-of-step alpha1
(~1e-19), so L_eff ~ 1e-10 and the guard sets k = 0.9 cp/(cp dTm) = 0.9/140 =
0.00643 /K. But T in this cell still responds to its own eps through
L1 rho1 div(alphaPhi, eps): the metal that LEFT the cell during the step
(alpha_old 2e-3) carries the cell's eps out through its faces. The update
therefore sees no latent heat while T sees some: observed dT/d eps = -52/0.22
= -236 K, so the per-pass gain is k x 236 = 1.5 > 1 at 0.05825 (oscillation
grows until eps hits the clamp at 1, then locks: the constant 0.2143 residual of
smoke5's 0.05826), and ~1.0 at 0.08239 (neutral, neither converging nor
growing: smoke5's 0.08234, growing 1 %/pass, was the same cycle on its way to
the clamp). A consistent coefficient would include the outflow metal flux,
L_eff = L1 rho1 (alpha1 + dt sum_out alphaPhi/V)/rho_mix. **Not implemented**
(candidate fix only).

**Bounded, by construction, and benign:**
- eps is clamped to [0, 1] every pass, so |d eps| <= 1 and the T swing is at most
  |dT/d eps| per unit eps; the observed amplitude is +-26 K about ~1716 K in an
  argon cell. A growing cycle saturates at the clamp: it cannot grow without
  bound. The ONLY growth seen (smoke5 0.08234) is the approach to that clamp.
- It does not carry over: the next steps take 8, 6-7, 7 passes (0.05826,
  0.05831, 0.0824) and the run is normal. The cell's metal is gone, so its eps
  then has no weight anywhere.
- Energy: one argon cell (rho cp 845 J/m3 K, 1.25e-10 m3) off by <= 26 K is
  ~3e-6 J.
- Frequency: 3 in 0.0825 s here, 4 in 0.6 s in smoke5. Over the 3.0 s run,
  expect tens; each costs 150 passes of one step.
Residual risk, stated: amplitude scales with the metal fraction that leaves a
cell in one step (alpha_old 6e-4 to 2e-3 here); maxCo 0.1 bounds that. A cycle
in a cell emptied of far more metal would swing T further; none seen.

Decision (user's rule: "if it is benign and bounded, say so and proceed"):
bounded and benign. Production launched.

**Production launched 2026-12-10 14:49** (`cases/ou-steel/ou7b-H13enh-rb2-prod`,
solver 4a019a1, inputs = smoke5 except endTime 3.0). ~0.27 s/step: ~23-25 h,
ETA 2026-12-11 afternoon. Live d/w per write: `results/ou7b-H13enh-prod.watch-live.txt`;
tripwire (w fuse @1745 < 5.5 mm at 1.5 s -> stopAt writeNow) automated there;
writeInterval 0.02 from 2.49 s. Final report: `results/ou7b-H13enh-prod.watch-final.txt`.

## 19. PREHEAT FALSIFIER (user, 2026-12-10) -- deliberately unphysical, NOT a validation case

`cases/ou-steel/ou7b-H13enh-preheat850`: smoke5 copied exactly (solver 4a019a1),
except the substrate (z < 0) is initialised at a **uniform 850 K** instead of
300 K (one line in setFieldsDict); 0.6 s. A uniform preheat, not a computed
quasi-steady field. It is a falsifier of a hypothesis, never a validation point.

**The argument (user).** d/w is not an independent shape: it is set by how far
the fusion contour sits from the heat source relative to r_b. Close to a
distributed surface source (r << r_b) the field is a flat pancake and d/w is
small; far from it (r >> r_b) the source looks like a point, dT ~ 1/r, the
isotherms are hemispheres and d/w -> 0.5. Our pool and the real one sit at
different points on that same curve:

| | fused half-width @1745 | / r_b (2.0 mm) | d/w |
|---|---|---|---|
| smoke5 @0.6 s | 1.885 mm | 0.94 | 0.20 |
| macrograph | 3.55 mm | 1.78 | 0.394 |

Preheating reaches the melting isotherm at a smaller temperature rise, which
selects a contour further out: the pool should get BIGGER and ROUNDER together.
The test is whether the model moves along that curve.

**Report** at 0.5 and 0.6 s: fused half-width @1745 K, / r_b, penetration, d/w;
the (half-width/r_b, d/w) pair against (0.94, 0.20) and (1.78, 0.394).

**Interpretation, PRE-REGISTERED (user, 2026-12-10, before the run):**
1. Pool grows AND d/w rises with it, landing near the line between those two
   points -> the shape is NOT structural; it follows pool size, and the real
   problem is that too little energy reaches the plate (user's estimate: 165 W
   of melting achieved against the 750 W the macrograph implies). The droplet
   heat-placement model becomes the target.
2. Pool grows but d/w stays near 0.20 at a larger half-width/r_b -> the shape
   is pinned by something other than source geometry, most likely Marangoni
   spreading or the x8.9 enhanced liquid conductivity flattening the field.
   More serious; its own investigation before any r_b fit.
3. Pool barely grows -> something limits the pool independently of the plate's
   base temperature. Report and stop rather than interpret.
If the pool lands well short of 1.78 r_b but d/w clearly tracks upward, say so:
a second run at ~950 K would put it near the target size (cheap follow-up).

**Concurrency (machine: Ryzen 5 7500F, 6 physical cores x 2 SMT threads, 32 MB
L3, 4.9 GB RAM visible to WSL; each rank ~170 MB, no rank pinned).** The
production run's 6 ranks occupy the 6 physical cores; "underused" in the host's
monitor was the idle SMT siblings. A second 6-rank case shares the cores
through SMT. Rule, fixed before measuring: run concurrently unless production
slows by more than 2x or the combined throughput (sum of each run's
alone/concurrent speed ratio) is <= 1.0; otherwise stop the falsifier and queue
it behind production.

**Concurrency MEASURED (2026-12-10 15:1x-15:33): thrashing, so queued.** With
both 6-rank cases on the 6 cores (12 SMT threads, load 12.1), over ~1000 steps
each: production 0.80 s/step (alone 0.30, smoke5's same window; 0.34 measured
just before), falsifier 0.577 s/step (alone 0.2415, smoke5's same window). Both
slowed 2.4-2.7x; combined throughput 0.296/0.800 + 0.2415/0.577 = **0.79 < 1**:
worse than running them in series (two runs sharing a core through SMT, plus
memory bandwidth; each rank's ~170 MB working set is far beyond the 32 MB L3).
Per the rule above: the first falsifier case was stopped (writeNow, t = 0.026 s,
kept, marked STOPPED) and an identical fresh copy, `ou7b-H13enh-preheat850b`,
is QUEUED (`queue.sh`) to start when the production Allrun finishes, with its own
final watcher -> `results/ou7b-H13enh-preheat850b.watch-final.txt`. Inputs
verified: constant/, initial/ and every system/ file byte-identical to smoke5
except the one setFieldsDict line (T 850 in the substrate box: 44 800 cells
at 850 K, 134 400 gas cells at 300 K, checked in the first case's 0/T).
Production lost ~35 min to the overlap.

## 20. Cloud sweep: two preheat falsifiers + an r_b pair (user, 2026-12-10)

**Replaces the local preheat falsifier** (sec. 19): `ou7b-H13enh-preheat850b` was
cancelled before it started; its case 1 is the 850 K case below. To run on the
user's cloudHPC account (cloud.cfdfeaservice.it, ESI v2506, custom solvers built
from an Allwmake at the case root), four cases concurrently at 6 cores each,
~120 vCPU-h of 300. More cores would not help: 179 200 cells / 24 cores =
7 500 cells/core, halo exchange dominates (~2.5x speed for ~60 % more vCPU-h).

**The four cases**: smoke5 exactly (solver 99589cc, r_b 2.0 mm), except:

| case | change | label |
|---|---|---|
| `ou7b-cloud-preheat850` | substrate (z < 0) initialised at a uniform 850 K | **DELIBERATELY UNPHYSICAL FALSIFIER** (uniform preheat, not a computed quasi-steady field) |
| `ou7b-cloud-preheat950` | substrate at a uniform 950 K | **DELIBERATELY UNPHYSICAL FALSIFIER** (same) |
| `ou7b-cloud-rb1p3` | r_b 1.3 mm, sigma_p = r_b, sigma_j = sqrt(2) r_b = 1.838 mm; no preheat | r_b sensitivity, inside the pre-registered sigma band [1, 3] mm |
| `ou7b-cloud-rb3p0` | r_b 3.0 mm, sigma_p 3.0, sigma_j 4.243 mm; no preheat | r_b sensitivity, inside the band |

The r_b pair moves the whole modelled knob (heat-source radius AND the one arc
column radius of the pressure and the current), not an isolated parameter. Arc
power unchanged: I U eta - H_d does not depend on r_b.

**What it tests (user).** d/w is set by how far the fusion contour sits from the
source relative to r_b: close in (r << r_b) a flat pancake, small d/w; far out
(r >> r_b) a point source, hemispherical isotherms, d/w -> 0.5. smoke5 at 0.6 s
sits at (half-width/r_b, d/w) = (0.94, 0.20); the macrograph at (1.78, 0.394).
Preheat moves pool size at fixed r_b; the r_b pair moves r_b at fixed power.
Five points, two axes.

**Interpretation, PRE-REGISTERED (user, 2026-12-10, before any run):** if all
five fall on one curve, the shape is NOT structural -- it follows pool size, and
the real problem is that too little energy reaches the plate (user: 165 W of
melting achieved against the 750 W the macrograph implies). If the r_b cases
move d/w but the preheat cases do not, or vice versa, that separates source
geometry from flow effects (Marangoni spreading, or the x8.9 enhanced liquid
conductivity flattening the field). Report at 0.5 and 0.6 s: fused half-width
@1745 K, / r_b (the case's own r_b), penetration, d/w.

**The bundle** (`tools/make_cloud_bundle.py`, archives in `cases/ou-steel/cloud/`):
- **What laserbeamFoam loads that is not ESI's**: exactly two libraries,
  `libMTHD.so` (src/MTHD) and `liblaserHeatSource.so` (src/laserHeatSource) --
  read from the memory map of the RUNNING production solver, not inferred from
  Make/options. Everything else, including `immiscibleIncompressibleTwoPhaseMixture`,
  `twoPhaseMixture`, `interfaceProperties`, `geometricVoF` and `libthermoTools`
  (controlDict `libs`), is ESI v2506's own. The vendored LMFOAM transport and
  turbulence libraries in src/ are built by the full lbf-com Allwmake but are
  NEITHER linked NOR loaded: not shipped.
- Solver source = `git archive 99589cc` of src/MTHD, src/laserHeatSource and
  applications/solvers/laserbeamFoam (relative layout kept: the app includes
  ../../../src/MTHD/lnInclude), tracked editor backups dropped, app Make/options
  gains `-Wl,-rpath,$(FOAM_USER_LIBBIN)`. ~0.4 MB per case.
- Allwmake: libMTHD -> liblaserHeatSource -> laserbeamFoam, into the platform's
  FOAM_USER_LIBBIN / FOAM_USER_APPBIN (the app must be on PATH for `application
  laserbeamFoam`); skips the build when an identical-source build is already
  installed (sha256 stamp), so if the four cases share one user environment only
  the first compiles; checks ldd for unresolved libraries and fails loudly.
- constant/polyMesh pre-built (byte-identical to smoke5's), 0/ populated
  (initial/ + setFields; no initial/, no Allrun); decomposeParDict = smoke5's
  (simple, (6 1 1)).
- Writes at 0.2, 0.4, 0.5, 0.6 s only: writeInterval is `#include`d from
  system/writeSchedule (0.2 s); a `timeActivatedFileUpdate` function object (the
  ESI windshieldCondensation tutorial's mechanism) swaps in 0.1 s at t = 0.45 s.
- **ASCII + writeCompression on, NOT binary**: every analysis tool reads .gz
  ASCII (slurp falls back to .gz; the time-directory filters in section_shape,
  penetration, deposit_area and energy_audit were fixed to accept T.gz). Checked
  on a gzipped copy of smoke5: pool_width, deposit_area, penetration,
  section_shape and energy_audit give byte-identical output. A write shrinks
  49 MB -> 16 MB. None of the tools parse binary; that would need a local
  foamFormatConvert first, so binary was not used. Local analysis also needs
  the case's log.laserbeamFoam (droplet enthalpy for energy_audit) and
  `postProcess -func writeCellCentres/writeCellVolumes -time 0` run here.

**Verified in a CLEAN environment (2026-12-10, `tools/verify_cloud_bundle.sh`).**
`env -i` with a fresh empty HOME, only `/usr/lib/openfoam/openfoam2506/etc/bashrc`
sourced; no entry points at the developer home or the repo (the one match is
OLDPWD, left by the harness's own cd). Each archive unpacked fresh, then exactly
the platform's sequence: Allwmake -> decomposePar -> mpirun -np 6 laserbeamFoam
-parallel -> reconstructPar.
- **preheat850, 100 steps, write schedule scaled x1/1000**: Allwmake exit 0 in
  228 s (nice 19, 1 core, beside the production run) from source in the clean
  HOME; laserbeamFoam 100 steps to 0.001 s, 70 s, 0 deaths; reconstructPar exit 0.
  Writes 0.0002, 0.0004, then every 0.0001: the timeActivatedFileUpdate switch
  fires (at full scale: 0.2, 0.4, 0.5, 0.6). Output is .gz. Substrate 850-880 K,
  arc r_b 2 mm, 1739.79 W intercepted.
- **ldd**: libMTHD.so and liblaserHeatSource.so resolve to the libraries this
  bundle's Allwmake built in the clean HOME; every other library to ESI v2506 or
  the system; 0 unresolved, 0 from anywhere else; RUNPATH = the clean
  FOAM_USER_LIBBIN.
- **preheat950, rb1p3, rb3p0, 20 steps each in the SAME clean HOME**: Allwmake
  skips the build (identical source sha256 3125884b...), decompose/run/
  reconstruct exit 0, 0 deaths, write at 0.0002 reconstructed; the logs report
  rb 2 / 1.3 / 3 mm and sigma_p 2 / 1.3 / 3 mm.
- Archives 6.0 MB each (polyMesh 28 MB uncompressed is most of it; solver
  0.43 MB; 0/ 1.1 MB). Repo record: `cloud/ou7b-sweep/` (provenance,
  SHA256SUMS, Allwmake, README).

## 21. What the cloudHPC API exposes (read 2026-12-10, nothing uploaded or submitted)

Sources: docs.cloudhpc.cloud (API-v2, APIKEY, API-INTRODUCTION, storage, simulation,
billing, errors, monitor, executions, scalability, account) and the vendor's own
clients, whose code gives the field names the docs omit: github.com/CFD-FEA-SERVICE/
cloudHPC-pythonSDK (client.py, simulations.py, storage.py, models.py) and
CloudHPC/exampleAPI (cloudHPCexec bash + .py). The full Swagger spec is login-gated
(cloud.cfdfeaservice.it/en/catuser/view-api) and was not read.

**API basics.** Base https://cloud.cfdfeaservice.it/api/v2, header `X-API-Key`;
`{"response": ...}` / `{"errors": [...]}`; 100 calls/hour on free accounts. **The docs
warn the API "may not be available on the FREE plan (i.e. while using the initial 300
vCPU Hours)" and access is enabled by contacting support.** Upload = POST
/storage/upload-url {dirname, filename, contentType} -> PUT raw bytes -> DELETE
/user/delete-cache; an archive whose name equals its single top folder unpacks to that
folder. Submit = POST /simulation/add {cpu, ram, script, folder, [mesh], [nopre]}
(response = the simulation id; there is NO create-without-start: a submission goes
straight to PENDING). Status GET /simulation/view-short/{id}: status (10/20/30/40/50/60),
idate, edate, **cpu_hrs, cost, ip_address**. Stop PUT /simulation/stop/{id}
{"signal": "SIGTSTP"} (soft, keeps results) / "SIGINT" (hard, DELETES results).
Results land in the storage folder as OPENFOAM-solution.tar.gz etc. at the end, every
10 h, or on PUT /simulation/sync/{id}; download = /storage/view-by-path -> id ->
/storage/view-url/{id} -> mediaLink. Storage is deleted 60 days after creation.

**The four questions:**
1. **Cores per job: yes** -- `cpu` (catalogue GET /simulation/view-cpu) and a RAM/instance
   type `ram` (GET /simulation/view-ram): standard (4 GB/vCPU, **hyper-threaded**),
   highmem, highcpu (1 GB/vCPU), **highcore (2 GB/vCPU, "multi-core, no
   hyper-threading")**, hypercpu, hypercore (premium cores), basegpu. **Which node:
   only an `ip_address` per job** (no hostname/instance id/instance type beyond cpu+ram).
2. **Separate nodes: documented as yes, at the VM level** -- "Every simulation runs on a
   dedicated virtual machine with a fixed-size hard disk"; REG machines are "dedicated to
   your analysis until it ends". Whether two VMs share a physical host is NOT documented
   (normal for cloud). Distinct `ip_address` values for concurrent jobs would confirm
   separate VMs; nothing exposes the host.
3. **Compilation: not billed separately -- it is billed as run time.** "The instance is
   billed for the whole time it runs, regardless of how its resources are used." The
   root Allwmake runs on the job's instance before the solver, so compile time costs
   cpu x compile-hours (~0.1 h x 6 = ~0.6 vCPU-h per case at our 228 s single-core build).
4. **Consumption: per job, `cpu_hrs` and `cost` (euro) on the simulation view; final
   figures "based on the actual consumption measured at the end of the run".
   Remaining free balance: NO endpoint** in the docs, the SDK or the example clients
   (the UI dashboard shows monthly usage only). Track it ourselves:
   `results/cloudhpc-submissions.log` + the jobs' cpu_hrs.

**Consequences for the plan:**
- The local thrash (fded678: 0.79 combined) came from TWO jobs on ONE set of 6 physical
  cores. On cloudHPC each job gets its own VM, so the packing risk the user raised is
  not the documented behaviour. **But the same SMT trap exists INSIDE one job: a
  'standard' 6-vCPU instance is hyper-threaded, plausibly 3 physical cores x 2 threads.
  Use `highcore` (no hyper-threading; 6 vCPU = 6 cores, 12 GB).** The preheat850-alone
  measurement of s/step settles it either way.
- **ESI v2506 is not in any script list read** (docs: openFoam-of13, openFoam-v2412,
  openFoam-of12; SDK README example openFoam-v2406). The exact string must come from GET
  /simulation/view-scripts (free) or the vendor, who confirmed v2506 exists.
- **decomposeParDict is rewritten by the platform** ("automatically updates your
  decomposeParDict file to match the number of vCPU"; its examples show only scotch and
  hierarchical with `#Automatic updated by cloudHPC`). Whether `method simple` survives
  is NOT documented. If it became scotch, the y-mirror symmetry CLAUDE.md protects would
  be lost. Candidate fix (not applied; the verified archives are unchanged): ship
  `method hierarchical; hierarchicalCoeffs { n (6 1 1); order xyz; }`, which is the same
  x-slab split as simple (6 1 1) and is a method they name. Check the downloaded
  log.decomposePar / processor sizes after the first run regardless.
- **Compile step semantics**: the root Allwmake runs first, then "each subfolder's
  Allwmake, or wmake if none". Our only extra subfolder is `solver/` (no Make/, no
  Allwmake). If the platform runs a bare wmake there it fails harmlessly or noisily;
  undocumented. Candidate fix: a no-op `solver/Allwmake`.
- **Spot vs regular**: the docs say REG is the default, the SDK says spot unless
  `nopre=1`. tools/cloudhpc.py always sends `nopre` explicitly (regular unless --spot): a
  spot reboot mid-run would cost the hours and the result.

**tools/cloudhpc.py** (stdlib only): catalog / storage / jobs / status / wait / estimate
(free) ; upload (no vCPU-h) ; **submit (bills: prints the estimate and the exact
--confirm phrase, refuses without it, asks again on a terminal, appends to
results/cloudhpc-submissions.log)** ; stop / sync ; download + unpack into
cases/ou-steel/NAME (bundle's constant/system/0 + downloaded .gz time directories +
log.laserbeamFoam at the root + other logs in cloud-logs/; refuses to overwrite).
Tested offline: estimate (preheat850 at 0.30 s/step: 5.1 h, 30.6 vCPU-h), the submit
guard (no/wrong phrase, missing --ram), key masking (****WXYZ, also scrubbed from error
text), and unpack of the clean-verification output -> section_shape and energy_audit run
on it. energy_audit now also parses the `h constant 8.4` Function1 form OpenFOAM writes
back into 0/T (the bundles have no hand-written initial/); smoke5's audit is unchanged.
Side observation: at 850 K the preheated plate loses ~41 W through walls and surface
(vs ~3 W at 300 K), 2.4 % of the 1740 W input.

### 21.1 Connection confirmed; decomposition settled; catalogue facts (2026-12-10, later)

**Connection.** Key in `~/.config/cloudhpc/token` (600; referenced only as its last 4).
The first call failed: HTTP 403, Cloudflare error 1010 `browser_signature_banned` --
Cloudflare in front of the API rejects the default `Python-urllib` User-Agent. Not an
account or plan problem. tools/cloudhpc.py now sends a neutral `cloudhpc-api-client/1.0`;
the catalogue call then succeeded (API access on the free tier confirmed by the user).

**Catalogue (GET /simulation/view-*, free):**
- ESI v2506 solver identifier, verbatim: **`openFoam-v2506`** (also v1706-v2606 and the
  Foundation of5-of14 listed; 102 scripts in all).
- No-hyper-threading machine type, verbatim: **`highcore`** (RAM types: highcpu,
  standard, highmem, hypercpu, basegpu, highcore, hypercore).
- **vCPU options: 1, 2, 4, 8, 16, 32, 48, 64, 96, 112, 192, 224. There is NO 6.** A
  (6 1 1) case cannot be submitted as built. Choices (DECIDED 21.2: 8): 8 vCPU
  with simple (8 1 1) -- 112 x-cells / 8 = 14 each, still x-only slabs, y-mirror kept,
  ~1.3x faster per run if it scales, round-off-level differences from smoke5's (6 1 1);
  or 4 vCPU with (4 1 1) -- 28 each, slower, fewer vCPU per hour. The generator takes
  `--nproc=N` (writes numberOfSubdomains N, n (N 1 1), and records it as an input
  difference); tools/cloudhpc.py refuses a submission whose --cpu is not offered or does
  not equal the case's numberOfSubdomains.

**Decomposition: `method simple; n (N 1 1);` is the ONLY usable configuration
(vendor, via the user, 2026-12-10).** cloudHPC PRESERVES `simple` as-is but REWRITES
`hierarchical`, auto-setting numberOfSubdomains and the n coefficients to match the
physical cores. This reverses the earlier candidate fix in sec. 21 (switch to
hierarchical) -- withdrawn. **scotch** breaks the y-mirror symmetry diagnostic (CLAUDE.md);
**hierarchical** gets its split rewritten; so simple, with a core count equal to its
numberOfSubdomains, is the only configuration that keeps the intended x-only slabs.

**Applied fixes:** (1) `solver/Allwmake`, an explicit no-op, so the platform's
per-subfolder compile step (after the root Allwmake: "each subfolder's Allwmake, or
wmake if none") does nothing in solver/; (2) every submission is `highcore` (no
hyper-threading: 6 HT vCPU would be 3 physical cores, the configuration that slowed the
local runs 2.4-2.7x) and REGULAR (`nopre` 1, never spot): tools/cloudhpc.py refuses any
other ram type or --spot before it calls the API.

### 21.2 Sweep at 8 cores for latency; production at 4 for cost (user, 2026-12-10)

**The cloud sweep runs at 8 vCPU**, `highcore` (no hyper-threading: 8 vCPU = 8 physical
cores), REGULAR (never spot), solver `openFoam-v2506`, `method simple; n (8 1 1);`
(112 x-cells / 8 = 14 per slab, x-only, y-mirror diagnostic kept; 22,400 cells/core,
above the ~20k efficiency threshold). The bundles were rebuilt with
`make_cloud_bundle.py --nproc=8`; they differ from the 6-rank set ONLY in
decomposeParDict and PROVENANCE (the 6-rank archives are kept in
cloud/superseded-nproc6/, the pre-no-op set in cloud/superseded-2f71aaa/). A different
rank count changes the parallel reduction order, so results match smoke5's (6 1 1)
decomposition only to round-off, not bit-for-bit.

**Why 8: LATENCY.** The user's estimates: about 4 h per case at 8 cores vs about 7 h at
4, ~134 vCPU-h vs ~114 for all four. These are scaling ASSUMPTIONS until the first
case's s/step is measured; preheat850 runs alone first for exactly that reason.

**Any later production run on cloudHPC uses 4 cores, for COST.** An overnight 20-35 h job
gains nothing from latency, and the 300 vCPU-h free tier holds exactly one sweep plus
one production run. Building it: `make_cloud_bundle.py`-style bundle with `--nproc=4`
(n (4 1 1), 28 x-cells per slab).

### 21.3 First submission: job 95219 failed at extraction (2026-12-10 17:29-17:34)

Job 95219 (preheat850, 8 x highcore, regular, openFoam-v2506) landed on a Google Cloud
**t2d-standard-8** in asia-south1-c (AMD EPYC, one thread per core: 8 vCPU = 8 physical
cores), `THREADS = 1`, `REGULAR = -nopre`, PREEMPTIBLE empty (not spot). Unit cost 0.8.
It ended ERROR after ~3 min, **0.46 vCPU-h, EUR 0.046**, before the solver started:
the archive had been uploaded to the storage ROOT (`ou7b-cloud-preheat850.tar.gz`,
the web-app method), but the API launcher "uncompresses ... files inside folder" and
ran `cd ou7b-cloud-preheat850`: No such file or directory. Its security scan of the
missing folder then printed "MALICIOUS or SUSPICIOUS file found -- Turning off"; the
final message is "Case folder not found after download, or a file was blocked by the
security scan". Read as a consequence of the missing folder, not of the content
(the scan ran on nothing; to be confirmed by the retry).
**Fix (tools/cloudhpc.py upload):** the vendor client's layout -- `upload.tar.gz` with
the case files at the archive root, uploaded into `dirname = <folder>`. The repack is
checked member-by-member byte-identical to the verified archive (88 files) before
sending. Resubmitted as job 95221. The stray root archive is left in storage (unused).

### 21.4 Job 95221: measured rate (2026-12-10 17:49)

Extraction and the security scan passed ("Clean scan"), confirming 95219's flag came
from the missing folder. The platform's run script did more than the local verification:
it ran **setFields** (idempotent here: same dict, same values on already-set fields) and
**createPatch** (no createPatchDict: no-op) before decomposePar, and warned "incorrect
decomposeParDict ... suggested method is scotch or hierarchical ... current method is
simple" -- a WARNING only; it kept simple, 8 ranks, "Using 8 physical CPU only".
`output` does not stream the solver log; PUT /simulation/sync copies the live case
(log.laserbeamFoam, OPENFOAM-solution.tar.gz, cpu.csv ...) to storage within ~2 min.

**Rate, from the synced log at t = 0.0316 s (3164 steps), against local smoke5 at the same
steps (6 ranks, run alone):**

| steps | cloud 8 x t2d-standard-8 | local smoke5 | ratio |
|---|---|---|---|
| 1-1000 | 113 s | 246 s | 2.18 |
| 1000-2000 | 112 s | 241 s | 2.15 |
| 2000-3164 | 174 s | 339 s | 1.95 |
| to t = 0.0316 | 399 s = **0.126 s/step** | 826 s = 0.261 s/step | **2.07** |

Pre-registered abort (> 0.50 s/step) not triggered; at or below 0.35, so the run goes on
to 0.6 s. Projection: smoke5's full-run mean 0.303 s/step / ~2.0 = **~0.15 s/step**, 2.5 h
solve + ~0.15 h setup/compile = **~21 vCPU-h** for this case, **~85 for all four**
(user's pre-run assumption: ~134). Caveat: extrapolated from the first 5 % of the run;
the cases differ (850 K plate vs 300 K), so the ratio is per window, not per case.

### 21.5 Job 95221 result: preheat850 at 0.4 and 0.6 s (2026-12-10 20:13)

**Run.** COMPLETED 20:12, **20.81 vCPU-h, EUR 2.08** (projection ~21), 60000 steps, 0
crashes. Results downloaded with `tools/cloudhpc.py download` into
`cases/ou-steel/ou7b-cloud-preheat850/` (the listing returns `FOLDER/name`; download now
matches on the basename -- before the fix it would have skipped log.laserbeamFoam).
Energy residual -2.69 / -2.67 / -2.71 % at 0.2 / 0.4 / 0.6 s (smoke5 -2.80 %); 23
droplets, 975.6 J. Q_down / droplet enthalpy 1.10-1.12 (smoke5 0.98-1.03).

**No 0.5 s write: the platform REWROTE system/controlDict** before the run
(`results/ou7b-cloud-preheat850.platform-controlDict.txt`): it flattened
`#include "writeSchedule"` into a literal `writeInterval 0.2;` and set `startFrom
latestTime` (its own warning). The timeActivatedFileUpdate still copied writeSchedule.045
at 0.45 s, but controlDict no longer read it, and the log has no "Re-reading" line at all
(the local verification has two). Physics unaffected: every other difference is
formatting; decomposeParDict identical. Writes: 0.2, 0.4, 0.6. **The report uses 0.4 s in
place of 0.5 s.** Fix for the other three (user's call): plain `writeInterval 0.1` from the
start (writes 0.1-0.6, two extra ~16 MB directories; no include, nothing to flatten).

**Observables at the widest plane (r_b = 2.0 mm; isotherm 1745 K):**

| | preheat850 0.4 s | preheat850 0.6 s | smoke5 0.4 s | smoke5 0.6 s | macrograph |
|---|---|---|---|---|---|
| fused width w@1745 (mm) | 5.00 | 5.34 | 3.38 | 3.77 | 7.42 +- 0.10 |
| half-width / r_b | 1.25 | **1.34** | 0.84 | **0.94** | **1.78** (user's point) |
| penetration d@1745 (mm) | 0.99 | 1.24 | 0.62 | 0.77 | 2.80 +- 0.20 |
| d/w, widest plane | 0.199 | **0.233** | 0.182 | **0.204** | **0.394** |
| d/w, median (planes >= 80 % of max w) | 0.189 | 0.214 | 0.186 | 0.196 | -- |
| crown (mm, max plane) | 1.11 | 1.61 | 1.41 | 2.08 | 2.76 +- 0.05 |
| deposit area A above (mm2, max plane) | 6.83 | 10.28 | 7.81 | 11.34 | 13.43 |
| fused area below A fus@1745 (mm2, max plane) | 3.66 | 4.46 | 1.56 | 2.25 | 10.08 +- 0.35 |
| dilution @1745, widest plane | -- | 42.0 % | -- | 32.0 % | 42.9 % |
| (1585 K: w / d / d/w) | 8.44 / 1.99 / 0.236 | 9.05 / 2.37 / 0.262 | 6.63 / 1.32 / 0.200 | 7.44 / 1.59 / 0.213 | |

**Against the pre-registration (sec. 19 / 20).** The pool grew: half-width/r_b 0.94 -> 1.34
(+42 %), i.e. 48 % of the way to 1.78. d/w rose 0.204 -> 0.233 (median 0.196 -> 0.214).
The straight line from smoke5 (0.94, 0.20) to the macrograph (1.78, 0.394) passes 0.292 at
1.34; the case reached 0.233, **about one third of the rise the line predicts (median: one
fifth)**. Neither outcome 1 (d/w tracks the line) nor a flat outcome 2 (d/w pinned at
0.20): d/w moved, but far less than size. The user's ~0.30 threshold for "preheat
confirmed" is NOT reached. Two caveats against reading it as final: (a) neither case is at
a plateau -- w, d and d/w all still climb from 0.4 to 0.6 s in BOTH cases, preheat850's
d/w by +0.034 and smoke5's by +0.022; (b) d/w is measured in one plane while the section
is still developing (per-plane d/w at 0.6 s runs 0.16-0.36 along x).
Side result: preheat makes the deposit flatter and the dilution right -- crown 2.08 ->
1.61, A above 11.34 -> 10.28, and 42.0 % dilution at the widest plane against the
macrograph's 42.9 % -- while both areas stay far short (A fus 44 %, A above 77 % of target).

## 22. Cavity heat source: K&B findings recorded, design written (2026-12-10)

Errata 13-15 (`../references/ou-errata.md`): Ou 2021's droplets are spray values at a
globular current (K&B: spray > 250 A; finger = spray); Ou 2018 A4 omits K&B's s > h
floor (h_e = a here); Ou A10 is not K&B Eq. [1] (factor ~2 in h; no effect at 7b).
Cavity for 7b, blind-verified: r_e = h_e = a = 1.746 mm (3.49 mm ACROSS), V 16.72 mm^3,
S_V = 1648.2 W / V = 9.86e10 W/m^3; K&B Table IV's two 200 A rows (same wire) bracket it
(densities 465 and 15 W/mm^3; ours 98.6). Design and the mass options:
`cavity-source-design.md` (A recommended, not implemented; user's call).

### 21.6 r_b pair submitted; preheat950 dropped (user, 2026-12-10 23:16)

**preheat950 DROPPED** (user): the preheat axis already answered (d/w moved a third of the
way, on a shallow slope); a second point refines a curve no longer bet on. Sweep = 42 vCPU-h
for the r_b pair, ~84 of 300 committed in total, ~84 held back for a 3.0 s run of the
winning model. **rb1p3 (job 95315) and rb3p0 (job 95316)** submitted, 8 x highcore,
regular, openFoam-v2506. Both bundles were REBUILT first with a plain `writeInterval 0.1`
(writes 0.1-0.6 s) instead of the #include + timeActivatedFileUpdate switch the platform
flattened in job 95221; otherwise byte-identical (diff: controlDict, PROVENANCE, the three
writeSchedule files gone). Clean-env verification at 8 ranks, 20 steps, scaled writes
(every 10 steps): exit 0, 0 deaths, writes 0.0001/0.0002, r_b 1.3 / 3 mm in the logs.
Upload sha256 (repacked, 85 files byte-identical): 514d634f... / e34eecb0...

### 21.7 r_b pair result: rb1p3 and rb3p0 at 0.5 and 0.6 s (2026-12-11 02:00)

Jobs 95315 (rb1p3, 21.37 vCPU-h) and 95316 (rb3p0, 21.65 vCPU-h), 60,000 steps each,
0.148 / 0.150 s/step, no errors. Cumulative cloud spend 68.4 vCPU-h + the running option C
job (95327, ~21). Table: `results/ou7b-cloud-sweep.shape_table.txt`; per-case
`results/ou7b-cloud-rb{1p3,3p0}.{section_shape,section_shape.t0p5,energy_audit.LATENT-alpha}.txt`.

| 0.6 s, widest 1745 K plane | smoke5 r_b 2 | preheat850 r_b 2 | rb1p3 | rb3p0 | macrograph |
|---|---|---|---|---|---|
| fused half-width @1745 (mm) | 1.88 | 2.67 | **2.44** | **0.92** | 3.55 |
| half-width / own r_b | 0.94 | 1.34 | **1.88** | **0.31** | 1.78 at r_b 2 (2.73 at 1.3, 1.18 at 3.0) |
| penetration (mm) | 0.77 | 1.24 | **1.22** | **0.53** | 2.80 |
| d/w | 0.204 | 0.233 | **0.250** | **0.286** | 0.394 |
| crown (mm) | 2.08 | 1.61 | 2.07 | 2.23 | 2.76 |
| deposit area A above (mm2) | 11.34 | 10.28 | 11.87 | 11.81 | 13.43 |
| fused area below plate @1745 (mm2) | 2.25 | 4.46 | 4.31 | 0.85 | 10.08 |
| d/w @1585 | 0.213 | 0.262 | 0.248 | 0.188 | - |
| audit residual | -2.80 % | -2.71 % | -3.31 % | -2.15 % | - |

At 0.5 s: rb1p3 half 2.29 (1.76 r_b), d 1.14, d/w 0.248, crown 1.81, A above 10.41, A fus 3.81;
rb3p0 half 0.88 (0.29 r_b), d 0.42, d/w 0.239, crown 1.85, A above 10.37, A fus 0.72.

**Not one curve.** The smoke5 -> preheat850 line, d/w = 0.204 + 0.0725 (x - 0.94), predicts
0.272 at rb1p3's x = 1.88 (got 0.250) and 0.158 at rb3p0's 0.31 (got 0.286), and reaches the
macrograph's 0.394 only at x = 3.56. Two reasons the r_b points cannot sit on it:
1. **The x axis moves with r_b.** Dividing by each case's own r_b puts the variable in the
   denominator, and the macrograph's own x is not fixed: 3.55 / r_b is 1.78 at 2.0, 2.73 at 1.3,
   1.18 at 3.0. rb1p3 "passes" 1.78 while its fused zone is 31 % too narrow in millimetres
   (2.44 vs 3.55).
2. **rb3p0's 1745 K zone is near the resolution limit**: 1.84 mm wide, 0.53 mm deep (about one
   0.5 mm cell), 0.85 mm2. Its d/w 0.286 is not resolved. At the 1585 K contour (6.75 mm wide,
   1.27 deep) it is 0.188, below smoke5.

**What the pair does show (inference, single runs):**
- r_b is a strong lever on fused size and penetration and a weak one on shape. 3.0 -> 2.0 -> 1.3
  mm: half-width 0.92 -> 1.88 -> 2.44 mm; penetration 0.53 -> 0.77 -> 1.22 mm; A fus 0.85 ->
  2.25 -> 4.31 mm2; d/w at the resolved 1585 K contour 0.188 -> 0.213 -> 0.248, monotonic.
- The deposit is set by the mass, not by r_b: A above 11.3-11.9 mm2 and crown 2.07-2.23 mm in
  all three r_b cases.
- Even at r_b 1.3 the fused zone is 69 % of the macrograph's half-width, 44 % of its penetration
  and 43 % of its fused area, with d/w 0.250 vs 0.394. Extrapolating the 2.0 -> 1.3 step, r_b 1.0
  (the floor of the pre-registered [1, 3] mm) would give roughly half 2.7, d 1.4 mm: still
  short (extrapolation, not a run).
- preheat850 (r_b 2) and rb1p3 reach the same penetration (1.24 vs 1.22) by different routes;
  preheat is wider (2.67 vs 2.44), rb1p3 rounder (0.250 vs 0.233).

**Audit residual depends on r_b**: -2.15 % (3.0), -2.80 % (2.0), -3.31 % (1.3) at 0.6 s; the
tighter, hotter arc loses more. The residual is therefore not only a droplet-injection effect;
it grows with surface temperature too. That bears directly on reading option C's -0.05 %
(cavity-source-design.md sec. 8.3): the improvement there was measured at r_b 2 against -2.95 %
at 0.1 s, and the 0.6 s comparison must be against smoke5 (same r_b), -2.80 %.

### 21.8 Option C (cloud job 95327) lands: FAIL, shape unchanged (2026-12-11 03:30)

0.6 s: half-width 2.03 mm (1.02 r_b), d 0.845 mm, d/w 0.208, crown 2.04, A above 11.13, A fus
2.61 mm²; audit residual -0.29 % (smoke5 -2.80 %). Against the pre-registration it FAILS (d/w <
0.27, d < 1.5 mm). In (half/r_b, d/w) it lands on the smoke5-preheat850 line: a small preheat,
not a shape lever. The five model points do not fall on one curve. Full reading, including the
energy partition and the (i)/(ii) residual answer: `cavity-source-design.md` sec. 8.4; table
`results/ou7b-cloud-sweep.shape_table.txt`.

### 21.9 Production run STOPPED by its tripwire at 1.5 s (2026-12-11 04:00)

`cases/ou-steel/ou7b-H13enh-rb2-prod` (smoke5 inputs, endTime 3.0). The pre-set tripwire (sec. 18:
w fuse @1745 < 5.5 mm at 1.5 s -> stopAt writeNow) fired. w fuse was **4.639 mm at 1.5 s**
(5.095 at 1.4). The run stopped at t = 1.50208 s after 13.2 h (150,208 steps). Final report:
`results/ou7b-H13enh-prod.watch-final.txt`.
- **Plateau: INDETERMINATE, leaning upward.**
  - w fuse 4.69 -> 4.93 mm over 1.1-1.5 s, slope +0.28 +- 0.53 mm/s;
  - -30.6 % from the 7.10 target at the last write;
  - w@1585 7.78 mm, flat since 1.0 s (7.68-7.78).
- **Penetration and shape:**
  - d@1745 1.31 mm and d@1585 2.34 mm at 1.502 s, both still rising (0.77 / 1.59 at 0.6 s);
  - d/w at 1745 K 0.265 (0.262 at 1.4 s; 0.204 at 0.6 s);
  - A fus@1745 4.58 mm² (envelope 4.75);
  - A fus@1585 13.25 mm².
- **Deposit and drainage:**
  - A above 17.24 mm², crown 3.08 mm. The deposit section is 16.8 mm² on the planes
    -2.25..-0.25 mm, 1.27x A_d.
  - The centroid lag grows: 0.29 mm (0.6 s), 0.96 (1.0 s), 1.43 (1.5 s). By the tool's own
    reading, that is MILD BACKWARD DRAINAGE, far smaller than run 1's 30 mm² hump.
  - Pool (T >= 1725 K) steady at 8.5-9.0 mm long since 0.7 s; mean liquid Ux -0.02..+0.001 m/s.
- **Temperature:** max T in metal 1880-2070 K, with transient spikes of 2637-2689 K at
  0.7-0.8 s and 2483 K at 1.5 s, in interface cells at droplet impacts. Iron boils at 3134 K.
- **Energy:** residual steady at -2.78 .. -2.94 % from 0.2 s to 1.5 s. z = 0 split at 1.5 s:
  Q_down/droplet enthalpy 1.11, Q_down/input above 0.655.
- **Stuck steps:** 4 latent-corrector steps hit the 151-pass cap, all before 0.15 s.
  The pass histogram is centred on 3-5.

### 21.10 Two single-variable runs from option C submitted (user, 2026-12-11)

cavC-pinned (job 95338, cavity anchored at z = 0, solver ec0d217) and cavC-klam (job 95339,
liquid k 30.96). Implementation and tests: `cavity-source-design.md` sec. 8.5. The melting
audit that goes with them is `melting-efficiency-audit.md`. In short: the energy budget is not
where the deficit is; the plate takes all 2406 W, and 87 % of it stays below 1745 K, mostly in
H13's 1200-1745 K band. At the model metal's own melting onset (1585 K), the fused area matches
the macrograph (9.59 vs 10.08 mm²), but the depth does not (1.77 vs 2.80 mm).

### 21.11 PRE-REGISTERED decision rule: were the 0.6 s screening runs transient-confounded? (user, 2026-12-11)

Recorded as given, before the reading below is written. **Timing, stated honestly:** the user
wrote this rule assuming the 3.0 s production run was still live. In fact it had already stopped
at 1.50208 s (04:00, tripwire, sec. 21.9). Its trajectory had already been read and reported
(sec. 21.9). cavC-pinned and cavC-klam had already been submitted (jobs 95338/95339, sec. 21.10)
on the user's earlier instruction. So the rule is applied to numbers already seen, and its
"hold the 42 vCPU-h" branch could no longer prevent the spend.

**Physics (user).** At 0.6 s, the thermal diffusion length in H13 is sqrt(alpha t) =
sqrt(6.03e-6 x 0.6) = 1.9 mm. The steady dwell time is pool length / U = 10.0/8.3 = 1.2 s, which
gives sqrt(alpha x 1.2) = 2.7 mm, the right order for the measured 2.80 mm penetration. A 0.6 s
reading cannot reach steady-state depth in principle.

**Rule, on d/w against time at the latest write:**
- d/w >= 0.30 and still rising -> the deficit is TRANSIENT. The two cloud hypotheses are not
  warranted yet: hold the 42 vCPU-h and let the run finish.
- d/w <= 0.25 and flat (change < 0.02 over the last 0.5 s of simulated time) -> the shape deficit
  is REAL, not transient: submit cavC-pinned and cavC-klam.
- Anything between -> AMBIGUOUS: report it and stop; do not pick.

Also report whether w fuse is still climbing or has plateaued: the r_b fit needs a plateau.
Width targets for comparison: 7.10 +- 0.12 mm at the 0.25 mm plane (pool_width.py's top plate
layer, cell centres at z = -0.250 mm), 7.40 +- 0.12 at the surface.

**Reading (production, smoke5 inputs, latest write t = 1.50208 s):**
- d/w @1745 K (widest plane) is 0.265. It was 0.184 at 1.0 s and 0.262 at 1.4 s, so +0.081
  over the last 0.5 s: RISING.
- d/w @1585 K is 0.295 (0.248 at 1.0 s), also rising.
- **Verdict: AMBIGUOUS.** 0.265 is between 0.25 and 0.30. It is not >= 0.30, and it is not
  <= 0.25 and flat. Per the rule: reported, no branch picked.
- **w fuse is still climbing, not plateaued:** 4.350 (1.0 s), 4.687, 4.781, 4.993, 5.095 (1.4),
  4.639 (1.5), 4.929 mm (1.502). The plateau verdict is INDETERMINATE, leaning upward.

## 23. Fit isotherm DECIDED 1585 K; what the stopped production run shows; the r_b rule falsified (user, 2026-12-11)

Every number below was checked against the committed result files before it was written. Where
the user's reading was wrong, the correction is stated in place, marked **CORRECTED**.

### 23.1 DECIDED (user, 2026-12-11): the fit isotherm is 1585 K

> *2026-12-19 (user, sec. 23.25): for the PENETRATION metric only, superseded by 1725 K (liquidus).*

This closes the OPEN item in CLAUDE.md ("w fuse is the case's Tsolidus contour (1745 K for 1040);
at 1585 K it reads ~0.87 mm wider, which flips the r_b correction's sign. OPEN, decide before the
plateau"). It SUPERSEDES the 2026-12-08 decision of 1745 K (sec. 8.3).

**Reasoning (user).** The simulation is all-H13. 1585/1725 K is the only melting range the solver
knows: latent heat, Darcy damping, the mushy zone and the liquid fraction eps1 are all defined
against it. 1745 K is AISI 1040's solidus, a temperature with no status anywhere in the model. The
1725/1585 pair is also what ExaCA consumes downstream, so fitting against a contour that is not a
phase boundary in the model would be an inconsistency to explain later.

1745 K is still reported alongside, as the single-material offset: shown, not fitted. The
validation target width stays **7.10 mm (range 6.98-7.22)**, measured at the 0.25 mm plane (the
top plate layer, cell centres at z = -0.250 mm), which is where pool_width.py measures.

**Where it was changed:**
- The production case's PROVENANCE.txt VALIDATION TARGET line now reads "isotherm 1585 K, also
  1745 K". pool_width.py, section_shape.py and penetration.py read their primary/secondary
  isotherms from that line.
- `tools/make_waam_case.py` writes it that way for H13 cases (an all-AISI1040 case keeps 1745,
  its own solidus).
- **CORRECTED:** `tools/watch_wfuse.sh` has no isotherm default of its own. It reaches the
  isotherm only through those tools, so its tripwire column follows the PROVENANCE line (sec. 23.4).
- The fallback in section_shape.py and penetration.py (used only when a case has no target line)
  is unchanged at 1745/1585. Old cloud cases carry smoke5's 1745-first line; analyses comparing
  them pass `--levels` explicitly.

### 23.2 Findings from the stopped production run (t = 1.50208 s)

**2A. The tripwire fired on a noise dip, on a metric that cannot mean what it was defined to
mean.** Our own erratum, also in `docs/references/ou-errata.md` (Project erratum P1).
- **w fuse @1745 K near the end:** 4.993 (1.3 s), 5.095 (1.4), 4.639 (1.5, fired), 4.929
  (1.50208). It moved -0.456 mm from 1.4 to 1.5 s and +0.290 mm in the 2.08 ms that followed.
  It was below 5.5 mm at EVERY write (1.905 mm at 0.2 s, never above 5.095), so a 5.5 mm test at
  any write after 0.2 s would have fired.
- **Fault 1, wrong isotherm.** 1745 K is 20 K above H13's liquidus, inside the pool, not on its
  boundary. w@1585, the model's real fusion boundary, was 7.678-7.777 mm from 1.0 s on. It was
  still creeping (+0.10 mm over the last 0.5 s, about +0.02 mm per 0.1 s; inside the ±0.12 target
  band) and was healthy when the run was killed.
- **Fault 2, a single-sample threshold** on a metric with ~0.3-0.46 mm write-to-write scatter.
- **CORRECTED provenance of the threshold.** The tripwire was not inherited from a 2026-12-07
  decision. It was set on 2026-12-10, for this H13 production run (user's launch instruction,
  tool commit 83b29e7). Its 5.5 mm was calibrated on run 1's 6.77 mm at 1.5 s, and run 1 was the
  all-AISI-1040 case, where 1745 K was the metal's own solidus. So the substance stands: the
  threshold's reference value came from a different material. Keeping the isotherm at 1745 K was
  a decision (sec. 8.3); calibrating the threshold on a 1040 run was an oversight.

**2B. 4.64 vs 4.93 mm at "t = 1.5 s": two different WRITES, not two planes.**
- 4.639 mm is the **t = 1.5 s** write, widest at x = 6.25 mm.
- 4.929 mm is the **t = 1.50208 s** write: the state stopAt writeNow saved 208 steps later,
  widest at x = 6.75 mm.
- Both are measured in the same layer, the top plate layer at z = -0.250 mm.
- **The tripwire tested 4.639:** the live loop tests only the write whose time equals TRIP_T = 1.5.

**2C. Convergence at t = 1.50208 s, 1585 K, against the macrograph.**

| | value | macrograph | | state (last 0.5 s, 1.0 -> 1.502 s) |
|---|---|---|---|---|
| width | 7.776 mm | 7.10 | +9.5 % | near-converged: +0.098 mm, about +0.02 per 0.1 s |
| crown | 3.083 mm | 2.76 | +11.7 % | flat over the last two writes (3.082 -> 3.083) but +0.31 over 0.5 s |
| depth | 2.295 mm | 2.80 | -18.0 % | NOT converged: +0.391; per 0.1 s +0.125, +0.125, +0.039, +0.021 at 1.2-1.5 s |
| d/w | 0.295 | 0.394 | -25.1 % | NOT converged: 0.248 -> 0.295 |
| fused area | 13.25 mm² | 10.08 | +31.4 % | NOT converged: 10.97 -> 13.25 |

**CORRECTED:** width is "flat" only to within its target band, not strictly flat since 0.8 s
(7.605 at 0.8 s). The crown is the max over planes, i.e. the top of the drainage pile (2E), not a
bead crown.

Crossing times (linear between writes): width ≈ 0.53 s, fused area ≈ 0.80 s (10.08 exactly at
the 0.8 s write), crown ≈ 0.99 s. All three overshot and kept going. Depth and d/w never crossed.

**Framing (user):** the model is not converging onto the macrograph. It passes through it in three
dimensions and lags in two. This is a SHAPE error, not a size error.

**2D. The deposit is NOT over-predicted: the mass is right, the distribution is wrong.** 17.24 mm²
is the top of a hump, not a bead section. Per plane at 1.50208 s (arc at x = 7.47):

| x | -5.25 | -3.25 | -1.25 | 0.75 | 2.75 | 4.75 | 6.75 |
|---|---|---|---|---|---|---|---|
| A above (mm²) | 9.17 | 15.62 | 17.24 | 15.85 | 11.55 | 7.15 | 2.70 |

**CORRECTED volume:** computed from the 1.50208 s fields, every 0.5 mm plane:
- metal above z = 0 is **163.75 mm³**, 163.71 of it plate-connected;
- net metal added to the domain is 163.50 mm³, and the plate's own metal deficit below z = 0 is
  0.25 mm³;
- the case's own wire rate is wire_volume_rate_m3_s 1.09394e-7 (A_d 13.18 mm² x 8.3 mm/s), so
  1.50208 s owes **164.32 mm³**;
- deposited/expected = **99.65 %**, not ~92 %. The mean section over the 12.47 mm of arc travel is
  **13.13 mm²** (A_d set point 13.18; macrograph 13.43), not 12.4.

The ~154 mm³ estimate came from 7 planes at 2 mm spacing, which miss the tails: metal extends to
x = -7.75 mm, 2.75 mm behind the arc start, and forms a ~2 mm² sheet to x = 9.75 mm, beyond the
arc. There is no uniform bead anywhere along the track.

**2E. Backward drainage persists: the thing to watch.**
- The arc passed x = 4.75 0.327 s before the final write; that plane holds 7.15 mm². It passed
  x = -1.25 1.050 s before; that plane holds 17.24 mm².
- From the 2 mm A(x) stations in the final report, each plane keeps growing for ~0.9-1.0 s after
  the arc leaves it, then SATURATES:
  - x = -4.25 at 13.13 from ~1.0 s;
  - x = -2.25 at 16.82-16.83 from 1.2-1.3 s;
  - x = -0.25 still rising at 1.4 s, 16.83 at 1.5 s.
- So the pile is not growing without bound: it settles at ~16.8-17.2 mm². smoke5's A(x) looked
  flat only because it ran 0.6 s.
- **OPEN QUESTION, not a result.** Where the crown is thick (3.08 mm at x = -1.25) penetration
  @1585 is shallow (1.61 mm); where it is thin (1.21 mm at x = 4.75) it is deep (2.30 mm). A
  thick raft insulating the plate would explain it, but the planes also differ in cooling time
  (1.05 s vs 0.33 s since the arc). Confounded; testing it needs a uniform bead.

### 23.3 The pre-registered r_b correction rule (sec. 7.2) is FALSIFIED: a finding, not a failure

Sec. 7.2 derived, from a conduction threshold-crossing model, d ln w / d ln r_b = +0.651: bigger
r_b, wider pool. The cloud sweep (0.6 s; results/ou7b-cloud-*.section_shape.txt and smoke5)
measured the opposite at every pair:

| widths (mm) | r_b 1.3 | r_b 2.0 | r_b 3.0 | exponent 1.3->2.0 | exponent 2.0->3.0 |
|---|---|---|---|---|---|
| w@1585 | 7.501 | 7.444 | 6.753 | -0.02 | -0.24 |
| w@1745 | 4.889 | 3.766 | 1.844 | -0.61 | -1.76 |
| A fus@1585 (mm²) | 10.26 | 8.34 | 6.26 | | |
| A fus@1745 (mm²) | 4.31 | 2.25 | 0.85 | | |

Mechanism: widening the Gaussian lowers the peak flux faster than it widens the footprint, so
total melting falls (A fus drops at both isotherms) and the pool narrows. The rule was committed
2026-12-07 (116af4e), before any sweep existed. Sec. 7.2 states its own limitation (conduction-only;
melt-pool Peclet ≈ 200). The secant fallback written into 7.2 becomes the correction route.

**THE FIT IS ON HOLD.**
- **Width.** The secant on measured points, with each 0.6 s width scaled by r_b 2.0's 0.6 ->
  1.5 s growth (7.776/7.444 = 1.0446), gives r_b ≈ **2.94 mm** to reach 7.10 at 1585 K.
- **Depth, at that r_b.** r_b 3.0's d/w@1585 is 0.188 at 0.6 s, about 0.260 scaled by r_b 2.0's
  d/w growth (0.295/0.213). That is against r_b 2.0's 0.295 and the macrograph's 0.394.
- **Width and depth respond to r_b in opposite directions,** so one parameter cannot fit both.
- **Check of the scaling (user's request): it is load-bearing.**
  - It assumes the 0.6 -> 1.5 s growth factor does not depend on r_b. Nothing tests that: only
    r_b 2.0 ran past 0.6 s.
  - Unscaled (0.6 s widths), the same secant gives **r_b ≈ 2.50 mm**.
  - So the width-fit r_b is somewhere in 2.5-2.9 mm depending on an untested assumption.
  - Either way it lies in the direction that makes d/w worse.

**r_b is NOT fitted.** The fit is held until the depth mechanism is resolved by cavC-pinned /
cavC-klam plus the converged baseline (sec. 23.5). Fitting now would hide a physical shortfall
inside a parameter that is supposed to be a physical arc radius.

### 23.4 The tripwire, fixed (Part 4): DISABLED for the restart, and off by default

`tools/watch_wfuse.sh` live mode now defaults to `TRIP_W=off`. It is armed only by setting TRIP_W
explicitly, and it then tests the PRIMARY isotherm's w column, which since sec. 23.1 is w@1585.

**Why disabled rather than re-pointed at w@1585:**
- **The test time has already passed.** TRIP_T = 1.5 s, and the restart starts at 1.50208 s,
  so the old 1.5 s test can never apply.
- **Nothing is left for it to catch.** w@1585 is near-converged (7.68-7.78 mm since 1.0 s).
  A threshold derived from it, say 7.0 mm, would only catch a collapse. A collapse shows up first
  in the observables the 2.0 s checkpoint already gates: A above, centroid lag, energy residual.
- **A single-sample threshold is Fault 2 of erratum P1.** Re-arming one, on any column, repeats
  the fault.

The 2.0 s checkpoint (sec. 23.5) is the real gate. DENSE_AT stays 2.49 (writeInterval 0.02 from
2.5 s). New: CHECK_T prints a marker when that write is reconstructed. The end-of-run sentinels
(SENT_RECON, SENT_DONE) must be newer than the watcher's start, so a restarted case's old
`log.reconstructPar` no longer ends the watch at once.

### 23.5 Restart to 3.0 s with a checkpoint at 2.0 s (Part 5)

**Pre-launch checks:**
- **writeControl is `adjustableRunTime`**, but that does NOT protect a restart from an off-grid
  time (Project erratum P2, tested). So the restart goes through `tools/restart_aligned.sh`:
  - stage A runs 1.50208 -> 1.6 s with writeInterval 0.09792 and writes 1.6;
  - stage B restarts from 1.6 with writeInterval 0.1, giving writes at 1.7 ... 3.0 on the
    absolute grid;
  - DENSE_AT 2.49 then lands the 0.02 s writes on 2.5, 2.52, ... (1.6 + k x 0.02).
- **controlDict:** stopAt writeNow -> endTime; startFrom startTime -> latestTime; endTime 3.
- **The arc stays on the plate.** x = -5 + 8.3 t mm is 19.9 mm at 3.0 s. The 0.5 mm core spans
  cell centres -11.75 .. 32.75 mm, and the plate (plateEnds wall) runs to x = 40 mm. That leaves
  ~10 mm of fine mesh ahead of the arc at 3.0 s.
- **Solver binary unchanged:** built 2026-12-10 14:04:15, 31 s after commit 4a019a1 and before
  the original launch, and not rebuilt since (later solver work was built only in scratch HOMEs).
- **Droplet state survives the restart (CORRECTED after launch).** A first draft of
  this section said the owed droplet volume was lost on restart. That was WRONG.
  `<time>/uniform/dropletState` (syncDropletState.H) carries dropOwed, dropImpactEnd and
  dropNum, and the restart log reads "Droplet state: restored from 1.50208/uniform/dropletState".
  dropOwed = 8.185e-10 m³ = 0.82 mm³ (0.29 droplet), dropNum 58. That equals expected minus
  placed, 164.32 - 163.50 mm³: the solver debits the volume actually placed. No artefact.

**Checkpoint at t = 2.0 s (user).** Report:
- width, depth, d/w and fused area at 1585 and 1745 K, each with its increment per 0.1 s over
  the last 0.5 s;
- the full per-plane A(x) and crown profile, and whether the x ≈ -1.25 pile has grown, spread or
  stabilised;
- total deposited volume against the case's wire rate;
- energy residual and iteration-cap hits.

STOP and report instead of continuing if any of these holds:
- any plane's A above > ~20 mm²;
- deposit centroid lag > 2.5 mm;
- energy residual outside -2.5 .. -3.5 %.

Otherwise continue to 3.0 s.

### 23.6 PRE-REGISTERED ACCEPTANCE CRITERION (user, 2026-12-11), written before the cavC-pinned / cavC-klam results

> **2026-12-19 (user): the Phase 3 gate is FINALISED as "two or more misses → do not proceed"; 0 misses = validated, 1 miss = proceed with the miss documented (never "validated"). Sec. 23.24. Made after results were seen; the Erratum 18 bound reading stays open.**

> **2026-12-19 (user, sec. 23.25): PENETRATION is counted at the LIQUIDUS, 1725 K** (width, d/w stay at 1585 K). Bar and target unchanged, so it is not like-for-like with Ou's solidus contour (disclosed). Every completed run now has ≥ 2 definite misses.

**The model is validated when its error against the Ou 2018 Fig. 7b macrograph is SMALLER than
Ou's own computed section's error, on EVERY metric.** It is measured at 1585 K (sec. 23.1), on a
CONVERGED run.

**Bars to beat** (Ou's computed section vs the macrograph), verified against sec. 8.1 (Ou's
curve re-measured 2026-12-08), sec. 17 and `ou-erratum7-computed-vs-experimental.md`:

| metric | Ou computed | macrograph | Ou's error = the bar | source |
|---|---|---|---|---|
| width | ~~7.73~~ **7.66** mm (surface) | 7.42 (sec. 8) / 7.40 (user, current) | ~~+4.2 % / +4.5 %~~ **+3.2 %** | ~~sec. 8.1~~ Erratum 7 / sec. 8.1 |
| penetration | ~~3.37~~ **3.12** mm | 2.80 (LOWER BOUND, Erratum 18) | ~~+20.4 %~~ **+11.4 %** | ~~sec. 8.1~~ Erratum 7 / sec. 8.1 |
| crown | ~~3.47~~ **2.69** mm | 2.76 | ~~+25.7 %~~ **−2.5 %** (bar 2.5 %) | ~~sec. 8.1 table~~ Erratum 7 / sec. 17 |
| deposit area | ~~15.40~~ **15.30** mm² | 13.43 | ~~+14.7 %~~ **+13.9 %** | ~~sec. 8.1~~ Erratum 7 / sec. 8.1 |
| ~~fused area below plate~~ (DROPPED as a criterion 2026-12-13 01:41; disclosed only) | 12.60 mm² | 10.08 (LOWER BOUND, Erratum 18) | ~~**+25 %** (unchanged)~~ | sec. 17 |
| d/w (derived) | ~~0.436 (3.37/7.73)~~ **0.4073 (3.12/7.66)** | 0.3774 (2.80/7.42, same plane) | ~~+15.5 %~~ **+7.9 %** | derived |

> **BARS RE-DERIVED 2026-12-13 01:13 (+06), user. This happened BEFORE the r_b 3.0 run's 2.0 s
> checkpoint.**
> - **Every bar is (Erratum 7 computed) / (sec. 8.1 or sec. 17 macrograph) − 1**: 7.66/7.42 = +3.2 %,
>   3.12/2.80 = +11.4 %, 2.69/2.76 = −2.5 %, 15.30/13.43 = +13.9 %, 12.60/10.08 = +25 %,
>   (3.12/7.66)/(2.80/7.42) = 0.4073/0.3774 = +7.9 %.
> - **Cause:** sec. 8.1 mis-measured Ou's computed crown and penetration (Project erratum P3).
> - **Adopted source rule:** the computed half comes from Erratum 7 (native 300 ppi extraction,
>   independently confirmed within 1.1 %). The macrograph half comes from sec. 8.1 / sec. 17 (137.7 px/mm).
> - **EVERY bar tightened or stayed the same (fused area); none loosened.** That direction makes a
>   pass HARDER, which is the evidence that this is a measurement correction and not bar-fitting.
> - **Width 3.2 % follows this section's own principle** of taking the strictest available reading:
>   7.66 against 7.42, not 7.40 (+3.5 %) or Erratum 7's 7.30 (+4.9 %).
> - **What had been read from `cases/ou-steel/ou7b-H13enh-rb3-prod` when this was written:**
>   - the live watcher's rows at 0.1-0.9 s, read 2026-12-12 ~23:35; one value (A above 14.33 mm² at
>     0.9 s) was copied into STATUS.md;
>   - its watcher and stop-guard files exist (since launch).
>   - At 0.9 s the arc was at x = 2.47 mm, short of the x = 10 measurement plane. These are live
>     transients, not envelopes. No midpoint, checkpoint or end number exists, and none informed
>     this correction.
> - **No decision is reversed.** Both completed runs already failed sec. 23.11's "two or more miss"
>   rule. Under these bars the misses only deepen: production 2 -> 3 at the midpoint; eta 0.67
>   3 -> 4 at both its sec. 23.9 plane and the midpoint.

> **FUSED AREA AND FILL FACTOR DROPPED AS CRITERIA (2026-12-13 01:41 (+06), user decision).**
> - The criterion is now FIVE metrics: width, penetration, crown, deposit area and d/w. The fused-area
>   row above stays visible but is no longer a bar.
> - **The fill factor A/(w d) was never a criterion** (it had no bar). It is now explicitly excluded
>   as well.
> - Both are still REPORTED in every result, as disclosure. `tools/section_shape.py` still prints a
>   fused-area PASS/FAIL; that line is not part of the criterion.
> - **Recorded honestly: this was decided AFTER the results were seen.** Visible at the time:
>   - every completed run's midpoint values (r_b 2.0 fused area +60.6 %, eta 0.67 -0.9 %, run 1 -22.0 %);
>   - the r_b 3.0 run's 1.1 s diagnostic at x = -0.5 (fused area -17.4 %, not final, not x = 10).
>   - No r_b 3.0 value at x = 10, at the 2.0 s checkpoint or at the end existed.
> - The user stated no reason. Context, recorded but NOT attributed as the reason:
>   - Erratum 18 makes 10.08 (and so 0.507) a lower bound.
>   - The same applies to penetration 2.80 and d/w 0.394, which STAY as criteria.
> - **Effect on completed runs (bars of 01:13): no decision reversed.**
>   - midpoint misses: r_b 2.0 3 -> 2 (width, penetration); eta 0.67 4 -> 4; run 1 5 -> 5;
>   - eta 0.67 at its sec. 23.9 plane: 4 -> 4.
>   - Both completed runs still fail "two or more miss".
> - The fill factor (0.64-0.73 against <= 0.507) remains the documented shape failure, reported beside
>   every result.

**CORRECTIONS to the user's statement:**
- **Width +4.5 %** is Ou's 7.73 against 7.40. Against sec. 8's 7.42 it is +4.2 %, and the original
  Erratum 7 reading was +5 % (7.66/7.30). The bar is the smallest of these, ~~**+4.2 %**~~: stricter,
  and adopted. **2026-12-13: now +3.2 % (Erratum 7's 7.66 against 7.42), by the same principle.**
- **"Ou d/w 0.454"** divides Ou's depth by the macrograph's width (3.37/7.42). Ou's own d/w is
  ~~0.436 (3.37/7.73), +15.5 %~~ **0.407 (3.12/7.66), +7.9 % (2026-12-13, Erratum 7)** against the
  macrograph at the same plane. ~~The bar is +15 % either way.~~
  So at the 0.25 mm plane (macrograph 0.394) the model needs ~~**0.335 < d/w < 0.453**~~
  **0.363 < d/w < 0.425** (0.394 × (1 ± 0.0794); re-derived 2026-12-13 01:13 (+06), above).
- Ou's widths are at the plate surface; the model's is at the 0.25 mm plane against 7.10. Each is
  compared like-for-like with the macrograph.

**Standing position** (production, t = 1.50208 s, 1585 K). It is NOT converged: depth, d/w and
fused area are still rising (sec. 23.2), so this is provisional, not a verdict.

| metric | model | error | bar | |
|---|---|---|---|---|
| crown | 3.083 mm | +11.7 % | 25.7 % | PASS (it is the top of the drainage pile) |
| deposit area, mean section over the travel | 13.13 mm² | -2.2 % | 14.7 % | PASS on mass |
| deposit area, at the pile (x = -1.25) | 17.24 mm² | +28.4 % | 14.7 % | FAIL as a section |
| penetration | 2.295 mm widest plane (2.340 deepest column) | -18.0 % (-16.4 %) | 20.4 % | PASS, thin, still rising |
| width | 7.776 mm | +9.5 % | 4.2 % | FAIL |
| fused area | 13.25 mm² | +31.4 % | 25 % | FAIL, rising |
| d/w | 0.295 | -25.1 % | 15.5 % | FAIL |

**CORRECTIONS:**
- **Deposit area is not "-8 %".** That came from the 12.4 mm² mean section, which sec. 23.2
  corrects to 13.13. The macrograph is ONE steady section, and the model has no steady section:
  planes run from 7.15 to 17.24 mm². So the mean passes and the pile fails, and the metric is
  strictly undetermined until a uniform bead exists.
- **Penetration is -18.0 % (widest plane) or -16.4 % (deepest column), not -14 %.**
- **The user's list omitted d/w: FAIL at -25.1 %.**

**No r_b satisfies the criterion (user's claim; checked independently).** The method:
- take the cloud sweep's 0.6 s values at 1585 K for r_b 1.3 / 2.0 / 3.0;
- scale each to the converged state with r_b 2.0's 0.6 -> 1.502 s growth factors (width x1.0446,
  depth x1.4470, fused area x1.5887; the user's method, extended to depth and area);
- interpolate linearly in r_b within the swept 1.3-3.0 mm.

| bar | r_b that passes, scaled | r_b that passes, unscaled 0.6 s |
|---|---|---|
| width < 4.5 % | >= 2.49 | 2.04-2.96 |
| fused area < 25 % | >= 2.20 | <= 2.37 |
| penetration < 20 % | <= 2.12 | none |
| d/w < 15 % | <= 1.43 | none |
| ALL | **none** | **none** |

- **The user's arithmetic holds:** 2.49 / 2.20 / 2.12 are reproduced. Width and depth are
  mutually exclusive, and d/w makes it worse: it needs r_b <= 1.43 against width's >= 2.49.
- **The conclusion does not depend on the scaling:** unscaled, no r_b passes either.
- **The scaling is untested, and the margin is a few percent.** Only r_b 2.0 ran past 0.6 s. At
  r_b 2.3 (between 2.12 and 2.49) the scaled values are width 7.559 (+6.5 %) and depth 2.156
  (-23.0 %). Both would pass only if, at r_b 2.3, the width growth factor were >= 1.9 % lower and
  the depth growth factor >= 3.9 % higher than at r_b 2.0. That is not excluded by data, but
  nothing suggests it, and d/w (<= 1.43) is out of reach in any case.

**Consequence.** The criterion requires a PHYSICS change that raises d/w, not a parameter fit.
cavC-pinned (heat 1.05 mm deeper) and cavC-klam (laminar k) are the live candidates. Neither
can pass at 0.6 s, which is not converged. Their job is to show which one moves d/w OFF the
r_b = 2 line (sec. 8.4 of `cavity-source-design.md`); a converged run of the winner then
decides the criterion.

**Restart verified (2026-12-11 05:47).** Stage A ran 1.50208 -> 1.6 s in 49.4 min and wrote
**1.6** exactly. Stage B started at 05:44:53 (writeInterval 0.1, endTime 3). No FATAL or signal.
- **Energy residual -2.92 % at 1.6 s** (-2.94 % at 1.50208). The restart interval added -9.2 J in
  0.098 s, the pre-stop rate (about -10 J per 0.1 s): NO JUMP.
- **1.6 s headline at 1585 K:** w 7.781, d 2.308, d/w 0.297, A fus 13.54 mm², crown 3.081;
  A above max 17.24 mm² still at x = -1.25 (pile unchanged).

### 23.7 cavC-pinned / cavC-klam at 0.6 s against sec. 23.6 (2026-12-11)

Full table: `cavity-source-design.md` sec. 8.6.
- **pinned moves d/w OFF the r_b = 2 line upward**, by +0.10 at 1745 K; at 1585 K, d/w
  0.300 against cavC's 0.235. Width falls (7.523 -> 7.100 at 1585) and depth rises (1.767 ->
  2.127). That is the physics change sec. 23.6 asked for. The energy residual is -0.04 %.
- **klam moves off the line DOWNWARD** (-0.04). It is rejected: shallower at 1585 K
  (1.190), A fus 6.23, plate peak 2190 K.
- **The criterion is UNDECIDED:** 0.6 s is not converged. The likely failing metric for
  pinned is fused area (an illustrative scaling gives +60 %). The next step is a converged
  pinned run. That needs either the user's confirmation for cloud vCPU-h (about 104 for
  3.0 s at 0.15 s/step, against about 167 left), or the local machine, which needs the
  solver rebuilt at ec0d217 (the installed binary is 4a019a1; ec0d217 only adds an optional
  key).


### 23.8 2.0 s CHECKPOINT (2026-12-11 09:09): all three gates PASS, the run continues to 3.0 s

| gate | limit | at 2.0 s | |
|---|---|---|---|
| max A above, any plane | ~20 mm² | 17.24 (x = -1.25, unchanged since 1.502 s) | PASS |
| deposit centroid lag | 2.5 mm | +1.82 mm | PASS |
| energy residual | -2.5 .. -3.5 % | -2.93 % | PASS |

- **The centroid lag** (`deposit_area.py`) went +1.43 (1.5 s), 1.49, 1.68, 1.74, 1.79, +1.82 mm.
  It is still rising but decelerating: +0.19, +0.06, +0.05, +0.03 per 0.1 s.
- **The residual** has held at -2.92 to -2.94 % for every write since 1.5 s.
- **Latent-corrector passes, 1.50208-2.014 s:** 50 888 steps at <= 7, 271 at 8-20 and 8 above 20.
  ONE step hit the 151-pass cap, at 1.88668 s: a constant max residual of 0.146, the same
  one-cell 2-cycle as the four pre-0.15 s hits (sec. 21). There is no energy jump at the next
  write.

**Headline** (widest plane at each isotherm; `section_shape.py`). Increments are per 0.1 s
over 1.5 -> 2.0 s, from the on-grid 1.5 s write.

| | 1.5 s | 2.0 s | per 0.1 s |
|---|---|---|---|
| w@1585 | 7.777 | 7.794 | +0.003 |
| d@1585 (widest plane) | 2.294 | 2.408 | +0.023 |
| d/w@1585 | 0.295 | 0.309 | +0.003 |
| A fus@1585 (current; envelope 14.75) | 13.25 | 14.38 | +0.23 |
| w@1745 | 4.639 | 4.927 | +0.058 |
| d@1745 | 1.045 | 1.234 | +0.038 |
| d/w@1745 | 0.225 | 0.250 | +0.005 |
| A fus@1745 | 3.80 | 4.50 | +0.14 |

The 1745 K values are noisy write to write: the 1.50208 write gave 4.929 / 1.305 / 0.265 /
4.58. Use the trend, not a single write.

**THE DEEPEST 1585 K PLANE IS NOT THE WIDEST ONE, and it is still deepening.** The
per-plane tables at each write give the maximum d@1585 as 2.340 (1.502 s, x = 2.75), 2.497,
2.593, 2.689, then **2.762 at 2.0 s, x = 5.25**. That is +0.084 per 0.1 s, not decelerating,
and it sits 4.7 -> 6.35 mm behind the arc. The headline d (2.408) is taken at the widest plane,
2.85 mm behind the arc. Behind the arc the 1585 K isotherm runs about 10 mm long, to its
maximum depth. The macrograph's penetration is the deepest point of the final fusion
boundary, so **for sec. 23.6 penetration must be read as the per-plane maximum (an envelope)**.
That is currently 2.762, -1.4 % against 2.80, and still rising. d/w at that plane is
0.382 (w 7.223). The earlier -18 % (sec. 23.6, 1.502 s) used the widest-plane depth and
understated the depth. The criterion's metrics must be measured on the FINAL (cold) section,
where width, depth and area are each the envelope. section_shape.py has an envelope for
A fus only. A depth/width envelope is needed before the criterion is judged.

**Deposit:**
- **Volume:** 217.0 mm³ against 109.394 x 2.0 = 218.79 mm³ of wire (99.2 %). Over 1.5 -> 2.0 s,
  53.5 mm³ was added against 54.7 expected; the difference is airborne or owed droplets.
- **A(x) at 2.0 s, every 0.5 mm from x = -4.75:** 11.20 13.13 14.63 15.62 16.33 16.83 17.17
  17.24 17.14 16.85 16.60 16.28 15.97 15.63 15.35 15.00 14.73 14.46 14.24 13.74 13.37 12.46
  11.51 10.25 9.24 8.08 7.28 6.31 5.27 4.27 3.41 2.54 1.82 (the arc is at 11.60).
- **The pile at x = -1.25 has STABILISED.** It reads 17.24 at both 1.502 and 2.0 s, and every
  plane from -4.75 to -0.25 is within 0.02 mm². It has neither grown nor spread: it is frozen.
- **The bead laid since 1.5 s descends from the pile toward A_d.** Planes 0.75 -> 5.25 went from
  15.85 -> 6.18 to 16.28 -> 13.37, i.e. 1.24 -> 1.01 A_d at the last fully solid planes.
- **Crown:** 3.078 at the pile, 2.683 at x = 4.75, 2.591 at 5.25 (macrograph 2.76).
  Files: `results/ou7b-H13enh-prod.{section_shape.t2p0,deposit_area.t1p5-2p0,energy_audit.LATENT-alpha.t2p0}.txt`.

### 23.9 PRE-REGISTERED MEASUREMENT PROTOCOL (user, 2026-12-11), written BEFORE the 3.0 s write

**Timestamp.** Written 2026-12-11 12:55 +06. At that time the production run was at model time
t = 2.448 s, the last write was 2.4 s, and the 3.0 s write was about 4.5 h away. This applies to
every acceptance-criterion number (sec. 23.6) from this run and from any later converged run.

**Rationale.** Ou's macrograph is:
- (i) a TIME ENVELOPE: the furthest melting ever reached, not a live contour;
- (ii) cut in the QUASI-STEADY part of the track;
- (iii) a SINGLE section, so width, depth and area must share one plane.

**Evidence from this run** (verified against `results/ou7b-H13enh-prod.watch-final.txt`, whose
per-plane table is the 1.50208 s write, and `.section_shape.t2p0.txt`):
- **(i) The live contour under-reports the fusion boundary.** At x = 0.75 the live 1585 K width
  fell from 6.882 to 5.273 mm between t = 1.50208 and 2.0 s as the section froze (-23.4 %). The
  full envelope there is 7.682 mm, from the t = 1.0 s write: the live 2.0 s contour is 31 % below
  it, and even the 1.50208 s value was already 10 % below.
- **(iii) Ratios must come from one plane.** At x = 5.25 the one-plane live d/w is 0.382.
  CORRECTION: the user's version said "taking depth from the deepest plane and width from the
  widest gives 0.309". It does not. 0.309 is the widest plane's OWN ratio (x = 8.75, 2.408/7.794).
  Mixing planes (deepest 2.762 / widest 7.794) gives 0.354.

**The d/w numbers. Record them so the wrong one is not carried forward:**

| d/w | what | status |
|---|---|---|
| 0.394 | Ou's macrograph | THE TARGET |
| 0.309 | model, live contour, widest plane (x = 8.75), at 2.0 s | the headline; UNDERSTATES |
| 0.382 | model, live contour, x = 5.25, at 2.0 s | OVERSTATES: a shrunk width divided by a near-peak depth |
| 0.345-0.361 (~0.355) | model, 2-point envelope (1.50208 and 2.0 s), x = 3.75-6.25 | user's estimate, -10 % |
| 0.345-0.355 | model, FULL envelope (all writes, `--protocol`), x = 3.75-6.25 | best current estimate; provisional |

- **Why 0.382 overstates.** Behind the arc the width is already shrinking while the depth is
  still growing. At x = 4.25, over 1.50208 -> 2.0 s, the width went 7.758 -> 6.874 while the
  depth went 2.315 -> 2.731 (verified).
- **Why the full envelope reads lower than the 2-point one.** Its widths come from earlier writes
  (wE 7.750-7.794) and are larger.
- **These planes are NOT final.** Their depth envelopes grew 6.5-13.9 % over the last 0.3 s, so
  ~0.355 is a LOWER BOUND for those planes. It is superseded by the protocol value.

**ENVELOPE (definition).**
- **Width, depth and fused area at isotherm K** come from the cell-wise maximum T over every saved
  write up to t: the metal cells' max T, the same field as section_shape's 'env' column.
  - Width is at the top plate layer (z = -0.25 mm), as the 7.10 target is.
  - Depth is the deepest point of the K contour of that field, in the plane.
  - A lower bound on the true peak: writes are 0.1 s (0.83 mm of travel) apart, 0.02 s after 2.49 s.
- **Crown and deposit area** are the maximum over writes of each plane's live value. The deposit
  settles about 8-9 mm behind the arc: A above at x = 1.75 has been unchanged since 1.8 s, and at
  2.75 it rose only +0.01 between 1.9 and 2.0 s. There, max-over-writes equals the final
  section. The tool prints live and envelope side by side; if they differ by more than 2 % at the
  measurement plane, both are reported and the difference is flagged.
- **d/w = dE/wE and dilution = AE/(A above E + AE)**, both in the measurement plane.

**TIME RULE: depth governs.** A plane is FINAL when its depth envelope at 1585 K grew less than
1 % over the last 0.3 s. The comparison is with the latest write at or before t - 0.3 s: three
writes at 0.1 s spacing.
- **Depth is the gate, not width or area.** The surface cools first while heat keeps diffusing
  downward, so width turns over long before depth. At x = 4.25 at t = 2.0 s the width has turned
  over while the depth is still rising.
- **Full solidification is neither required nor reachable here.** It needs about 20 mm of travel
  past the plane (Ou's L_AB for H13 is 20.7 mm), and the whole 3.0 s run is 19.9 mm of travel.
  The fusion line in a macrograph is written at the thermal peak, not at the freeze.

**Peak passage: the user's estimate, checked independently** (`--protocol` at 2.0 s, live
contour at 1585 K, resolution one write = 0.83 mm):
- **Width peaks 2.4-3.2 mm behind the arc**, at every plane from 0.25 to 8.25. CORRECTION: not
  9-11 mm.
- **Depth peaks 6.4-8.0 mm behind the arc** at planes 0.25-3.25, and the lag GROWS with x: 6.37 at
  x = 0.25, 8.02 at 2.75. Planes x >= 3.75 are still rising at 2.0 s (>= 7.85 mm behind).
- **FINAL (the time rule) is reached about 9.5-10 mm behind the arc.** x = 1.75 is final at 9.85
  mm behind; x = 2.25 at 9.35 mm grew 1.09 %. The user's "9-11 mm" matches this FINALITY
  distance, not the peak. The user's two data points are right: x = 0.75 had turned over by
  10.9 mm, and x = 4.25 (depth) had not by 7.4 mm.
- **The usable window at 3.0 s (arc at 19.9) is NOT [5, 11] as given.**
  - Upper end: x <= 19.9 - (finality distance), about 10 if it stays near 10 mm. But the
    depth-peak lag grew 1.65 mm over 2.5 mm of x. If that continues, the upper end falls toward
    about 8.
  - Lower end: set by the 2 % flatness, not by x >= 0. The final planes at 2.0 s have A fus
    envelopes rising 11.57 -> 12.73 mm² over x = 0.25-1.75 (+10 % in 1.5 mm; start transient).
  - Estimate: x in about [3-5, 8-10]. The 2 % flatness, not the window length, is the binding
    test.
  - Precedent: run 1 (AISI1040, 3.6 s, gate 1745) has final planes over x = 0-21.9 and still NO
    2 % interval. A null result is a live possibility.

**PLANE RULE.**
- **Candidates:** FINAL planes (the time rule) with centre x >= 0 and centre <= arc - 3 mm.
  x < 0 is excluded: the start transient, cold plate and drainage pile at x = -1.25.
- **Interval:** the LONGEST run of mesh-adjacent candidates whose outermost centres are >= 3 mm
  apart (at least 7 planes at 0.5 mm), over which the 1585 K fused-area envelope varies by
  <= 2 %, i.e. (max - min)/mean.
- **Ties:** the smaller variation first, then the run farther from the arc.
- **Measurement plane:** the interval's centre plane. With an even count, the central plane
  farther from the arc. Never an average of planes.
- **Uncertainty:** each metric's min-max over the interval.
- The arc - 3 mm exclusion is never binding in practice: finality is about 10 mm behind the arc.

**METRICS.** Width, penetration, fused area, crown, deposit area, d/w and dilution, all as
envelopes, all from that single plane. They are measured at 1585 K, with 1745 K reported
alongside and never fitted. They are scored against sec. 23.6's bars.

**NULL RESULT CLAUSE.**
- If no interval satisfies the plane rule at 3.0 s, extend to 3.614 s and re-test. The arc is then
  at x = 25.0 mm, inside the 0.5 mm core (to 32.75) and the plate (to 40).
- CORRECTION: 3.614 s is 7b's planned endTime from sec. 6 (run 1 ran to it). It is not in
  CLAUDE.md.
- The extension is a restart from the on-grid 3.0 s write. The machine's allocation (production
  vs cavC-pinned, sec. 23.7) is the user's call, so it is launched on the user's go.
- If there is still no interval: record that the run does not reach quasi-steady state in the
  available track, and that the acceptance criterion cannot be judged on it. Publish the
  envelope-vs-x curve instead of choosing a plane. An extrapolated asymptote may be reported as a
  diagnostic, never as a criterion value.

**TOOL.** `python3 tools/section_shape.py --protocol[=1585] [--table=t] CASE`. It is a new option,
so the default output and the watcher's calls are unchanged. Verified before the 3.0 s write:
- **Default output** at 2.0 s is identical to the committed `section_shape.t2p0.txt`.
- **The envelope is >= the snapshot maxima:** x = 4.25 gives wE 7.764 >= 7.758 and dE 2.732 >= 2.731;
  x = 0.75 gives wE 7.682 >= 6.882.
- **AE equals the existing 'Afus env' column** at every plane (14.39 at 4.25, 14.57 at 4.75, ...).
- **The success path was exercised** on run 1 with a scratch copy at 10 % tolerance: an 11-plane
  interval and its centre-plane metrics with ranges. The tool keeps the pre-registered 2 %.
- **At 2.0 s the protocol gives NO INTERVAL:** the final candidates are only x = 0.25-1.75. That is
  expected mid-run and is not a verdict.

`results/ou7b-H13enh-prod.protocol.t2p0.txt`.

**CORRECTING THE RECORD: crown and deposit area.**
- **The user is right that the headline is pinned to the pile.** Since t = 1.4 s the headline max
  has sat on the solidified pile at x = -1.25. Crown read 3.082, 3.083, 3.083, 3.081, 3.080,
  3.079, 3.079 and 3.078 over eight writes (1.4 to 2.0 s, including 1.50208): within 0.005, not
  exactly unchanged. A above read 17.24 at all eight. It stopped tracking the bead being laid.
  At x = 4.75 the crown went 1.206 -> 2.683 mm and A above 7.15 -> 13.73 mm² (over 1.50208 -> 2.0
  s, not 1.4 -> 2.0).
- **Sec. 23.6 implied convergence; sec. 23.8 did not.** Sec. 23.6 listed only depth, d/w and fused
  area as still rising, and scored crown PASS. Sec. 23.8 called the PILE stabilised, which is
  true for the pile, but quoted no converged bead crown.
- **Both 23.6 rows (crown PASS, deposit area) are SUPERSEDED:** undetermined until the protocol
  plane exists.

**THE FIX: report crown and A above at a STATED DISTANCE BEHIND THE ARC, 10 mm** (the nearest
plane). This is for the live diagnostic only; the criterion uses the protocol's plane.
- Excluding the first 5 mm (x < 0) does not work. The pile's flank runs past x = 0: the max over
  x in [0, arc] at 2.0 s is crown 3.046 / A 16.60 at x = 0.25, still the pile.
- Why 10 mm: the deposit section settles 8-9 mm behind the arc (above), and depth finality is
  about 10 mm.
- **Restated at 2.0 s** (x = 1.75, 9.85 mm behind): **crown 2.973 mm (+7.7 % vs 2.76) and A above
  15.63 mm² (+16.4 % vs 13.43).** Both still sit in the drainage-affected start region
  (A > A_d). This is a reading, not a converged value.
- `--protocol` prints both this and the pile-pinned headline.

**THE DEPOSIT ARITHMETIC, resolved.**
- **The user's 9.90 mm² mixes two times.** It is 164.32 mm³ (the wire volume at 1.502 s) / 16.6 mm
  (the travel at 2.0 s). At the same time the quotient is A_d by construction (wire_volume_rate =
  A_d x U_S): 164.32/12.47 = 13.18, and 218.79/16.6 = 13.18 mm².
- **Wire-fed section pi r_w² w_f / U, with r_w = 0.6 mm:**
  - the case's w_f of 96.7 mm/s gives **13.18 mm²**. That w_f was set FROM the macrograph's
    A_d: sec. 6, implied w_f 95.8-97.6.
  - Ou Table 2's 68 mm/s would give **9.27 mm²**. Table 2's feed does not match its own deposit
    (sec. 6; the Erratum 5 class).
- **Bead length at h > 0.2 mm** (the adopted criterion) at 2.0 s: x = -7.25 .. 13.75 (plane
  centres), **21.5 mm** cell-inclusive. The mean section over it is 216.86/21.5 = **10.09 mm²**
  (h > 0.1: 22.0 mm, 9.86; h > 0.5: 17.5 mm, 12.39). The volume above z = 0 is 217.00 mm³, or
  216.86 plate-connected, against 218.79 fed.
- **Where the discrepancy sits: all three numbers are right, and they measure different things.**
  - **(a) The bead is 4.9 mm longer than the travel.** It starts 2.25 mm behind the arc start
    (-7.5 vs -5, from backward spread and drainage) and runs a thin front (h 0.2-0.4 mm) 2.4 mm
    past the arc. A length-mean therefore dilutes A_d by 16.6/21.5.
  - **(b) 16.3 mm² at x = 0.75 is +24 % over A_d because metal drained BACKWARD.** The planes with
    A > A_d (x = -4.75 .. 5.25) hold 23.4 mm³ of excess. It is balanced by the thin tail before
    -4.75 and the unfilled front ramp.
  - **(c) 13.43 (macrograph, sec. 8.1) vs 13.18 (case set point, the middle of sec. 6's
    13.06-13.30)** is 1.9 %: two readings of the same photograph.
  - The model can be compared with the macrograph only at a plane where A has settled to a
    plateau. That is exactly what the plane rule demands.

### 23.10 3.0 s RESULT under the pre-registered protocol (2026-12-11 18:00): NO INTERVAL, null clause step 1

The run reached 3.0 s at 17:36 (stage B exit 0, reconstructPar exit 0). `section_shape.py --protocol`
applied to all writes from t = 0, unchanged since e66d13b. Output:
`results/ou7b-H13enh-prod.protocol.t3p0.txt`.

**Run health.**
- Energy residual is **-2.95 %** at 3.0 s, flat since 2.0 s (-2.93 %).
  `results/ou7b-H13enh-prod.energy_audit.LATENT-alpha.t3p0.txt`.
- Deposit is 326.75 mm³ above z = 0.
- The latent corrector hit its cap of 151 passes **twice** since the restart, at 1.88668 and
  2.01622 s, each in a single step.

**Time rule.** Planes are final at x = -5.25 .. 8.75. That is 11.15 mm or more behind the arc, which
sits at x = 19.90. The x = 9.25 plane, 10.65 mm behind, is still growing at 1.61 % per 0.3 s.

**Depth peak passage.** The lag behind the arc when the live depth peaks keeps lengthening: 6.4 mm
at x = 0.25, 9.0 mm at x = 7, 9.3 mm at x = 10. The width lag stays at 2.5-3.2 mm.

**PLANE RULE: NO INTERVAL.**
- Candidates are the final planes at x = 0.25 .. 8.75.
- The fused-area envelope at 1585 K rises monotonically across all of them, from 11.57 to
  15.95 mm².
- The flattest window of 3 mm or more is x = 5.75 .. 8.75, which varies by **5.5 %**. The rule
  needs 2 %.
- The rise is slowing. Per 0.5 mm, A fus grows by 0.47 at x = 0.25, 0.25 at x = 4.75 and 0.10 at
  x = 8.75.
- **Per the null clause, the next step is to extend the run to 3.614 s** (arc at x = 25.0). At the
  current finality lag, the final planes would then reach about x = 13.5-14.

**Diagnostics at the last final plane, x = 8.75 (NOT a verdict; sec. 23.9 forbids one).**
(CORRECTED 2026-12-11, in bef171e at 19:20. The width row first read +5.0 % against 7.42 mm, which is the plate-surface
macrograph width. The model's width is measured at the 0.25 mm plane, whose target is 7.10 mm, the
same target sec. 23.6 uses: 7.794 is **+9.8 %**, a FAIL against the 4.2 % bar. The other rows already
used the right targets.)

| metric | envelope | macrograph | error | Ou's bar |
|---|---|---|---|---|
| width | 7.794 | 7.10 | **+9.8 %** | 4.2 % |
| depth | 3.164 | 2.80 | +13.0 % | 20.4 % |
| d/w | 0.406 | 0.394 | +3.0 % | 15.5 % |
| fused area | 15.95 | 10.08 | **+58 %** | 25 % |

- The envelope d/w along the final planes climbs from 0.275 at x = 0.25 and passes 0.394 at
  x ≈ 7.5. The 0.345-0.355 recorded at 2.0 s was the lower bound it was said to be.
- **The fused area is the problem metric, not d/w.** The envelope fused area at 1585 K is
  already 58 % over the macrograph at a plane that is still on a rising curve.
- **Crown / A above at 10 mm behind the arc** (x = 9.75): 2.629 mm (-4.7 %) / 13.06 mm²
  (-2.8 %). The headline max is still the frozen pile, 3.078 / 17.24 at x = -1.25.

**Deposit at h > 0.2 mm.** The bead runs from x = -7.25 to 22.25, **30.0 mm** long, with a mean
section of 10.89 mm². The length-mean dilution of sec. 23.9 still applies.

### 23.11 PRE-REGISTERED: production at eta = 0.67, ONE cloud run (user, 2026-12-11), written BEFORE the bundle exists

**The run.**
- The production case `ou7b-H13enh-rb2-prod` with ONE change: arc efficiency `arc_eta` 0.77 -> 0.67.
- `arc_power_W` must follow: the solver checks it against I U eta - H_d to 0.1 %.
- H_d (1648.209 W) is set by the wire feed and T_d = 2673 K, NOT by eta. If it moves, the build is
  wrong.
- eta enters the solver in one place only, `createFields.H:575`
  (`arcPower_ = ouI*arcU_*arc_eta_ - arcHd_`).
- endTime 3.614 s (7b's original). The protocol found no interval at 3.0 s, so this run gets the
  longest track from the start.
- 8 ranks, simple (8 1 1), solver ec0d217. cavity_source is absent, so the code path is
  bit-identical to production's (cavity-source-design.md sec. 8, 27/27 fields).

**eta = 0.67 is Ou 2018's own value,** used here for a like-for-like comparison with Ou's model. It
is NOT adopted as our physical value. Erratum 8 records that 0.67 sits below every calorimetric
eta in its own citation (Häelsig). **eta = 0.77 remains our value; this run is its sensitivity pair
(pre-registered 2026-12-06) and is reported as such.**

**Rationale (user).**
- Production at 3.0 s fails 2 of 6 criterion metrics, both of which want less melting: width
  +9.8 % (bar 4.2 %) and fused area +58 % (bar 25 %).
- H_d is fixed by the wire feed, so the cut is larger than eta's 13 %.
  - Surface flux: 200 x 22 x eta - 1648.209 = **1739.79 -> 1299.79 W (-25.3 %)**.
  - Melting budget, surface flux + droplet superheat 666.5 W: **2406.3 -> 1966.3 W (-18.3 %)**.
    The superheat is rho Vdot cp_liq (2673 - 1725) with cp_liq 824 J/kg.K, independent of eta.

**Predicted values (user). Arithmetic verified independently, 2026-12-11.**
- Fused area is taken to scale with the melting budget (exponent n = 1).
- Shape is held at the measured values at x = 8.75: d/w 0.406, fill factor A/(w d) 0.647.
- So A/w² = 0.2626, w = sqrt(A / 0.2626) and d = 0.406 w.

| metric | now (0.77), x = 8.75 | predicted (0.67) | macrograph | bar |
|---|---|---|---|---|
| width | 7.794, +9.8 % FAIL | 7.04, -0.8 % | 7.10 +- 0.12 | 4.2 % |
| penetration | 3.164, +13.0 % | 2.86, +2.1 % | 2.80 +- 0.20 | 20.4 % |
| d/w | 0.406, +3.0 % | 0.406, +3.0 % | 0.394 | 15.5 % |
| crown | 2.629, -4.7 % | ~2.60, -5.8 % | 2.76 +- 0.05 | 25.7 % |
| deposit area | 13.06, -2.8 % | ~13.0, -3.2 % | 13.43 | 14.7 % |
| fused area | 15.95, +58.2 % FAIL | 13.0, +29.3 % | 10.08 +- 0.35 | 25 % |

Range on fused area: +20 % to +39 %, central +29 %. It straddles the bar.

**Verification notes (recorded with the prediction, before any result).**
1. **Every number reproduces:**
   - 15.95 x 0.8172 = 13.03 mm² (+29.3 %);
   - w = sqrt(13.03/0.2626) = 7.045 (-0.8 %);
   - d = 2.860 (+2.1 %);
   - at w = 7.10 the fused area is 0.2626 x 7.10² = 13.24 (+31.3 %).
   - The window: width needs w >= 7.10 x 0.958 = 6.802; fused area needs A < 12.60, i.e.
     w < sqrt(12.60/0.2626) = 6.927.
2. **The +20 % .. +39 % range corresponds to A_fus ~ budget^n with n = 1.37 .. 0.64.**
   - At its low end (n = 1.37, +20 %) the width is 6.79 mm (-4.4 %): **the width then fails
     LOW**.
   - Both metrics pass only for n in [1.17, 1.35], i.e. A_fus in [12.14, 12.60] mm², a 3.7 %
     window in fused area.
   - **At the central n = 1 the prediction is "only fused area misses".**
3. **CORRECTION to the fill-factor argument: falling fill factor narrows the window rather than
   widening it.**
   - The quantity that fixes fused area at a given width is A/w² = fill factor x d/w, not the fill
     factor alone.
   - Along the final planes at 3.0 s the fill factor falls (0.676 at x = 4.25, 0.662 at 6.25,
     0.647 at 8.75) because DEPTH grows at nearly fixed width and d/w rises faster
     (0.354 -> 0.380 -> 0.406). A/w² therefore RISES: 0.239 -> 0.251 -> 0.263.
   - The user's 0.640 is x = 10.25, a plane that is NOT yet final. A/w² is 0.267 there, and peaks
     at 0.268 at x = 11.25 (also not final, depth still growing).
   - So the both-pass window is:
     - w in [6.80, 6.93] at A/w² 0.2626;
     - [6.80, 6.87] at 0.268;
     - **closed** at A/w² >= 0.2725.
   - The widening to [6.80, 7.13] needs fill factor 0.61 at FIXED d/w 0.406 (A/w² 0.248). That is
     the opposite of the trend the planes show.
   - The steady-state shape remains the run's main uncertainty, as the user states. The observed
     direction is adverse.
4. **Crown direction.** With the deposit area fixed by the wire feed and the bead narrower, the
   crown more likely RISES, to ~2.9 mm (+5 %) if the bead width scales with the fused width,
   rather than falling to ~2.60. It passes the 25.7 % bar either way.
5. **d/w upper bar.** d/w must stay below 0.453. Along the 3.0 s planes it peaks at 0.419 at
   x = 10.75-11.25 (not final). Not at risk at the predicted shape.

**DECISION RULE (user; recorded now, not after the numbers).**
- **All six pass** -> validated; close the 7b validation.
- **Only fused area misses** -> record as "pre-registered criterion NOT met on fused area; cause:
  fill factor 0.647 vs 0.507". **Not a pass.** The user then decides whether Phase 3 proceeds
  with the bias documented.
- **Two or more miss** -> do not proceed to Phase 3.
- *(2026-12-19, sec. 23.24: FINALISED as the gate; a single miss on any metric now means proceed with the miss documented, which replaces the "user decides" step above.)*
- The numbers are measured by sec. 23.9 exactly as written: envelopes, the time rule on the
  1585 K depth envelope, the plane rule on the fused-area envelope, and the null clause.
- The rule presupposes an interval. Under sec. 23.9 a null result means the criterion cannot be
  judged on the run. The report then gives the envelope-vs-x curve and the fill factor at each
  final plane, with no verdict.
- **No bar or target is adjusted after the result.**
- Reported against the predictions above, with the fill factor at the measurement plane.

**Write schedule.**
- A plain writeInterval of 0.02 s from t = 0, the same interval production used over 2.49-3.614 s,
  where its measured planes were sampled. The envelope is a max over writes, so a coarser grid
  biases it low.
- 181 writes x ~16 MB (compressed ASCII) is ~2.9 GB.
- The platform flattens #include schedules (sec. 21.5), so a single plain interval is the only
  safe form.

**The eta 0.77 reference.** Production continues locally from 3.0 to 3.614 s (sec. 23.9 null
clause, step 1). Started 2026-12-11 19:16 with `tools/restart_aligned.sh`, whose new stage C writes
the off-grid 3.614 s endTime.

**Bundle status (2026-12-11 19:28). Built, verified and uploaded. NOT submitted: waiting for the user's
confirmation.**
- **Build:** `make_cloud_bundle.py --commit=ec0d217 --nproc=8 --only=ou7b-cloud-eta0p67`, commit
  b42a03f.
- **Inputs:** polyMesh and every 0/ field byte-identical to production's. constant/ differs only in
  `arc_eta 0.67` and `arc_power_W 1299.791`.
- **Clean environment:**
  - compile OK;
  - 10 steps on 8 ranks with no deaths;
  - 8 slabs of exactly 22,400 cells;
  - ldd: 0 unresolved.
- **Solver startup print:** Hd = 1648.208783 W (production: identical), and power
  I U eta - Hd = 1299.791217 W.
- **Last write:** the 3.614 s endTime is off the 0.02 s write grid, so the job's last write is
  3.6 s. Compare the two runs at 3.6 s; production writes both 3.6 and 3.614.
- **Cost estimate:** 361,400 steps x 0.155 s/step, from rb1p3/rb3p0's measured 21.4-21.7 vCPU-h per
  0.6 s, plus a 0.1 h compile = 15.7 h wall = **125.3 vCPU-h**.
  - Used so far: 132.96 vCPU-h, the sum over all 8 jobs. That leaves 167.0, and 41.7 after this
    run.
  - Production's own wall-time profile has later steps no slower than early ones: 2.5-2.6 h per
    0.3 s after the first bin.

**SUBMITTED 2026-12-11 21:40:39 (user confirmed): cloudHPC job 95411**, 8 vCPU highcore, regular, estimate
125.3 vCPU-h.

### 23.12 3.614 s RESULT (eta 0.77, 2026-12-12 00:32): NO INTERVAL again -> the criterion CANNOT be judged on this run

**The extension ran cleanly.**
- Stage B (3.0 -> 3.6) and the new stage C (3.6 -> 3.614, writeInterval 0.014) both exited 0, and
  **3.614 s was written**.
- Energy residual: -2.95 % at 3.3 s, -2.96 % at 3.6 s, unchanged.
- One more latent-corrector cap hit, at 3.60994 s.
- Deposit: 394.25 mm³ above z = 0.

**Protocol output.**
- `results/ou7b-H13enh-prod.protocol.t3p614.txt`.
- Also `protocol.t3p6.txt` at the 3.6 s write, which is the common time with the eta 0.67 cloud
  run. The new `--tmax` option produces it; it reproduces `protocol.t3p0.txt` byte for byte with
  `--tmax=3.0`.
- At 3.6 s and 3.614 s every final plane is identical to two decimals. Only the non-final planes
  at x >= 15.25 differ.

**Time rule.** Planes are final at x <= 13.25, i.e. 11.75 mm or more behind the arc (the arc is at
x = 25.0).

**PLANE RULE: NO INTERVAL.**
- The fused-area envelope at 1585 K still rises monotonically over every final plane:
  15.95 mm² at x = 8.75, 16.67 at x = 13.25.
- The flattest window of 3 mm or more is x = 10.25 .. 13.25, at **2.7 %**. The rule needs 2 %.
- The per-0.5 mm rise has stopped decelerating: 0.10 at x = 8.75, then 0.08 at every plane from
  x = 10.25 to 11.75, then 0.06-0.07.
- **The apparent flattening at x = 11-12 in the 3.0 s table (sec. 23.10) was an artefact of planes
  that were not yet final.** Those planes have since grown by 0.05-0.15 mm².
- **NULL CLAUSE, STEP 2 (sec. 23.9): the pre-registered criterion cannot be judged on the eta 0.77
  production run.** The result is the envelope-vs-x curve in the protocol file. Asymptotes are
  diagnostic only.

**Diagnostics at the last final plane, x = 13.25 (NOT a verdict).**

| metric | envelope | macrograph | error | bar |
|---|---|---|---|---|
| width | 7.831 | 7.10 | +10.3 % | 4.2 % |
| depth | 3.399 | 2.80 | **+21.4 %** | 20.4 % |
| d/w | 0.434 | 0.394 | +10.2 % | 15.5 % (< 0.453) |
| fused area | 16.67 | 10.08 | +65.4 % | 25 % |
| crown, 10 mm behind (x = 14.75) | 2.615 | 2.76 | -5.3 % | 25.7 % |
| A above, 10 mm behind | 12.91 | 13.43 | -3.9 % | 14.7 % |

- **The depth envelope keeps growing along the track, by about 0.024 mm per 0.5 mm.**
  - At x = 13.25 it is already past Ou's 20.4 % bar.
  - d/w rises with it: 0.406 at x = 8.75, 0.434 at x = 13.25, and 0.445 on the non-final planes
    at x = 15.25-15.75, which are still growing. **The d/w upper bar of 0.453 is now within
    reach.**
- **On sec. 23.11's prediction:**
  - A/w² rises over the final planes: 0.2626 at x = 8.75, 0.2718 at x = 13.25. That closes the
    both-pass window (width >= 6.80 and fused area < 12.60) to **w in [6.80, 6.81]**, the closure
    that sec. 23.11 note 3 anticipated.
  - At the shape the eta 0.77 run has reached by x = 13.25, no eta can pass width and fused area
    together.
  - This is recorded as an observation. The sec. 23.11 predictions and decision rule stand as
    written. The eta 0.67 run will be read by sec. 23.9 exactly, and a null result there also
    means no verdict.

### 23.13 HEAT-SINK AUDIT of the eta 0.77 production run: DECISION RULE (user, 2026-12-12), written BEFORE any audit number

**The question.**
- The fused-area envelope at 1585 K never plateaus over the final planes (sec. 23.12), while the
  deposit envelope AabE settles at ~13.6 mm².
- Hypothesis: the substrate saturates thermally and preheats itself, so the same arc melts more
  plate further along the track.
- The audit is READ-ONLY on the finished run. No new runs; cloud job 95411 is left alone.

**The tests.**
1. Pre-arc plate temperature against x. At (x, y = 0, z = -2 mm), sampled when the arc was 5 mm
   short of plane x, tabulated against AE@1585(x).
2. Boundary reach:
   - farField / plateEnds temperature, max and area-mean against time;
   - cumulative energy through each patch;
   - fraction of the plate mass above 310 K at 1.0, 2.0, 3.0 and 3.614 s;
   - sqrt(alpha t) at 3.614 s against the domain half-width.
3. Energy ledger at 3.614 s:
   - total in;
   - plate ever melted / never melted (envelope);
   - deposit;
   - radiation and convection;
   - each patch;
   - residual;
   - the mean temperature rise of the never-melted plate, with its history.
4. Preheat calibration: ou7b-cloud-preheat850 against smoke5 at 1585 K and 0.6 s, giving
   mm² of fused area per 100 K of preheat. Does the self-preheat from test 1 explain the +44 %
   (x = 0.25 -> 13.25)?

**DECISION RULE (user, verbatim intent).**
- **Pre-arc temperature rises > 100 K from x = 0 to x = 13, AND correlates with AE(x), AND the preheat
  calibration accounts for most of the +44 %** -> domain saturation CONFIRMED. The next run is a
  graded mesh with a substrate large enough to act as a sink (~2.7x cells, ~3.5 days/run). Not eta,
  not viscosity, not the cavity.
- **Pre-arc temperature rise < 30 K AND boundaries at ambient** -> domain EXCLUDED. The envelope growth
  has another cause and the hypothesis is dead.
- **Anything between, or the calibration explains less than half** -> AMBIGUOUS. Report and stop; do
  not pick.

**Caveats recorded before any number (they do not change the rule).**
- (a) A pre-arc temperature that rises along x is not unique to a finite domain.
  - On a semi-infinite plate the moving-source field also builds toward its quasi-steady
    (Rosenthal) form after the arc starts.
  - A 4 mm plate saturates through its thickness in L²/alpha ~ 2.9 s (production PROVENANCE).
    **The experiment's plate is also 4 mm**, so that part is physical, not a domain artefact.
  - Test 1 can show that self-preheating occurs. Only test 2 (has the heat reached the
    near-adiabatic side and end walls?) can attribute it to the DOMAIN.
  - **No audit can show that removing it would produce a plateau. Only a larger-domain run can.**
- (b) "A substrate large enough to act as a sink" means the EXPERIMENT's plate: 4 mm thick, wider
  in y and longer in x (250 x 150 x 4 mm, Erratum 11). It does not mean Ou's simulated
  320 x 360 x 17 mm. A thicker plate would remove physical through-thickness heating that the
  macrograph contains.

**RESULT (2026-12-12 ~01:45; `tools/heat_sink_audit.py`, `results/ou7b-H13enh-prod.heat_sink_audit.t3p614.txt`).
VERDICT BY THE RULE: AMBIGUOUS. Reported; no next run is picked.**

**Verification.** The audit imports energy_audit.py's stored-energy and loss terms. Its total
residual, -362.0 J = **-2.96 %**, reproduces energy_audit at 3.6-3.614 s.

**Domain facts, corrected against the mesh.**
- The plate is **60 x 30 x 4 mm** (x -20..40, y -15..15), not 56 x 25: 7200 mm³ = **0.0562 kg**.
  The mesh is 112 x 50 x 32 = 179,200 cells.
- The experiment's plate (250 x 150 x 4 mm, 1.170 kg) is **20.8x** heavier, not 27x. Ou's
  simulated plate (320 x 360 x 17 mm, 15.28 kg) is **272x**, not 350x.
- Input by 3.614 s: 12,227.7 J. The nominal I U eta t is 12,244 J.

**Test 1: pre-arc temperature.** Measured at (x, 0, -2 mm) when the arc was 5 mm short of plane x,
interpolated from every write in the arc's frame.

| plane x | 0.25 | 2.25 | 5.25 | 8.75 | 13.25 | (30.0) |
|---|---|---|---|---|---|---|
| T_pre at z = -2 mm (K) | 301.1 | 318.1 | 333.4 | 337.1 | 337.0 | 339.6 |
| AE@1585 (mm²) | 11.57 | 13.09 | 14.90 | 15.95 | 16.67 | - |

- The rise from x = 0 to 13 is **37.3 K**. All of it is the start-up transient: x = 0 -> 5.25, the
  first 0.63 s, as the arc's forward precursor field builds.
- **From x = 5.25 to 13.25 it is +3.6 K**, while AE grows 14.90 -> 16.67 (+1.77 mm², +12 %).
- To x = 30 the plate ahead of the arc stays at 337-340 K, with a ~1 K write-to-write ripple.
- Correlation with AE: r = 0.96 over x = 0.25-13.25, but driven by x < 5. Over x >= 5.25 the
  r = 0.90 is computed on a 3.6 K range comparable to the ripple, so it is not meaningful.
- At the other depths: the near-surface z = -0.25 mm rises 118 K, again entirely by x ~ 5. The y-mean
  of the plate cross-section ahead of the arc rises only 10.7 K.

**Test 2: boundary reach, values at 3.614 s.**
- **Walls (area-mean / max T):**
  - farField, plate part (y = +-15): 330.7 / 393.1 K;
  - plateEnds x-min: 316.3 / 330.3 K;
  - plateEnds x-max: 300.0 K (unreached);
  - substrateBottom: 568 K mean, **1578 K max under the trailing pool**, which reflects
    through-thickness heating of the 4 mm plate.
- **At the time the arc passed x = 13 (t ~ 1.6 s)** the farField plate part was at 301 K mean and
  305 K max, so the walls were effectively at ambient then.
- **Energy out by 3.614 s is 83.9 J of 12,228 J (0.69 %):**
  - all walls: 7.1 J (substrateBottom 6.3);
  - interface radiation: 64.0 J;
  - interface convection: 10.0 J;
  - inlet/outlet: 2.8 J.
  - **The domain is effectively adiabatic**: 99.3 % of the input is stored, less the -2.96 %
    residual.
  - The ~125 W outlet sink of the OLD mesh no longer exists. MESH_V2 closes the plate ends with
    a wall.
- **Plate mass above 310 K:** 22.4 % at 1.0 s, 44.2 % at 2.0 s, 64.5 % at 3.0 s, 75.1 % at
  3.614 s.
- **Diffusion length:** sqrt(alpha t) at 3.614 s = **4.4-4.6 mm** (2 sqrt(alpha t) = 8.8-9.1 mm),
  with alpha = 5.4-5.8e-6 m²/s for H13 solid over 300-1200 K. The domain half-width is 15 mm.
  The arc starts 15 mm from the x-min end.

**Test 3: ledger at 3.614 s.**
- In: 12,227.7 J, of which arc 6,287.6 and droplets 5,940.1.
- Stored:
  - plate cells ever melted (envelope >= 1585 K, 443 mm³): **2,741.5 J**;
  - plate never melted (6,757 mm³): **6,550.1 J**;
  - deposit: 2,485.3 J;
  - gas: 4.9 J.
- Out: 83.9 J. Residual -362.0 J (-2.96 %).
- **The never-melted plate's mass-mean temperature rises steadily:** +52.8 K at 1.0 s,
  +115.5 K at 2.0 s, +183.7 K at 3.0 s, **+234.4 K at 3.614 s**. That is ~6.5 K per 0.1 s,
  creeping up to ~9.5. This heat sits mainly in the WAKE (1b below), not ahead of the arc.

**Test 4: preheat calibration at 1585 K and 0.6 s, max-over-x envelope.**
- smoke5: 8.34 mm². preheat850: 16.09 mm².
- The user's 1745 K values reproduce exactly (2.25 / 4.46).
- Calibration: +7.75 mm² per 550 K = **1.41 mm² per 100 K**, or +12.7 % per 100 K geometric.
- Applied to test 1's +35.9 K (x = 0.25 -> 13.25, z = -2 mm): **+0.51 mm², 10 % of the observed
  +5.10 mm² (+44 %)**.
  - Using the near-surface rise (118 K) instead: 1.66 mm², 33 %.
  - Using the y-mean (10.7 K): 3 %.
  - Over x = 5.25 -> 13.25: 0.05 mm² predicted against 1.77 observed.
- **The calibration explains well under half, whatever the depth.**
- A uniform whole-plate preheat is also a stronger stimulus than a local pre-arc rise, so these
  fractions are upper bounds.

**Classification under the pre-registered rule.**
- CONFIRMED needs > 100 K: fails (37 K), and the calibration explains < half.
- EXCLUDED needs < 30 K AND boundaries at ambient: fails (37 K; farField +31 K mean at the end).
- -> **AMBIGUOUS. Report and stop; no next run is picked.**

**What the audit can and cannot say.** Facts, not a pick:
- (i) **The specific mechanism in the hypothesis is not seen.** The metal about to be melted is NOT
  getting hotter along the track beyond x ~ 5 mm. It holds at 337-340 K from x = 8 to 30 while AE
  keeps rising.
- (ii) **The heat is accumulating in the wake, and the wake is not yet in a steady state.**
  - Diagnostic 1b, in the arc's frame. Between 2.0 and 3.6 s the plate warms:
    - 9 mm behind the arc at z = -2: +20 K (1610 -> 1630 K);
    - 9 mm behind at the plate bottom: +75 K (1502 -> 1577 K, now 8 K under the solidus);
    - 12 mm behind: +96 K;
    - 9 mm behind at y = 6 mm: +47 K.
  - The depth envelope is set 6-9 mm behind the arc (sec. 23.12). There the bottom of the 4 mm
    plate is approaching the solidus against a near-adiabatic substrateBottom (h 8.4).
  - Through-thickness heating of a 4 mm plate is shared with the experiment (caveat (a)). Lateral
    walls at +-15 mm are a domain property. They were at ambient when the arc passed x = 13.
- (iii) **The audit cannot separate the two.** That would need the same run with the lateral and
  end walls moved out, keeping the 4 mm thickness and the same bottom condition. **Only a
  larger-domain run can show whether removing the walls produces a plateau. No audit can.**
- Whether the experiment's 1040 plate sat on a backing bar or a table is the open physical question.
  The bottom boundary decides how much of the through-thickness heating is real.
  - Nothing in this repo's Ou records (ou-tables-reference.md, ou-errata.md, this doc) states that
    bottom condition.
  - The papers themselves were NOT re-read for it in this audit, so "unpublished" is unverified.
  - The model's bottom is Ou 2021's h = 8.4 W/m²K domain boundary (sec. 2 table).

**For cloud job 95411 (eta 0.67, same domain).**
- This audit does not change how its result is read. Sec. 23.9 and sec. 23.11 apply exactly as
  written.
- It may well return no interval too. A null result means no verdict, as pre-registered.
- The eta comparison is still like-for-like as a diagnostic: same domain, same transient,
  compared at matched planes at the common 3.6 s write.
- `heat_sink_audit.py` runs on it unchanged (`--U`/`--x0` defaults are 7b's). Its wake and
  bottom temperatures at lower power show whether the slower heat-up tracks the envelope.

### 23.14 PRE-REGISTERED: the 25 mm substrate run, the UPPER end of an underside bracket (user, 2026-12-12), written BEFORE the build

**What this run is.** 7b, eta 0.77, r_b 2.0, everything identical to the finished production run
(`ou7b-H13enh-rb2-prod`) except the plate thickness (4 -> 25 mm) and the z-mesh below -6 mm.
**This run is one end of a bracket, not a correction.**

**The underside condition is unpublished (CONFIRMED 2026-12-12 by re-reading both papers, closing
the sec. 23.13 caveat).**
- Ou 2018 sec. 3 says only that the builds were deposited "on a 250 mm x 150 mm x 4 mm AISI 1040
  steel substrate", and that "the specimens were fabricated using a welding robot combined with
  control box, workbench and wire feed system".
- It names no clamping, backing bar, table contact or underside condition.
- Ou 2018 sec. 2.4 gives boundary conditions only for the top surface and the symmetry plane.
- Ou 2021 sec. 2.1 gives "a boundary flux based on convective heat loss (h_c = 8.4 W m^-2 [K^-1])"
  on the metal region's domain boundaries, which are the boundaries of its SIMULATED plate, not the
  coupon.
- Also recorded: the experimental builds were **120 mm long** single tracks. Ours is 30 mm.
- A clamped coupon bows off the table as it heats, so the contact conductance under the arc is
  unknown and spans orders of magnitude. **No value is picked; it is bracketed.**

| bracket end | underside | plate | status |
|---|---|---|---|
| LOWER (no backing contact) | 4 mm, adiabatic (h 8.4) | 4 mm | ALREADY RUN: fused +65.4 %, width +10.3 %, depth +21.4 %, d/w 0.434 (diagnostic, x = 13.25, 3.614 s) |
| UPPER (perfect backing) | never reached | 25 mm | THIS RUN |

**Why 25 mm.**
- A 25 mm plate never feels its own underside in these runs. It is thermally equivalent to a
  coupon in perfect contact with a thick steel table.
- 4 sqrt(alpha t) with alpha = 5.5-6.0e-6 m²/s (H13 solid, sec. 23.13) and each condition's
  30 mm track time (7c 2.564 s, 7b 3.614 s, 7a 6.0 s) gives **15.0-15.7 / 17.8-18.6 /
  23.0-24.0 mm**. The user's 15.6 / 18.2 / 23.5 are reproduced within the alpha band.
- So 25 mm covers all three conditions with ONE mesh. The prediction test requires that: 7a and
  7c must differ from 7b only in travel speed and wire feed.

**Predictions: DIRECTION only, no magnitudes.** Fused area, depth and width all FALL. The adiabatic
4 mm underside reflects heat back up (the image-source effect), which is why its bottom sits at
1577 K nine millimetres behind the arc (sec. 23.13).

**The two gates, written before the numbers.**
- **GATE 1 (the point of the run).** Does the 1585 K fused-area envelope now plateau, i.e. a
  >= 3 mm window of final planes varying <= 2 %, per sec. 23.9 exactly?
  - YES -> the criterion becomes judgeable for the first time.
  - NO -> the adiabatic underside was not the cause, and the hypothesis is dead.
- **GATE 2 (did the fix work at all).** The underside (substrateBottom, z = -25 mm) must end within
  a few K of 300 K, against 1577 K now (the 4 mm bottom 9 mm behind the arc). If it does not, the
  plate still is not thick enough and nothing else in the run means anything.
- Reported FIRST at the end, before any criterion metric. Then all six metrics as envelopes at
  the protocol's plane, against the 4 mm values, as the bracket. Then the underside temperature
  profile along the track. **No r_b fit; no bar or target adjusted.**

**2.0 s CHECKPOINT (as before).**
- Report:
  - the fused-area envelope against x;
  - the underside temperature;
  - A(x);
  - the deposit centroid lag;
  - the energy residual (production -2.9 %).
- **STOP AND REPORT instead of continuing** if:
  - the residual leaves -2.5 .. -3.5 %; or
  - the deposit pile exceeds 20 mm² at any plane (A above, any write).

**Mesh.**
- z from -25 to +12 mm:
  - 0.5 mm uniform from -6 to +12 mm (12 + 24 = 36 cells). The fusion zone reached only -3.4 mm,
    so every graded cell stays in solid metal, clear of the VOF interface.
  - Graded from -25 to -6 mm (19 mm): **10 cells**, geometric ratio **1.2769 per cell (<= 1.3)**,
    first cell 0.5 mm at -6 mm, largest **4.51 mm** at -25 mm (block expansion 9.023).
- **46 z-cells; 112 x 50 x 46 = 257,600 cells = 1.4375x** production.
- x and y unchanged. Decomposition simple (6 1 1), x-only: never scotch, the y-symmetry is still
  a diagnostic.
- Built by an EXPLICIT generator option. `make_waam_case.py` has no thickness key (MESH_V2
  hard-codes Z0 = -0.004), so `--plate` / `--zfine` are added. The case is not hand-patched.
- Checks: checkMesh clean, max aspect ratio and non-orthogonality at the -6 mm interface,
  substrateBottom at z = -25 mm, alpha.metal = 1 over the whole -25..0.

**Inputs: single variable.**
- Copied from the production case: eta 0.77, r_b 2.0, H13enh, darcy_A 1.6e11, endTime 3.614,
  adjustableRunTime, the same write schedule (0.1 s; 0.02 s from 2.49 s).
- **`substrate_L_m` stays 0.004.** It is the depth of the arc-Lorentz current slab
  (updateArcLorentz.H: force only for 0 <= z0 - z <= L, with f = 1 - d/L).
  - The generator writes it as -Z0, which would make it 0.025, a SECOND variable: an electrical
    change inside a thermal bracket.
  - The current path is the 4 mm coupon's. A thermally perfect backing says nothing about current
    entering the table.
  - Copying production's caseParameters keeps 0.004, and with it a Lorentz field identical cell for
    cell: the top 4 mm is still uniform 0.5 mm.
- Startup print must show **H_d 1648.209 W and arcPower_ 1739.791 W**. If either moves, something
  other than the mesh changed.

**Cost.** Production ran ~8.67 h per simulated second on 6 local ranks. x 1.4375 x 3.614 s gives
**~45 h**. Sequential: nothing else runs locally. Cloud job 95411 is unaffected.

**LAUNCHED 2026-12-12 01:49 (+06): `cases/ou-steel/ou7b-H13enh-rb2-plate25`, 6 ranks, solver binary
4a019a1 (production's own; built 2026-12-10 14:04:15).**
- **Build.** `make_waam_case.py ... --plate 25 --zfine 6`: new generator options, with the default
  4 mm output unchanged against production's blockMeshDict apart from one comment line. Then every
  input except blockMeshDict was replaced by production's and diff-verified identical. controlDict
  takes production's original schedule.
- **checkMesh** (on a scratch copy, so the real case's Allrun stays unrun until launch): Mesh OK,
  257,600 cells.
  - Max aspect ratio 9.80, in the 4.51 mm bottom layer.
  - At the -6 mm interface: 1.09-1.39 in the 0.5 mm core, 2.08 in the graded x/y margins. Cell
    size steps 0.5 -> 0.638 mm (1.277).
  - Non-orthogonality 0; skewness 7e-14.
  - substrateBottom at z = -25.000 mm.
  - alpha.metal = 1 on all 123,200 z < 0 cells (centres -22.74..-0.25 mm) and 0 above.
- **Startup print:** Hd = 1648.208783 W and power I U eta - Hd = 1739.791217 W, both identical to
  production. Lorentz `L=4 mm`.
- **Watchers:**
  - `watch_wfuse.sh` live (CHECK_T 2.0, DENSE_AT 2.49) -> `results/ou7b-H13enh-plate25.watch-live.txt`;
  - final -> `.watch-final.txt`;
  - **`tools/stop_guard.sh`** enforces the stop rules unattended (A above > 20 mm² at any write;
    residual outside -3.5..-2.5 % at 2.0 s) and logs to `.stop-guard.txt`. It was tested on
    production's files: residual -2.93 % at 2.0 s read correctly; a 17 mm² test threshold trips at
    17.24.
- **ETA** ~45 h: the 2.0 s checkpoint at ~2026-12-13 03:00, the end at ~2026-12-13 23:00.

### 23.15 Mid-run comparison, 25 mm vs 4 mm (user, 2026-12-12, PRE-REGISTERED before any number was read)

Read-only on the running case. At the latest write:
1. T at z = -4 mm along the track, especially ~9 mm behind the arc, against the 4 mm run's 1577 K there.
2. Vertical T profile under the arc and 9 mm behind, z = 0 down to -25 mm.
3. Side by side with `ou7b-H13enh-rb2-prod` at every shared write (0.1 to 0.8 s): w, d and A fus at
   1585 K, crown, A above. Report where they separate and by how much.

**Predicted direction:** the 25 mm case is cooler at depth and has a smaller fused area, and the gap
widens with time. **Confound rule:** if the 25 mm case is LARGER, or the two diverge immediately at
t = 0.1 s, then something other than thickness changed in the mesh and the comparison is confounded.
That is reported as such, not interpreted.

**RESULT at the 0.8 s write (read 2026-12-12 ~14:00; `results/ou7b-H13enh-plate25.vs-prod.t0p8.txt`).
In the pre-registered direction; NOT confounded.**
- **Confound check passes.** 0.1 and 0.2 s are identical to 3 decimals on every metric (crown 0.451 vs
  0.452). 0.3 and 0.4 s are within 0.3 %. Nothing diverges at 0.1 s and nothing is larger.
- **Separation starts at 0.5 s, in depth first.** These are headline section values: the max over
  x-planes of each write, instantaneous (`section_shape.py --tmax=0.8`). 25 mm vs 4 mm:

  | t (s) | w@1585 | d@1585 | A fus@1585 | crown | A above |
  |---|---|---|---|---|---|
  | 0.5 | -0.04 % | -0.77 % | -0.40 % | -0.06 % | -0.11 % |
  | 0.6 | -0.23 % | -2.27 % | -1.44 % | -0.05 % | 0.00 % |
  | 0.7 | -0.08 % | -2.91 % | -2.42 % | +0.14 % | +0.25 % |
  | 0.8 | -0.18 % | -1.40 % | -2.48 % | +0.46 % | +0.15 % |

  - The fused-area gap widens monotonically (-0.4 -> -2.5 %), but only slightly from 0.7 to 0.8.
  - Depth is not monotonic: -2.9 % at 0.7, then -1.4 % at 0.8. These are single-write maxima
    and their plane moves.
  - Width is unaffected so far (< 0.25 %), and so is the deposit (crown, A above), as expected.
- **T at z = -3.75 mm** (the 4 mm plate's bottom cell centre), y = 0, at 0.8 s:
  - under the arc: 533 vs 669 K (-136);
  - 3 mm behind: 724 vs 979;
  - 6 mm behind: 706 vs 962 (-256);
  - 9 mm behind: 515 vs 662 K (-147).
  - **The 1577 K reference is the 4 mm run at 3.6 s (1502 K at 2.0 s) and is not comparable at
    0.8 s.** At 0.8 s the track is only 6.6 mm long, so 9 mm behind (x = -7.36) lies 2.4 mm behind
    the arc's start. 6 mm behind is the on-track point.
  - In the 25 mm case, z = -4.0 reads 488 K at 9 mm behind and 491 K under the arc. In the 4 mm
    case z = -4 is the adiabatic face itself.
- **Vertical profile, 25 mm case** (under the arc / 9 mm behind):
  - -2 mm: 1286 / 797;
  - -4.25: 450 / 460;
  - -6: 330 / 347;
  - -7: 311 / 321;
  - -8: 304 / 308;
  - -10 and below: 300.
  - The +10 K front is at ~-7.5 to -8 mm. The bottom layer (z = -22.74) is 300.0 K everywhere.
  - In the 4 mm case the same heat is held in the plate: 669 / 662 K at its bottom cell.

### 23.16 REPLACEMENT plane rule: the fixed geometric midpoint (user, PRE-REGISTERED 2026-12-12)

**Why sec. 23.9's plane rule is replaced.** It returned NO INTERVAL twice: at 3.0 s (best 3 mm
window 5.5 %) and at 3.614 s (2.7 %). Precisely, the reason is not "no plateau was found" but
**"no plateau exists"**:
- The 1585 K fused-area envelope rises monotonically across every final plane, 11.57 -> 16.67 mm².
- The heat-sink audit (23.13) showed this is not pre-arc preheating: the metal 5 mm ahead is flat
  at 337-340 K from x = 8.
- Nor is it lateral domain saturation: 84 J of 12,228 leave through all boundaries.

**The rule.** The measurement plane is the bead midpoint, **x = +10 mm**, for all three conditions.
Arc x0 = -5 mm. The generator fixes the TRACK (30 mm), not the time: `END_TIME = round(0.030/U_S, 3)`
and `ARC_X0 = -0.005` (MESH_V2). Production has endTime 3.614 and arc_x0_m -0.005. The arithmetic
is verified:

| | U_S (mm/s) | endTime (s) | track (mm) | arc ends | midpoint |
|---|---|---|---|---|---|
| 7a | 5.0 | 6.000 | 30.000 | +25.000 | +10.000 |
| 7b | 8.3 | 3.614 | 29.996 | +24.996 | +9.998 |
| 7c | 11.7 | 2.564 | 29.999 | +24.999 | +9.999 |

The midpoints differ by at most 0.002 mm, far inside one 0.5 mm plane, so the four-plane window is
the same in all three conditions.

**Justification.**
- A macrograph is a fixed geometric location. Ou sectioned the coupon somewhere in the bead and did
  not search for a converged region.
- The plateau rule assumed a steady state exists. If the fusion zone genuinely varies along a real
  bead, that rule demanded of the model something the experiment does not have either.
- **Ou never states where he sectioned** (verified, pdftotext, 2026-12-12). Ou 2018 sec. 3 and the
  Figs. 6-8 captions give no section position for the macrographs or the computed sections. This
  is an unresolved comparison uncertainty, entered as Erratum 16 (`ou-errata.md`) alongside the
  unpublished underside condition (Erratum 17).
  - Ou 2018 Fig. 9 monitors temperature "at the mid-height and mid-length of the deposit" of the
    SIMULATION, not of a section.
  - Ou 2021 Fig. 6 re-simulates "H13 Steel single-track deposit [15]", where [15] = Ou 2018. It
    takes "the simulation cross-section ... after 2.3 s of deposition. At travel speed 4.3 mm/s,
    the x-location is 9.89 mm from the starting position", i.e. at the arc's own position at that
    moment.
  - 4.3 mm/s is none of Ou 2018's speeds (5-11.7; its Fig. 6 is 11.7). That is recorded with
    Erratum 16 and not pursued.
- **The rule is geometric and independent of any result, so applying it retroactively to the
  finished 4 mm run is not gameable.** The plane was fixed by the bead's length before any number
  at it was read, and it would be the same plane whatever the run had produced.

**Kept.**
- **Time rule, as a null condition.** The plane is valid only if its 1585 K depth envelope grew
  < 1 % over the last 0.3 s. If x = 10 is not final, the measurement is INVALID and is reported as
  such; no other plane is substituted.
- **Envelopes.** Every criterion number is the cell-wise max over all writes.
- **Isotherms.** 1585 K is the fit isotherm; 1745 K is reported alongside, never fitted.

**Time-rule margin, 7b and 7a (and 7c).**
- **7b (verified on production).** Depth envelopes are final from 11.75 mm behind the arc. x = 13.25
  grew 0.62 % and x = 13.75 (11.25 behind) grew 1.89 %. The depth peak passes 6.4-9.2 mm behind
  (PEAK PASSAGE table). x = 10 sits 15 mm behind at 3.614 s, and all four window planes grew 0.00 %.
- **7a CANNOT be verified now: no 7a run exists.** Scaling 7b's 11.75 mm three ways:
  - same distance behind (thick-plate Rosenthal tail, length independent of v): 11.75 mm, passes;
  - same delay after arc passage (1.42 s): 7.1 mm at 5 mm/s, passes;
  - heat input per length (thin-plate tail ~ 1/v; the 4 mm plate's bottom nears the solidus, so
    this regime is plausible): 11.75 x 8.3/5 = **19.5 mm > 15, fails**.
  - The bounds straddle 15 mm, so 7a at x = 10 is a real risk. The time rule decides when 7a runs.
  - Note also that 0.3 s is only 1.5 mm of travel at 5 mm/s (2.5 mm at 7b), so at 7a the time rule
    is a weaker test per unit distance. This is recorded, not changed.
- **7c** fails the same-delay scaling instead: 1.42 s x 11.7 = 16.6 mm > 15. It passes the other
  two (11.75 and 8.3 mm). The time rule decides.

**Averaging, required for the deposit metrics.**
- Every metric is averaged over the four planes x = 9.25, 9.75, 10.25 and 10.75: symmetric about
  x = 10, two full periods of the alternation below. The within-window spread of each is reported.
- **The alternation diagnosis was checked, and it is corrected in one respect** (production,
  3.614 s envelope table, final planes 4.25-13.25):
  - Crown and A above alternate on 100 % of plane-to-plane steps.
  - The alternation is phase-locked to the mesh over the whole bead (4.25 to 14.75): high at every
    x = n.25 plane, low at every n.75. Second-difference residuals are crownE 10.1 % and AabE
    4.0 % of the mean.
  - The fusion metrics show no lock: residuals 0.03-0.06 % of the mean, with no phase.
  - It is not bead ripple. Spawned droplet centres are **0.21-0.23 mm apart**: 140 droplets in
    3.6 s, ~39 Hz, = 109.4 mm³/s over 2.787 mm³ per droplet, not 30 Hz and 0.277 mm. Either way the
    spacing is not 1 mm, and a physical ripple would not hold phase with the mesh for 10 mm.
  - **CORRECTION: it is NOT a measurement staircase of the interface.** The metal volume itself
    alternates. Σα·V/dx above z = 0 at the final write is 13.73 / 13.07 / 13.67 / 13.00 mm² in the
    window, equal to A above to 0.01. Each high plane holds 54 metal cells (α > 0.5) against 52 in
    each low plane.
  - So the solution carries a two-cell (grid-Nyquist) alternation in deposited mass along x. It is
    a numerical, mesh-scale artefact; its mechanism is unidentified (odd-even decoupling and
    droplet rasterisation are candidates, unproven).
  - Pair sums are smooth (26.80, 26.67, 26.58 mm² for successive pairs), so averaging over whole
    periods is the right treatment: it conserves the deposited mass.

**Mandatory disclosure alongside the number** (the midpoint always yields a value, so it loses the
old rule's convergence test):
1. the full envelope-vs-x curve for every metric across all final planes (the --protocol table);
2. the along-bead range of each metric over all final planes x >= 0, quoted as the measurement
   uncertainty. For the 4 mm run, fused area is 11.57-16.67 mm², and it is never hidden behind the
   midpoint value;
3. crown vs crownE in the window. If they differ, the bead has not stabilised there and the deposit
   comparison is PROVISIONAL.

Tool: `tools/section_shape.py --midpoint[=10]` prints (1) first, unchanged, then the window,
time-rule check, six metrics, spreads, (2) and (3).

**APPLIED to the finished 4 mm run** (`ou7b-H13enh-rb2-prod`, eta 0.77, 3.614 s;
`section_shape.py --midpoint`, `results/ou7b-H13enh-prod.midpoint.t3p614.txt`). Its `--protocol`
output is byte-identical to `results/ou7b-H13enh-prod.protocol.t3p614.txt`.
- Window 9.25-10.75 (mean centre 10.000), 15.00 mm behind the arc.
- **Time rule: all four planes FINAL** (growth 0.00 %).

At 1585 K: window mean [within-window range]; along-bead range over the 27 final planes
x = 0.25..13.25:

| metric | value | window range | along bead | macrograph | error | Ou's bar | |
|---|---|---|---|---|---|---|---|
| width mm | 7.801 | 7.799-7.804 (0.1 %) | 7.662-7.831 | 7.10 | **+9.9 %** | 4.2 % | FAIL |
| penetration mm | 3.237 | 3.196-3.276 (2.5 %) | 2.105-3.399 | 2.80 | **+15.6 %** | 20.4 % | pass |
| fused area mm² | 16.19 | 16.06-16.31 (1.6 %) | **11.57-16.67** | 10.08 | **+60.6 %** | 25 % | FAIL |
| crown mm (crownE) | 2.810 | 2.639-2.988 (12.5 %) | 2.625-3.068 | 2.76 | +1.8 % | 25.7 % | pass (provisional) |
| deposit area mm² (AabE) | 13.37 | 13.00-13.74 (5.5 %) | 12.93-16.61 | 13.43 | -0.5 % | 14.7 % | pass (provisional) |
| d/w | 0.415 | 0.410-0.420 (2.4 %) | 0.275-0.434 | 0.394 | **+5.2 %** | 15.5 % | pass |

- Dilution 0.548 (+27.7 %; no bar).
- At 1745 K (alongside): w 4.875, d 1.171, A fus 4.22, d/w 0.240.
- **The user's interpolation is confirmed except d/w**: +5.2 % against 2.80/7.10 = 0.3944, or
  +5.3 % against the rounded 0.394, not +5.6 %. Depth is +15.6 %, not +15.7 %.
- **Crown vs crownE: they differ.** Live crown is 2.762, crownE 2.810 (+1.7 %), and per plane
  0.6-2.7 %. A above equals AabE (+0.01 %). The crest has fallen slightly since its peak while the
  area has not changed. **By the rule as written, the deposit comparison is PROVISIONAL.**
  - The rule sets no tolerance for "differ". 1.7 % is far inside the crown bar, and crown passes
    either way (+0.1 % live, +1.8 % envelope). A tolerance is the user's to set and has not been
    chosen here.
- **4 of 6 metrics are inside Ou's bars; width and fused area are not.** The 4 mm run does NOT meet
  the acceptance criterion at the midpoint.
- **The midpoint is a MORE FAVOURABLE location than the last final plane (x = 13.25).** At that
  plane, depth is +21.4 % and d/w 0.434 = +10.1 % (+10.2 % vs 0.394), fused area +65.4 % and width
  +10.3 %. At the midpoint: +15.6 %, +5.2 %, +60.6 % and +9.9 %. **The location was NOT chosen for
  that reason.** It is the geometric midpoint of a 30 mm track, fixed before this table was
  computed, and it is identical for 7a, 7b and 7c. The user's own interpolation already showed the
  same direction before the rule was written.
- **This is the LOWER END of the underside bracket (sec. 23.14).** The 25 mm run (upper end) will be
  read by the same `--midpoint` rule.

### 23.17 RESULT of sec. 23.11: eta 0.67 (cloud job 95411), measured by sec. 23.9 exactly as written

**Run.** COMPLETED 2026-12-12 08:15 UTC: 132.54 vCPU-h against an estimate of 125.3. The account
has now used 265.5 of 300 vCPU-h, leaving 34.5.
- Clean to 3.614 s ("End").
- 180 writes, 0.02-3.6 s.
- 140 droplets, the same count as production.
- Startup Hd 1648.208783 W and power 1299.791217 W.
- Energy residual -3.22 % at 3.6 s (production -2.96 % at 3.614 s).
- Compared at the common 3.6 s write: `section_shape.py --midpoint` on both runs prints the
  sec. 23.9 table and verdict, then the sec. 23.16 block. Files:
  - `results/ou7b-cloud-eta0p67.midpoint.t3p6.txt`;
  - `results/ou7b-H13enh-prod.midpoint.t3p6.txt` (its 23.9 table is identical to the committed
    `protocol.t3p6`);
  - plane by plane, with fill factor: `results/ou7b-cloud-eta0p67.vs-prod.t3p6.txt`.

**Sec. 23.9 FINDS AN INTERVAL at eta 0.67** (it found none at 0.77, at 3.0, 3.6 or 3.614 s).
- Final planes x = 0.25-18.25, 6.6 mm behind the arc; at 0.77 they reached only 13.25.
- Interval x 9.75-18.25 (18 planes): the fused-area envelope varies 1.83 % (rule: <= 2 %).
- **Measurement plane x = 13.75 mm**, 11.13 mm behind the arc.
- So the pre-registered decision rule applies.

| metric (1585 K) | predicted (23.11) | measured, x = 13.75 [interval] | macrograph | error | bar | |
|---|---|---|---|---|---|---|
| width | 7.04 (-0.8 %) | 6.781 [6.769-6.785] | 7.10 | **-4.5 %** | 4.2 % | **MISS** |
| penetration | 2.86 (+2.1 %) | 2.043 [2.014-2.057] | 2.80 | **-27.0 %** | 20.4 % | **MISS** |
| d/w | 0.406 (+3.0 %) | 0.301 [0.297-0.303] | 0.394 | **-23.6 %** | 15.5 % (0.335-0.453) | **MISS** |
| crown (crownE) | ~2.60 (-5.8 %); note 4: ~2.9 more likely | 2.964 [2.942-3.012] | 2.76 | +7.4 % | 25.7 % | pass |
| deposit area (AabE) | ~13.0 (-3.2 %) | 13.284 [13.142-13.394] | 13.43 | -1.1 % | 14.7 % | pass |
| fused area | 13.0 (+29.3 %; range +20..+39) | 10.096 [9.974-10.158] | 10.08 | **+0.2 %** | 25 % | pass |

- Dilution 0.432 (+0.7 %).
- **Fill factor at the measurement plane is A/(w d) = 0.729** (macrograph 0.507; the prediction
  held 0.647). A/w² = 0.220.
- At 1745 K (alongside): w 4.112, d 1.136, A fus 3.39, d/w 0.276.

**DECISION RULE (23.11), applied as written: THREE metrics miss (width, penetration, d/w) -> "two or
more miss -> do not proceed to Phase 3."** No bar or target was adjusted.
- eta 0.67 is Ou's value and our sensitivity pair, not adopted. eta 0.77 remains our value, and on
  it the criterion cannot be judged (null, sec. 23.12).

**Against the predictions (what failed in the prediction).**
- **The prediction got fused area wrong in the favourable direction and the shape wrong in the
  unfavourable one.** Fused area fell far more than the melting budget: at the same plane x = 13.25,
  16.67 -> 10.09 mm² (x 0.605) for a budget ratio of 0.817. That is A ~ budget^n with **n = 2.5**
  (2.3 measured from the prediction's x = 8.75 basis), against the pre-registered 0.64-1.37.
- **The shape did not hold.** Depth fell 40 % (3.399 -> 2.042) while width fell only 13 %
  (7.831 -> 6.776). d/w went 0.434 -> 0.301, and the fill factor ROSE 0.626 -> 0.729, away from the
  macrograph's 0.507. Fused area lands on target, but as a shallow, full section, not the
  macrograph's shape.
- Crown rose (+7.4 %), as verification note 4 expected, against the user's ~2.60. Deposit area is
  unchanged, as predicted.
- The sec. 23.11 both-pass window (width >= 6.80) is missed by 0.02 mm (6.781). Penetration and d/w
  are far outside their bars, so the outcome is not close.

**Supplementary, NOT the pre-registered measure: sec. 23.16 midpoint** (adopted after 23.11 was
registered; reported for comparability with the 4 mm/25 mm bracket).
- At x = 10 (all four planes final): w 6.772 (-4.6 %), d 2.017 (-28.0 %), A fus 9.984 (-0.9 %),
  crownE 2.983 (+8.1 %), AabE 13.38 (-0.4 %), d/w 0.298 (-24.5 %).
- The same three miss. Along-bead ranges over 37 final planes: A fus 8.22-10.16 and d 1.685-2.057.
- crown vs crownE +0.9 %; A above = AabE.

**Observations, not interpreted further.**
1. A plateau exists at eta 0.67 and not at 0.77. At 0.67 the depth is 2.04 mm, half the 4 mm plate,
   while at 0.77 the 4 mm plate's bottom approaches the solidus in the wake (sec. 23.13). This is
   consistent with the underside mattering at 0.77 (an inference; the 25 mm run tests it).
2. **The two-plane deposit alternation of sec. 23.16 is ABSENT at eta 0.67.** In the window,
   crownE is 2.972-2.997 (0.8 %), against 2.639-2.988 at 0.77, and AabE is 0.3 %. So the
   alternation depends on the solution (the hotter, deeper 0.77 pool), not on the mesh and droplet
   placement alone. This refines the 23.16 diagnosis; the four-plane averaging is unaffected.

### 23.18 r_b FIT on 7b: r_b = 3.0 mm, eta 0.77 FIXED (user, PRE-REGISTERED 2026-12-12, before the build)

**1. CORRECTION OF THE RECORD: "No r_b passes" (sec. 23.6) is INVALID.**
- It was derived 2026-12-11 from 0.6 s live-contour readings at the widest plane, scaled by r_b
  2.0's 0.6 -> 1.502 s growth factors.
- Three measurement corrections have landed since, and each changed the errors materially:
  - envelopes, not live contours (23.9);
  - one consistent plane, not two (23.12);
  - the fixed midpoint (23.16).
- At the midpoint with envelopes the width error is +9.9 % (the old basis said w needs r_b >= 2.49
  with d/w at -25 %). Width now needs r_b to go UP, and d/w at r_b 2.0 is 0.415 (+5.2 %), passing.
- **Redone independently** from the 23.16 midpoint values at r_b 2.0, 3.614 s:
  - basis: w 7.801, d 3.237, A 16.185, d/w 0.4149;
  - the 0.6 s sweep ratios r_b 3.0 / 2.0 at 1585 K (`results/ou7b-cloud-sweep.shape_table.txt`):
    w 6.753/7.444 = 0.9072, d 1.266/1.586 = 0.7982, A 6.26/8.34 = 0.7506;
  - linear in r_b on [2, 3], linear extrapolation beyond 3.0 (marked *).

  | metric | passes for r_b in | user |
  |---|---|---|
  | width (4.2 %) | [2.557, 3.380*] | [2.56, 3.38] |
  | fused area (25 %) | >= 2.889 | >= 2.89 |
  | penetration (20.4 %) | <= 3.544* | <= 3.54 |
  | d/w (15.5 %) | <= 3.548* | <= ~3.6 |
  | **combined** | **[2.889, 3.380*]** | [2.89, 3.38] |
  | **within the pre-registered [1, 3]** | **[2.889, 3.000]** | [2.89, 3.00] |

  - The user's arithmetic holds. Every upper limit is an extrapolation past the swept 3.0 mm.
  - My earlier depth ratio from rounded d/w (0.8007) is superseded by the sweep's own depths
    (0.7982, the user's).

**2. Mechanism (recorded as stated by the user; tested only in DIRECTION).**
- Total power is fixed and only its distribution changes:
  Jh(r) = P/(2 pi r_b²) exp(-r²/(2 r_b²)) with P = 1739.79 W. This is the form in
  `updateArcSource.H:82`.
- Peak flux: 69.2 MW/m² at r_b 2.0 and 30.8 MW/m² at 3.0, 2.25x lower (verified).
- **Narrower, not wider.** The pool is convection-dominated (Pe ~ 200). The user's mechanism: width
  is set mainly by Marangoni spreading, driven by the surface temperature gradient. A flatter
  source gives a weaker gradient, weaker outward flow and a narrower pool. Depth falls because
  less flux is concentrated under the arc.
  - This is why 7.2's conduction-based rule was falsified (23.3).
  - The sweep confirms the direction only: w, d and A all fall from 2.0 to 3.0. Surface
    gradients and Marangoni velocities have not been compared between r_b runs, so the mechanism
    is a hypothesis consistent with the data, not a measured result.
- **Addition:** r_b is not only the heat radius. By the one-column-radius decision (2026-12-07),
  sigma_p = r_b and sigma_j = sqrt(2) r_b. At 3.0 mm the peak ARC PRESSURE also falls 2.25x (its
  integral mu0 I²/4 is fixed), and the Lorentz current spreads. Less surface depression is a second
  route to a shallower pool. The sweep cannot separate the two.
- **Why one value can fix three metrics:** the needed and available ratios at r_b 3.0
  (0.6 s sweep) are:
  - width: needed 0.9101, available 0.9072;
  - depth: needed 0.8650, available 0.7982;
  - fused area: needed 0.6228, available 0.7506.

  The smallest error falls slowest and the largest fastest.
- At 0.5 mm cells, r_b 3.0 is 6 cells against 4, so the peak is better resolved (CLAUDE.md Mesh
  section).

**3. The fit is by the pre-registered secant (7.2 fallback), targeting width 7.10:**
  r = 2.0 + (7.10 - 7.801)(3.0 - 2.0)/(7.077 - 7.801) = **2.968 mm**, rounded to the band edge
  **3.0 mm**, a point the sweep already sampled.
- Recorded precisely: the second secant point (7.077) is NOT a measured 3.614 s value. It is r_b
  2.0's midpoint width x the 0.6 s ratio 0.9072. With a linear ratio model the secant is identical
  to the interpolation above, so it is not an independent confirmation.
- 2.968 also lies inside the pre-registered band, so no falsification clause (7.2, condition 2)
  is triggered.

**4. PREDICTION (user), arithmetic verified:**

| | projected | macrograph | error | bar |
|---|---|---|---|---|
| width | 7.077 | 7.10 | -0.3 % | 4.2 % |
| penetration | 2.584 | 2.80 | -7.7 % | 20.4 % |
| fused area | 12.15 | 10.08 | +20.5 % (user +20.6, from 16.19) | 25 % |
| d/w | 0.365 | 0.394 | -7.4 % | 15.5 % |
| crown, deposit | ~unchanged (set by the wire feed) | | | |

- **The fill factor rises, 0.641 -> 0.664, against the macrograph's 0.507.** A pass would again be
  compensating errors, and is reported with the fill factor beside it.
- **PRINCIPAL RISK (user):** 0.6 s live-headline ratios are applied to 3.614 s midpoint envelopes.
  That assumes the r_b response is independent of time and of the measurement convention, an
  assumption that has failed repeatedly this week.
- **That assumption was TESTED today on the one parameter where both ends exist: eta** (23.17;
  production vs 95411, ratio 0.67/0.77):

  | | 0.6 s live headline | 3.6 s midpoint envelope | amplification ln(r3.6)/ln(r0.6) |
  |---|---|---|---|
  | width | 0.8775 | 0.8681 | 1.08 |
  | depth | 0.8342 | 0.6231 | **2.61** |
  | fused area | 0.7818 | 0.6169 | **1.96** |

  - Width transfers. Depth and area do NOT: their 3.6 s response is 2-2.6x stronger in log terms.
  - **If r_b amplifies the same way** (an assumption: eta removes power while r_b redistributes it),
    the projection becomes:
    - w 7.020 (-1.1 %);
    - **d 1.798 (-35.8 %, FAIL)**;
    - A 9.22 (-8.6 %);
    - **d/w 0.256 (-35.1 %, FAIL)**;
    - fill factor 0.730.

    That is the eta-0.67 failure pattern: two misses -> do not proceed to Phase 3.
  - Recorded as an ALTERNATIVE projection, not a replacement for the user's. The run decides
    between them.
- eta stays 0.77: a fixed, measured input (Haelsig band, decided 2026-12-06), not a parameter.
  r_b is the one free parameter and the only thing being fitted.

**5. The 25 mm run is STOPPED** at its next write (stopAt nextWrite; state preserved, resumable via
`tools/restart_aligned.sh`).
- **Why:** 4 mm is the experiment's geometry (250 x 150 x 4 mm), and the underside condition is
  unpublished (Erratum 17). Ou used h = 8.4 on his own plate.
- So 25 mm is a SENSITIVITY, not the baseline, and belongs after validation. Sec. 23.15's 0.8 s
  comparison stands as recorded.

**6. The run.** `cases/ou-steel/ou7b-H13enh-rb3-prod`:
- production's inputs exactly, except arc_rb_m 0.003, sigma_p_m 0.003 and sigma_j_m 0.00424264;
- eta 0.77, H13enh, darcy_A 1.6e11, 4 mm plate, endTime 3.614, adjustableRunTime.
- 2.0 s checkpoint stop rules:
  - residual outside -2.5..-3.5 %;
  - any plane's A above > 20 mm²;
  - deposit centroid lag > 2.5 mm.
- **End report:** the 23.16 midpoint (six metrics, fill factor, along-bead range, crown vs crownE);
  the 23.9 plane as a supplementary check.
- No bar, target or isotherm is adjusted, and eta is not touched.

**LAUNCHED 2026-12-12 15:39:41 (+06): `cases/ou-steel/ou7b-H13enh-rb3-prod`, 6 ranks, binary 4a019a1.**
- **The 25 mm run stopped cleanly at its 1.0 s write** (stopAt nextWrite, "End", reconstructed
  0.1-1.0 s; controlDict copy in system/controlDict.before-stop). It is resumable with
  `restart_aligned.sh`.
- **Startup print:**
  - Hd = 1648.208783 W and power I U eta - Hd = 1739.791217 W, both unchanged from production;
  - `rb=3mm`, `sigma_p=3 mm`, `sigma_j=4.24264 mm`, `L=4 mm`, `eta=0.77`.
- **Watchers:** live (CHECK_T 2.0, DENSE_AT 2.49) -> `results/ou7b-H13enh-rb3.watch-live.txt`;
  final -> `.watch-final.txt`.
- **Stop guard:** `LAG_MAX=2.5`, `results/ou7b-H13enh-rb3.stop-guard.txt`. Rules: A above > 20 at
  any write; at 2.0 s, residual outside -3.5..-2.5 % or centroid lag > 2.5 mm.

**2.0 s CHECKPOINT (2026-12-13 08:40 +06): STOP RULE TRIPPED on the energy residual. The run is STOPPED and not restarted.**
- **Residual −2.41 %, outside the pre-registered −3.5..−2.5 % band** (0.09 points on the LESS-negative side).
  `stop_guard.sh` set `stopAt writeNow` at 08:40:23; the solver wrote **2.00662** (OFF the write grid) and
  ended cleanly ("End"). Recomputed independently: `results/ou7b-H13enh-rb3.energy_audit.LATENT-alpha.t2p0.txt`.
- **It is a systematic offset, not an event.** The residual was outside the band at EVERY write from 0.2 s
  (−2.17 % at 0.2 s, drifting smoothly to −2.41 % at 2.0 s). Production at the same writes ran −2.54 → −2.93 %.
  The band was centred on production (−2.93 %). At r_b 3.0 the residual is ~0.5 points smaller throughout,
  with the same smooth drift and no jump. This is consistent with a cooler interface: max T in metal at 2.0 s
  is 1849 K here against 1931 K in production (`deposit_area.py`). The residual's suspected source is the
  hot moving interface (CLAUDE.md, energy). That link is an INFERENCE, not tested.
- **The other two rules pass:**
  - A above max 19.17 mm² (< 20), at x = −0.75, the start pile;
  - deposit centroid lag **+1.81 mm** (< 2.5), against production's +1.82
    (`results/ou7b-H13enh-rb3.deposit_area.t2p0.txt`).
  - The guard stops at the first trip, so it never evaluated the lag; it was computed afterwards.
- **Resuming is the user's decision** (instruction: "if a stop rule trips, report and stop"). The run
  stopped at an off-grid time, so a resume must use `tools/restart_aligned.sh` (Project erratum P2), with
  `stopAt` restored from `writeNow` to `endTime`.

### 23.21 r_b CANNOT fit 7b: the pre-registered falsification test has fired (user, 2026-12-13)

*(Numbering follows the user's. Secs. 23.19-23.20 were never written into this file; the μ/k plan once
numbered 23.20 is superseded by the droplet change, see `ou-configured-baseline.md`.)*

**Measured: r_b 2.0 vs r_b 3.0 at the SAME time (2.0 s) and SAME plane (bead midpoint x = +3.25, planes
2.75-3.75, envelopes at 1585 K).** `section_shape.py --protocol --tmax=2.0` on both cases.

| | r_b 2.0 (`ou7b-H13enh-rb2-prod`) | r_b 3.0 (`ou7b-H13enh-rb3-prod`) | change | log elasticity d ln y / d ln r_b |
|---|---|---|---|---|
| width @1585 | 7.738 mm | 7.607 mm | −1.69 % | **−0.042** |
| depth @1585 | 2.590 mm | 1.909 mm | −26.29 % | **−0.752** |

Depth is 17.9× more sensitive to r_b than width. Both bead midpoints are at x = 3.25 (beads −7.25..13.75 and
−6.75..13.25). The r_b 3.0 depth envelopes there were nearly final (0.9-2.9 % growth over 0.3 s).

**THE RESULT (MEASURED, no extrapolation).**
- Across the entire range swept to 2.0 s (r_b 2.0-3.0), the width spans **7.607-7.738 mm**.
- The width acceptance window (7.10 ± 3.2 %) is **6.873-7.327 mm**.
- **There is no overlap at any r_b in the swept range.**
- The width falls monotonically with r_b, so no r_b between the two runs reaches the window.

**Where depth sits on target (two readings, both fail).**
- *Interpolation in r_b of END-STATE values: one measured, one PROJECTED* (user's number, verified).
  - Inputs: the r_b 2.0 run's final x = 10 depth (3.237), and the r_b 3.0 end value projected as
    3.237 × 0.737 = 2.386.
  - Depth = 2.80 falls at r_b = 2.43 mm.
  - There, width is 7.74 (+9.0 %, bar 3.2 %) and d/w is 0.362 (−8.2 %, bar 7.9 %). **Both fail.**
- *On the measured 2.0 s data alone:* depth 2.80 is reached at no r_b in [2, 3], because both runs are
  below it. Log extrapolation puts it at r_b ≈ 1.80 mm, where width is 7.77 (+9.5 %). **It fails.**
- Penetration 2.80 is a lower bound (Erratum 18). A deeper true target moves the depth-matching r_b down
  and the width further up, so both readings only get worse.

**PROJECTION, with large uncertainty: closing the width gap by r_b alone.**
- At the measured elasticity, width reaches the window edge 7.327 at r_b ≈ **8.9 mm** (from the end-state
  x = 10 values; 7.3 mm from the 2.0 s / x = 3.25 values).
- It reaches 7.10 at r_b ≈ 15-19 mm.
- This is far outside the pre-registered [1, 3] mm band, and outside the 2-4 mm GMAW arc radius of
  `ou-feasibility-check.md`.
- It assumes the elasticity holds 3-6× beyond the sweep, which is untested.

**CONCLUSION: r_b cannot fit 7b.** The PRE-REGISTERED falsification criterion, `ou-feasibility-check.md`,
"The falsification test for the model", step 5, was written 2026-12-06, before any Ou case was run
(commit 61b5397):

> 5. Fit outside 2-4 mm, OR a different `r_b` needed per condition -> `r_b` is
>    absorbing discretisation and model error rather than measuring an arc, and
>    **Ou fails the same way Zhao did.** Write it up as a finding and stop.

**It has fired**, on its first clause:
- Within [2, 3] no r_b fits; this is measured.
- The width-closing r_b lies outside 2-4 mm. This is projected, but the 3-4 mm part of the range is
  covered by the same monotone trend: at elasticity −0.042, r_b 4.0 gives about 7.52 at x = 3.25, still
  outside the window.

(The 2026-12-06 text fitted on Fig. 8c against width. The plan moved the fit to 7b on 2026-12-07; the
criterion is applied to the fit actually made.)

- **This REINSTATES sec. 23.6's conclusion:** "the criterion requires a PHYSICS change that raises d/w,
  not a parameter fit". Sec. 23.18 had overturned it ("No r_b passes" INVALID), on midpoint arithmetic
  built from 0.6 s r_b ratios. Those ratios were the failure.
- **The 0.6 s screen is RETIRED.** It gave width −9.28 % for r_b 2 → 3; at 2.0 s the true change is
  −1.69 %. That overstated it 5.5×. No knob is screened at 0.6 s again.
- **DECISION (user, 2026-12-13): the r_b line is CLOSED, and the r_b 3.0 run is NOT resumed.** It stays
  stopped at 2.00662 s. Which r_b later runs use is NOT decided here. Production's 2.0 mm, the
  pre-registered first value, is the reference until a pre-registration says otherwise.

### 23.22 PRE-REGISTERED: three single-variable runs against the production control (user, 2026-12-13), written BEFORE any of them exists -- R3 DONE 2026-12-17 (23.22.4: k_liq is LIVE, ff +4.1 %); R1 DONE (LIVE, ff -6.2 %), R2 DONE (NOT LIVE, ff -2.85 %); R2 CHOSEN and extended to 3.614 s (23.22.6); R2 FULL RUN 3.614 s: NOT VALIDATED, worse than production at the midpoint, 1585 K envelope through the 4 mm plate (23.22.7)

**Decisions (user, 2026-12-13, recorded before any run).**
- **W_d = 3.87 mm**, the radius of the disc the time-averaged wire volume goes onto. It is half the model's OWN
  2.0 s width at the sec. 23.21 plane (7.738 / 2 = 3.869). **3.55 mm** (half the 7.10 mm validation target) is NOT
  used: a validation target must not set a model input. It is recorded as a documented sensitivity, not run.
- **Both cavity anchors are run** (pinned and tracking). The result decides; neither is chosen in advance.
- **Ou Erratum 19 adopted** (`ou-errata.md`): the enthalpy of the added wire volume is never stated, and S_V = H_d
  conserves only if that volume enters at T_a. Its 29.0 % consequence for Ou's penetration is an unverified
  inference and an upper bound.
- **k target: k_eff = 5.5 × 31.02 = 170.6 W/m·K.** Y&D 1999's 4.5 is the turbulent ratio k_t/k; their effective
  maximum is 1 + 4.5 = 5.5. 31.02 = 304/9.8 is the molecular value behind Ou 2018's enhanced 304.
- **Corrections accepted.** The relocatable lever is the superheat, **666.5 W = 19.7 % of I U η**, not H_d's
  48.6 %. The Y&D finger-penetration analogy is weak for globular 7b.

**Control.** `ou7b-H13enh-rb2-prod`: r_b 2.0 mm, η 0.77, discrete droplets, k_liq 304. Its own writes to 2.0 s are
the 0.1 s grid plus the off-grid 1.50208 s stop write. The extra write is included, as in sec. 23.21.

**The three runs.** Each changes ONE input from production. Each is built by COPYING production's inputs (Allrun,
initial, system, constant except polyMesh; CLAUDE.md rule), with `endTime 2.0` and `writeInterval 0.1`. The
solver binary is built from **ce5ab3c** (`SOLVER_COMMIT`).

| run | case | the one change |
|---|---|---|
| **R1** | `ou7b-H13enh-ta-pinned` | `droplet_mass timeAveraged` + cavity (r_e = h_e = a = 1.746 mm, carries ALL of H_d = 1648.21 W), **`droplet_cavity_anchor pinned`** (slab −1.746..0 mm: the Ou 2018 geometry) |
| **R2** | `ou7b-H13enh-ta-tracking` | the same, **`droplet_cavity_anchor tracking`** (slab under the local plate-connected free surface: the physical geometry) |
| **R3** | `ou7b-H13enh-k170` | `poly_kappa_liquid` 304 → **170.6**. Droplets UNCHANGED (discrete). This isolates the closure |

In R1 and R2, "one variable" is the droplet FORMULATION. Mass and enthalpy are time-averaged together, because Ou's
S_V = H_d is defined only with the volume entering at T_a (Erratum 19). Three things change together and are not
separable here:
- the time-averaged mass (disc r ≤ W_d);
- the mass entering at T_a, via the matching sink;
- all of H_d in the cylinder.

The budget is unchanged: I U η = 3388.00 W = arc 1739.79 + cylinder 1648.21 + mass path 0 (net).

**Numerical difference, disclosed.** R1 and R2 use a **slab-aligned manual decomposition** (whole x-slabs
19/19/19/19/18/18 on 6 ranks; `tools/slab_decomposition.py`). Production and R3 use `simple (6 1 1)`.
- Why: the cavity and mass column scans need every (x, y) column on one processor, and createFields refuses split
  columns.
- `simple (6 1 1)` cuts 179,200 cells into equal counts of 29,866.7. That is 18.67 x-slabs of 1,600 cells, so the
  cuts fall mid-slab and split columns. The cloud cavity runs used 8 ranks, exactly 14 slabs each.
- Found at V2 start-up, where the first time-averaged restart stopped with "columns hold 1 to 32 cells"; nothing ran.
- The difference is round-off level per step. Its size after chaotic amplification to 2.0 s is NOT measured. The
  3 % decision floor below is the guard against it.

**Verification before launch (sec. 23.22.1).** V1: the discrete path is bit-identical. V2: the time-averaged mass and
cavity, on 0.05 s restarts from production's 2.0 s state. **Every numerical check passed, but the crust check did not
(sec. 23.22.2), so NOTHING WAS LAUNCHED.**

**Measurement (fixed now).** `tools/bead_trajectory.py` (new; definitions copied from `section_shape.py`, which is
unchanged). At **2.0 s** it reads the sec. 23.21 window: planes 2.75 / 3.25 / 3.75, the bead midpoint at 2.0 s.
- From the 1585 K ENVELOPE (cell-wise max metal T over all writes ≤ t), averaged over the three planes: width w,
  depth d, fused area A.
- crownE and AabE: per plane, the max over writes of the live crown and deposit area, averaged.
- d/w = mean d / mean w. **Fill factor ff = mean A / (mean w × mean d).**
- **Control at 2.0 s:** w 7.738, d 2.590, A 13.81, crownE 2.869, AabE 14.73, d/w 0.335, **ff 0.689**
  (`results/ou7b-H13enh-prod.traj.t2p0.txt`; it reproduces sec. 23.21's 7.738 / 2.590).
- **At every write:** the same tool, with the window centred on the moving bead midpoint x0 + U_S t / 2, so the
  trajectories of all three runs and production are visible as they go. Files:
  `results/ou7b-2322-R{1,2,3}-*.traj.txt`.

**DECISION RULE (fixed now).** The fill factor is the metric under test.
- |Δff| / ff_control ≥ **3 %** (relative), against production at the same time (2.0 s) and the same plane, means
  the variable is LIVE. Below 3 % it is not.
- 3 % is above the 0.9 % the 25 mm substrate moved ff. Recomputed from sec. 23.15's 0.8 s headline row:
  (1 − 0.0248) / ((1 − 0.0018)(1 − 0.0140)) − 1 = −0.92 %.
- It is also above the plane-to-plane scatter: production's three window planes at 2.0 s give ff 0.696 / 0.689 /
  0.683, ±0.9 % about the mean.
- It is applied ONCE, at 2.0 s. The per-write trajectory is reported, never used to decide.

**Predictions (pre-registered).**
- **R1 (pinned): d/w UP.** cavC-pinned moved it +0.10 at 0.6 s (sec. 23.7), unconverged.
- **R2 (tracking): little change.** Option C already moved the 666.5 W into a tracking cylinder with no shape
  change (cavity-source-design.md sec. 8.4).
- **R3 (k 170.6):**
  - At fixed velocity and length, Ma rises ×1.78 (∝ 1/α), Pe 3.78 → 6.73 (mean |U| 0.065 m/s, half-width 2.75 mm,
    sec. 3.2 of STATUS) and Pr 0.285 → 0.507. So the pool is less conduction-dominated.
  - **No confident prior on the direction of width or fill factor. None is invented.**
- **All three:**
  - A_d is unchanged at 13.18 mm² by mass conservation (same V̇ / U_S).
  - The crown may move, and AabE at one plane can move by redistribution.
- **Energy residual:** likely to shrink with no superheated spheres (cavC: −2.80 → −0.29 %).

**Guards.**
- The one-sided P4 guard (`tools/stop_guard.sh`) runs on every run, with A_MAX 20 mm², R_LO −3.5 % and jump 0.3
  points from t ≥ 0.3 s.
- **CHECK_T = 1.0 s, not the default 2.0.** These runs END at 2.0 s, and the live watcher never reconstructs the
  final write while the solver runs, so a 2.0 s checkpoint would never fire. The old two-sided band would
  false-trip R1 and R2.
- **No bar, target or isotherm is adjusted by any of this.**

**Order and hardware (step D).**
- The machine is a Ryzen 5 7500F: `nproc` 12 = 6 physical cores × 2 SMT. RAM is 4.9 GB (WSL).
- Peak resident memory of a 6-rank run is **1.03 GB summed over the ranks** (21 % of RAM). Production's logs do not
  record memory; this was sampled every 20 s during V2.
- **Rule applied: SEQUENTIAL, R1 → R2 → R3, 6 ranks each.** `nproc ≥ 12` would select the concurrent-pair branch,
  but its premise ("concurrency helps ONLY if cores are otherwise idle") fails: one 6-rank case already fills the
  6 physical cores.
  - Measured 2026-12-10: two 6-rank cases at once each slowed 2.4–2.7×, a combined throughput of 0.79 (setup doc
    sec. 19).
  - So the branch taken is the one for which the cores are honestly counted (6 < 12).
- `tools/queue_2322.sh`.

#### 23.22.1 Verification (2026-12-13; solver ce5ab3c; `results/ou7b-2322-V2-*`, `tools/v2check_2322.py`)

**V1: the discrete path is unchanged.** Old binary 4a019a1 against new ce5ab3c, restarts from production's
decomposed 2.0 s state (`simple (6 1 1)`):
- **20 steps:** 156 of 156 field files byte-identical (26 fields × 6 ranks), and dropletState identical. Logs are
  identical apart from paths.
- **20 steps do not reach a droplet** (the next is due ~913 steps on), so the run was **extended to 1000 steps**,
  which covers droplet 78 at t = 2.00914 (22 cells, 2.75 mm³, 41.43 J). **174 of 174 files byte-identical,
  including `uniform/`.**
- 0.288 s/step on 6 ranks.

**V2: time-averaged mass + cavity.** 0.05 s restarts from production's RECONSTRUCTED 2.0 s state, redecomposed into
whole x-slabs. Writes every 0.01 s. The matched discrete restart uses the same binary and decomposition.
- **The first attempt stopped at start-up** ("columns hold 1 to 32 cells"): see the decomposition note above.
  Nothing ran; the slab decomposition was added.
- The restart carried 1.788 mm³ of droplet volume owed from production's discrete state. The time-averaged path
  placed it in step 1, so it is included in "placed" below.

| check | R1 path (pinned) | R2 path (tracking) | result |
|---|---|---|---|
| cylinder energy = H_d (≤ 0.1 %) | ∫cavitySource dV = 1648.208783 W at all 5 writes, max rel. dev 2.7e-10; log closure −7.9e-12; undelivered 0 J | same, max 2.7e-10 | **PASS** |
| sink = enthalpy carried, exactly | every logged step: field integral vs scalar differs by ≤ 9e-15 J; cumulative carried 55.631159 J = sink 55.631159 J | 56.559217 = 56.559217 J | **PASS** |
| delivered volume = V̇ t (≤ 0.1 %) | Σα·V grew 7.2577 mm³ = placed 7.2577 = 1.788 owed + V̇ × 0.05 s (5.4697), to 4 decimals; logged placed + owed change = V̇ (t − t0) exactly | identical | **PASS** |
| α in [0, 1] | min 0, max 1.000000000000 at every write | same | **PASS** |
| no NaN | none in α, T, cavitySource, dropletMassSink or the log; no FATAL | same | **PASS** |
| argon enthalpy destroyed | 0.0080 J (0.16 W) | 0.0081 J | logged, negligible |
| placement, 2.01 / 2.03 / 2.05 s | slab 208 cells, centres −1.75..−0.25 mm (slab −1.746..0); centroid z −0.891 mm; x offset from the axis +0.0002 / −0.0010 / −0.0018 mm; metal 1.000. The free surface sits 0.16–0.72 mm above the slab top (the deposit under the arc) | 257–259 cells; x offset −0.030 / −0.012 / −0.007 mm; centroid z −0.45..−0.59 mm; slab top within one cell of the local free surface (the top heated cell straddles the interface; z_s − top face −0.25..−0.50 mm); metal-weighted 0.945–0.954 | **PASS** |
| crust: placed volume into cells below the solidus / liquidus (cumulative) | **22.8 % / 52.8 %** | **22.4 % / 50.0 %** | **FAIL, see 23.22.2** |
| audit residual, 2.00–2.05 s (LATENT alpha) | **−1.15 %** | **−1.19 %** | vs the matched discrete restart **−2.88 %** (production ~−2.9 %): smaller, as predicted |
| wall / step, peak RSS | 1485 s, 0.297 s/step; 1.03 GB | 1501 s, 0.300 s/step; 1.03 GB | discrete 1562 s, 0.312 s/step |

The audit's raw 2.00–2.05 s residual reads +6.29 J (pinned) / +6.23 J (tracking). That includes an 8.24 J artefact:
production's 2.00 write has no cavitySource field, so the first trapezoid misses 1648.21 W × 0.005 s. The corrected
values are −1.95 / −2.01 J of 169.39 J. The 2.01–2.05 s interval, which has no artefact, gives −0.76 / −0.92 %.

#### 23.22.2 NOT LAUNCHED: the mass disc puts its leading half on unmelted plate

**Finding.** Across the V2 window, **22–23 % of the wire volume was placed into cells below the SOLIDUS, and half
below the liquidus.** Located at 2.05 s (pinned; tracking is the same, because the mass path does not depend on the
anchor):
- **ahead of the arc:** 65.7 % of the receiving cells are below 1585 K, as cold as 677 K;
- **behind the arc:** 3.8 %;
- **by radius:** r < 2 mm 0 %, 2–3 mm 21 %, 3–3.87 mm 56 %.

A 3.87 mm disc CENTRED on the arc reaches past the pool's leading edge onto solid plate. That is not Ou's model:
- Ou 2021 sec. 2.3: "Surface height change occurs only on cells in the molten pool".
- Ou 2018 Eq. 10's W_d is a TRANSVERSE half-width of the pool, not a radius about the arc.
The revised proposal flagged a rim crust as a risk; V2 shows it is the whole leading half.

**Consequence if run as built.** About a quarter of the wire would be laid as cold solid metal ahead of the arc,
which the arc must then remelt. That would change exactly what R1 and R2 test (deposit shape, crown, fill factor)
for a reason that is neither Ou's model nor the physics. By the rule "if anything fails, stop and report", R1 and R2
were not launched. R3 (discrete droplets, unaffected) was not launched either: the rule was applied to the set.

**Proposed fix (NOT implemented; the user's call).**
- Gate the mass footprint to the molten pool, Ou 2021's own rule. Within r ≤ W_d (3.87 mm, unchanged), only
  columns whose receiving cell is at T ≥ T_liquidus (1725 K) take volume, renormalised over those columns.
- With no qualifying column (start-up), the volume stays owed and carries over.
- Cost: about 15 lines, a rebuild, then V1 and V2 again (~1.5 h).
- The crust check becomes zero below the liquidus by construction. It is replaced by:
  - the fraction of steps that place nothing;
  - the maximum owed volume;
  - the area of the effective footprint (at 2.05 s about half the disc: 33 % of the receiving cells ahead of the
    arc are at ≥ 1725 K, and 68 % of those behind).
- Alternatives: gate at the solidus (looser), or a half-disc behind the arc (not Ou's rule).

**State.**
- Solver ce5ab3c is built and pushed.
- The three R cases are built and unlaunched: `cases/ou-steel/ou7b-H13enh-{ta-pinned,ta-tracking,k170}`.
- `tools/queue_2322.sh` is ready.
- The pre-registration above stands unchanged for whichever runs are launched after the fix, except that the
  footprint rule must be added to it.

#### 23.22.3 SCHEME C replaces mass-at-T_a; pool gate; re-verification (user 2026-12-17; solver 4a0f86f)

**Decision (user, 2026-12-17), recorded before any R1/R2 result exists.** The crust was caused by the SCHEME, not
only by the footprint:
- the 2026-12-13 scheme created the mass cold (net T_a) over the 3.87 mm disc;
- the 981.7 W that must melt it went into the 1.746 mm sub-surface cylinder;
- the two do not overlap, so metal created at the disc rim had no local heat.

**Why mass-at-T_a is dropped.** Copying Ou's S_V = H_d bookkeeping into a code that DOES add mass reproduces
Erratum 19's own error: it forces the added volume in at T_a. Erratum 19 says S_V = H_d conserves energy only for a
model that adds no hot volume. Ours adds the volume, so its enthalpy has to be stated, not defaulted to T_a.

**Scheme C, as implemented** (`updateDropletMassTA.H`, `createFields.H`):
- **Mass enters AT THE LIQUIDUS.** The argon fraction of a receiving cell becomes metal at the cell's own T,
  as before. The full sink is DELETED. In its place a correction −ρ₁ δV [h(T_cell) − h(T_liq)]/dt in the same cell
  leaves the new metal carrying exactly ρ₁ δV h(T_liq).
  - **Why literal "no sink" was not used.** The new metal appears at the cell's T, which the gate makes ≥ T_liq.
    With no correction it would carry h(T_cell), up to ~1.2 × h(T_liq) at the 1905-1925 K seen in V2. That
    breaks the H_d sum.
  - The correction is adiabatic mixing of liquidus-temperature metal into the cell. It is small: 67-75 W at the
    V2 writes, against 981.7 W carried.
- **Cylinder = H_d − ṁ h(T_liq), computed in code** from the case's own cp and L. The code prints:
  - h(T_liq = 1725 K) = 1,150,516.708 J/kg (∫₃₀₀¹⁷²⁵ cp dT 876,516.708 + L 274,000);
  - mass at the liquidus 981.7050727 W;
  - **cylinder 666.5037106 W** (expected ~666.5);
  - sum = H_d = 1648.208783 W (rel 1.8e-10).
  - r_e = h_e = a = 1.746 mm (Erratum 14 floor), both anchors, unchanged.
- **POOL GATE** (Ou 2021 sec. 2.3):
  - Only columns inside the W_d = 3.87 mm disc whose receiving cell is at T ≥ T_liq (1725 K) take volume, with
    the weights renormalised over those columns.
  - Filling stops at the first cell below T_liq.
  - Volume not placed stays owed. The log reports steps with no placement, steps with partial placement, the
    volume placed late and the maximum owed volume.
- **BACKLOG CAP (implementation choice, disclosed):** a step places at most 2 V̇ dt, so a backlog drains at no
  more than the wire rate.
  - Without it, the volume owed before the pool exists (start-up, from t = 0 in R1/R2) would be dumped in ONE step
    into the first molten columns as a tower.
  - It changes no steady-state quantity: in V2, no step after the inherited backlog was cleared placed less than
    was due.
  - **Untested from t = 0.** The start-up backlog is visible in R1/R2's logs (max owed, volume placed late).
- **No pre-registration change.** 23.22's predictions, the decision rule (|Δff| ≥ 3 % against production's
  ff 0.689 at planes 2.75-3.75, 2.0 s) and the guards stand as written. Only the enthalpy scheme changed, from
  mass-at-T_a to scheme C, for the reason above.

**V1, the discrete path (new binary 4a0f86f against 4a019a1):**
- 20 steps: 174 of 174 files byte-identical, including uniform/.
- 1000 steps, including droplet 78: 174 of 174 byte-identical.

**V2, scheme C** (0.05 s restarts from production's 2.0 s state, slab decomposition, writes every 0.01 s;
`results/ou7b-2322-V2c-*`, `tools/v2check_2322c.py`).

| check | R1 path (pinned) | R2 path (tracking) | result |
|---|---|---|---|
| cylinder field = 666.5037 W | max rel dev 6.6e-11 over 5 writes; log closure −7.9e-12; undelivered 0 J | max 3.5e-11 | **PASS** |
| mass-carried + cylinder = H_d (≤ 0.1 %) | net mass-path energy 65.130821 J = ρ₁ h(T_liq) × placed (rel −4.7e-10). Supplied this run (placed + owed change = V̇ t, exact): 981.705073 + 666.503711 = 1648.208784 W (rel +4.2e-10) | identical | **PASS** |
| correction sink = log, every step | diff ≤ 4e-19 J | ≤ 4e-19 J | **PASS** |
| volume = V̇ t | placed + owed change 5.4697 = V̇ × 0.05 s exactly; Σα·V 7.2577 = placed | same | **PASS** |
| α in [0, 1], no NaN, no FATAL | yes | yes | **PASS** |
| **crust: wire volume into cells below T_liq** | **0.00 %** (below solidus 0.00 %). Receiving cells at 1730-1905 K; 13-29 % ahead of the arc, at most 1.7 mm ahead (molten); 3.6-4.0 mm behind | **0.00 %**, cells 1730-1924 K | **PASS** |
| carry-over | 5000 steps: placed NONE 0, placed PART 0. Late volume 1.788 mm³, which is EXACTLY the 1.788 mm³ inherited from production's discrete state (drained within ~16 ms by the cap), so 0 from the gate. Max owed 1.787 mm³ (the inheritance). Molten footprint 25.7-28.0 of the disc's 47.05 mm² (55-60 %) | identical | **PASS** |
| placement | slab 208 cells, centroid within 0.004 mm of the axis | 258-260 cells, slab top within one cell of the free surface | **PASS** |
| audit residual 2.00-2.05 s (LATENT alpha) | raw +0.83 J; corrected for the first-trapezoid artefact (production's 2.00 write has no cavitySource: 666.50 W × 0.005 s = 3.33 J) −2.50 J of 185.43 = **−1.35 %** | **−1.36 %** | vs discrete −2.88 % |
| wall time (concurrent with R3) | 3518 s | 3470 s | — |

**Decomposition confound** (`results/ou7b-2322-V2c.decomposition-confound.txt`). Production's DISCRETE inputs were
restarted from 2.0 to 2.05 s on the slab decomposition (A, `verify-ta/v2m-disc`) and on production's own
`simple (6 1 1)` (B, `verify-c/c-v2-dsimple`).
- **The six metrics are IDENTICAL in every printed digit** (w, d, A fus, crownE, AabE, d/w, ff; |Δ| < 0.0005), at
  every write 2.01-2.05 and at three planes:
  - 3.25, the 23.21 window, a frozen region in this history-free envelope;
  - 9.0 and 10.5, live pool, 3.0 and 1.5 mm behind the arc.
- The energy audit is identical to 0.01 J. The same droplets landed at the same times.
- **The fields are NOT bit-identical, and the difference GROWS.**
  - T: max |ΔT| 0.04 K at 2.01, then 10.8, 8.4, 167 (2.04, droplet 79 just landed), 16.4 K at 2.05.
  - The rms stays 0.06-0.5 K, and max |Δα| 1e-3 at 2.05.
  - This is round-off seeded chaotic divergence, local and still sub-metric at 0.05 s.
- **Verdict by the user's rule: round-off level in the six metrics, so the R1/R2 vs control comparison is treated
  as clean.**
- **Caveat:** 0.05 s cannot bound the amplification to 2.0 s. The 3 % ff floor, three times the ±0.9 % plane
  scatter, remains the guard. R3 runs on production's own decomposition, so it has no such confound.

**Scheduling.** V1 and V2 ran CONCURRENTLY with R3. The aim was to find a scheme C failure while it could still
be fixed, and to let R1/R2 queue automatically.
- Measured cost: R3 ran at 0.79-0.83 s/step for those ~3.2 h (alone 0.25-0.29), so it finishes ~2 h later.
- Order: R3 (running) → R1 → R2, sequential, 6 ranks each.

#### 23.22.4 R3 RESULT: k_liq 170.6 at 2.0 s -- the variable is LIVE (fill factor +4.1 %); depth −21.5 %

`cases/ou-steel/ou7b-H13enh-k170`, solver ce5ab3c (the discrete path is byte-identical to 4a0f86f, V1).
- Launched 2026-12-17 01:48 and finished cleanly at t = 2.0 s at 20:35, on production's own `simple (6 1 1)`
  decomposition, so the decomposition confound does not apply.
- The first ~3.4 h ran alongside the V1/V2 verification runs (23.22.3).
- P4 guard: the 1.0 s checkpoint residual was −3.22 %, healthy (largest jump 0.08 points).
- Max metal T over writes ≤ 2.0 s: 2712.5 K at 1.6 s (production 2709.2 K). Below the 3134 K vaporisation watch.
- Files: `results/ou7b-2322-R3-k170.{traj,vs-prod.t2p0,energy_audit.LATENT-alpha.t2p0,stop-guard,watch-live}.txt`.

**Decision metric** (23.22 rule, applied ONCE, at 2.0 s, window planes 2.75 / 3.25 / 3.75, 1585 K envelope):

| | production | R3 | change |
|---|---|---|---|
| **fill factor** | 0.6891 | **0.7175** | **+4.1 %** |
| width w (mm) | 7.738 | 7.777 | +0.5 % |
| depth d (mm) | 2.590 | 2.034 | **−21.5 %** |
| fused area (mm²) | 13.81 | 11.35 | −17.8 % |
| d/w | 0.335 | 0.262 | −21.8 % |
| crownE (mm) | 2.869 | 2.832 | −1.3 % |
| AabE (mm²) | 14.73 | 15.17 | +3.0 % |

**|Δff| = 4.1 % ≥ 3 %: by the pre-registered rule, liquid conductivity (304 → 170.6 W/m·K) is LIVE.**

- **Per plane the sign is the same everywhere.** At 2.75 / 3.25 / 3.75, R3 has ff 0.7196 / 0.7174 / 0.7155 against
  production's 0.6957 / 0.6893 / 0.6825, i.e. +3.4 / +4.1 / +4.8 % plane for plane.
  - The cross-plane worst case (R3's lowest against production's highest) is +2.8 %.
  - R3's own plane scatter is ±0.3 %, production's ±0.9 %.
- **How robust the verdict is: the fill factor is borderline; the depth is not.**
  - The per-write trajectory (`...vs-prod.t2p0.txt`; window at the moving bead midpoint) shows Δff of −6 to +14 %
    during start-up (t ≤ 0.6 s). From 1.4 s it is +2.7 to +3.6 %, rising to +4.1 % at 2.0 s. So ff crosses 3 %
    only near the end, and is still drifting: production's ff falls 0.708 → 0.689 over 1.5-2.0 s, R3's 0.730 → 0.717.
  - The rule was fixed as a single 2.0 s reading and is applied as such. The +4.1 % is NOT a converged value.
  - The depth effect is large and steady: −11 to −21 % at every write from 0.6 s, growing with time.
    Width is unchanged to within 0.5 % from 0.9 s. **The ff change is almost entirely depth falling at fixed
    width, with fused area falling a little less (−17.8 %) than depth.**

**Against the predictions (23.22).**
- **Direction of width / ff:** no prior was registered, so there is nothing to score. Ma ×1.78, Pe 3.78 → 6.73 and
  Pr 0.285 → 0.507 were derived inputs, not predicted outcomes.
- **"A_d unchanged":** the deposit mass is unchanged by construction (same discrete droplets, 77 injected, same
  3269.5 J). At this window, AabE moved +3.0 % and crownE −1.3 %. Both are within "crown may move, AabE can move by
  redistribution".
- **"Residual likely to shrink": NOT MET for R3.** It is −3.31 % at 2.0 s against production's −2.93 %, i.e.
  0.38 points worse, and it drifts from −3.22 % at 1.0 s. That prediction was written mainly for the droplet
  reformulation (R1, R2); R3 changes no droplet term.

**Diagnostic only (not a criterion; not the protocol plane or time).** At this window the lower k_liq moves depth
FURTHER below the 7b macrograph's 2.80 mm penetration, itself a lower bound (Erratum 18): production 2.590 → R3
2.034. d/w moves 0.335 → 0.262, away from the 0.394 photographed value.
- Taken alone, the Y&D-supported conductivity (k_eff = 5.5 × molecular) makes the penetration shortfall worse,
  not better.
- What that means for the baseline waits on R1 and R2: the cavity scheme moves heat in depth, which is where R3
  loses it. Nothing is decided from R3 alone.

**Against the 7b targets (user request 2026-12-17). DIAGNOSTIC: this is NOT the acceptance criterion.**
The criterion (23.6, 23.9, 23.16) needs a CONVERGED run, read at the x = +10 mm midpoint as an envelope. At 2.0 s
the arc is at x = 11.6, so the midpoint is not final; and neither run is converged. This is the 23.21 like-for-like
window (planes 2.75-3.75, 1585 K envelope, 2.0 s). The targets and bars are 23.6's (re-derived 2026-12-13):
- width 7.10 at the 0.25 mm plane (window 6.873-7.327);
- penetration 2.80, a LOWER bound (Erratum 18);
- crown 2.76;
- deposit area 13.43;
- d/w 0.394 (0.363-0.425; also a lower bound through the penetration).
crown = crownE and deposit area = AabE, as in 23.21.

| metric | target | bar | production | R3 (k 170.6) |
|---|---|---|---|---|
| width | 7.10 | 3.2 % | 7.738, +9.0 % **FAIL** | 7.777, +9.5 % **FAIL** |
| penetration | 2.80 (lower bound) | 11.4 % | 2.590, −7.5 % PASS | 2.034, −27.4 % **FAIL** |
| crown | 2.76 | 2.5 % | 2.869, +3.9 % **FAIL** | 2.832, +2.6 % **FAIL** (by 0.1 point) |
| deposit area | 13.43 | 13.9 % | 14.73, +9.7 % PASS | 15.17, +13.0 % PASS (0.9 point margin) |
| d/w | 0.394 (lower bound) | 7.9 % | 0.335, −15.0 % **FAIL** | 0.262, −33.6 % **FAIL** |
| *misses (of 5)* | | | *3* | *4* |
| fused area (disclosed) | 10.08 (lower bound) | — | 13.81, +37.0 % | 11.35, +12.6 % |
| fill factor (disclosed) | 0.507 (lower bound) | — | 0.689, +35.9 % | 0.718, +41.5 % |

- **R3 is FURTHER from the macrograph than production on the shape: one more miss.**
  - Penetration goes from a pass to −27 %. d/w roughly doubles its error.
  - Width does not move toward 7.10.
  - The fill factor moves AWAY from 0.507 (+36 → +42 %).
- Crown improves slightly (+3.9 → +2.6 %), still just outside its bar.
- The only metric R3 improves materially is fused area (+37 → +13 %). That is no longer a criterion, and its target
  is a lower bound.
- **Penetration and d/w targets are lower bounds, so every negative error above is a minimum.** R3's −27.4 %
  depth miss can only be larger against the true fusion line.
- Read together with 23.22.4: with molecular-plus-turbulent conductivity (Y&D's ×5.5) in place of Ou's ×9.8,
  this model makes a shallower, flatter-bottomed pool. The macrograph's 0.507 needs the opposite: deeper and more
  pointed.

#### 23.22.5 PRE-REGISTERED: choosing between R1 and R2, and the full run of the chosen one (user, 2026-12-19 ~01:30, written BEFORE R2 reaches 2.0 s)

**User instruction (2026-12-19):** "drop R4 and record that it was dropped. compare R1 and R2 and decide which one is
best. then continue with the best one for a full run and analyze against the Ou exp and simulation."

**What had been seen when this was written (disclosed).** R1 complete to 2.0 s (12:11 Dec 18; window values
w 7.636, d 3.186, crownE 3.040, AabE 14.78, d/w 0.417, ff 0.646; residual −0.74 %; max metal T 1912 K). R2's live
trajectory to 1.7 s (`results/ou7b-2322-R2-ta-tracking.traj.txt`: at 1.7 s w 7.706, d 2.644, ff 0.686; R1 at 1.7 s
w 7.603, d 2.889, ff 0.670). R2's 2.0 s values did not exist. A ranking of the finished runs against the
macrograph at the 23.21 window (2.0 s) had been reported to the user: R1 first (2 definite misses), production second.

**This is a CHOICE between two configurations, not the 23.22 liveness rule** (that rule, |Δff| ≥ 3 % vs production,
is still applied to R2 and reported in 23.22.6 as pre-registered).

**Eligibility** (both must hold for a run to be chosen):
- reached t = 2.0 s with no FATAL; the P4 checkpoint at 1.0 s passed;
- energy residual (LATENT alpha) at 2.0 s not worse than −3.5 % (the P4 R_LO);
- max metal T over writes ≤ 2.0 s below the 3134 K vaporisation watch.

If only one is eligible it is chosen. If neither, nothing is launched and it is reported.

**Choice rule** (2.0 s, the 23.21 window, planes 2.75 / 3.25 / 3.75, 1585 K envelope, `tools/bead_trajectory.py`,
writes on the 0.1 s grid), against the 7b macrograph with the sec. 23.6 bars, as in the reported ranking:

| metric | target | bar | bound handling (Erratum 18) |
|---|---|---|---|
| width (0.25 mm plane) | 7.10 | 3.2 % | two-sided |
| penetration | 2.80 | 11.4 % | LOWER BOUND: below −11.4 % is a definite miss; above +11.4 % is NOT counted as a miss |
| crown (crownE) | 2.76 | 2.5 % | two-sided |
| deposit area (AabE) | 13.43 | 13.9 % | two-sided |
| d/w | 0.394 | 7.9 % | LOWER BOUND: as penetration |

1. Fewer DEFINITE misses wins.
2. Tie: smaller Σ |error| / bar over the five metrics (bounds read literally).
3. Still tied (Σ within 0.1): **tracking (R2)**, the physical geometry (the cavity under the local free surface),
   because the chosen configuration is the Phase 3 baseline candidate and its deposit is real.

**The full run.** The chosen case is EXTENDED IN PLACE from its 2.0 s state to **3.614 s** (arc at x = +25 mm,
the full 30 mm 7b bead, sec. 6), with `tools/restart_aligned.sh <case> 6` (stage B to 3.6, stage C 3.6 → 3.614).
- Same solver binary (installed laserbeamFoam, 4a0f86f), same slab decomposition, same inputs; only `endTime 3.614`
  and `writeInterval 0.02` change (production's `controlDict.prod`, so the envelope is sampled as densely as the
  production run it is compared with). The 0.1 s writes ≤ 2.0 s stay as they are.
- Sequential: launched only after the 23.22 queue (R2) has exited and no laserbeamFoam runs.
- Estimated ~13 h (R1's 7.8 h per simulated second).

**Analysis of the full run (fixed now).**
- **Measurement: the sec. 23.16 midpoint protocol** (`section_shape.py --midpoint`, x = +10 mm, envelopes averaged
  over 9.25 / 9.75 / 10.25 / 10.75, time rule as a null condition, along-bead range disclosed). If the time rule
  fails at a window plane, the measurement is INVALID by 23.16 and is reported as such; nothing is substituted.
- **Against the experiment** (macrograph): width 7.10 at the 0.25 mm plane and 7.42 at the surface; penetration
  2.80 (LB); crown 2.76; deposit area 13.43; d/w 0.394 (LB); fused area 10.08 (LB) and fill factor 0.507 (UB)
  disclosed.
- **Against Ou's computed 7b section** (Erratum 7): surface width 7.66, penetration 3.12, crown 2.69, deposit area
  15.30 (at Ou's own feed, Erratum 20: comparable only as a number, not a like-for-like section), fused area 12.60
  (inferred).
- **The sec. 23.6 acceptance criterion is applied as registered** (five metrics, bars 3.2 / 11.4 / 2.5 / 13.9 /
  7.9 %), on a converged run if the time rule holds. Both readings of the Erratum 18 bounds are shown.
- Also reported: production's 3.614 s midpoint result (sec. 23.16) beside it, the energy audit at 3.614 s, max T.
- **No bar, target, isotherm or plane is changed by any of this.**

#### 23.22.6 R1 and R2 RESULTS at 2.0 s, and the 23.22.5 CHOICE: R2 (tracking) is chosen; its extension to 3.614 s LAUNCHED 2026-12-19 03:45

**R2 finished cleanly.** `cases/ou-steel/ou7b-H13enh-ta-tracking`, installed binary 4a0f86f (md5 f2466d8c...),
slab decomposition. It ran 12:11 Dec 18 → 03:40 Dec 19 (15.5 h), Allrun exit 0, last time 2, no FATAL.
- P4 checkpoint at 1.0 s: residual −0.58 %, largest jump 0.160 points (at 0.40 s), passed.
- Energy residual (LATENT alpha) at 2.0 s: **−1.06 %** (production −2.93 %); the cylinder delivers 666.50 W at
  every write.
- Max metal T over writes ≤ 2.0 s: 1966.3 K at 0.3 s.
- Files: `results/ou7b-2322-R2-ta-tracking.{traj,energy_audit.LATENT-alpha.t2p0,section_shape.t2p0,stop-guard,watch-live}.txt`.
- R1's equivalents (finished 12:11 Dec 18): residual −0.74 %, max T 1912 K, checkpoint −0.15 %; files `results/ou7b-2322-R1-ta-pinned.*`.

**The 23.22 liveness rule** (|Δff| ≥ 3 % vs production at 2.0 s, window planes 2.75 / 3.25 / 3.75):

| | production | R1 pinned | R2 tracking |
|---|---|---|---|
| width w (mm) | 7.738 | 7.636 (−1.3 %) | 7.749 (+0.1 %) |
| depth d (mm) | 2.590 | 3.186 (+23.0 %) | 2.874 (+11.0 %) |
| fused area (mm²) | 13.81 | 15.72 (+13.8 %) | 14.91 (+8.0 %) |
| crownE (mm) | 2.869 | 3.040 (+6.0 %) | 3.031 (+5.6 %) |
| AabE (mm²) | 14.73 | 14.78 (+0.3 %) | 14.97 (+1.6 %) |
| d/w | 0.335 | 0.417 | 0.371 |
| **fill factor** | 0.6891 | **0.646 (−6.2 %) LIVE** | **0.6695 (−2.85 %) NOT LIVE** |

- R1 per plane −5.7 / −6.3 / −6.7 %, cross-plane worst −3.8 %: LIVE on every reading.
- R2 per plane −3.06 / −2.93 / −2.56 %, cross-plane −1.2 to −4.4 %. The window mean (the registered reading) is
  below 3 %, so **the tracking anchor is NOT LIVE by the rule**, although one plane crosses 3 %. Recorded as
  borderline; not re-read.
- Against 23.22's predictions: **R1 "d/w UP": MET** (0.335 → 0.417). **R2 "little change": MET for the fill factor,
  but depth rose +11 %** at fixed width (fill factor falls only because fused area rises less than w × d).
  **"Residual likely to shrink": MET for both** (−2.93 → −0.74 / −1.06 %).

**The 23.22.5 choice** (`results/ou7b-2322-R1R2.choice.t2p0.txt`). Both runs are eligible.

| metric | target | bar | R1 pinned | R2 tracking |
|---|---|---|---|---|
| width | 7.10 | 3.2 % | +7.55 % **miss** | +9.14 % **miss** |
| penetration | 2.80 (LB) | 11.4 % | +13.79 % (overshoot of a lower bound: literal miss, not definite) | +2.64 % |
| crown | 2.76 | 2.5 % | +10.14 % **miss** | +9.82 % **miss** |
| deposit area | 13.43 | 13.9 % | +10.05 % | +11.47 % |
| d/w | 0.394 (LB) | 7.9 % | +5.90 % | −5.87 % |
| definite misses | | | 2 | 2 |
| literal misses | | | 3 | 2 |
| Σ \|e\|/bar | | | 9.096 | **8.583** |

- Rule 1: 2 = 2, a tie. Rule 2: R2's Σ is smaller by 0.513 (> 0.1). **R2 (tracking) is CHOSEN** by the rule
  itself, not by the rule-3 preference.
- Disclosed: the margin is set mostly by penetration (R1 +13.8 % against a lower bound, R2 +2.6 %). Width (R2
  worse by 1.6 points) and crown (both ~+10 %) are misses for both. Neither choice changes the miss count.
- Production at the same reading has 3 definite misses (Σ 7.647: smaller Σ, but the d/w miss decides rule 1).

**Extension LAUNCHED 2026-12-19 03:45** (as registered): `system/controlDict` backed up to `controlDict.to2p0`,
then replaced by `controlDict.prod` (diff: endTime 2.0 → 3.614, writeInterval 0.1 → 0.02, nothing else);
`setsid nohup bash tools/restart_aligned.sh cases/ou-steel/ou7b-H13enh-ta-tracking 6`, detached, no other
laserbeamFoam running. Latest processor time 2 is on the 0.02 grid (no stage A); stage B → 3.6, stage C → 3.614.
The restart restored the droplet-mass state (placed 218.788 mm³, carried 2126.73 J, sink 163.32 J) and reports
P_cav 666.5037 W, tracking slab. Same binary (md5 checked), same decomposition. ETA ~17:00 Dec 19 (R2's 7.8 h per
simulated second at the 2.0 s pace). Analysis as registered in 23.22.5 (23.16 midpoint protocol).

#### 23.22.7 R2 FULL RUN RESULT at 3.614 s (23.22.5 analysis, 2026-12-19 16:30): NOT VALIDATED; WORSE than production at the midpoint; the 1585 K envelope reaches the 4 mm plate's BOTTOM

**Run.** `restart_aligned` stages B (→ 3.6) and C (→ 3.614) exit 0 (16:00:48), reconstructPar exit 0 (16:03:21),
FATAL 0 in every log. Energy residual (LATENT alpha) at 3.614 s **−1.46 %** (smallest of any run to date; production
−2.95 % at 3.0 s); cavity 666.50 W at every write. Max metal T 1966.3 K (at 0.3 s; < 3134 K watch). Files:
`results/ou7b-2322-R2-ta-tracking.midpoint.t3p614.txt` (section_shape `--midpoint`, unchanged tool),
`results/ou7b-2322-R2-ta-tracking.energy_audit.LATENT-alpha.t3p614.txt`,
`results/ou7b-2322-R2-ta-tracking.verdict.t3p614.txt` (the scoring below, the 1725 K and w_surf readings, the
bottom-face envelope). The section_shape printout still carries the OLD bars (4.2/20.4/25.7/14.7/15.5); the
verdict below uses the 23.6 bars as registered.

**Time rule:** all four window planes FINAL → the measurement is valid. Plane rule (23.9, reported only): interval
x 11.25-16.25, plane 13.75.

**PENETRATION IS DOMAIN-CLIPPED (found in the analysis, disclosed, NOTHING substituted).** The window reads 3.750 mm
in every plane, and the along-bead maximum is 3.750 from x = 6.75 on. That is the bottom plate cell's centre:
`depth()` returns −cz[bottom] when the whole column envelope is above the isotherm. The 1585 K envelope at the
plate's bottom-face cells (z −3.75) is ≥ 1585 K over **x 6.75-19.25** (peak 1603 K at x 15-17). At x = 10 the bottom
cell reaches 1598.5 K at t = 3.02 s (10 mm behind the arc) and cools afterwards. Centreline envelope at x ≈ 10:
1621 K at z −2.75, 1606 K at −3.25, 1598 K at −3.75. So the solidus envelope goes **through the 4 mm adiabatic
plate**. The true protocol value is **≥ 3.75 mm**, and fused area and d/w are lower bounds too. Production's
bottom-face envelope peaks at **1578 K** (x 14.75-15.75) and never crosses. The wake heat accumulation of
sec. 23.13 sits ~7 K under the solidus in production, and R2's extra downward heat (+11 % depth at 2.0 s) pushes it
over. Consequence: at this plate thickness and underside condition (Erratum 17), the 1585 K penetration at the
midpoint is set by bulk plate heating, not by the pool. It is hypersensitive: a ~25 K bottom-face difference turns
3.24 mm into through-thickness. **R2's liquidus (1725 K) depth is 1.55 mm (production 1.35)**: no liquid is anywhere
near the bottom.

**Against the macrograph, sec. 23.6 bars (window mean x 9.25-10.75, 1585 K envelope)**, production's 3.614 s
midpoint (23.16) beside it:

| metric | target | bar | R2 | R2 error | production | prod error |
|---|---|---|---|---|---|---|
| width (0.25 mm plane) | 7.10 | 3.2 % | 7.786 | **+9.66 % MISS** | 7.801 | **+9.87 % MISS** |
| penetration | 2.80 (LB) | 11.4 % | ≥ 3.750 (clipped) | +33.9 % (literal MISS; LB: not counted) | 3.237 | +15.6 % (literal MISS; LB: not counted) |
| crown (E) | 2.76 | 2.5 % | 2.958 | **+7.17 % MISS** | 2.810 | +1.81 % pass |
| deposit area (E) | 13.43 | 13.9 % | 13.555 | +0.93 % pass | 13.368 | −0.46 % pass |
| d/w | 0.394 (LB) | 7.9 % | ≥ 0.482 | +22.3 % (literal MISS; LB: not counted) | 0.415 | +5.3 % pass |
| **misses, literal / bound-aware** | | | | **4 / 2** | | **2 / 1** |
| Σ \|e\|/bar | | | | 11.759 | | 5.887 |
| disclosed: surface width | 7.42 | - | 8.076 | +8.85 % | 8.145 | +9.77 % |
| disclosed: fused area | 10.08 (LB) | - | ≥ 18.73 | +85.8 % | 16.19 | +60.6 % |
| disclosed: fill factor (bead_trajectory window) | ≤ 0.507 | - | 0.64 | | 0.64 | |

**Verdict (sec. 23.6, as registered): R2 is NOT VALIDATED** under both readings of Erratum 18 (every metric must
pass; width and crown miss definitely). By sec. 23.17's rule ("two or more miss: do not proceed to Phase 3") R2
fails under both readings. Production at the same protocol has 1 definite miss (width). **R2 is WORSE than
production at the midpoint** on crown (+7.2 vs +1.8 %), penetration (clipped vs 3.24) and fused area. It is better
only on surface width (−0.07 mm) and the energy residual. The 2.0 s choice (23.22.6, early-bead window 2.75-3.75,
R2 Σ 8.583 vs production 7.647 with production at 3 definite misses there) does not carry to the midpoint. The
window, the protocol and the time all differ, and that is disclosed, not reconciled.

**Against Ou's computed 7b section** (deposit at Ou's feed, Erratum 20: a number only; fused area inferred):

| | surface width 7.66 | penetration 3.12 | crown 2.69 | deposit 15.30 | fused 12.60 | d/w (surface) 0.4073 |
|---|---|---|---|---|---|---|
| R2 | 8.076 (+5.4 %) | ≥ 3.750 (≥ +20.2 %) | 2.958 (+10.0 %) | 13.555 (−11.4 %) | ≥ 18.73 (+48.6 %) | ≥ 0.464 (+14.0 %) |
| production | 8.145 (+6.3 %) | 3.237 (+3.8 %) | 2.810 (+4.5 %) | 13.368 (−12.6 %) | 16.19 (+28.5 %) | 0.397 (−2.4 %) |

Production is also closer to Ou's own computed section on every metric except surface width.

**1725 K (liquidus) diagnostic** (bead_trajectory `--iso=1725`, mean of the two 3-plane windows at x 9.75/10.25):
R2 w 5.55 / d 1.55 / A 6.34 / d/w 0.279; production 5.47 / 1.35 / 5.22 / 0.248. Never fitted.

**What this says (interpretation, not a decision).**
1. The time-averaged droplet scheme with a tracking cavity conserves energy best of all runs (−1.46 %) and gets
   the deposit area right (+0.9 %). Its geometry error is in the direction already seen: too wide, too high a crown,
   and too much fused area at 1585 K.
2. The midpoint's 1585 K depth and fused area on the 4 mm adiabatic plate are now dominated by the
   underside/heat-sink condition (sec. 23.13, Erratum 17). Any configuration that adds heat at depth will hit the
   plate bottom. The 25 mm substrate run (sec. 23.14, stopped, resumable) is the bracket's other end, and the only
   existing way to tell the pool's own depth from plate saturation.
3. The sec. 23.6 / 23.17 inconsistency is unchanged ("every metric must pass" vs "two or more miss: do not
   proceed"; 1 miss is undefined by 23.17). It needs the user's ruling and is not resolved here.

No bar, target, isotherm or plane was changed.

### 23.23 PRE-REGISTERED: R4, a REPLICATION FIT of Ou's own 7b model (user, 2026-12-18), written BEFORE any code, case or run exists -- DROPPED 2026-12-19 before any R4 run started (23.23.7); REINSTATED as ONE run at r_b 2.0 mm, no fit (23.23.8, user 2026-12-19)

**What R4 is.** A fit of r_b inside Ou 2018's OWN formulation (as far as our solver can carry it), against two
independent target sets. It is NOT a validation run. It separates "Ou's formulation is wrong" from "our departures
from it are wrong", which are currently entangled, and buys three comparisons: R4 vs Ou's computed curve (our
fidelity), R4 vs the macrograph (does Ou's formulation miss his own experiment the way he does), R4 vs production
(what our accumulated departures cost).

> **HARD RULE.** r_b is TUNED here, and openly declared a fit. A model fitted this way is NEVER called validated.
> **The sec. 23.6 bars do not apply to R4 and are never reported as pass/fail for it.**

**Material (user, settled; not a decision of this section).** Single material, H13enh exactly as production
(ρ 7800; T_sol/T_liq 1585/1725 K; L 274 kJ/kg; σ 1.2 N/m; dγ/dT −0.43e-3 N/m·K). Measurement contour 1585 K. No
two-material H13-on-1040 case is built or proposed. The single-phase simplification is a residual gap (below).

#### 23.23.1 Configuration: every change from production, with its source

| item | production | **R4** | source / reason |
|---|---|---|---|
| η | 0.77 | **0.67** | Ou 2018 Table 1 for H13 and AISI 1040. Erratum 8: below every Häelsig plate efficiency; kept because it is Ou's |
| wire feed | 96.72 mm/s (A_d 13.18 mm², the macrograph) | **112.3 mm/s** (`wire_volume_rate_m3_s` 1.27008e-7) | **Ou prints no feed for 7b** (Table 2's Fig. 7 row is "68–143" for 5–11.7 mm/s; 68 is 7a's, Erratum 6). 112.3 is inverted from OU'S OWN plotted 7b computed deposit, 15.30 mm² (Erratum 7), by A_d = π r_w² w_f / U_S: 15.30 × 8.3 / 1.13097 = **112.28** (±1 % area: 111.2–113.4). The constant-A_d route from 7a's printed 68 mm/s gives 112.9. Basis: Erratum 20. **Caveat found 2026-12-18:** Ou 2021 Table 3 prints 203.7 mm/s for an H13 single track at 200 A / 22 V / 8.3 mm/s (its Fig. 6, citing Ou 2018). That gives 27.76 mm², +81 % over 7b's plotted 15.30 and equal to 7a's plotted 27.7, so it is not the feed of Ou 2018's 7b computed section and is not used (Erratum 20) R4's input is thereby self-consistent with the set-A target it fits |
| droplet mass and enthalpy | discrete spheres (mass + h(T_d)) | **`droplet_mass none`**: NO volume enters the thermal domain; the cylinder carries ALL of H_d | Ou 2018 App. A (S_V = H_d) + Erratum 19. This is also how Ou gets his flat thermal-solve surface (2018 sec. 2.2). New third value of the existing key (solver change, 23.23.5) |
| cylinder | none | r_e = a = **1.746 mm**; h_e = a = **1.746 mm**; anchored at z = 0 (pinned: slab −1.746..0 mm) | Eq. A3 (r_e = drop DIAMETER) and Eq. A4 with the Erratum 14 floor, checked at THIS feed below. With no added mass the surface stays the plate top, so pinned and tracking coincide (user-accepted) |
| arc pressure | ON (σ_p = r_b) | **OFF** (`arc_pressure false`, new key) | **Deliberate, not an omission.** Ou 2018 sec. 2.3: the momentum sources S_j are buoyancy, heat-source motion, electromagnetic force and mushy-zone friction ONLY. P_a appears solely in Eq. 6, the post-hoc surface fit (sec. 2.5). Consistent with the flat surface: a surface pressure has nothing to act on |
| droplet impact pressure | ON (ṁ v/(π r²)) | **OFF** (`droplet_momentum none`, new value) | Same: P_d appears solely in Eq. 6 |
| r_b | 2.0 mm | **THE TUNED PARAMETER**: 1.5 / 2.5 / 3.5 mm | 23.23.2 |
| σ_j (Lorentz current radius) | √2 r_b | √2 r_b (follows each r_b) | Lorentz force KEPT: "electromagnetic force" is one of Ou 2018's S_j |

**Kept as production:** k_liq 304, μ 0.105 (Ou 2018 Table 1); dγ/dT −0.43e-3; Carman–Kozeny C 1.6e11; h 8 W/m²K on
the metal–gas surface and 8.4 on the walls; T_d 2673 K; U_S 8.3 mm/s; 200 A / 22 V; droplet radius 0.873 mm (it
sets a); β, emissivity, mesh (0.5 mm), plate (4 mm), domain, maxCo. Built by COPYING R1's inputs (production's
inputs + endTime 2.0, writeInterval 0.1, slab decomposition) and changing only the rows above.

**Budget at 112.3 mm/s, from the case's own cp and L** (h(T_d) = 1,931,630.787 J/kg and h(T_liq) = 1,150,516.708 J/kg,
the values production's and R1's solver logs print from `transportProperties.H13enh`):

| quantity | value |
|---|---|
| V̇ = π r_w² w_f | 1.270083e-7 m³/s |
| ṁ | 9.90665e-4 kg/s (user ~9.9066e-4) |
| I·U·η = 200 × 22 × 0.67 | **2948.00 W** |
| H_d = ṁ h(T_d) | **1913.60 W** (user ~1913.6) |
| of which melting to the liquidus, ṁ h(T_liq) | 1139.78 W (user ~1139.8) = **38.66 %** of I·U·η, the Erratum 19 surplus |
| of which superheat 1725 → 2673 K | 773.82 W (user ~773.8) |
| arc surface flux I·U·η − H_d | **1034.40 W** (user ~1034.4), 59.5 % of production's 1739.79 W |
| cylinder | 1913.60 W = all of H_d; mass path 0 W |

All agree with the user's figures to the printed digits. The solver's own startup print is checked against them in
the verification (23.23.5); any disagreement is reported, not absorbed.

**Erratum 14 floor at this feed.** Droplet frequency f = V̇ / (4/3 π R³) = 1.27008e-7 / 2.7869e-9 = **45.57 Hz**,
interval t' = 21.94 ms. Ou's A10/A12 (γ 1.2): h_c = 0.271 mm, the cavity bottom travel s first reaches h_c after
**0.91 ms** (s(t') = 27.6 mm); K&B's [1]-[2] form: h_c 0.530 mm, s = h_c at 1.76 ms. At γ 1.8: 0.50 / 0.98 ms. The
cavity refills within the first 2-8 % of every interval, so literal A4 is negative (−25.6 mm Ou form, −34.5 mm K&B
form) and **the floor applies: h_e = a = 1.746 mm.** (Check of the formula: at 39.25 Hz it reproduces Erratum 14's
s = 15.8 mm.)

**Residual gaps, NOT implemented (declared):**
1. **Vaporisation** (Ou 2021: evaporative loss with accommodation 0.05). Off: `Tvap` is coupled to recoil in this
   solver. Max metal T is reported against ~3134 K.
2. **h = 80 W/m²K inside the arc radius** (Ou 2021 sec. 2.1). One `h_conv_Wm2K` key only; the missing loss is
   ~(80 − 8) × π r_b² × (T − 300) ≈ 2-7 W over r_b 1.5-3.5 mm.
3. **Ou's post-hoc 2D deposit-surface fit** (2018 Eqs. 6-10). Not reproduced; with no added mass there is no
   deposit at all (crown and deposit area are therefore NOT comparable, 23.23.3).
4. **Single material** instead of H13 wire on an AISI 1040 plate.
5. **Our VOF free surface** instead of Ou's flat, fixed thermal-solve surface: with both pressures off and no mass,
   the surface is free to move only under Marangoni, buoyancy, Lorentz and gravity. Disclosed, not a choice.
6. **A transient window, not Ou's steady section.** Ou 2018 solves steady state in the arc frame; R4 is read at the
   2.0 s window below, which is not converged (as in 23.21-23.22). Disclosed beside every number.

#### 23.23.2 Stage 1: the r_b bracket

**Runs** (all three to t = 2.0 s, SEQUENTIAL, QUEUED BEHIND R2, launched by nothing until R2 has finished):

| run | case | r_b = σ_p (inactive) | σ_j = √2 r_b |
|---|---|---|---|
| R4a | `cases/ou-steel/ou7b-R4-rb1p5` | 1.5 mm | 2.12132 mm |
| R4b | `cases/ou-steel/ou7b-R4-rb2p5` | 2.5 mm | 3.53553 mm |
| R4c | `cases/ou-steel/ou7b-R4-rb3p5` | 3.5 mm | 4.94975 mm |

- **Why 1.5/2.5/3.5 (user):** at 112.3 mm/s the surface flux falls to 1034 W (59 % of production's) with 1914 W
  sub-surface, so the fit may land below 2.0 mm and must be BRACKETED, not extrapolated.
- **If a fitted value falls outside [1.5, 3.5], the cell says so ("below 1.5" / "above 3.5") and carries NO
  number. Nothing is extrapolated, and stage 1 stops there.**
- Production's mesh (0.5 mm) and plate (4 mm). **Slab decomposition** (`tools/slab_decomposition.py`, whole x-slabs
  19/19/19/19/18/18), required because the solver refuses split columns for any cylinder source; disclosed as for
  R1/R2 (23.22, 23.22.3 decomposition confound).
- **Guards:** the one-sided P4 guard (`tools/stop_guard.sh`, CHECK_T 1.0 s, R_LO −3.5 %, jump 0.3 points from
  t ≥ 0.3 s; A_MAX is moot with no deposit). No bar, target or isotherm is adjusted.
- **Solver:** a SEPARATE binary built from the commit that adds `droplet_mass none` (23.23.5), placed on the PATH by
  R4's Allrun only. R2 stays on 4a0f86f.
- **Order and time:** R4a → R4b → R4c after R2 (R2 expected ~05:00 2026-12-19); ~16-17 h each, so stage 1 ends
  ~2026-12-21. Per-write trajectories via `tools/watch_traj.sh`.

#### 23.23.3 Measurement and fitting (fixed now)

**Window:** sec. 23.21's, for comparability: planes 2.75 / 3.25 / 3.75, 1585 K ENVELOPE, at 2.0 s
(`tools/bead_trajectory.py`, definitions unchanged). Reported per run: width at the 0.25 mm plane w₀.₂₅, width at the
plate surface w_s, penetration d, fused area below the plate A. Crown and deposit area are **NOT comparable: no
deposit exists with `droplet_mass none`.** They are stated as such, never reported as zeros.

**PLANE DISCIPLINE.** Ou's widths (7.66) and the macrograph's 7.42 are at the PLATE SURFACE; the model's w is at the
top plate cell centres, z = −0.25 mm. With no deposit there is no metal above z = 0, so the surface width is
**extrapolated linearly from the two top cell planes**, per x-plane:
    w_s = w(−0.25) + [w(−0.25) − w(−0.75)] × (0.25/0.50) = 1.5 w(−0.25) − 0.5 w(−0.75),
then averaged over the three planes (`bead_trajectory.py --surface`, an opt-in extension; default output unchanged).
The offset w_s − w₀.₂₅ is reported beside it; the macrograph's own offset is +0.30 mm (sec. 8.4: 7.40 vs 7.10, same
method). Pairing: 7.66 and 7.42 ↔ w_s; 7.10 ↔ w₀.₂₅. **Never mixed.** If the 1585 K envelope does not reach
z = −0.75 at a window plane, w_s is "not clean" at that run and only the offset-free w₀.₂₅ is used.

**Targets.**

| set | metric | target | plane | status |
|---|---|---|---|---|
| **A** (Ou's computed 7b) | width | 7.66 ± 0.05 mm | surface | Erratum 7, 300 ppi. User's remeasurement 7.63 (recorded as the user's; no repo file holds it) |
| A | penetration | 3.12 ± 0.05 mm | — | Erratum 7. User's remeasurement 3.12 (the user's) |
| A | fused area below the plate | 12.60 ± 0.44 mm² | — | sec. 17. **Itself inferred from a ratio** (10.08 × 1.25; 9.53 × 1.32 = 12.58); ±0.44 = 1.25 × 0.35 |
| **B** (macrograph) | width | 7.42 ± 0.10 mm | surface | sec. 8.1 |
| B | width | 7.10 ± 0.12 mm | 0.25 mm | sec. 8.4, the Phase 2 fit target |
| B | penetration | 2.80 ± 0.20 mm | — | **LOWER BOUND** (Erratum 18) |
| B | fused area below the plate | 10.08 ± 0.35 mm² | — | **LOWER BOUND** (Erratum 18) |

**Fitting rule.**
- Each metric m(r_b) is interpolated **piecewise-linearly** between the two bracket runs that straddle the target
  (primary). Sensitivity: the quadratic through all three runs; the difference between the two is the interpolation
  uncertainty, reported with every cell.
- The target's own ± is mapped to r_b through the local slope.
- A metric not monotonic over the bracket: every crossing is reported.
- Target outside the three runs' range: "outside [1.5, 3.5]", no number (23.23.2).
- **BOUND DISCIPLINE.** Depth (and fused area) FALL with r_b (sec. 23.21: +50 % r_b, −26 % depth). The true
  experimental penetration is ≥ 2.80, so the r_b fitted to 2.80 is an **UPPER BOUND on r_b**, not a value; likewise
  the r_b fitted to 10.08 mm². Those two cells are labelled "≤". (If R4 shows depth or area RISING with r_b, the
  direction of the bound flips, and is stated.)

**WHAT IS REPORTED (stage 1 end).**
1. The fitted-r_b table, three metric rows (width, penetration, fused area) × two sets; set B's width row carries
   both planes. Every cell with its interpolation, its uncertainty and its plane. **Not collapsed to one number.**
2. **Within set A:** the three fitted values AGREE if their intervals (target ± and interpolation uncertainty) overlap
   pairwise. Agreement = Ou's inputs are mutually consistent and our implementation is close to his; scatter = they
   cannot all be right together, reported as max − min in mm of r_b.
3. **Within set B:** AGREE if the two width fits overlap AND both lie at or below the two upper bounds. A width-fitted
   r_b ABOVE a bound is an inconsistency.
4. **Between A and B, THE HEADLINE:** the gap r_b(A, 7.66 surface) − r_b(B, 7.42 surface), same plane, in mm of r_b.
   Also the penetration pair r_b(A, 3.12) vs r_b(B, ≤ at 2.80). See the SET-B BIAS below.
5. Whether any fitted r_b lies outside the 2-4 mm physical GMAW arc radius (`ou-feasibility-check.md`): outside means
   r_b is absorbing model error rather than measuring an arc, the conclusion sec. 23.21 reached for production.

**SET-B BIAS (pre-registered).** 112.3 mm/s makes R4 self-consistent with SET A, not with the experiment, which
deposited ~96.7 mm/s (13.18 mm²). R4's H_d is therefore **+16.1 %** above what the macrograph implies (1913.6 vs
1648.2 W), its surface flux −20.4 % (1034.4 vs 1299.8 W at η 0.67), its cylinder +265.4 W. **Because no mass is
added, the total heat entering the plate is I·U·η = 2948 W in both cases: the bias is a PARTITION shift of 265.4 W
(9.0 % of the budget) from the r_b Gaussian into the 1.746 mm cylinder, not a change of total heat.** The set-B
fitted r_b inherits it, so the A-vs-B gap is not pure formulation error. **Stage 1 cannot measure the bias**: no run
at 96.7 mm/s is in it. It is therefore reported in input terms with its expected sign, and the gap is quoted GROSS
with that statement beside it. Netting it quantitatively needs one more run (96.7 mm/s at the set-B surface-width r_b,
~16 h); whether to run it is the user's decision at the stage-1 report.

#### 23.23.4 The Erratum 19 test (as defined 2026-12-17, accepted by the user 2026-12-18)

- **Penetration is read AT THE WIDTH-FITTED r_b**, never at the penetration-fitted one (which matches by
  construction). **Primary: the set-A surface-width fit (7.66)**, where R4 reproduces Ou's own width, so that the
  question is "does Ou's formulation, at Ou's width, overshoot the experiment's depth as Ou does". Secondary: the two
  set-B width fits (7.42 surface, 7.10 at 0.25 mm). The interpolated d at each, with its uncertainty.
- Compared with the macrograph's **2.80 mm (LOWER BOUND)** and Ou's computed **3.12 mm**.
- **Verdict words, fixed now:** **CONSISTENT WITH** Ou's over-prediction if d > 3.00 mm (2.80 + its 0.20 reading
  uncertainty); **NOT CONSISTENT WITH** it if d < 2.80 mm (the model then under-reaches even the lower bound);
  **INDETERMINATE** for 2.80 ≤ d ≤ 3.00. If the width target lies outside the bracket, the test is not read.
- **The limit, stated plainly:** at 7b the macrograph depth is a lower bound (Erratum 18), so R4 can only be
  CONSISTENT with an over-prediction, never establish one. **And R4 cannot establish the MECHANISM:** it has no
  mass-added twin, so the ~1139.8 W melting surplus cannot be separated from our free-surface solver, mesh, plate and
  single material. Erratum 19 is upgraded or weakened in WORDING only, within that limit.

**Stage 2 is NOT started** (user): a confirmation at Ou's mesh (0.4 mm) and substrate (17 mm), ~70 h (estimated
2026-12-17 from the cell count: ~625k cells, ~3.5× production, × 1.25 for the time step). Two candidate r_b values
will exist (set A and set B); which one it confirms is the USER's decision. The stage-1 r_b will not transfer exactly
to stage 2 (r_b is mesh-dependent, CLAUDE.md "Mesh"). Stage 1 STOPS and reports.

#### 23.23.5 Implementation and verification plan (written before the code)

- **Solver (one commit):** `droplet_mass none` (no spheres, no time-averaged mass; cylinder power = H_d; requires
  `cavity_source true` and an explicit `droplet_cavity_anchor`; refuses `droplet_mass_radius_m` and
  `droplet_T_inject_K`); `droplet_momentum none` (no droplet momentum; allowed ONLY with `droplet_mass none`);
  `arc_pressure` Switch, default true (false: pArc ≡ 0). Every default unchanged.
- **Separate binary** `$FOAM_USER_APPBIN/r4/laserbeamFoam`, built from that commit in an untracked sibling copy of the
  solver directory; R4's Allrun prepends that directory to PATH. The installed `laserbeamFoam` (4a0f86f, R2's) is not
  touched.
- **Verification before launch** (short, low rank count, niced, alongside R1; cost reported):
  - V1: the discrete and timeAveraged paths of the new binary byte-identical to 4a0f86f over 20 steps.
  - V-R4: a 0.02 s run of the R4 configuration from t = 0: startup prints vs the budget table; cylinder field
    integral = H_d at every write; Σα·V unchanged (no mass); pArc ≡ 0 and pDrop ≡ 0; no dropletMassSink written;
    no FATAL; energy audit residual.
- **Commit and push** the pre-registration, Erratum 20 and the solver before stage 1 launches (user).

#### 23.23.6 Implementation and verification (2026-12-18; solver 5f9bbf3; `results/ou7b-2323-V.txt`)

**Solver 5f9bbf3** (`createFields.H`, `updateArcPressure.H`, `updateDropletSource.H`): `droplet_mass none`,
`droplet_momentum none` (only with it), `arc_pressure` (Switch, default true). Every default unchanged.
- **Separate binary:** built (niced, 2 min 46 s) from `git archive 5f9bbf3` in an untracked sibling copy of the solver
  directory, `EXE = $(FOAM_USER_APPBIN)/r4/laserbeamFoam`. The installed `laserbeamFoam` is untouched (md5
  f2466d8c..., = the 4a0f86f copy now also kept as `laserbeamFoam.4a0f86f`): that is what R2 will run.
- **R4 cases** `cases/ou-steel/ou7b-R4-rb{1p5,2p5,3p5}` built by copying R1's inputs; caseParameters as 23.23.1
  (diff against R1: arc_power_W, arc_rb_m, arc_eta, arc_Hd_W, sigma_p_m, sigma_j_m, wire_volume_rate_m3_s,
  droplet_momentum, droplet_mass, droplet_mass_radius_m removed, arc_pressure false). Their Allrun prepends
  `$FOAM_USER_APPBIN/r4` to PATH and refuses to start if that binary is not first.

**V1, the other paths unchanged** (20 steps from production's 2.0 s state, 6 ranks, new binary vs 4a0f86f):
discrete 0 of 181 files differ, timeAveraged (R1/R2's path, slab decomposition) 0 of 193, including
uniform/dropletState; logs identical except the case path. **PASS.**

**V-R4, the R4 configuration** (ou7b-R4-rb2p5's inputs, t = 0 → 0.02 s, 2 ranks slab 56/56, niced, alongside R1;
wall 34 min):

| check | result |
|---|---|
| startup budget | arc 1034.401368 W + mass 0 + cylinder 1913.598632 W = 2948 W; **matches 23.23.1** (1034.40 / 1913.60) |
| arc pressure | "OFF (arc_pressure false ...)"; max \|pArc\| = 0 at every write |
| droplet momentum / mass | "momentum: NONE", "MASS: NONE"; 0 placements; pDrop and dropletMassSink not written |
| cylinder | 1913.598632 W at every write (rel ≤ 4.6e-10); log closure 1.4e-14 J; 52 columns, 208 cells, slab −1.746..0 mm |
| no mass added | Σα·V = 7200.0000 mm³ (the 60 × 30 × 4 mm plate) at every write |
| α in [0, 1], no NaN, no FATAL | yes |
| energy audit (LATENT alpha) | in 2948.00 W; residual +0.01 % at 0.02 s |

**PASS.** Limit: 0.02 s from t = 0 reaches 1045 K, so no melting is exercised. The none path has no state-dependent
gate (a fixed source), and the cylinder with a molten pool was exercised in 23.22.3's V2.

**Measurement tools.**
- `tools/bead_trajectory.py --surface` (automatic for `droplet_mass none`): adds w(−0.75), w_s and the offset. Default
  output byte-identical to before (checked on production to 0.5 s), so R1/R2's running watchers are unaffected. On
  production at 2.0 s (deposit present, for scale only): w₀.₂₅ 7.738, w(−0.75) 6.907, extrapolated w_s 8.154,
  offset +0.416 mm (macrograph +0.30).
- `tools/r4_fit.py`: the 23.23.3/23.23.4 rule in code (piecewise-linear primary, quadratic sensitivity, target ±
  through the slope, bounds labelled, "OUTSIDE, no number" beyond the bracket, the Erratum 19 verdict). Tested on
  synthetic rows only; no R4 number exists.
- `tools/queue_2323.sh <queue_2322 PID>`: waits for the 23.22 queue to exit, then for no laserbeamFoam process, then
  REQUIRES R2's log to have reached t = 2.0 with no FATAL (otherwise launches nothing and logs why), then
  R4a → R4b → R4c with the same three watchers as R1/R2.

#### 23.23.7 R4 DROPPED (user, 2026-12-19 ~01:29), before any R4 run started

**User instruction:** "drop R4 and record that it was dropped."

- **What was stopped.** The R4 waiter `tools/queue_2323.sh 10784` (PID 37308) and its `sleep` child, killed by PID at
  2026-12-19 01:29:01 (logged in `results/ou7b-2323.queue-R4.txt`). It was still waiting for the 23.22 queue; R2 was at
  t = 1.714 s. **No R4 case ever ran:** `cases/ou-steel/ou7b-R4-rb{1p5,2p5,3p5}` hold inputs only (no logs, no time
  directories). R1/R2's queue, watchers and solver were not touched (checked after: queue_2322 PID 10784 and the
  6 ranks alive; installed laserbeamFoam md5 f2466d8c050ab129ecbe26dbba203e52, unchanged).
- **No R4 number exists**, so the drop cannot have been influenced by an R4 result.
- **The user's reasoning** (as discussed 2026-12-19): R4 is a replication fit, not on the path to closing Phase 2; its
  r_b would not transfer to the baseline (eta 0.67, no added mass, no pressures); it has no deposit, so it cannot serve
  Phase 3; it would have cost ~48 h of the only machine. (A first stated reason, "R4 has no melt pool", was corrected
  before the decision: R4 has a melt pool but no deposit.)
- **What is lost, recorded:** the code-to-code check of our solver against Ou's own computed 7b section; the
  pre-registered Erratum 19 test (23.23.4), which therefore stays an UNVERIFIED INFERENCE; an r_b anchor from Ou's own
  model.
- **What stays:** Erratum 20 (feeds vs plotted deposits), the solver's `droplet_mass none` / `droplet_momentum none` /
  `arc_pressure` switches (5f9bbf3; every default unchanged), the separate r4 binary, the R4 case inputs and
  `tools/r4_fit.py`, `tools/queue_2323.sh` (all unused). Nothing is deleted.
- Next: 23.22.5 (choose R1 or R2, run it to 3.614 s).

#### 23.23.8 R4 REINSTATED as ONE run at r_b = 2.0 mm (user, 2026-12-19 ~12:40), PRE-REGISTERED before it starts

**User instruction (2026-12-19):** "i want r4 to run only using one value of rb". Asked which value, the user chose
**2.0 mm** (offered 2.0, 2.5, 1.5, 3.5; 2.0 recommended because it is production's, R1's and R2's r_b).
- Context, disclosed: written while R2's extension runs (sec. 23.22.6). Seen so far: R1/R2 at 2.0 s (23.22.6),
  and the argument given to the user that day that Ou's pointed fused zone comes mainly from putting ALL of H_d in the
  1.746 mm column (Ou ~50-65 % of the power in the column, R2 ~20 %), supported by the order production → R2 → R1.
- **No R4 run has ever started.** The 23.23.7 drop is reversed for this ONE run only; the three-run stage 1, the bias run
  and stage 2 stay dropped.

**What changes from 23.23.**
- **Nothing is fitted.** With one r_b, the 23.23.3 fitting rule, the fitted-r_b table and the A/B r_b gap cannot be
  computed, and are not. r_b is FIXED at 2.0 mm, untuned. It is still a replication run of Ou's formulation, NOT a
  validation: the sec. 23.6 bars are never applied to it as pass/fail.
- **Case** `cases/ou-steel/ou7b-R4-rb2p0`: a copy of `ou7b-R4-rb2p5` (23.23.1 configuration) with ONLY arc_rb_m =
  sigma_p_m 0.0025 → 0.0020 and sigma_j_m → 0.0028284271 (= √2 r_b; production writes 0.00282843, a 3e-10 m
  difference). η 0.67, feed 112.3 mm/s, `droplet_mass none` (cylinder 1913.60 W), droplet momentum none, arc pressure
  off, slab decomposition, endTime 2.0, writeInterval 0.1. Solver 5f9bbf3, separate binary `$FOAM_USER_APPBIN/r4`
  (md5 b9547c2b...).
- **Queue:** `tools/queue_2323b.sh` (new; `queue_2323.sh` kept unchanged as the record). It waits for R2's
  `restart_aligned.sh` (PID 308132) to exit and for no laserbeamFoam to run, and launches ONLY if R2's latest
  processor time is 3.614; otherwise nothing launches and the user decides. Same three watchers (P4 guard, CHECK_T 1.0).
  ~16-17 h; start ~16:10 Dec 19, end ~09:00 Dec 20.

**Measurement (unchanged from 23.23.3):** sec. 23.21 window, planes 2.75 / 3.25 / 3.75, 1585 K envelope, 2.0 s,
`bead_trajectory.py` (surface columns automatic). Reported: w₀.₂₅, w_s (linear surface extrapolation, offset beside it;
"not clean" rule kept), penetration d, fused area A, d/w, ff. **Crown and deposit area: NOT COMPARABLE** (no deposit),
never reported as zeros. Plane pairing kept: 7.66 and 7.42 ↔ w_s; 7.10 ↔ w₀.₂₅; never mixed.

**Reported (differences only, no pass/fail):**
1. Against **set A**, Ou's computed 7b: w_s vs 7.66, d vs 3.12, A vs 12.60 (inferred). The code-to-code difference at
   r_b 2.0. Since Ou's r_b is unpublished, a difference is NOT attributed to implementation error alone.
2. Against **set B**, the macrograph: w_s vs 7.42, w₀.₂₅ vs 7.10, d vs 2.80 (LB), A vs 10.08 (LB), as 23.23.3.
3. Beside R1, R2 and production at the same window (23.22.6).

**Erratum 19 test (23.23.4) at a fixed r_b.** It is read with 23.23.4's verdict words (CONSISTENT WITH if d > 3.00;
NOT CONSISTENT WITH if d < 2.80; INDETERMINATE between) **only if R4's surface width lies within 7.66 ± 0.25 mm**
(±3.3 %, about Ou's own width error against the macrograph), i.e. if R4 at r_b 2.0 reproduces Ou's width. Otherwise d
and w_s are reported and the test is "NOT READ (R4 not at Ou's width)". 23.23.4's limit stands: it cannot establish
the mechanism.

**Predictions (pre-registered now; R4 against R1 at the same window, 2.0 s).** They test the formulation as a package
(η, feed, no mass, all of H_d in the column, no pressures change together), not the column alone:
- **P1:** the fused zone is more pointed: **ff < 0.646** (R1).
- **P2:** **d/w > 0.417** (R1), from w₀.₂₅ and d.
- **P3 (direction only):** w₀.₂₅ < 7.636 (R1), because the surface Gaussian carries 1034 W vs R1's 1740 W.
Each is scored MET / NOT MET once, at 2.0 s. A NOT MET P1 weakens the column-heat explanation given to the user on
2026-12-19 and is reported as such.

### 23.24 DECISION RULE FINALISED: "two or more misses" is the Phase 3 gate (user, 2026-12-19 ~16:40)

**User instruction (2026-12-19):** "finalize two or more misses".

**What it resolves.** Two rules were in force and overlapped. Sec. 23.6 said "validated ... on EVERY metric". Sec. 23.11's
decision rule (quoted under sec. 23.17) said "all pass → validated; only fused area misses → user decides; two or
more miss → do not proceed". Since fused area was dropped as a criterion (2026-12-13 01:41), a single miss on any of
the five metrics was undefined.

**The rule from now on (five metrics, sec. 23.6 bars 3.2 / 11.4 / 2.5 / 13.9 / 7.9 %, sec. 23.16 midpoint protocol):**

| misses | verdict | Phase 3 |
|---|---|---|
| 0 | **VALIDATED** (sec. 23.6 wording kept: smaller error than Ou's computed section on every metric) | proceed |
| 1 | **NOT validated on that metric.** The miss is named and its size reported wherever the run is cited. | **proceed**, with the miss documented as a known bias of the baseline |
| ≥ 2 | not validated | **do not proceed** |

- "Validated" is claimed only at 0 misses. A 1-miss run is a "Phase 3 baseline with a documented bias", never
  "validated".
- This replaces sec. 23.11's "only fused area misses → user decides" step. A 1-miss outcome no longer needs a
  separate ruling.
- Bars, targets, isotherm (1585 K), plane rule and metrics are unchanged.

**Disclosed: this ruling was made AFTER results were seen.** At the moment of the ruling, the 3.614 s midpoint results
of production (sec. 23.16) and R2 (sec. 23.22.7) and the eta 0.67 result (sec. 23.17) were all known to the user:

| run | literal misses | bound-aware (Erratum 18) definite misses | under this rule |
|---|---|---|---|
| production (r_b 2.0, eta 0.77) | 2 (width +9.9 %, penetration +15.6 %) | 1 (width) | literal: do not proceed; bound-aware: **proceed, 1 documented miss (width +9.9 %)** |
| R2 ta-tracking | 4 | 2 (width, crown) | do not proceed (both readings) |
| eta 0.67 | 3+ | ≥ 2 (width −4.5 %, penetration −27 %) | do not proceed (both readings) |

**The reading of the Erratum 18 lower bounds (penetration 2.80 and d/w 0.394) is NOT decided by this ruling.** Under
the literal reading, an error above +11.4 % on penetration (or above +7.9 % on d/w) is a miss. Under the bound-aware
reading (used for the sec. 23.22.5 choice), only an error below −bar is a definite miss, because the true value can lie
above the target. Production's outcome is decided by that choice alone. It is OPEN and needs the user's ruling; nothing
here selects it.

Caveat (carried from 23.22.7): on the 4 mm adiabatic plate the midpoint's 1585 K penetration is close to plate
saturation (production's bottom face peaks 1578 K, 7 K under the solidus). Any penetration verdict on this plate is
conditioned on the underside condition (sec. 23.13, Erratum 17).

### 23.25 PENETRATION IS COUNTED AT THE LIQUIDUS, 1725 K (user, 2026-12-19 ~16:50): every run to date now has ≥ 2 misses

> **REVERSED 2026-12-19 (user, sec. 23.26): penetration is read at 1585 K again. This section is kept as history; its liquidus numbers are diagnostics only.**

**User instruction (2026-12-19):** "count penetration at liquidus isotherm". Context: the user had argued earlier the
same day that, by definition, the fusion zone is the region above the liquidus, not the solidus.

**What changes.** For the sec. 23.24 gate, the **penetration** metric is read from the **1725 K (H13 liquidus)**
envelope. Everything else stays as registered:
- width at 1585 K, 0.25 mm plane, target 7.10;
- crown and deposit area are isotherm-free;
- **d/w stays at 1585 K** (both of its factors from the same isotherm, as the 7.9 % bar was derived). This is the
  least change. The user named penetration only, and this choice is recorded as an inference, not an instruction.
  With d/w at 1725 K, or from mixed isotherms, d/w also misses for every run below, so no verdict depends on it;
- target 2.80, bar 11.4 %, the sec. 23.16 midpoint (x 9.25-10.75) and the 1585 K time rule (the null condition) are
  unchanged.

Measured with the unchanged tool: `section_shape.py --midpoint --levels=1725,1585` (results
`results/<case>.midpoint.liq1725.t3p614.txt`, eta 0.67 at `t3p6`). Time rule: all four window planes FINAL in all
three runs.

**Disclosed:**
1. **Made AFTER every result was seen**, the same day as sec. 23.24. It supersedes sec. 23.1 (2026-12-11, 1585 K as
   the single fit isotherm) for penetration only.
2. **The bar is no longer like-for-like.** The 11.4 % bar is Ou's computed penetration 3.12 mm, read from Ou's
   **1585 K solidus** contour (Erratum 11), over the macrograph's 2.80. Our penetration is now read at the liquidus
   against the same bar and target. Ou's own liquidus depth is not published, so a liquidus bar cannot be derived.
3. **The Erratum 18 bound question becomes moot for penetration.** Every run's liquidus depth sits more than 40 %
   below the 2.80 lower bound, so the result is a definite miss under both readings.
4. Width is still read at 1585 K. The fusion-zone argument would put width at 1725 K too: production 5.463 (−23.1 %),
   R2 5.546 (−21.9 %). That would be another miss for every run and changes no verdict. It is not applied, because
   the user named penetration only.

**Result: sec. 23.24 gate, penetration at 1725 K** (width, crown, deposit, d/w as registered):

| run | width (1585) | penetration (1725) | crown | deposit | d/w (1585) | definite misses | gate |
|---|---|---|---|---|---|---|---|
| production (r_b 2.0, η 0.77), 3.614 s | 7.801 **+9.9 %** | 1.347 **−51.9 %** | 2.810 +1.8 % | 13.368 −0.5 % | 0.415 +5.3 % | **2** | **do not proceed** |
| R2 ta-tracking, 3.614 s | 7.786 **+9.7 %** | 1.546 **−44.8 %** | 2.958 **+7.2 %** | 13.555 +0.9 % | 0.482 +22.3 % (LB: literal miss only) | **3** (4 literal) | **do not proceed** |
| η 0.67 (cloud 95411), 3.6 s | 6.772 **−4.6 %** | 1.200 **−57.1 %** | 2.983 **+8.1 %** | 13.378 −0.4 % | 0.298 **−24.5 %** | **4** | **do not proceed** |

(1585 K penetration, for reference: production 3.237, R2 ≥ 3.750 clipped, η 0.67 2.017. 1725 K fused area:
production 5.20, R2 6.34, η 0.67 3.75 mm² vs 10.08 LB.)

**Consequence: under secs. 23.24-23.25 no completed run may proceed to Phase 3.** At the liquidus the model's pool
is about half the macrograph's depth (1.35-1.55 vs 2.80 mm). The 1.3-1.6 mm mushy band (sec. 23.22.6 diagnostic)
puts the solidus depth near or above the target while the liquidus depth sits far below it. Under this reading, the
depth problem flips from over-penetration (solidus) to under-penetration (liquidus). No mechanism is decided here.
The candidates already on record that move liquidus depth: enhanced k/μ (R3 k_liq showed depth −21.5 % at 1585 K),
the Marangoni coefficient, the cavity placement (R1 pinned depth +23 % at 2.0 s), and Ou's depressed-surface
arc/droplet pressure, which our runs do not reproduce (2026-12-19, to the user).

### 23.26 PENETRATION BACK AT THE SOLIDUS, 1585 K (user, 2026-12-19 ~17:30): sec. 23.25 REVERSED

**User instruction (2026-12-19):** "read penetration at solidus isotherm". It came after Claude pointed out that Ou's
computed 7b section, which sets every sec. 23.6 bar, is drawn at the H13 solidus. The user had also decided the same
day that the model stays all-H13, as Ou simulated it.

**Rule now in force:** all five metrics are read at **1585 K**, as in sec. 23.1 (2026-12-11). Penetration is again
like-for-like with Ou's computed 3.12 mm and the 11.4 % bar. The sec. 23.25 liquidus readings remain in
`results/*.midpoint.liq1725.*` as diagnostics only. The sec. 23.24 gate (0 / 1 / ≥ 2 misses) is unchanged.

**Disclosed:** sec. 23.25 and this reversal were both made on 2026-12-19, after every result was seen.

**Consequence: the Erratum 18 bound reading decides the verdict again.**

| run (sec. 23.16 midpoint) | literal misses | bound-aware definite misses | gate, literal | gate, bound-aware |
|---|---|---|---|---|
| production, 3.614 s | 2 (width +9.9 %, penetration +15.6 % over a LOWER bound) | 1 (width) | do not proceed | proceed, width miss documented |
| R2 ta-tracking, 3.614 s | 4 | 2 (width, crown) | do not proceed | do not proceed |
| η 0.67, 3.6 s | ≥ 3 | ≥ 3 | do not proceed | do not proceed |

That reading is OPEN (sec. 23.24) and needs the user's ruling.

### 23.27 WIDTH = BEAD WIDTH AT THE PLATE SURFACE, for every run (user, 2026-12-19 ~18:00)

**User instruction (2026-12-19):** "always measure bead width at the plate surface", clarified as "just take width of
bead at the surface".

**Definition (tools/bead_toe.py, `results/ou7b-bead-toe-width.txt`).** Width of the DEPOSITED BEAD where it meets the
plate (z = 0):
- in each x-plane, the bead's metal edge (alpha = 0.5, interpolated in y) is taken in the two lowest cell rows above
  the plate (centres z +0.25 and +0.75 mm);
- it is extrapolated linearly to z = 0: w₀ = w(+0.25) − (w(+0.75) − w(+0.25))·0.25/0.5;
- the value is the mean over the sec. 23.16 midpoint planes 9.25-10.75 (or the 23.21 window at 2.0 s);
- it uses the live field at the final write (the deposit there is solid).

**Target 7.42 mm** (the macrograph's bead toe, half-width 3.71, sec. 8.4). **Bar 3.2 %** (Ou's computed surface width
7.66 / 7.42). The bar was always a surface-width bar, so the comparison is now like-for-like.

This REPLACES the 1585 K fused width at the 0.25 mm plane (target 7.10) as the width metric. The old width is still
printed by section_shape.py and stays a diagnostic.

**d/w follows the width (an inference by Claude, disclosed; the user named width only).** The 7.9 % d/w bar was derived
from surface widths: (3.12/7.66)/(2.80/7.42). So d/w is now penetration (1585 K) / bead surface width, with target
**0.3774** (2.80/7.42; still a LOWER bound, Erratum 18). The old d/w (0.25 mm plane, target 0.394) is diagnostic.

**Disclosed:** made after every result was seen, the same day as 23.24-23.26.

**Results** (penetration at 1585 K per 23.26; crown and deposit unchanged):

| run | bead width @ z = 0 | vs 7.42 | d/w (surface) | vs 0.3774 | definite misses | literal misses |
|---|---|---|---|---|---|---|
| production, 3.614 s midpoint | 8.255 | **+11.3 % ✗** | 0.392 | +3.9 % ✓ | **1** (width) | 2 (+ penetration +15.6 %) |
| R2, 3.614 s midpoint | 7.700 | **+3.8 % ✗** | ≥ 0.487 | +29 % (over a LB) | 2 (width, crown) | 4 |
| η 0.67, 3.6 s midpoint | 7.194 | −3.0 % ✓ | 0.280 | −25.7 % ✗ | 3 (penetration, crown, d/w) | 3 |
| production, 2.0 s window | 8.248 | +11.2 % ✗ | - | - | - | - |
| R1 pinned, 2.0 s window | 7.626 | +2.8 % ✓ | 0.418 | +10.7 % (over a LB) | - | - |
| R2 tracking, 2.0 s window | 8.061 | +8.6 % ✗ | 0.357 | −5.4 % ✓ | - | - |
| R3 k_liq, 2.0 s window | 8.676 | +16.9 % ✗ | 0.234 | −37.9 % ✗ | - | - |

The gate verdicts are unchanged: production is 1 definite / 2 literal, and the Erratum 18 bound reading (open) decides
it. R2 and η 0.67 fail either way. Production's bead is 0.84 mm too wide at the surface, so its width miss grows from
+9.9 % (0.25 mm fused plane) to +11.3 %.

### 23.28 ERRATUM 18 BOUNDS: AN OVERSHOOT BEYOND THE BAR IS A MISS (user, 2026-12-19 ~19:00): the LITERAL reading

**User ruling (2026-12-19):** "i dont accept overshoot is not a miss. an overshoot cant go on indefinitely".

**Rule now in force** for penetration (target 2.80) and d/w (target 0.3774, sec. 23.27): both are TWO-SIDED, like every
other metric. |error| ≥ bar is a miss, whatever its sign. The lower-bound nature of the targets (Erratum 18) is still
disclosed, but it no longer exempts an overshoot. This closes the open question of sec. 23.24.

**Disclosed:** decided after every result was seen, the same day as 23.24-23.27.

**Gate (sec. 23.24) under all rules now in force** (width = bead width at the surface, 23.27; penetration at 1585 K,
23.26; two-sided, 23.28):

| run (sec. 23.16 midpoint) | width | penetration | crown | deposit | d/w | misses | gate |
|---|---|---|---|---|---|---|---|
| production, 3.614 s | 8.255 +11.3 % ✗ | 3.237 +15.6 % ✗ | 2.810 +1.8 % | 13.368 −0.5 % | 0.392 +3.9 % | **2** | **do not proceed** |
| R2, 3.614 s | 7.700 +3.8 % ✗ | ≥ 3.750 +33.9 % ✗ | 2.958 +7.2 % ✗ | 13.555 +0.9 % | ≥ 0.487 +29 % ✗ | **4** | do not proceed |
| η 0.67, 3.6 s | 7.194 −3.0 % | 2.017 −28.0 % ✗ | 2.983 +8.1 % ✗ | 13.378 −0.4 % | 0.280 −25.7 % ✗ | **3** | do not proceed |

**No completed run may proceed to Phase 3.** Production misses on width (+11.3 %) and penetration (+15.6 %). Its
penetration at the 2.0 s window (2.590, −7.5 %) was inside the bar: the midpoint overshoot is the along-track growth
(2.1 → 3.4 mm) attributed to heat accumulation in the 4 mm, nearly adiabatic, 60 × 30 mm plate (sec. 23.13).
**The R1 extension is no longer worth running as a validation attempt**: R1 puts the heat deeper than R2, and R2
already reaches the plate bottom by the midpoint, so R1's penetration overshoot is near-certain.

### 23.29 PHASE 3 GATE OVERRIDDEN BY THE SUPERVISOR (user, 2026-12-21 ~22:30): production is accepted as the Phase 2 result

**User, reporting the supervisor's decision (2026-12-21):** "i talked with my supervisor the production run is satisfactory
to move on to phase 3".

**What this decides.** The project proceeds to Phase 3 on steel with `ou7b-H13enh-rb2-prod` (η 0.77, r_b 2.0 mm, 3.614 s)
as the accepted no-field result. This SUPERSEDES the sec. 23.24 outcome for production ("2 or more misses: do not proceed")
and resolves the open Phase 3 gate question (phase3-ou-pair.md sec. 5). The Phase 3 pair already running (field on = cloud
96254, field off = local `ou7b-H13enh-eta0p77-rb2-p3-exaca`) is the Phase 3 study.

**What it does NOT change (to be disclosed in the thesis, every time production is cited):**
- Production is **not "validated"** under the pre-registered criterion (sec. 23.6 bars, sec. 23.24 gate): at the sec. 23.16
  midpoint it misses on **bead surface width 8.255 mm (+11.3 %, bar 3.2 %)** and **penetration 3.237 mm (+15.6 %, bar
  11.4 %)**; crown +1.8 %, deposit area −0.5 %, d/w +3.9 % pass. The wording is "accepted by the supervisor for Phase 3 with
  two documented misses".
- The penetration target 2.80 is a lower bound (Erratum 18), so the +15.6 % is an upper bound on that error; the miss
  stands under the sec. 23.28 two-sided rule.
- The decision was made after every result was seen (as were 23.24-23.28).
- **Production is not the Phase 3 baseline.** The Phase 3 runs differ from it in six model respects (phase3-ou-pair.md
  sec. 1): solved welding current with Joule heating, arc Lorentz as a body force (the CSF form doubled it), applied-B
  input, `marangoni_mushy true` (sec. 24: production had Marangoni zeroed below the liquidus), `Gauss upwind` for
  epsilon1, endTime 2.0 s. The supervisor accepted production; whether the Phase 3 field-off run reproduces production's
  section is a separate check (proposed: the same 2.0 s / plane comparison when the local run finishes).

**ALL PHASE 3 GATING DROPPED (user, 2026-12-21 ~23:00):** "drop all the phase 3 gate. tomorrow we will extract the exaca data from the two
H13 runs and give it to my thesis partner. then we will move on to runs with IN625." Dropped: the sec. 23.24 gate as a
condition for Phase 3, the proposed field-off-vs-production section check (sec. 23.29 last bullet), and the Zhao
η 0.86 r_b-calibration sequence (amendments 8, 8b, 9: local `zhao-spsl-p3-rb2-eta0p86` stays stopped at 0.1389 s,
96242 stays stopped, no run 3, no literal-heat-input run). Disclosure of production's two misses (sec. 23.29) stands.
NEXT: (1) 22 Dec, ExaCA export of the Ou 7b Phase 3 pair (96254 field on, local field off) for the thesis partner
(`tools/export_exaca.py`, generalised 2026-12-21: metal TL/TS from the case, Ou MESH_V2 core, lattice snapping);
(2) IN625 runs.

## 24. DISCLOSED LIMITATION (2026-12-21): every completed Ou run had Marangoni ZEROED below the liquidus

All 39 steel cases (local and cloud, production, R1-R4, eta 0.67, r_b sweep, plate25) carry no
`marangoni_mushy` key, so upstream's hard zero of the Marangoni force below the liquidus (1725 K)
applied: the 1585-1725 K mushy band, i.e. the edge of the fused zone where every width was read
(1585 K), had no surface-tension-gradient flow. Ou's own model shows no such gate (inference: not
mentioned in Ou 2018/2021). From 2026-12-21 the user's rule puts `marangoni_mushy true` in every
case (make_waam_case.py). Expected direction for steel (inference, untested): dsigma/dT < 0 ->
outward flow at the edge -> wider/shallower; production's misses were width +11.3 % and
penetration +15.6 %, which this would move in opposite directions. No Ou case has been re-run.


## 25. WIDTH AUDIT, every 7b width re-measured (user 2026-12-21: "check each width thoroughly")

Trigger: a Claude-project table gave "experiment 7.30, Ou 7.66 +4.9 %, ours 7.801 +6.9 %". That pairs a SURFACE width
(7.30) with our 1585 K width 0.25 mm BELOW the surface (7.801): two planes, error understated. Every width below was
re-measured from the native PDF image (`tools/width_audit_7b.py`; pdfimages, 300 ppi) or re-run from the case
(`bead_toe.py`, `section_shape.py --midpoint`, production at 3.614 s, x 9.25-10.75). Model values reproduce exactly.

**Photo checks.** (1) The PDF image is natively 69.0 px/mm (bar 207 px / 3 mm). Sec. 8.1's "137.7 px/mm, a
higher-resolution render" is a 2x upsample of the same pixels: no extra detail (the 7.42 value stands regardless).
(2) Centreline: the photo is a half-section and every width is 2 x half-width from its left edge; a circle fit to the
crown puts the apex 0.03 mm from that edge (parabola fits -0.08..+0.19): +-0.15 mm on the full width, no bias.
(3) Plate surface row 970.5 +- 1. Surface width 7.35-7.47 over row +-1 and three thresholds, central 7.41: confirms
7.42 +- 0.10. Erratum 7's 7.30 is the same edge at a stricter threshold, ~0.06 mm above the surface.
(4) The fusion line IS visible just below the surface near the toe (fused ~115 vs plate ~90 grey): 7.15 at 0.25 mm
below, consistent with 7.10 +- 0.12 (sec. 8.4).

| plane | experiment | Ou computed | Ou error | ours (production, midpoint) | our error |
|---|---|---|---|---|---|
| **bead at plate surface (CRITERION, sec. 23.27)** | 7.42 +- 0.10 | 7.66 | +3.2 % | 8.255 | **+11.3 %** |
| same, two-row rule on all three (z +0.25/+0.75 extrapolated) | 7.46 | 7.65 | +2.5 % | 8.255 | +10.7 % |
| bead 0.25 mm above the surface (no extrapolation) | 7.03 | 7.46 | +6.1 % | 7.573 | +7.7 % |
| bead 0.75 mm above the surface | 6.17 | 7.09 | +14.9 % | 6.209 | **+0.6 %** |
| melted zone 0.25 mm below the surface, 1585 K | 7.10 +- 0.12 | 7.33 | +3.2 % | 7.801 | +9.9 % |

Ou's computed 1585 K width 0.25 mm below the surface (7.33) was "not measured" before; it is now.
**Finding:** our excess width sits in the bottom ~0.5 mm of the bead (a spread foot): at 0.75 mm above the plate the
model matches the photo to 0.6 % (Ou's computed section is 15 % wide there). The surface value is a linear
extrapolation across one 0.5 mm cell, so it is mesh-sensitive (disclosed). No verdict changes: width misses at every
plane except 0.75 mm above, which is not a criterion.

### 25.1 Height and depth, same audit (user 2026-12-21)

**Crown (photo, native 69 px/mm):** top edge at the centreline 2.70-2.73 mm above the plate (25/50/75 % thresholds,
cols 493-497; surface row 970.0-971.6 across the far field), **2.72 +- 0.03**, the same as Erratum 7's 2.72 +- 0.05.
The adopted 2.76 +- 0.05 (sec. 17) is the user's reading of a per-panel image at 66 px/mm that is not in the repo, so
it cannot be re-checked here. Ou computed 2.68-2.69 (red top at cols 485-490): confirmed.
**The crown verdict sits inside measurement resolution:** vs 2.76, Ou -2.5 % (the bar), ours 2.810 +1.8 % PASS; vs
2.72, Ou -1.1 % (bar), ours +3.3 % MISS. The reading uncertainty (+-1.1-1.8 %) is as large as the bar, and the model's
own crown alternates 2.62/2.99 between adjacent planes (mesh-locked, sec. 23.16). NOT changed: target stays 2.76
(user decision needed).
**Depth (photo):** at y 0.06-1.57 mm the metal ends at a FLAT boundary 2.80-2.83 mm below the surface with dark field
(55-65 grey) below, where a 4 mm plate would still be grey: Erratum 18 confirmed on the native image, 2.80 is the edge
of the visible field, a LOWER BOUND. Ou computed 3.12 (red bottom at cols 485-491): confirmed. Ours 3.237 (window
3.196-3.276), along the bead 2.105 (x 0.25) -> 3.399 (x 13.25), not steady; 2.590 at the 2.0 s window.

### 25.2 Width at every height, photo vs Ou computed vs ours (user 2026-12-21)

Ours: `tools/width_profile.py` (deposit alpha 0.5 edge above the plate, live at 3.614 s; 1585 K envelope below;
mean of planes 9.25-10.75; reproduces 7.573 / 6.209 / 7.801). Photo above the plate: bead edge (half-level). Photo
below: fused (light, ~106-115 grey) vs plate (dark, pitted, ~90) boundary, scanned in from the plate side with a 7x7
smoothing and an 8 px run at grey 106 (lower thresholds jump onto light plate patches); checked by eye on a
contrast-stretched crop. Below 2.02 mm the "3mm" inset covers everything beyond 1.70 mm from the centreline: no
fusion-line reading there. A pore sits on the line at ~1.5-1.75 mm. Ou: red (>= 1585 K) region on the plot axes.

| z (mm, + above plate) | photo | Ou computed | Ou error | ours | our error |
|---|---|---|---|---|---|
| +2.25 | 3.20 | 3.83 | +19.7 % | 2.801 | -12.5 % |
| +1.75 | 4.44 | 5.43 | +22.4 % | 4.059 | -8.5 % |
| +1.25 | 5.14 | 6.43 | +25.2 % | 5.133 | -0.1 % |
| +0.75 | 6.17 | 7.09 | +14.9 % | 6.209 | +0.6 % |
| +0.25 | 7.03 | 7.46 | +6.1 % | 7.573 | +7.7 % |
| 0 (surface, criterion) | 7.42 | 7.66 | +3.2 % | 8.255 (extrapolated) | +11.3 % |
| -0.25 | 7.10 (7.10-7.19) | 7.33 | +3.2 % | 7.801 | +9.9 % |
| -0.75 | 4.6 (4.6-4.8) | 6.24 | +36 % | 7.112 | +55 % |
| -1.25 | 3.4 (3.36-3.42) | 4.88 | +44 % | 6.141 | +81 % |
| -1.75 | 3.1-3.3 (pore) | 3.11 | -3 to +0 % | 4.872 | +48 to +57 % |
| -2.25 | hidden (inset) | 2.06 | - | 3.570 | - |
| -2.75 | hidden (inset) | 1.53 | - | 2.103 | - |

**Finding.** Above the plate our bead profile matches the photo to within 1 % from +0.75 to +1.25 mm and is
narrower near the crown; Ou's computed deposit is 15-25 % too wide over the whole upper bead. Below the plate the
photo's fusion zone is a shallow wide dish (7.1 mm at 0.25, 4.6 at 0.75) over a narrow finger (~3.2-3.4 mm wide from
1.25 mm down, to at least 2.80); both models make a bowl, ours much fuller (+55 to +81 % at 0.75-1.25 mm). This is
the fill-factor failure (sec. 23.6) resolved by depth; it is not visible in any single-plane width.
