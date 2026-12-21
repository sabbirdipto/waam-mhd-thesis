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
| free-surface h_conv | ~~none~~ **80 W/m²K from AMENDMENT 5** (runs before it: none = solver default 0) | Zhao Eq. 29 / Table 4. CORRECTED 2026-12-20: production DOES write h_conv_Wm2K 8; "production writes none" was wrong |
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
- **Interval:** r_b in [1.0, 3.0] mm (as the steel pre-registration, user 2026-12-07).
  ~~measured GMAW arc radii at 100-200 A are about 1.5-3 mm~~ CORRECTED 2026-12-21: that claim
  was WITHDRAWN as unsourced in ou-fig7-validation-setup.md sec. 4 and must not be cited. The
  actual reasons: upper 3 mm = a surface Gaussian should put at least half its power inside the
  bead it melts (50 % inside the 7.23 mm Zhao bead's half-width at sigma 3.07 mm); lower 1 mm =
  MESH LIMIT at 0.5 mm cells (2 cells per sigma; below it the Gaussian peak is not resolved). The generator refuses anything outside it. sigma_p = r_b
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

### AMENDMENT 2b (user, 2026-12-21 ~01:30, BEFORE run 1's result): r_b IS FITTED to Zhao (supervisor's advice)

User: "i want to fit rb to match zhao since rb is not calculable and supervisor advised me to do so
given that all the other values and models are prepared correctly." Recorded consequences:
- The calibration CONTINUES at the interval edge: when the rule asks for r_b < 1.0 (or > 3.0),
  the run is made AT the boundary (the "clipped" clause governs). The fit is declared FAILED only
  if a run AT the boundary still misses the 0.85-1.15 band in the needed direction, or the
  measured elasticity is wrong-signed / |e| < 0.1, or run 3 misses. At most 3 runs, as before.
- The 1.0 mm floor stays because of the mesh (0.5 mm cells), not as a plausibility judgement. If
  the fit needs r_b < 1.0 mm, the honest report is "fitting Zhao's penetration needs an arc narrower
  than this mesh resolves"; the remedy is a 0.25 mm mesh (HPC), not a sub-resolution r_b.
- Disclosed: a fitted r_b absorbs EVERY upstream difference, above all the heat budget (ours
  1663 W total = eta 0.77 UI with H_d inside it; Zhao's literal reading ~2274 W, 0.70 UI to the
  pool plus droplets). The fitted r_b is therefore an effective parameter, not a measured arc radius.
- Expected run 2 (inference, not a result): if run 1 repeats the crashed run's ~0.57 mm, the rule
  asks 0.95 -> run 2 at r_b 1.0; steel slope predicts ~0.96 mm.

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

### RUN 1 WITH THE CLOSED CEILING CRASHED (2026-12-20 08:19, t = 1.0435 s)

`cases/zhao-al/zhao-spsl-gas-rb2` stopped with a floating-point exception (negative T
in the evaporation term) on the processor ahead of the arc. An unchanged restart from
1.04 s crashed again one step later.

- **Cause:** detached metal. Droplet 3 (0.0996 s) splashed molten metal onto the ceiling
  by 0.112 s, and 0.5-1.1 mm³ of detached metal stayed in the domain after that.
- **Side effects:**
  - A 9 m/s gas column formed at a ceiling fragment (x -12.2 mm). That halved the
    timestep (5.4e-6 s from 0.3 s on).
  - A hot fragment 7 mm ahead of the arc crashed the run.
- **The gas jet is the discriminant.** We checked every run for metal not connected to
  the plate:
  - G1 (gas): 0.46-1.4 mm³;
  - M2 (identical but no gas): 0, one 0.014 mm³ cell at most;
  - steel production (no gas): 0 at every time checked.
- **Reading (inferred, not proven):** under the "faithful" boundary condition
  (`shielding-gas-eq28.md` sec. 2), the whole ceiling outside the nozzle is a fixed
  Vz = 0 lid.
  - Displaced gas can leave only through the two x-faces, producing 2-9 m/s pockets.
  - Metal that reaches the ceiling sticks to the lid.
- **Status:** no result is taken from this run. Its writes to 1.04 s are kept.

### AMENDMENT 4 (user, 2026-12-20 ~13:00, before any open-ceiling result): OPEN ceiling outside the nozzle

The user chose an open ceiling over two alternatives: dropping the gas, and getting past
the crash with a smaller timestep.

- **Ceiling:** `tools/shieldgas_open.py` decides each face of the top patch at every
  timestep.
- **Nozzle (r < Rn):** the Eq. 28 jet, with the formula, keys and constants unchanged.
  p_rgh has zero gradient there; it was fixedFluxPressure, and the difference is the
  gravity term on argon, about 1e-4 Pa per cell.
- **Outside the nozzle:** the no-gas open top. Velocity is zero-gradient on outflow and
  normal-from-flux on inflow; p_rgh is totalPressure with p0 0.
- **Ceiling exit:** metal can leave through the ceiling. The boundary condition prints
  the nozzle inflow, the ceiling out/in flows and the cumulative metal out at every write.
- **Smoke test** (200 steps, binary 4a019a1):
  - nozzle 17.06 L/min, against 17.05-17.07 predicted for the clipped nozzle;
  - ceiling out 8.4-8.8 L/min, ceiling in at most 0.2 L/min;
  - Courant max 0.05; no errors.
- **Case:** `cases/zhao-al/zhao-spsl-gasopen-rb2`. Everything else is byte-identical to
  `zhao-spsl-gas-rb2`, apart from the dropped `gasFlux` monitor.
- **Calibration:** AMENDMENT 2 runs 2-3 carry the same boundary condition.

**PRE-REGISTERED CHECK of the open ceiling** (written before the run starts). Read at the
writes 0.112-0.208 s, which cover droplets 3-7; the closed-ceiling run had ceiling spatter
from 0.112 s.

- **C1:** no metal (alpha > 0.1) above z = 4.0 mm at any of those writes. The closed
  ceiling had metal at z 6.25-6.75 mm at every one of them.
- **C2:** detached metal below 0.1 mm³ at every write that is at least 10 ms after a
  droplet spawn. In-flight droplets are excluded by that rule.
- **Reported alongside:**
  - the mean timestep over 0.15-0.2 s;
  - the fastest gas speed;
  - the cumulative metal leaving through the ceiling.
- **Decision:**
  - Both pass: the run continues to 2.0 s as run 1.
  - Either fails: the run is stopped at the next write and the user decides.
  - The ceiling is not iterated further without the user.

### Open-ceiling CHECK RESULT (2026-12-20 14:35): C2 PASS, C1 FAIL (one cell). Run STOPPED at 0.24 s, user decides

Droplets spawned at 0.0996, 0.132, 0.163 and 0.198 s. Writes 0.112-0.192 are at least
10 ms after a spawn; 0.208 is only 9.6 ms after one.

| write (s) | detached metal, open / closed ceiling (mm³) | cells with alpha > 0.1 above z 4 mm, open / closed | max gas speed, open / closed (m/s) |
|---|---|---|---|
| 0.112 | 0.028 / 0.257 | 0 / 7 | 2.33 / 3.27 |
| 0.128 | 0.055 / 0.167 | 0 / 5 | 2.38 / 2.53 |
| 0.144 | 0.029 / 0.183 | 0 / 5 | 2.43 / 6.98 |
| 0.160 | 0.061 / 0.165 | 0 / 4 | 2.39 / 2.53 |
| 0.176 | 0.080 / 4.807 (droplet in flight) | **1** / 44 | 3.68 / 4.94 |
| 0.192 | 0.072 / 0.197 | 0 / 5 | 3.13 / 2.51 |
| 0.208 | 0.088 / 0.374 | 0 / 9 | 4.49 / 4.94 |

- **C2 PASSES.** Detached metal stayed below 0.1 mm³ at every qualifying write
  (0.028-0.080 mm³, against 0.17-0.26 mm³ with the closed ceiling).
- **C1 FAILS** on one cell at 0.176 s: x -8.25, z 5.75 mm, alpha 0.149, 0.019 mm³, 1266 K,
  rising at 0.3 m/s. It came from the splash of droplet 5 (0.163 s), and it was gone by
  0.192 s.
- **Timestep:** mean 9.94e-6 s over 0.15-0.20 s (closed ceiling 9.58e-6).
- **Metal leaving through the ceiling:** 3e-5 mm³ by 0.224 s, which is negligible.
- **Seen after the check:** at 0.192 s a mushy metal wisp (alpha below 0.06, about 850 K,
  between solidus and liquidus) sits at z 4.25-4.75 mm, x -11.5 mm. (CORRECTED in "Hovering
  metal: CHECKED": it moves with the gas and is not pinned.)
  - The closed-ceiling run's detached metal at 1.04 s also had U = 0.00 in every cell.
  - **Inferred mechanism:** the Darcy brake (darcy_A 1e9) acts on any cell whose metal
    is below the liquidus, including metal floating in gas. A splash fragment that
    freezes in mid-air is therefore held in place, not dropped.
  - This is an enthalpy-porosity artefact, independent of the ceiling. Not yet verified
    in the code.
- **Status:** stopped at 0.24 s by stopAt nextWrite (`system/controlDict.before-stop`
  kept). Resume with `tools/restart_zhao.sh` after restoring stopAt endTime.

**RESUMED (user, 2026-12-20 16:31)** from 0.24 s to 2.0 s, unchanged (`tools/restart_zhao.sh`, binary 4a019a1); the one-cell C1 failure is accepted as recorded above.

### OPEN-CEILING RUN CRASHED at 0.9104 s (2026-12-20 20:26); NOT deterministic

- Solver exit 136 at t = 0.9104308184 (rank 2, x 1.7-10 mm, the arc's slice; arc at x 8.21 mm): sigFpe in
  `Foam::pow` after the first T solve / epsilon1 correction, the same signature as the closed-ceiling crash
  (Qv = .../pow(2 pi Mm R T, 0.5) with T < 0 in some cell). Last write 0.896 (reconstructed). Droplet 27 landed
  at 0.899 s.
- NOT ceiling spatter: at 0.896 detached metal is 0.12 mm3 (5 cells, 310-650 K, U = 0, Darcy-pinned); two flakes
  at z 6.25 mm over x 6.75-7.25 receive 0.000 W of arc source (the arc flux lands on the pool, 3-7 W per column).
- REPRODUCTION FAILED (diagnostic, scratch copy of processor*/0.896, same binary, writes every 0.5 ms): the run
  passes 0.9104 and reaches 0.9106 cleanly; min T = 300.0 K at all 30 writes on every rank. The negative T is a
  single-step, round-off-seeded event (restart from written data changes the trajectory), not a state the fields
  carry. epsilon1 corrections with max residual >= 0.9 occur 300-1300 times per 0.1 s in this run and did not
  crash, so they are not by themselves the signature.
- Status: run STOPPED, nothing restarted; the user decides (resume unchanged from 0.896 / auto-resume on
  sigFpe / a T floor in Qv, which would be a solver change and break "production model unchanged").

### ROOT CAUSE OF BOTH CRASHES FOUND AND FIXED IN TEST (2026-12-20): `crash-root-cause-latent-scheme.md`

Central-differenced latent-heat advection (`div(rhoPhi,epsilon1) Gauss linear`, upstream default):
solid trace-metal cells stripped by the gas lose latent heat they never had, with eps clamped at 0
and argon's heat capacity, until T < 0 and the (inactive) Qv square root traps. Fix: `Gauss upwind`
for that term (fvSchemes only). Closed-ceiling deterministic crash passes with min T 300.0 K; open
ceiling 0.896-0.96 min T 300.0 K (linear twin 127 K); bulk pool effect within +-3 %.
**Parameter audit (subagent, verified):** the Zhao case has NO free-surface `h_conv_Wm2K` (solver
default 0), while production has 8 and Zhao Eq. 29 / Table 4 has 80; this doc's input table (line
~44) and make_waam_case.py's comment wrongly say production has none. Other Zhao values present;
darcy epsilon 1e-12 vs Zhao 0.001 (shared with production, disclosed). Nothing restarted.

### AMENDMENT 6 (user 2026-12-21 ~01:00, before any metric of run 1): Marangoni ON in the mushy zone, every run

User: "always set marangoni mushy on for every run" (a project rule; the generator now writes
`marangoni_mushy true` for EVERY case). Why it was off: upstream laserbeamFoam hard-zeroes the
Marangoni force below the liquidus; the switch added in dd395e2 (2026-09-19) defaulted to false
only to keep old cases bit-identical, and production never set it. With it on, the force keeps its
liquid-fraction ramp (Zhao sec. 4.2: "the velocity field still exists" in 815-906 K).
Run 1 = `cases/zhao-al/zhao-spsl-a6-rb2`, launched 01:02 Dec 21 from t = 0; it differs from
`zhao-spsl-a5-rb2` ONLY by that line. a5 (off) was stopped cleanly at 0.3003 s (stopAt writeNow; its
controlDict restored) and is SUPERSEDED: runs 1-3 of the calibration must differ only in r_b, so
run 1 cannot be the off-variant. No metric of a5 was read.

### AMENDMENT 5 (user 2026-12-20 ~23:05, before any metric was read): fix + h 80, restart from 0

User: "restart from 0s apply the fix use 80 same as zhao".
(a) `div(rhoPhi,epsilon1) Gauss upwind` (crash root cause, `crash-root-cause-latent-scheme.md`); the
generator now writes it for EVERY case it builds. (b) free-surface `h_conv_Wm2K 80` (Zhao Eq. 29 /
Table 4; production 8; the earlier Zhao cases had none = 0). (c) binary `prod4a019a1tw` = 4a019a1 +
`tools/diag/twatch.H`, print-only min-T watchdog (prints the running min T over every corrector pass
at each write, and a full term breakdown if any cell drops below 290 K); byte-identical T, U, alpha,
eps, p_rgh to prod4a019a1 after 150 steps from the 0.896 s state (ranks 0, 2, 4).
Run 1 = `cases/zhao-al/zhao-spsl-a5-rb2`, launched 23:12 Dec 20 (`tools/queue_zhao.sh 0`), from t = 0.
`zhao-spsl-gasopen-rb2` (linear, h 0, crashed 0.9104 s) is SUPERSEDED: no metric was read from it.
Everything else is unchanged (caseParameters, fvSolution, mesh, initial fields identical).

### EARLY LOOK (user request 2026-12-21 ~00:45): bead of the SUPERSEDED crashed run, NOT a scored result

User asked for the geometry of `zhao-spsl-gasopen-rb2` (linear eps scheme, h 0) at its last write 0.896 s
(arc at x 7.92; the pre-registered plane x = +10 was never reached). Measured over the formed bead,
21 planes x -6.25..+3.75 (`bead_toe.py`, `section_shape.py --levels=815`, 815 K envelope over all
writes): crown mean 2.33 (1.77-3.00) vs 1.80 (+30 %); bead width at the plate surface mean 5.24
(4.13-6.20) vs 7.23 (-28 %); penetration mean 0.57 (0.44-0.71) vs 1.0 (-43 %); length not measurable.
Disclosed because it was seen BEFORE run 1 (`zhao-spsl-a5-rb2`) finished. No decision was taken on
it: AMENDMENT 2 sets run 2's r_b from run 1's measured penetration by formula.

### INTERIM LOOK at 1.648 s (user request 2026-12-21 ~12:45): run 1 `zhao-spsl-a6-rb2`, NOT a scored result

Read BEFORE the pre-registered 2.0 s write (the machine restarted at 11:48 with the run at 1.6468 s; resumed
from 1.632 s with `tools/restart_zhao.sh`, ZHAO_BIN=prod4a019a1tw, a58b8cf). Writes 0..1.648 reconstructed
(`log.reconstructPar.partial`) plus 0/C, 0/V. Arc at x = 22.96, so the x 9.25-10.75 band is 12.96 mm behind
it, solidified (bead_profile window) and FINAL by the 23.16 time rule.

| metric (band x 9.25-10.75) | 1.648 s | Zhao target (band) | error |
|---|---|---|---|
| height, equivalent h max over y (`bead_profile.py`) | 3.015 (3.000-3.033) | 1.80 (1.53-2.07) | +67.5 % |
| bead width at plate surface (`bead_toe.py`) | 4.213 (4.155-4.305) | 7.23 (6.15-8.31) | -41.7 % |
| penetration, 815 K envelope (`section_shape.py --midpoint --levels=815`) | 0.687 (0.624-0.728) | 1.0 (0.85-1.15) | -31.3 % |
| length, h > 0.2, plate-connected | not measurable before 2.0 s (arc still moving; 42.34 mm so far) | 43.28 (36.79-49.77) | - |

Also: deposit area 8.85 mm2 in the band vs wire-feed/travel 8.48 (+4 %): the metal is THERE; the bead is too
tall and too narrow (free-surface shape / spreading, not delivery). 815 K fused width 3.04, d/w 0.226
(diagnostic). Plate-connected volume 263.79 of 267.20 mm3. Along-bead (final planes x 0.25-15.75):
penetration 0.48-0.73, crown 2.5-3.6. (section_shape's "macrograph/bar" columns are Ou 7b steel targets and
do not apply to this case.) No decision taken on it; AMENDMENT 2 sets run 2's r_b from the 2.0 s penetration.

**Why tall and narrow (diagnosis at 1.648 s, user question; measured, mechanism partly inference).**
- Height and width are ONE error: the area is fixed by delivery (8.85 vs 8.48 mm2) and a cap obeys
  A ~ (2/3) w h: ours (2/3)(4.21)(3.02) = 8.48; Zhao's (2/3)(7.23)(1.80) = 8.68. Narrow forces tall.
- The pool is heat-starved (live section, scratchpad `sec.py`): max metal T 1047 K (liquidus 906);
  liquid only 2.5 mm wide at z +0.25 and ~4 mm long; the plate's top cell (z -0.25) never exceeds
  906 K, fused (815 K) width there 3.0 mm at the arc. Zhao's own simulation (Fig. 11): w liq 3.42,
  pool length 10.07, w fuse 5.68, d fuse 1.60. Bead toe 4.2 mm is WIDER than the fused zone 3.0 mm:
  the bead edges sit on plate that never melted, so the contact line freezes where it lands.
- Not an energy leak: `energy_audit.py` to 1.648 s stores 2499 of 2728 J in; losses ~80 W
  (walls 23, interface 22, gas in/out 34); residual -5.3 %. The heat is in the plate, spread by
  aluminium's conduction. Input 1663 W (eta 0.77) vs Zhao's literal ~2274 W (sec. 3) is -27 %.
- Not tested (candidates): darcy_A 1e9 arrests mushy metal at once; backward drainage (crown 0.5-1.0
  under the arc, 2.5-3.0 behind it); deposit already ahead of the arc at +2.3 mm on 853 K plate.
- Inference: AMENDMENT 2's lever (r_b, fitted to penetration) would SHRINK r_b (~1.2 mm by the
  first-step formula from 0.687), concentrating the same 900 W. That can deepen the pool; it does not
  obviously widen it. Width/height are predictions under AMENDMENT 2, so they are not tuned.

### Pool vs Zhao's own simulated pool at t = 0.832 s (Fig. 11), run 1 a6 (measured 2026-12-21, diagnostic only)

Live write 0.832 s (arc x 6.64). `pool_width.py`: plate-surface (z -0.25) fused width max 2.24 mm, liquid width
at the plate surface 0 at every plane. Scratchpad `pool.py` (metal cells, any z): T > 815 K length 8.5,
width 5.0, depth below z = 0 0.50 mm (cell face); T > 906 K length 5.5, width 3.0, depth 0 (liquid never
enters the plate); max metal T 978 K. Zhao Fig. 11: w fuse 5.68, d fuse 1.60, w liq 3.42, d liq 1.22, pool
length 10.07. **The melting deficit is present against Zhao's own MODEL, not only his experiment**: fused
depth -69 %, plate-surface fused width -61 %, liquid depth 0 vs 1.22. This points at the heat input/
distribution (Zhao's literal budget ~2274 W vs our 1663 W, sec. 3), ahead of flow or wetting.

### Heat budget reconciliation: ours 1663 W vs Zhao's ~2274 W (desk work, user 2026-12-21; no run)

Sources: Zhao 2021 sec. 3.5 (text under Eq. 27) and Table 4; our solver (`createFields.H:511`); M4
(`M4-1512W-literal-eta-and-the-calibrated-heat-source.md`); errata 3/5 (`zhao-2021-vs-our-model-differences.md`).

| W | Zhao, as written | ours (a6, eta 0.77) | difference |
|---|---|---|---|
| U*I | 135 x 16 = 2160 | 2160 | - |
| arc heat to the plate | eta*U*I = 0.70 x 2160 = **1512** ("arc efficiency for heating molten pool, EXCLUDING heating droplets") | I*U*eta - H_d = **900.7** (pool-only share 0.417) | **-611 (-40 %)** |
| droplet enthalpy | liquid metal enters at 1506 K (Table 3); our integral from 300 K = 762.5 (Zhao prints none) | 762.5 (solver integral, same 1506 K) | 0 |
| total | **2274.5 = 105.3 % of U*I** | **1663.2 = 77.0 %** | -611 |

1. **The whole gap is the arc term; the droplets are identical.** It comes from ONE reading: Zhao's text applies
   0.70 to the pool alone, with droplet heat on top (105 % of the electrical input: impossible as written,
   errata 5); Table 4 cites 0.70 to a welding textbook as a TOTAL efficiency. Read as a total, Zhao's model would
   have 1512 W in all (749.5 W arc), LESS than ours. Either Zhao ran the over-budget reading, or his Fig. 11 pool
   came from an unstated number.
2. **Distribution differs as much as magnitude.** Zhao's Goldak double ellipsoid (af 3, ar 6, b 4, c 4 mm) puts
   the heat INTO the plate volume, Gaussian sigma_z = c/sqrt(6) = 1.63 mm deep in a 4 mm plate; ours is a surface
   flux. Laterally ours is WIDER (sigma 2.0 mm vs b/sqrt(6) = 1.63). Peak column flux: Zhao 3 f_r Q/(pi a_r b)
   = 8.0e7 W/m2 (f_r = 1.333 from continuity f_f/a_f = f_r/a_r; Zhao prints no f values) vs ours
   Q/(2 pi r_b^2) = 3.6e7, ratio 2.2.
3. **Zhao's source dimensions were FITTED**: "af, ar, b, and c are obtained by comparing the calculated and
   experimental morphologies of molten pool of first deposition layer" (sec. 3.5). His Fig. 11 pool (d fuse
   1.60) is the output of a heat source calibrated to that pool, at 105 % of U*I. It is not an independent
   prediction we should expect to reproduce with a physical budget.
4. **The literal budget was already tested.** M4 (Zhao's 1512 W, Goldak, darcy_A 1e6): w fuse 3.56 -> 4.96 mm
   for +35.8 % arc power, but the 4 mm plate's underside reached 846-859 K (> 815 K solidus) and was still
   climbing: melt-through, which Zhao's macrograph does not show.
5. **Physical headroom.** The decided eta band is 0.70-0.86 (Haelsig). eta 0.86: total 1857.6 W, arc 1095.1 W
   (+194.4 W, +21.6 % on the arc term) -- a third of the 611 W gap. Inference from M2->M4 (w fuse elasticity
   ~1.1 on arc power, different source and darcy_A): fused width ~3.0 -> ~3.8 mm, Zhao's simulated 5.68.

**Conclusion.** Within a physically admissible efficiency, heat input can close only about a third of the arc
power gap, and the comparison target itself (Zhao's simulated pool) was made with a fitted volumetric source at
105 % of the electrical input. Raising eta to 0.86 is a legitimate pre-registered sensitivity but is not
expected to fix width/height on its own. The r_b fit (AMENDMENT 2) will absorb the remainder as an effective
parameter, already disclosed (sec. 3).

### Is darcy_A 1e9 too high? (assessment, user question 2026-12-21; no run, no decision)

- **Implementation: correct.** UEqn.H `fvm::Sp(DC, U)`, DC = A (1-epsM)^2/(epsM^3 + q), A in kg/m3/s,
  q = 1e-12 (default). Carman-Kozeny mu/K with K = d^2 eps^3/(180 (1-eps)^2) gives A = 180 mu/d^2 exactly;
  1e9 <-> d = 15.0 um at mu 1.25e-3.
- **Value: consistent with any physical spacing.** d 5-50 um gives 9e9 .. 9e7. Reaching 1e6 needs d = 474 um
  (the cell size); 1e5 needs 1.5 mm. No measured SDAS for WAAM ER5356 was found in one search: the 15 um is
  still an assumption, but the uncertainty is ~x10, not x1000.
- **What it does here (1.648 s, live):** stopping time tau = rho eps^3/(A (1-eps)^2) vs cell transit
  0.5 mm / 0.15 m/s = 3.3 ms. At 1e9 flow stops below eps ~ 0.97 (solid fraction ~3 %, ~2.6 K under the
  liquidus with the linear eps(T)); at 1e6 it would stop below eps ~ 0.6. Near the arc 135 of ~300 bead
  cells are mushy, mean |U| 0.010-0.012 vs liquid 0.11-0.16 m/s. The mush is THICK relative to this cold
  pool (max T 1047 K), the regime in which enthalpy-porosity results are most sensitive to A
  (Ebrahimi et al., arXiv 2004.14168).
- **Model-form caveat (legitimate):** Carman-Kozeny assumes a fixed coherent network from the liquidus down.
  Above dendrite coherency, crystals move with the liquid, so damping from fs ~ 0 overstates the resistance
  in the upper mush. The physical remedy is a coherency threshold, not a smaller A.
- **History says a smaller A widens the bead by the wrong mechanism.** M3 (1e5): width +101 %, crown -54 %,
  but the bead was 3.27x the fused width (metal creeping over plate that never melted). G2 (1e6): crown
  1.781 PASS but creep per side 1.97 mm vs Zhao's 0.25 (7.9x). a6 at 1e9: creep per side
  (4.21 - 3.04)/2 = 0.59 mm (2.4x). Lowering A would likely pass height by re-introducing creep.
- **Verdict:** not too high for what it represents; the tall/narrow bead is a melting deficit (sec. above).
  darcy_A 1e9 is a pre-registered user decision for this transfer run; changing it now would be post hoc.

### What removing the gas jet would change (assessment, 2026-12-20; no metric has been read)

Measured on the open-ceiling run (`gasheat.py` in the session scratchpad: phi*rho_g*cp_g*(T-300) over
outflow faces of gas cells): the argon carries out **3.4-11.9 W** (top 0.7-3.8 W, x-outlets 3.7-8.1 W;
mean outflow T 305-355 K) at 0.304-0.896 s, i.e. **0.2-0.7 %** of the 1663 W input (900.7 arc + 762.5
droplets). A no-gas buoyant plume also carries some, so the net thermal difference is smaller still.
Force ledger (inputs, not measured): jet stagnation 0.5*1.6228*1.693^2 = 2.3 Pa at r = 4.2 mm, vs arc
pressure peak mu0 I^2/(4 pi)/(2 pi sigma_p^2) = 72.5 Pa, droplet pressure 83.3 Pa, bead hydrostatic
2650*9.81*1.8e-3 = 47 Pa; jet shear ~0.1 Pa. Expected effect on penetration and width: below ~2 %
(inference, from the eta 0.67 pair's depth elasticity ~2 on power); on height ~ a few % at most
(the 2.3 Pa peak sits at the bead toe); on length: none beyond the detached metal (0.03-0.15 mm3
of ~340 mm3 deposited). Old evidence that points the other way: G1 (gas, closed ceiling) vs M2 (no gas),
Goldak and darcy_A 1e6: w toe +22 %, crown -33 %, A -25 % (never explained; different model, soft mush).
The gas jet is the only term that produced detached/ceiling metal in any run (G1, both Zhao gas runs;
M2 and Ou steel production: none); whether it causes the one-step negative-T crashes is NOT shown
(the 0.9104 s crash was under the arc, with no spatter nearby).

### Hovering metal: CHECKED (2026-12-20)

**The code** (solver 4a019a1, `UEqn.H` lines 13-18, the non-powder path) applies the
Darcy drag `DC = darcy_A (1 - epsM)^2 / (epsM^3 + darcy_q)` with
`epsM = 1 - alpha (1 - eps)` in EVERY cell. Nothing restricts it to metal connected to
the plate, so a solid or mushy fragment floating in gas gets the same brake as the
substrate. Gravity is not masked off this path (`updateProps.H` 148-155; `gh` is masked
only when `powderSim` is on).

**Terminal fall speed** = alpha·rho_m·g / DC, with darcy_A 1e9 and darcy_q 1e-12:

| run (time) | cells | alpha | eps | DC (kg/m³s) | predicted fall speed | observed Uz |
|---|---|---|---|---|---|---|
| closed-ceiling detached metal (1.04 s) | 45 cells at z ≥ 2.75 mm | 0.10-0.43 | 0 (solid) | 1.4e7-1.0e9 | 1e-5 to 2e-4 m/s | ≤ 5e-4 m/s |
| open-ceiling wisps (0.192 s) | 5 cells at z 4.25-4.75 mm | 0.015-0.057 | 0.27-0.56 | 9e4-7e5 | 2-5e-3 m/s | -0.08 to +0.02 m/s |

**Closed-ceiling fragments: CONFIRMED.** Solidified spatter is held in place by the Darcy
brake. Falling one 0.5 mm cell would take 2.5-50 s, longer than the whole run.
- This is the enthalpy-porosity assumption that solid is stationary. It is correct for the
  substrate and wrong for free spatter, which is a rigid body that should fall.
- It does not depend on darcy_A. A fully solid, fully metal cell has
  DC = darcy_A / darcy_q (1e21 here, 1e18 at 1e6), so it is pinned whatever darcy_A is.

**Open-ceiling wisps (0.192 s): NOT hovering.** The earlier "does not fall" was wrong.
- They are VOF haze (alpha < 0.06) moving with the gas at 0.02-0.08 m/s in both directions.
- The drag on them is weak (DC 1e5), so they are carried by the gas, not pinned.

**Consequence:** any splash fragment that freezes before it lands stays where it froze for
the rest of the run, in every case built on this solver. In the closed-ceiling run such
fragments sat in the arc's path until the arc reached one. The open ceiling cuts the amount
of detached metal 3-9×, but a fragment that freezes in mid-air will still hang there.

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

## AMENDMENT 7 (user 2026-12-21, before any metric of run 1 was read): the Phase 3 current model

User: "i want current to flow in deposit as well since that is the place we will do exaca runs ...
we will start with constant magnetic field and changed direction first"; "keep the current run on
this machine. build the changes and we will run it on cloudhpc with my new token"; "yes use the
potential solve". The calibration runs move to the Phase 3 current model so the calibrated
field-off case IS the Phase 3 baseline: welding current SOLVED through plate and deposit,
Joule heating, the arc Lorentz force as a body force (the CSF damper doubled it in every earlier
run, this one included). `make_waam_case.py --zhao --phase3`; docs/analysis/phase3-current-model.md.
Run 1 on the old model (`zhao-spsl-a6-rb2`) keeps running locally and is reported as the
old-model comparison; AMENDMENTS 1-6 and 2b apply unchanged to the Phase 3 runs.

## AMENDMENT 8 (user 2026-12-21, "option b"): eta 0.86 for the calibration; the r_b fit RESTARTS

**Timing, disclosed:** decided AFTER the interim look at the old-model run 1 (`zhao-spsl-a6-rb2`, 1.648 s:
height +67.5 %, width -41.7 %, penetration -31.3 %) and the heat-budget reconciliation above; BEFORE any result
at eta 0.86 and before the Phase 3 eta 0.77 run (cloud 96220) reached 2.0 s.

- **eta 0.86** = the top of the decided Haelsig band 0.70-0.86 (`eta-haelsig-decision.md`), the largest
  physically admissible total efficiency. Arc power I*U*eta - H_d = 1857.6 - 762.5 = **1095.08 W** (+21.6 % on
  the arc term, +11.7 % total). Nothing else changes: `make_waam_case.py --zhao --phase3 --eta 0.86` ->
  `cases/zhao-al/zhao-spsl-p3-rb2-eta0p86`; diff vs `zhao-spsl-p3-rb2` = arc_eta, arc_power_W, one comment, the
  PROVENANCE line. Default (0.77) generator output verified byte-identical.
- **Fit sequence restarts at eta 0.86** under AMENDMENTS 2/2b unchanged: run 1 r_b 2.0; run 2 by the
  formula from run 1's penetration; run 3 log-secant; interval [1.0, 3.0] with the boundary clause; at most 3.
  The eta 0.77 runs are NOT part of this sequence (the steel-slope formula assumes eta fixed).
- **Cloud 96220** (Phase 3, eta 0.77, r_b 2.0) is scored as the eta 0.77 transfer result and is the eta
  partner of the eta 0.86 run 1 (same r_b): it measures Al's eta elasticity directly. Both are reported; the
  better one is NOT picked afterwards.
- **Predictions, written before any eta 0.86 result** (inference; anchor = old-model a6 at 1.648 s, which
  differs from Phase 3 by the halved arc Lorentz force and ~0.5 W Joule heating): penetration elasticity
  1-3 on arc power -> **0.84-1.24 mm** (may FIT at run 1); bead width at the plate surface elasticity
  0.5-1.1 -> **4.6-5.2 mm, a MISS** (band 6.15-8.31); height from area conservation A ~ (2/3) w h with
  A ~ 8.5 mm2 -> **2.45-2.75 mm, a MISS** (band 1.53-2.07). Length: in band (weak metric).
- **Reading rule:** if width and height still miss at the fitted r_b, the conclusion is "within the
  admissible heat input the model's bead is narrower and taller than Zhao's; heat magnitude is not the
  remaining cause", and the next step is spreading physics (Darcy coherency threshold / darcy_A 1e8,
  creep guard <= 0.5 mm per side), pre-registered separately.
- **Melt-through check (M4 precedent):** the plate-underside max T over the run is reported; > 815 K is flagged
  (Zhao's macrograph shows no melt-through).
- **User rule (2026-12-21, before any eta 0.86 result): "if 0.86 at rb 2 mm fail to validate we will fit rb".**
  Run 1 at eta 0.86 / r_b 2.0 is scored first on all four metrics (AMENDMENT 1); all four in band =
  validated at r_b 2.0, no fit. Otherwise the AMENDMENT 2/2b fit follows. **OPEN, flagged to the user:** the
  fit metric is penetration only, so if run 1's penetration is ALREADY in band (0.85-1.15) while width or
  height miss, AMENDMENT 2 declares run 1 the fit and runs no more; r_b is a depth lever (steel: width
  -1.7 % for r_b 2.0 -> 3.0). Fitting r_b to width/height instead would be a new amendment, decided before
  run 1's result.
- **Queued locally** (user accepted the local recommendation implicitly, 2026-12-21 ~13:25):
  `tools/queue_zhao.sh <restart_zhao PID> cases/zhao-al/zhao-spsl-p3-rb2-eta0p86`, starts when the a6 restart's
  solver exits (sequential rule), Phase 3 binary p3f2935e2, 6 ranks, ~15 h.
- **Open case DEFERRED (user 2026-12-21 ~13:25: "i will decide after results").** If eta 0.86 run 1's
  penetration is in band while width/height miss, the choice between (i) AMENDMENT 2 as written (penetration fit,
  misses reported) and (ii) a new fit target will be made AFTER run 1's result. Disclosed: any choice of (ii)
  then is a post-hoc amendment and must be reported as one; (i) is the pre-registered default.

## RESULT: Phase 3 run 1, cloud 96220 (eta 0.77, r_b 2.0), at 2.0 s (scored 2026-12-21)

`cases/zhao-al/zhao-cloud-p3-rb2` (downloaded; `tools/cloudhpc.py download`), 90.42 vCPU-h. Log: reaches
Time = 2, "End", no FPE/fatal. Band x 9.25-10.75 (20 mm behind the arc) max T 568 K: solid, final; all four
planes FINAL by the 23.16 time rule. Plate underside max T 657-663 K (no melt-through).

| metric (AMENDMENT 1) | 96220 at 2.0 s | Zhao band | error | verdict |
|---|---|---|---|---|
| height, equivalent h max over y (`bead_profile.py`) | **2.993** (2.906-3.036) | 1.80 (1.53-2.07) | +66.3 % | **MISS** |
| bead width at the plate surface (`bead_toe.py`) | **4.581** (4.496-4.651) | 7.23 (6.15-8.31) | -36.6 % | **MISS** |
| penetration, 815 K envelope (`section_shape.py --midpoint --levels=815`) | **0.492** (0.489-0.496) | 1.0 (0.85-1.15) | -50.8 % | **MISS** |
| length, plate-connected h > 0.2 (`section_shape.py`) | **48.92** (x -14.59 .. 33.83) | 43.28 (36.79-49.77) | +13.0 % | pass |

**Transfer verdict at eta 0.77: three of four miss.** Disclosed on length: 3.8 mm of it is plate-connected metal
AHEAD of the arc (arc at x 30.00, bead to 33.83); Zhao extinguished the arc and measured the cooled bead. Other
readings: deposit area in the band 9.50 mm2 (vs 8.48 wire-feed/travel, +12 %); 815 K fused width 2.53, d/w
0.195; plate-connected 315.17 of 324.57 mm3. (section_shape's "macrograph/bar" columns are Ou 7b steel
targets, not applicable.)

**Phase 3 vs old model (a6 interim 1.648 s, same band; a6's 2.0 s read follows):** penetration 0.492 vs 0.687
(-28 %), width 4.58 vs 4.21 (+9 %), height 2.99 vs 3.02. The Phase 3 model halves the arc Lorentz force (the CSF
damper doubled it in the old model); the downward pinch-driven flow it removes was carrying heat into the plate.
**Consequence for AMENDMENT 8 (noted, predictions NOT changed):** its predictions were anchored on a6 (caveat
stated there). From the Phase 3 anchor 0.492, the same elasticity range 1-3 on arc power gives 0.60-0.89 mm, so
eta 0.86 run 1 is now more likely to MISS penetration low, and an r_b fit to follow.

## AMENDMENT 8b (user 2026-12-21 ~13:50: "i want a cloud run with 0.86 at rb 1.2mm"), BEFORE any eta 0.86 result

Pre-registered after 96220's scored result (eta 0.77) and before either eta 0.86 run has started.

- **Run 2 of the eta 0.86 fit = r_b 1.2 mm, on cloudHPC, in PARALLEL with run 1** (r_b 2.0, local, queued).
  This REPLACES AMENDMENT 2's formula step for run 2: r_b 1.2 comes from a FORECAST, not from run 1's measured
  penetration (Phase 3 anchor 0.492 at eta 0.77 -> 0.60-0.89 mm expected at eta 0.86 / r_b 2.0; the formula
  2.0 (d1)^(1/0.75) maps that to 1.01-1.71 mm; 1.2 = d1 ~ 0.68). Reason: save ~15 h and get aluminium's own
  r_b elasticity from two runs at once. `make_waam_case.py --zhao --phase3 --eta 0.86 --rb 0.0012` ->
  `cases/zhao-al/zhao-spsl-p3-rb1p2-eta0p86`; sigma_p = r_b, sigma_j = sqrt(2) r_b move with it (production
  coupling). r_b 1.2 = 2.4 cells per sigma, above the 1.0 mm mesh floor.
- **Decision rule (unchanged otherwise; at most 3 runs at eta 0.86):** (1) run 1 (r_b 2.0) scored first on all
  four metrics; penetration in 0.85-1.15 -> fit at r_b 2.0 (user's rule: validate at 2.0 first), run 2 reported
  as an r_b sensitivity only. (2) Else run 2 in band -> fit at r_b 1.2. (3) Else run 3 = log-secant through runs
  1-2 (aluminium's measured elasticity) to d = 1.0, clipped to [1.0, 3.0] with the 2b boundary clause.
  Falsified as in AMENDMENT 2 (|e| < 0.1 or wrong sign; run 3 misses). The deferred fit-target choice
  (AMENDMENT 8, user) still applies.
- **Predictions (inference, written before any eta 0.86 result):** penetration at r_b 1.2 = run 1's x
  (2/1.2)^0.75 = x1.467 with the steel elasticity -> **0.88-1.31 mm** (may FIT); aluminium's faster
  conduction may make the elasticity weaker (lower end). Width within +-5 % of run 1 (steel width
  elasticity -0.04) -> **MISS**; height **2.3-2.8 mm, MISS**. Peak surface flux 1.21e8 W/m2 (3.4x 96220's
  3.6e7): max metal T reported; vaporisation is OFF in this model, so a max T above ~2700 K (Al boiling; Mg
  boils far lower) is FLAGGED as outside the model's validity.
- **Cost:** ~90-110 vCPU-h (96220: 90.42; a hotter, faster pool may shorten the timestep). Account ~209.6 before.
- **SUBMITTED 2026-12-21 ~14:00 (user: "submit the cloud run"): cloudHPC simulation id 96242**, folder
  `zhao-cloud-p3-rb1p2-eta0p86`, 8 vCPU highcore, regular, openFoam-v2506; estimate 89.7 vCPU-h (~11.2 h).
  Submitted WITHOUT a Darcy coherency threshold (the threshold question was raised and not adopted; both
  eta 0.86 runs carry the same physics).

## AMENDMENT 9 (user 2026-12-21 ~14:40, CONDITIONAL; written BEFORE any eta 0.86 result)

User: "if the 0.86 1.2mm run cant validate we will have to do his literal arc power even though it is wrong".

- **Trigger:** the eta 0.86 sequence (AMENDMENT 8/8b) does not VALIDATE, i.e. no eta 0.86 run has all four
  AMENDMENT 1 metrics in band. **Run 3 FIRST (user 2026-12-21, option a, before any eta 0.86 result):** if neither
  r_b 2.0 nor r_b 1.2 fits penetration, the log-secant run 3 at eta 0.86 is made; the switch to the literal
  heat input happens only after the complete eta 0.86 sequence (up to 3 runs) has failed to validate.
- **Setting = Zhao's literal heat input:** arc heat to the plate 0.70 x U x I = **1512 W** (Zhao sec. 3.5:
  "excluding heating droplets"), droplet enthalpy 762.5 W on top: **2274.5 W = 105.3 % of U*I**. Physically
  impossible as written (Erratum 5); used as a REPLICATION setting, never called a physical efficiency.
- **Implementation (when triggered):** the solver computes arc power = I*U*eta - H_d, so this needs an
  effective eta_total = 2274.5/2160 = 1.053 (> 1) or a literal-power option; the generator's --eta band
  (0.70-0.86) refuses it by design. To be built and verified (default byte-identical) only if triggered.
- **r_b:** the fit restarts at r_b 2.0 mm (Zhao's own Table 4 radius) under AMENDMENT 2/2b rules.
- **Melt-through gate (pre-registered, from M4):** M4 ran Zhao's 1512 W (Goldak, darcy_A 1e6) and the 4 mm
  plate's underside reached 846-859 K (> 815 K solidus), still climbing. If the plate underside exceeds
  815 K at any write, the run FAILS regardless of the four metrics (Zhao's macrograph shows no melt-through).
- **Claim wording if it passes:** "the model reproduces Zhao's SPSL experiment when given Zhao's literal
  (over-unity) heat input", disclosed with the 105.3 %; NOT "validated with physical inputs". Phase 3 note:
  the field-on/off comparison is within-case, but the pool size that the Lorentz force acts on is set by this
  input, so the baseline's heat input is reported with every Phase 3 number.

**96242 STOPPED (user 2026-12-21 ~16:00: "stop the zhao run on cloud").** Soft stop (results kept on the platform,
not downloaded), ended 10:06 UTC after 17.45 vCPU-h. No result read. The eta 0.86 r_b 1.2 run of AMENDMENT 8b is
therefore NOT done; the local r_b 2.0 run continues. Account after the stop: ~192 vCPU-h (300 - 90.42 - 17.45).


## DROPPED (user, 2026-12-21 ~23:00)

The η 0.86 calibration sequence (amendment 8 local r_b 2.0, 8b cloud r_b 1.2 = 96242, run 3 log-secant) and the
conditional amendment 9 (literal heat input) are DROPPED with all Phase 3 gating ("drop all the phase 3 gate").
Nothing further runs on Zhao. Completed: 96220 (η 0.77, r_b 2.0, 3 of 4 miss). Old-model `zhao-spsl-a6-rb2` is
not scored. Stopped cases stay on disk, resumable.
