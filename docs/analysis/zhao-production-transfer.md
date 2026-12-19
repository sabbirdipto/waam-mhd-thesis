# Zhao 2021 SPSL with the PRODUCTION model: a transfer test (pre-registered 2026-12-19)

**Decision (user, 2026-12-19):** "i wanna use the production model on zhao validation".
This reopens, for this one run, CLAUDE.md's "Do not frame new results against Zhao"
(2026-12-06). The Zhao replication stays CLOSED AS A FINDING. This run is something
different: the 7b production model, **unchanged and untuned**, given Zhao's alloy and
process, predicting Zhao's EXPERIMENT. Nothing is fitted, so a pass or a miss is a
prediction result.

It is NOT a Phase 3 gate. It changes nothing about the Ou 7b verdict (production: 2 misses,
sec. 23.28), and Al-5Mg stays retired as a thesis alloy (2026-12-06). It reports whether the
production model transfers to a second alloy and process.

Earlier in the session (same day) Claude advised against tuning r_b on Zhao: Zhao uses
Goldak, not r_b; his experiment publishes only two numbers; and in Case A every
creep-immune pool size was short of Zhao's simulation at once. This transfer run replaces
that idea. r_b is NOT tuned.

## 1. Decisions (user, 2026-12-19, asked one by one before any run)

| item | decided | note |
|---|---|---|
| model | production, unchanged | 7b `ou7b-H13enh-rb2-prod` physics, solver binary 4a019a1 |
| eta | **0.77** (production) | Asked with this explanation: 0.77 is a setup value (Häelsig 2015 pulsed-arc eta_eff, steel only; Ou 2021 uses it uncited), not measured for Al. The old Al 0.85 was chosen after 0.70 failed to melt. |
| liquid k / mu | **Zhao's plain Al-5Mg values** (Table 4, `materials/transportProperties`) | production's Ou 2018 enhancement factors (k x9.8, mu x18.4) are NOT applied |
| darcy_A | **1.0e9, Carman-Kozeny** 180·mu/d², mu 1.25e-3 (Al-5Mg), d 15 µm | Zhao publishes neither a value nor a dendrite spacing. Uncertainty stated in advance: d 5-20 µm -> 5.6e8 .. 9.0e9. Production's 1.6e11 would imply d 2.5 µm on Al. |
| bars | **Zhao's blanket 15 %** ("maximum dimensional error does not exceed 15%", Zhao sec. 4) | the like-for-like alternative (his own SPSL errors, 13.9 % / 1.9 %) was offered and not chosen |

## 2. Settings Claude chose (disclosed, not user decisions)

Rule: production's model and method wherever it is a modelling choice; Zhao's published
inputs wherever Zhao gives a usable value.

| item | value | source / reason |
|---|---|---|
| heat source | Ou surface Gaussian, r_b 2.0 mm | production. Zhao's own arc-pressure/current radius is also 2 mm (Table 4) |
| surface power | I·U·eta - H_d = 1663.2 - 762.5 = **900.7 W** | H_d = solver's staged integral, 300 -> 1506 K (Case A had 1073.8 W at eta 0.85) |
| arc pressure, Lorentz | sigma_p = r_b, sigma_j = sqrt(2)·r_b, pressure ungated (arc_p_zmax = top), substrate_L 4 mm | production |
| gas jet | none | production (Zhao's gas properties are unpublished anyway) |
| droplets | radius 1.105 mm (Zhao Eq. 30, 30 Hz), T 1506 K (Zhao Table 3), **v 0.711 m/s**, momentum as pressure (Ou Eq. 9 form) | v is the K&B chain at 135 A (`droplet-model-derivation.md` sec. 5), production's method; Zhao's 0.9 m/s is internal circulation, not impact speed (CLAUDE.md) |
| process | 135 A, 16 V, 20 mm/s, 150 mm/s of 1.2 mm wire (1.696e-7 m³/s) | Zhao Table 2 |
| coupon | 50 x 30 x 4 mm, x[-15,35] y[-15,15], air to z +7 mm | Zhao sec. 2-3 (7 mm air is Zhao's) |
| walls | h 80 W/m²K on substrateBottom, farField and plateEnds (real coupon edges) | Zhao Table 3 Eq. 29. Production's 8.4 was for TRUNCATED faces of Ou's large plate |
| free-surface h_conv | none | production (it writes no h_conv_Wm2K) |
| emissivity | emS 0.3 / emL 0.15 | the Al file; Zhao gives only a symbol |
| vaporisation | off (Tvap 1e6) | production and the Al file |
| mesh | MESH_V2 topology, 0.5 mm, 98 x 50 x 22 = 107,800 cells, plate ends on a WALL patch | production; removes the outlet leak of the old Al mesh |
| track | arc x -10 -> +30 mm over 2.0 s = Zhao X 5 -> 45 | arc-on at Zhao X = 5.00 (`zhao-fig11-measured.md` check 4); our x = Zhao X - 15 |
| writes | every 0.016 s (0.832 s and 2.0 s both on the grid) | 0.832 s is Zhao's Fig. 11 time |
| decomposition | simple (6 1 1) | production |

Build: `python3 tools/make_waam_case.py --zhao` -> `cases/zhao-al/zhao-spsl-prod` (no gas; superseded by AMENDMENT 3 -> `zhao-spsl-gas-rb2`).

## 3. Criterion (pre-registered)

Zhao Table 5, SPSL, EXPERIMENT:

| metric | experiment | Zhao's simulation | pass band (15 %) |
|---|---|---|---|
| deposit height at Zhao X = 25 mm (our x = +10) | 1.80 mm | 1.55 | **1.53 - 2.07** |
| deposit length | 43.28 mm | 42.47 | **36.79 - 49.77** |

**Both in band = the production model reproduces Zhao's SPSL experiment within Zhao's
own 15 %. Either out = it does not.** ~~No other number decides it.~~ **Superseded by AMENDMENT 1 below (four metrics).**

### AMENDMENT 1 (user, 2026-12-19 ~22:20, BEFORE the run started): bead width and penetration added

"add bead width and penetration to validation criteria". Both are now measured from Zhao's own
experimental section, Fig. 18a (`docs/analysis/zhao-fig18a-measured.md`, `tools/zhao_fig18a.py`).
The criterion becomes **four metrics, all must be in band (15 %)**:

| metric | experiment | pass band (15 %) | measured how |
|---|---|---|---|
| deposit height at our x = +10 | 1.80 mm (Table 5) | 1.53 - 2.07 | as below (unchanged) |
| deposit length | 43.28 mm (Table 5) | 36.79 - 49.77 | as below (unchanged) |
| **bead width at the plate surface** | **7.23 mm** (Fig. 18a, 2 x half) | **6.15 - 8.31** | `tools/bead_toe.py` (sec. 23.27 rule: alpha 0.5 deposit edge at z +0.25/+0.75 extrapolated to z = 0), mean of the planes x 9.25-10.75, t = 2.0 s |
| **penetration** | **1.0 mm** (Fig. 18a fusion line, 0.97-1.01) | **0.85 - 1.15** | depth of the **815 K (Al-5Mg solidus)** isotherm below z = 0 in the ENVELOPE (cell-wise max T over all writes), column maximum, mean of the planes x 9.25-10.75 (`tools/section_shape.py --midpoint --levels=815`; sec. 23.16/23.26 protocol) |

Caveats carried from the Fig. 18a reading:
- the full width assumes a symmetric bead;
- the photo's scale comes from the plot axes, checked to 3-4 % by the crown (1.74 vs Table 5's 1.80);
- the penetration band (+-0.15 mm) is under a third of a 0.5 mm cell, but the isotherm depth is
  interpolated, not quantised.

"Validated" for this transfer test = all four in band. It is still not a Phase 3 gate.

### AMENDMENT 2 (user, 2026-12-19 ~23:00, BEFORE run 1 started): r_b CALIBRATION on penetration

"i want to calibrate rb to fit zhao data". The user chose: fit metric = **penetration**, and
**sequential local runs**. This turns the study from a pure transfer test into a
**one-parameter calibration**. Run 1 (r_b 2.0) is still reported as the transfer result.

- **Why penetration.** On steel at 2.0 s (sec. 23.21), r_b 2.0 -> 3.0 changed width by -1.7 %
  (log elasticity -0.04) and depth by -26 % (elasticity -0.75). r_b is a depth lever. Width
  and crown are effectively not r_b-controlled, so they stay as real tests.
- **Fit target:** penetration at 815 K (AMENDMENT 1 definition) = 1.0 mm; a run with
  0.85 <= d <= 1.15 is a FIT.
- **Interval:** r_b in [1.0, 3.0] mm (as the steel pre-registration; measured GMAW arc radii
  at 100-200 A are about 1.5-3 mm). The generator refuses anything outside it. sigma_p = r_b
  and sigma_j = sqrt(2)·r_b move with r_b (production's one column radius).
- **Runs:** at most 3, sequential, local.
  - Run 1: r_b 2.0 mm (`cases/zhao-al/zhao-spsl-prod`).
  - Run 2 (if run 1 is not a fit): r_b2 = 2.0 x (d1 / 1.0)^(1/0.75), the steel elasticity as
    the prior slope, clipped to [1.0, 3.0].
  - Run 3 (if run 2 is not a fit): log-secant through runs 1-2 (Al's own measured elasticity)
    to d = 1.0, clipped to [1.0, 3.0].
  - Each built by `make_waam_case.py --zhao --rb <metres>`, otherwise identical to run 1.
- **Falsification:** the fit FAILS if the rule asks for r_b outside [1.0, 3.0], if the measured
  elasticity has the wrong sign or |e| < 0.1 (r_b cannot move penetration), or if run 3 is
  not a fit. Then: report "r_b cannot fit Zhao SPSL penetration" and stop.
- **Verdict at the fitted r_b.** Width (7.23), height (1.80) and length (43.28) are PREDICTIONS,
  each judged in its 15 % band.
  - All three in band: "r_b calibrated on Zhao SPSL penetration; width, height and length
    predicted within 15 %".
  - Any miss is reported as a miss.
  - The fitted metric itself is never called validated.
- **Disclosed:**
  - The steel elasticity may not transfer: aluminium's thermal diffusivity is several times
    steel's.
  - Run 1's transfer-test verdict (all four metrics at r_b 2.0) is reported first, unchanged.

### AMENDMENT 3 (user, 2026-12-19 ~23:00, BEFORE any result): Zhao's shielding-gas jet ADDED

"i think we should also add shielding gas pressure of zhao". The model is now **production +
Zhao's Eq. 28 shielding gas**. This is a departure from production, which has no gas jet
because Ou has no gas phase.

- **The jet:** 20 L/min argon as laminar annular Poiseuille flow between the wire
  (Rw 0.6 mm) and the nozzle (Rn 10 mm), centred on the moving torch.
  - Peak 1.693 m/s at r = 4.21 mm, mean 1.065 m/s (`shielding-gas-eq28.md`).
  - Stagnation pressure ½ρu² ≈ 2.3 Pa, about 1 % of the 228 Pa arc pressure.
- **Implementation:**
  - Inlet U is a codedFixedValue and inlet p_rgh is fixedFluxPressure; both are
    `tools/patch_shieldgas.py`'s own text, byte-identical to Case A's.
  - Three `gas_*` keys and a `gasFlux` monitor were added.
  - The generator writes these for `--zhao`; nothing else changes (checked by file
    comparison).
- **Smoke test** (50 steps, production binary 4a019a1): the jet reports 19.999998 L/min.
  - The inlet flux was -2.8421e-4 m³/s against an independent prediction of -2.8411e-4 for
    the clipped nozzle.
  - That is 85 % of Q at t = 0, because the nozzle overhangs the x = -15 plate end. It is
    fully inside for t 0.25-1.75 s, the same as in Case A and C1.
- **Kept (disclosed):**
  - Argon properties at 300 K. Zhao publishes none (our sec. 5.2 erratum).
  - Two x-face gas outlets with no-slip y walls. Zhao has three outlets (sec. 5.3).
- **Run 1 restarted with the jet:** `cases/zhao-al/zhao-spsl-gas-rb2`. The no-gas stub
  `zhao-spsl-prod` was stopped at t = 0.029 s (stopAt writeNow) and holds no result.
- **Calibration:** runs 2-3 (AMENDMENT 2) carry the jet too, so they differ from run 1 in
  r_b only.
- **Run 1 is now the transfer result of "production + Zhao gas"**, not of production alone.

### Measurement

- **Height:** deposit crown = the EQUIVALENT METAL HEIGHT h(x, y) = sum(alpha·V)/(dx·dy)
  over the column above z = 0 (`tools/bead_profile.py`, no threshold, the measure G2's
  Zhao scorecard used), maximum over y, mean over the planes x 9.25-10.75 (the 23.16
  midpoint band), at t = 2.0 s. The alpha 0.5 contour crown is reported alongside. At 2.0 s that plane is 1.0 s
  behind the arc. Zhao has X = 20 fully solid 0.72 s after the arc passes (sec. 4.2). If any
  cell in the band is still above 815 K, that is reported, and the reading is labelled not final.
- **Length:** deposit extent along x of the same equivalent height, max over y, with
  h > 0.2 mm (the adopted threshold, CLAUDE.md), at t = 2.0 s.
  **Clarified before the run (2026-12-19 ~22:30):** only PLATE-CONNECTED metal counts (no
  airborne droplets, no spatter). The tool test on Case A shows why this matters: its
  column-sum length ran to x = +32.7 mm with the arc at +14 mm.
  - `section_shape.py` reports the plate-connected volume. The length must come from a
    plate-connected mask; if the tool's length line uses all metal, the mask is applied in
    post-processing and the change is disclosed.
  - Gate flags for an aluminium case: `--midpoint --protocol=815 --levels=815`. **Disclosed limitation:** Zhao extinguished the arc at 2.0 s and
  measured the cooled bead with calipers. Our arc has no off-switch, so the arc-end crater
  and the end collapse Zhao describes are not modelled. 0.1 and 0.5 mm thresholds are
  reported alongside.
- **The length band is weak.** The 40 mm track alone sits inside 36.79-49.77, so this
  metric can hardly fail. Height is the discriminating metric: at the fixed 8.48 mm² area it
  measures how far the bead spreads.

### Reported, never scored (Zhao's SIMULATION, Fig. 11, t = 0.832 s; `zhao-fig11-measured.md`)

w fuse 5.68, d fuse 1.60, w liq 3.42, d liq 1.22, pool length 10.07 mm, solidification
front 8.82 / 6.95 mm behind the arc, crown at Zhao X 15/18/20. Also reported: bead width
at the plate surface (`tools/bead_toe.py`, sec. 23.27 rule) at x = +10 against Zhao's
simulated 6.18 (Fig. 11) / 7.76 (Fig. 16); energy residual (`tools/energy_audit.py`);
max T; blocked droplet spawns.

### Claude's expectation (written before the run; qualitative)

- **Pool smaller than Case A's.** The surface heat is 901 W against 1074 W, so the fused
  depth and liquid pool should fall further below Zhao's simulation.
- **Height probably above 1.80 mm, with a real chance of exceeding 2.07 (a miss).**
  - darcy_A 1e9 is 1000x Case A's 1e6, which makes the mush stiffer.
  - In M3, lowering darcy_A 1e6 -> 1e5 doubled the toe width and dropped the crown by 54 %.
  - The opposite move should narrow the bead and raise it.
- **Length within its band** (see above).

## 4. Cost and order

- About 15-25 h on the local machine (estimate: C1, 88k cells, took 15.4 h for 2.0 s).
- Runs AFTER R4 (sequential rule). R4 was at t = 0.73 s of 2.0 at 5.7 h; its expected end
  is about 07:00-09:00 on 2026-12-20.
- Queued only with the user's approval.
- 2026-12-19 22:21 (user): R4 STOPPED cleanly at t = 0.80745 s (stopAt writeNow) to free the machine for this run.
