**START HERE: `docs/analysis/STATUS.md`** (current model, parameters, findings, running/parked runs, open decisions; verified against source files).

# WAAM-MHD thesis

Undergraduate thesis: the effect of magnetic fields on melt-pool flow and
microstructure in GMAW-based wire-arc additive manufacturing of Al-5Mg
(5A05 substrate, ER5356 wire). OpenFOAM v2506 (ESI) + vendored laserbeamFoam.

**The thesis contribution is Phase 3: injecting the welding current so an
applied field does real work.** MTHD as shipped has motional EMF only
(~1e4 N/m3, below gravity); a real welding current gives ~5e5 N/m3, twenty
times gravity. That 50x is the result. Everything before it is groundwork to
make the no-field baseline credible.

---

## HARD RULES — destructive commands

Auto mode runs lower-risk tool calls without asking. These are not lower-risk.
**Show the command and wait for confirmation** before any of:

- `tools/make_waam_case.py --force` — calls `shutil.rmtree` on the WHOLE case
  directory. It has already destroyed a completed run once. A guard refuses
  when `log.laserbeamFoam` exists; do not work around it by deleting the log
  without saying so.
- `rm -rf`, `rm` on anything under `cases/`
- `git clean`, `git reset --hard`, `git checkout` that discards work
- `./Allrun -f` — clears `0/`, `processor*/`, `log.*` and time directories

`cases/` holds ~11 GB of results. Most cost 3-17 h of compute to regenerate.
**Archive before `--force`, not after.**

## After every `--force`

`endTime` and `maxDeltaT` revert to generator defaults and must be re-set.
**The generator does NOT reproduce C1-c1p6 (found 2026-12-06).** C1 carries
hand-added `arc_lorentz`, `sigma_j_m`, `substrate_L_m`, `gas_*` (caseParameters),
`marangoni_mushy`, `h_conv_Wm2K 80`, `darcy_A 1e6`, `darcy_q 1e-3`
(transportProperties) and patched U/p_rgh/T. Cases compared with C1 must be
built by COPYING C1's inputs. `docs/analysis/caseA-ou-swap-al.md` sec. 7.

## HARD RULE — cloudHPC credentials

The cloudHPC API key (cloud.cfdfeaservice.it) is **never committed, never printed in
full, never pasted into a commit message, a doc, a results file or a log**. It is read
only from `$CLOUDHPC_TOKEN` or `~/.config/cloudhpc/token` (outside the repo; the paths
are gitignored as a backstop). If one ever has to be shown, show the **last 4
characters** only (`tools/cloudhpc.py` masks it as `****abcd`). Never pass it as a
command-line argument (it would land in shell history and process listings).
**Every cloudHPC call that costs vCPU-hours needs the user's explicit confirmation**
(`tools/cloudhpc.py submit` refuses without the exact `--confirm` phrase it prints):
the free tier is 300 vCPU-h and one 3.0 s run at 6 cores is ~150.

## PUSH AT EVERY MILESTONE

Not at session end — at every milestone. A commit that sits unpushed exists in
exactly one place, and on 3-6 Dec the Ou heat source (`b4e0cf2`) sat local for
three days while a separate review could not see it and reported the work as
missing. `git push origin main` costs five seconds.

---

## Status — rev 2026-12-06

**The Zhao 2021 replication is CLOSED AS A FINDING, not a success.** Nine
documented errata; the parameters that decide the answer (`darcy_A`, gas-phase
properties, bead width) are never published. Every creep-immune quantity fails:
`w fuse` -38%, `w liq` -97%, creep 7.9x too large. The conclusion, which is a
thesis result in its own right: **a faithful replication of Zhao 2021 is not
specified by Zhao 2021.**

**Do not frame new results against Zhao.** The goal changed; C1 was initially
written up as a Zhao comparison and had to be rewritten.

### CURRENT PLAN — Ou 2018 Fig. 7 steel validation (rev 2026-12-07, user)

**Ti is DROPPED as the validation alloy**: Ayed 2020 used CMT (contact
transfer, intermittent arc); a DC model cannot be validated against it. Ou
2018's own experiments are DC MIG/MAG. **Fig. 7: 200 A / 22 V at 5 / 8.3 /
11.7 mm/s. Fit r_b on 7b (A_d 13.06-13.30, measured to +-0.9%), PREDICT
7a and 7c** (switched from 7a, user 2026-12-07; setup doc sec. 7).
Everything is in `docs/analysis/ou-fig7-validation-setup.md`. Decided
(user, 2026-12-07): AISI1040 baseline (H13 sensitivity); OU_AD_PICK mid
(chosen point); eta 0.77 (0.70/0.86); droplet_momentum pressure with K&B
droplets 0.873 mm / 0.575 m/s (Ou's 0.3 mm deposits NOTHING on a 0.5 mm
mesh: zero-cell spawns, geometric certainty); darcy_A Carman-Kozeny 5.12e9
(d 15 um); Lorentz + arc pressure with ONE column radius (sigma_p = r_b,
sigma_j = sqrt(2) r_b), no gas jet; h_conv 8, walls 8.4. **r_b
PRE-REGISTERED sigma in [1, 3] mm, first run 2.0 mm** (case PROVENANCE).
New mesh MESH_V2 (z to +12, plateEnds wall patch): `make_waam_case.py --ou
7a`. Steel cases live in `cases/ou-steel/` — a cases/ subdir whose name
starts with 1-9 is gitignored whole. The Ti plan below is history.
**7b RUN 1 (r_b 2.0) FINISHED 2026-12-08 — NO STEADY BEAD, FIT BLOCKED.**
Deposit drains backward along a 17-18 mm liquid pool (mean Ux -0.02 to
-0.045 m/s) into a 30 mm2, 5.25 mm hump at the track start; trough gouged
under the arc. w fuse NOT a plateau (STILL CLIMBING) and artefact-afflicted
in the trough (edge() stops at gas). Do not iterate r_b until the drainage
is understood. **Check deposit section A(x) alongside width in every run.**
`ou-fig7-validation-setup.md` sec. 9.
**Inputs for the H13 runs (user, 2026-12-08; setup doc secs. 10-11):** all-H13
with Ou 2018's ENHANCED liquid k 304 / mu 105e-3 (`materials/transportProperties.H13enh`),
darcy_A 1.6e11, sigma 1.2 N/m SOURCED (Y&D99 Table IV pairs it with the same
dgamma/dT -0.43e-3; K&B95; sensitivity 1.8/1.9). KEPT: eta 0.77 (0.67 =
sensitivity), vaporisation off pending max T (watch for 3134 K), mesh 0.5 mm,
sigma_b = r_b. Arc pressure CODE is right (= Ou 2021 Eq. 8 with typos fixed,
Erratum 12; integral mu0 I^2/4 = 12.57 mN at 200 A). **FIT ISOTHERM = 1585 K (H13's solidus;
DECIDED user 2026-12-11, supersedes 1745 K of 2026-12-08): the model is all-H13 and 1585/1725 K
is the only melting range it (and ExaCA) knows. 1745 K (1040's solidus) is reported alongside as
the single-material offset, never fitted. Target width stays 7.10 (6.98-7.22) mm at the 0.25 mm
plane.** setup doc sec. 23.1.
**r_b correction rule (sec. 7.2) FALSIFIED (2026-12-11): w FALLS with r_b at both isotherms;
width and depth move opposite ways, so THE r_b FIT IS ON HOLD** (lifted 2026-12-12: r_b 3.0 fit run, sec. 23.18) until the depth mechanism is
resolved (cavC-pinned/klam + the converged baseline). Do not fit r_b. Production
(`ou7b-H13enh-rb2-prod`) was stopped at 1.502 s by a faulty tripwire (Project erratum P1,
`ou-errata.md`) and restarted to 3.0 s with a 2.0 s checkpoint (sec. 23.4-23.5).
**The deposit MASS is right (163.75 of 164.32 mm3 at 1.502 s); the DISTRIBUTION is not**:
backward drainage piles ~17 mm2 behind the arc. sec. 23.2.
**ACCEPTANCE CRITERION (user, 2026-12-11, pre-registered):** validated when the error vs the
7b macrograph is SMALLER than Ou's own computed section's on EVERY metric, at 1585 K, on a
converged run. Bars: ~~width 4.2 %, penetration 20.4 %, crown 25.7 %, deposit area 14.7 %, fused
area 25 %, d/w 15.5 % (0.335 < d/w < 0.453)~~ **RE-DERIVED 2026-12-13 01:13 (sec. 23.6; Project erratum P3:
sec. 8.1 mis-measured Ou's computed crown/penetration; computed half now Erratum 7): width 3.2 %, penetration
11.4 %, crown 2.5 %, deposit area 13.9 %, ~~fused area 25 %,~~ d/w 7.9 % (0.363 < d/w < 0.425).** Every bar tightened or
held. **FUSED AREA AND FILL FACTOR DROPPED as criteria (user, 2026-12-13 01:41, AFTER results were seen; sec. 23.6):
five metrics; both still reported.** Misses: prod ~~3~~ 2, eta 0.67 4; no gate conclusion changes. **Erratum 18: 7b's macrograph does not show the
fusion line, so penetration 2.80, d/w 0.394, fused area 10.08 and fill factor 0.507 are LOWER BOUNDS** (targets
unchanged). The r_b interval below was derived with the OLD bars and has not been re-derived. ~~No r_b passes (width needs r_b >= 2.49, penetration
<= 2.12, d/w <= 1.43)~~ **INVALID (2026-12-12, sec. 23.18): derived from 0.6 s live contours; redone at the
23.16 midpoint with envelopes, the bars pass for r_b in [2.89, 3.38] (upper ends extrapolated), [2.89, 3.00] in band.**
**cavC-pinned (cavity slab fixed at -1.746..0 mm) moves d/w OFF the r_b line UPWARD (+0.10 at
1745 K; 0.300 vs 0.235 at 1585 K, residual -0.04 %) at 0.6 s; cavC-klam (liquid k 30.96) moves it
DOWN (rejected).** Criterion undecided until a converged pinned run; fused area is the risk.
cavity-source-design.md sec. 8.6, setup doc sec. 23.7.
**MEASUREMENT PROTOCOL (user, PRE-REGISTERED 2026-12-11 12:55, before the 3.0 s write; setup doc
sec. 23.9): every criterion number is an ENVELOPE (cell-wise max T over all writes) read in ONE
plane.** Time rule: a plane is final when its 1585 K depth envelope grew < 1 % over 0.3 s (depth
governs; width peaks ~3 mm behind the arc, depth 6-8 mm, final ~10 mm). Plane rule: the centre of
the longest run (>= 3 mm, x >= 0) of final planes whose fused-area envelope varies <= 2 %. No
interval at 3.0 s -> extend to 3.614 s; still none -> the criterion cannot be judged on the run
(publish the envelope-vs-x curve; asymptotes diagnostic only).
`tools/section_shape.py --protocol`. **Never quote 0.309 (live widest plane) or 0.382 (live one
plane, shrunk width / near-peak depth) as the model's d/w; the full envelope gives 0.345-0.355,
not final.** The headline crown/A above (3.078/17.24) is the frozen pile at x = -1.25, not the
bead: read them 10 mm behind the arc (2.0 s: 2.973 / 15.63).
**3.0 s RESULT (2026-12-11 18:00, setup doc sec. 23.10): NO INTERVAL -> null clause step 1
(extend to 3.614 s).** Final planes x 0.25-8.75; the 1585 K fused-area envelope rises monotonically
11.57 -> 15.95 (best 3 mm window 5.5 %, rule 2 %), slowing. DIAGNOSTIC only at x = 8.75: w +9.8 % (vs 7.10 at the 0.25 mm plane),
d +13.0 %, d/w 0.406 (+3 %), fused area +58 % (the real problem metric, not d/w). Residual -2.95 %.
**3.614 s (2026-12-12, sec. 23.12): NO INTERVAL AGAIN -> the criterion CANNOT be judged on the eta 0.77
run (null clause step 2).** Fused-area envelope still rising over final planes (best 3 mm window 2.7 %);
depth keeps growing along the track (diagnostic x = 13.25: d +21.4 %, d/w 0.434, fused +65 %). eta 0.67
sensitivity pair: cloud job 95411 (sec. 23.11, pre-registered), compare at the common 3.6 s write
(`section_shape.py --protocol --tmax=3.6`).
**HEAT-SINK AUDIT (2026-12-12, sec. 23.13): AMBIGUOUS by the pre-registered rule; nothing picked.** Pre-arc
T (5 mm ahead, z -2) rises 37 K, all of it in x < 5 (start-up); flat 337-340 K from x = 8 to 30 while
AE keeps rising. Preheat calibration (1.41 mm2/100 K at 1585 K) explains 10 % of the +44 %. Domain
effectively adiabatic (84 J out of 12,228; walls 7 J); heat accumulates in the WAKE, with the 4 mm
plate's bottom 9 mm behind the arc at 1577 K. Plate is 60 x 30 x 4 mm (0.0562 kg; experiment 20.8x).
Only a larger-domain run can show whether removing the walls gives a plateau. `tools/heat_sink_audit.py`.
**25 mm SUBSTRATE RUN (pre-registered sec. 23.14, LAUNCHED 2026-12-12 01:49, ~45 h): upper end of the underside
bracket (4 mm adiabatic = lower end).** `cases/ou-steel/ou7b-H13enh-rb2-plate25`, production's inputs exactly,
z graded -25..-6 (`make_waam_case.py --plate 25 --zfine 6`), 257,600 cells, substrate_L_m KEPT 0.004.
GATE 1 plateau (sec. 23.9), GATE 2 underside within a few K of 300 K: report both FIRST. Ou's underside
condition is UNPUBLISHED (confirmed: Ou 2018 sec. 3 names only a 'workbench'). `tools/stop_guard.sh` enforces
the 2.0 s stop rules.
**PLANE RULE REPLACED (user, PRE-REGISTERED 2026-12-12, setup doc sec. 23.16): the measurement plane is the
fixed bead MIDPOINT x = +10 mm** (30 mm track from -5 mm in 7a/7b/7c), envelopes averaged over x = 9.25-10.75
(the deposit metrics carry a mesh-locked two-plane alternation in the deposited MASS itself), time rule kept
as a null condition, along-bead range always disclosed. `section_shape.py --midpoint`. 4 mm run (LOWER end of
the underside bracket): w +9.9 % FAIL, d +15.6 %, A fus +60.6 % FAIL (along bead 11.57-16.67), crown +1.8 %,
A above -0.5 %, d/w 0.415 +5.2 %; crown != crownE (1.7 %) -> deposit comparison provisional. Section
location and underside condition are Ou Errata 16-17.
**eta 0.67 RESULT (cloud 95411, sec. 23.17, 2026-12-12): sec. 23.9 FINDS an interval (x 9.75-18.25, plane 13.75)
-> decision rule applies: THREE MISS (w 6.781 -4.5 %, d 2.043 -27.0 %, d/w 0.301 -23.6 %; fused area 10.10 +0.2 %,
crown +7.4 %, deposit -1.1 % pass) -> 'two or more miss: do not proceed to Phase 3'.** Prediction failed: fused area
fell as budget^2.5 (not ~1) and the shape went shallow (fill factor 0.729 vs macrograph 0.507). eta 0.77 stays our
value (null on it). Cloud account: 34.5 vCPU-h left.
**r_b FIT RUN (user, PRE-REGISTERED 2026-12-12, sec. 23.18): r_b = 3.0 mm (secant 2.968, band edge), eta 0.77 FIXED.**
`cases/ou-steel/ou7b-H13enh-rb3-prod`; --rb takes METRES (0.003). Prediction w 7.077 / d 2.584 / A 12.15 / d/w 0.365,
fill factor 0.664 (macrograph 0.507). PRINCIPAL RISK, tested on eta: 0.6 s ratios understate the 3.6 s depth/area
response (log amplification 2.6 / 2.0); r_b transferred the same way gives d -36 %, d/w -35 % (two misses).
The 25 mm run is STOPPED (sensitivity, after validation; resumable).
**r_b FALSIFIED (2026-12-13, sec. 23.21): r_b 2.0 -> 3.0 at the same 2.0 s / plane moves width 7.738 -> 7.607 (-1.7 %)
vs window 6.873-7.327: NO OVERLAP (measured). ou-feasibility-check.md step 5 FIRED; r_b line CLOSED, r_b 3.0 run NOT resumed
(stopped 2.00662 s). Sec. 23.6 reinstated: a PHYSICS change is needed. The 0.6 s screen is RETIRED (overstated 5.5x).**
Energy guard now ONE-SIDED (Project erratum P4). What "following Ou" means (replication impossible: r_b unpublished, height
function vs VOF, 9 holes): `docs/analysis/ou-configured-baseline.md`. NEXT: time-averaged droplet mass/enthalpy (proposal),
then a pre-registered 7b baseline, then the Ou 2021 mu/k pair.
**2026-12-13 (sec. 23.22): time-averaged droplet mass implemented (solver ce5ab3c; Ou Erratum 19: S_V = H_d
conserves only if the wire volume enters at T_a). R1 TA-pinned / R2 TA-tracking / R3 k_liq 170.6 pre-registered
(decision rule |d ff| >= 3 % vs production at 2.0 s, plane 2.75-3.75). NOT LAUNCHED: V2 crust check failed (the
W_d = 3.87 mm disc lays ~23 % of the wire on unmelted plate ahead of the arc). Proposed fix: liquidus-gated
footprint (Ou 2021: height change only in molten-pool cells). Cavity/TA runs need `tools/slab_decomposition.py`
(simple (6 1 1) splits columns on MESH_V2). Machine: 6 physical cores, runs SEQUENTIAL.**
**2026-12-17 (sec. 23.22.3): SCHEME C (user) replaces mass-at-T_a: mass enters at the LIQUIDUS into molten cells only
(pool gate, carry-over, 2*Vdot*dt backlog cap), cylinder = H_d - mdot*h(T_liq) = 666.5037 W computed in code (solver
4a0f86f). V1 byte-identical, V2 all PASS (crust 0.00 %, closure 4e-10); slab vs simple decomposition: six metrics identical,
fields diverge locally (round-off seeded). R1 RUNNING (since 20:36 Dec 17), R2 queued behind it.**
**R3 RESULT (sec. 23.22.4, 2026-12-17): k_liq 304 -> 170.6 is LIVE by the 3 % rule: ff 0.689 -> 0.717 (+4.1 %) at 2.0 s,
planes 2.75-3.75; depth 2.590 -> 2.034 (-21.5 %), width +0.5 %, d/w 0.335 -> 0.262. ff crossed 3 % only from ~1.5 s and is
still drifting (not converged); the depth drop is robust (-11 to -21 % from 0.6 s). Residual -3.31 % (prod -2.93 %): the
'residual shrinks' prediction NOT met for R3. Diagnostic: lower k_liq moves penetration further below the macrograph.**

**R4 PRE-REGISTERED (user, 2026-12-18, setup doc sec. 23.23): a REPLICATION FIT of Ou's own 7b model, NOT a validation (r_b TUNED; sec. 23.6 bars never applied). eta 0.67, wire feed 112.3 mm/s (inverted from Ou's plotted 7b computed 15.30 mm2; Erratum 20: Ou 2018 prints no 7b feed, its 68 is 7a's and fails 7a's plot by -44.5 %), `droplet_mass none` (cylinder = all of H_d 1913.6 W, no mass), arc pressure AND droplet impact pressure OFF (Ou 2018 uses P_a, P_d only in its post-hoc surface fit). r_b 1.5/2.5/3.5, to 2.0 s, slab decomposition, queued BEHIND R2; separate binary on R4's PATH only. Fitted against set A (Ou's computed 7.66/3.12/12.60) and set B (macrograph 7.42 surface, 7.10 @0.25, 2.80 LB, 10.08 LB), reported 3x2, never collapsed. Stage 2 (0.4 mm / 17 mm, ~70 h) is the user's call.**
**R4 DROPPED (user, 2026-12-19 01:29), before any R4 run started (sec. 23.23.7): not on the path to closing Phase 2, no deposit for Phase 3, ~48 h. The Erratum 19 test stays untested. NEXT (pre-registered sec. 23.22.5): choose R1 or R2 at 2.0 s (bound-aware misses vs the 23.6 bars), extend the chosen case to 3.614 s, measure by the 23.16 midpoint protocol against the macrograph and Ou's computed section.**
**R1/R2 CHOICE (sec. 23.22.6, 2026-12-19 03:43): R2 TRACKING chosen** (tie at 2 definite misses, width and crown; sum |e|/bar
8.583 vs R1 9.096). R2's ff -2.85 % vs production: NOT LIVE by the 3 % rule (borderline), depth +11 %; R1 LIVE (-6.2 %). R2
residual -1.06 %, max T 1966 K. **R2 EXTENDED in place to 3.614 s (done 16:03 Dec 19).**
**R2 FULL-RUN RESULT (sec. 23.22.7, 2026-12-19): NOT VALIDATED, WORSE THAN PRODUCTION at the 23.16 midpoint.** Misses literal 4 /
bound-aware 2 (width 7.786 +9.7 %, crown 2.958 +7.2 %; deposit 13.56 +0.9 % pass); production 2 / 1. **R2's 1585 K penetration is
CLIPPED at the plate bottom (3.750 = bottom cell centre; true >= 3.75)**: the solidus envelope reaches z -3.75 over x 6.75-19.25
(production's bottom peaks 1578 K, 7 K short). On the 4 mm adiabatic plate the midpoint depth is set by plate saturation, not the pool.
Liquidus depth 1.55 (prod 1.35). Residual -1.46 % (best to date). The 2.0 s R1/R2 choice did not carry to the midpoint.
**PHASE 3 GATE FINALISED (user, 2026-12-19, setup doc sec. 23.24): 0 misses = VALIDATED; 1 miss = proceed to Phase 3 with the miss
documented (never called "validated"); 2 or more = DO NOT PROCEED.** Five metrics, 23.6 bars, 23.16 midpoint. Decided after
results were seen (disclosed). OPEN: the Erratum 18 bound reading. Production is 2 literal (width, penetration +15.6 % over a
lower bound) / 1 bound-aware (width); R2 and eta 0.67 fail under both readings.
**PENETRATION AT THE LIQUIDUS (user, 2026-12-19, sec. 23.25): the penetration metric is read at 1725 K** (width, d/w stay
1585 K; bar 11.4 % and target 2.80 unchanged, though the bar came from Ou's SOLIDUS contour: not like-for-like, disclosed).
Midpoint liquidus depth: production 1.347 (-51.9 %), R2 1.546 (-44.8 %), eta 0.67 1.200 (-57.1 %). **NO completed run passes
the gate** (production 2 misses: width + penetration; R2 3; eta 0.67 4). At the liquidus the pool is about HALF the macrograph's depth.
**ALL-H13 STAYS (user, 2026-12-19): NO two-material (1040 plate + H13 deposit) model.** "they simulated using only H13 and i wanna
do the same." The 1040-vs-H13 melting-range offset stays a disclosed limitation (sec. 23.1 single-material offset), not a model change.
**PENETRATION BACK AT 1585 K (user, 2026-12-19, sec. 23.26): sec. 23.25 REVERSED; all five metrics at the solidus, like Ou's
computed section.** The Erratum 18 bound reading decides production again: 2 literal misses (do not proceed) / 1 bound-aware (proceed,
width documented). R2 and eta 0.67 fail either way. Bound reading OPEN.
**WIDTH = BEAD WIDTH AT THE PLATE SURFACE (user, 2026-12-19, sec. 23.27): ALWAYS.** `tools/bead_toe.py`: deposit edge (alpha 0.5) in
the two lowest rows above the plate (z +0.25/+0.75), extrapolated to z = 0; target 7.42 (macrograph toe), bar 3.2 % (Ou 7.66/7.42,
like-for-like). d/w = penetration(1585 K)/bead surface width, target 0.3774 (Claude's inference from how the bar was derived; disclosed).
The 0.25 mm-plane fused width (7.10) is diagnostic only. Midpoint: production 8.255 (+11.3 %), R2 7.700 (+3.8 %), eta 0.67 7.194 (-3.0 %).
**OVERSHOOT IS A MISS (user, 2026-12-19, sec. 23.28): penetration and d/w are TWO-SIDED** ("an overshoot cant go on indefinitely");
the Erratum 18 lower bounds no longer exempt overshoots. **NO completed run passes: production 2 misses (width +11.3 %, penetration
+15.6 %), R2 4, eta 0.67 3.** Production's penetration was inside the bar at 2.0 s (2.590); the midpoint overshoot is along-track heat
accumulation in the small adiabatic plate. R1 extension NOT worth running (its penetration overshoot is near-certain).
**R4 STOPPED (user, 2026-12-19 22:21) at t = 0.80745 s (stopAt writeNow, clean, reconstructed) to run the Zhao transfer case; resumable with `tools/restart_aligned.sh` (restore `system/controlDict.before-stop`).** **R4 REINSTATED as ONE run (user, 2026-12-19 ~12:40; sec. 23.23.8): `ou7b-R4-rb2p0`, r_b 2.0 FIXED (production's), NO fit,
never 'validated'. Queued behind R2's extension (`tools/queue_2323b.sh`), ~16 h. Pre-registered: P1 ff < 0.646, P2 d/w > 0.417,
P3 w < 7.636 (vs R1, 2.0 s window); Erratum 19 test read only if surface width within 7.66 +- 0.25.**

**ZHAO TRANSFER RUN (user, 2026-12-19; `docs/analysis/zhao-production-transfer.md`): the 7b PRODUCTION model, unchanged and
untuned, on Zhao 2021's SPSL condition** (reopens "Do not frame new results against Zhao" for THIS run only; the Zhao replication
stays closed; not a Phase 3 gate). User: eta 0.77, Zhao's plain Al-5Mg liquid k/mu (no Ou enhancement), darcy_A Carman-Kozeny 1e9
(mu 1.25e-3, d 15 um; 5-20 um range stated), bars Zhao's 15 %. Pass = Zhao Table 5 SPSL EXPERIMENT: height 1.80 mm at Zhao X = 25
(our x = +10; 1.53-2.07) AND length 43.28 (36.79-49.77). **AMENDED before the run (user, 22:20): + bead width at the plate surface 7.23 (6.15-8.31) and penetration 1.0 mm at 815 K (0.85-1.15), from Zhao Fig. 18a, which DOES show the experimental section with its fusion line (`zhao-fig18a-measured.md`); four metrics, all must pass.** **AMENDMENT 2 (user, before run 1): r_b CALIBRATED on PENETRATION (1.0 mm, fit band 0.85-1.15; r_b in [1.0, 3.0] mm; at most 3 sequential local runs: 2.0, then 2.0*(d1/1.0)^(1/0.75), then log-secant); width/height/length are the predictions; falsified if r_b leaves the interval or |elasticity| < 0.1. `make_waam_case.py --zhao --rb METRES`.** **AMENDMENT 3 (user, before any result): Zhao's Eq. 28 shielding-gas jet ADDED (20 L/min, patch_shieldgas.py BC text; production has no gas); run 1 = `cases/zhao-al/zhao-spsl-gas-rb2` (the no-gas `zhao-spsl-prod` stub was stopped at 0.029 s, no result).** **RUN 1 (closed ceiling) CRASHED at 1.0435 s (2026-12-20; ceiling spatter from droplet 3, negative T); AMENDMENT 4 (user 2026-12-20): ceiling OPEN outside the nozzle (`tools/shieldgas_open.py`), run 1 = `cases/zhao-al/zhao-spsl-gasopen-rb2`, pre-registered spatter check at 0.112-0.208 s (zhao-production-transfer.md).** **OPEN-CEILING RUN CRASHED at 0.9104 s; ROOT CAUSE (2026-12-20, `crash-root-cause-latent-scheme.md`): `div(rhoPhi,epsilon1) Gauss linear` (upstream default) drains latent heat from solid trace-metal cells until T < 0 -> sigFpe in the inactive Qv sqrt. FIX: Gauss upwind (generator writes it for EVERY case now). AMENDMENT 5 (user 2026-12-20): upwind + free-surface h_conv_Wm2K 80 (Zhao; earlier Zhao cases had 0, production 8), binary prod4a019a1tw (4a019a1 + print-only min-T watchdog `tools/diag/twatch.H`), restart from 0: ~~run 1 = `cases/zhao-al/zhao-spsl-a5-rb2`~~ (stopped 0.30 s). **AMENDMENT 6 (user 2026-12-21): `marangoni_mushy true` in EVERY run (project rule; generator writes it); run 1 = `cases/zhao-al/zhao-spsl-a6-rb2`, from t = 0. AMENDMENT 2b: r_b FITTED to Zhao penetration (supervisor), continuing at the 1.0 mm mesh-limit floor.** **AMENDMENT 7 (user 2026-12-21): the Zhao calibration runs on the PHASE 3 current model (welding current SOLVED through plate AND deposit by a potential solve, Joule heating, arc Lorentz as a BODY force: the CSF damper DOUBLED it in every earlier run); its field-off case IS the Phase 3 baseline. `make_waam_case.py --zhao --phase3 [--bfield Bx,By,Bz]`, solver f2935e2, `docs/analysis/phase3-current-model.md`. Run 1 on it = cloudHPC job 96220 (`zhao-cloud-p3-rb2`, 8 vCPU, ~90 vCPU-h, new account 300 vCPU-h); the old-model run 1 (`zhao-spsl-a6-rb2`) keeps running locally as the comparison.** **AMENDMENT 8 (user 2026-12-21, option b, after the a6 interim look + heat-budget reconciliation): eta 0.86 (top of the Haelsig band; arc 1095.08 W) for the calibration, r_b fit RESTARTS at r_b 2.0 (`--zhao --phase3 --eta 0.86` -> `zhao-spsl-p3-rb2-eta0p86`); 96220 (eta 0.77) is its eta partner, both reported. Pre-registered: penetration 0.84-1.24, width 4.6-5.2 MISS, height 2.45-2.75 MISS.** **96220 RESULT (2.0 s, clean): height 2.993 +66 % MISS, width 4.581 -37 % MISS, penetration 0.492 -51 % MISS, length 48.92 pass (3.8 mm ahead of the arc): 3 of 4 miss. Phase 3 penetration is 28 % below the old model's (halved Lorentz).** **AMENDMENT 8b (user): eta 0.86 r_b 1.2 mm = cloudHPC job 96242 (`zhao-cloud-p3-rb1p2-eta0p86`, ~90 vCPU-h), in parallel with local run 1 (r_b 2.0, queued); log-secant run 3 if neither fits.** **AMENDMENT 9 (user, CONDITIONAL, before any eta 0.86 result): if the full eta 0.86 sequence (run 3 included, user option a) cannot VALIDATE, Zhao's LITERAL heat input (arc 0.70 UI = 1512 W + droplets 762.5 W = 105.3 % of UI; never called physical), r_b fit restarts at 2.0, melt-through gate (underside > 815 K = FAIL; M4 precedent).** **ALL PHASE 3 GATING DROPPED (user 2026-12-21 ~23:00), incl. the Zhao η 0.86 sequence (amendments 8/8b/9: nothing more runs on Zhao). NEXT: 22 Dec ExaCA export of the Ou 7b Phase 3 pair for the thesis partner (`tools/export_exaca.py`, now case-generic), then IN625 runs.** **PHASE 2 CLOSED BY THE SUPERVISOR (user report 2026-12-21 ~22:30, setup doc sec. 23.29): production (`ou7b-H13enh-rb2-prod`) is satisfactory to move on to Phase 3. Overrides the sec. 23.24 gate for production; it is NEVER called "validated" (2 documented misses: width +11.3 %, penetration +15.6 %), and it is not the Phase 3 baseline (the p3 field-off run is).** **OU 7b PHASE 3 PAIR RELAUNCHED ExaCA-READY (user 2026-12-21, option a; `--exaca` = per-step exacaRecorder inline, TL 1725 K): FIELD ON = cloud job 96254, FIELD OFF = local `ou7b-H13enh-eta0p77-rb2-p3-exaca`; the first launch (96253 / `...-p3`, no recorder) was stopped and is superseded.** **OU 7b PHASE 3 PAIR LAUNCHED (user 2026-12-21 ~16:10, `docs/analysis/phase3-ou-pair.md`): production's inputs on the Phase 3 model to 2.0 s (`make_waam_case.py --ou 7b ... --phase3 [--bfield 0,0,0.05]`); FIELD ON (axial 50 mT) = cloud job 96253, FIELD OFF = local `ou7b-H13enh-eta0p77-rb2-p3` (6 ranks). Production is NOT the baseline (6 model differences). Platform/decomposition differ between the pair (user's choice): noise floor unknown. 96242 soft-stopped by the user (17.45 vCPU-h, no result); local `zhao-spsl-p3-rb2-eta0p86` stopped at 0.1389 s (resumable).** `make_waam_case.py --zhao` -> `cases/zhao-al/zhao-spsl-prod` (107,800
cells, binary 4a019a1 on its own PATH); runs after R4 with the user's approval (`tools/queue_zhao.sh`).

### Ti-6Al-4V + IN625 plan (rev 2026-12-06) — SUPERSEDED 2026-12-07

1. **Validate on Ti-6Al-4V** against Ayed et al. 2020 via Ou 2021 Fig. 7
   (width and height vs travel speed). **BLOCKED on the supervisor: Ayed
   fixes the condition and the plate thickness. Build no validation case
   until it lands.**
2. **MHD (Phase 3) on Ti AND IN625 at the same arc**, so `r_b` transfers.
3. **ExaCA on IN625** (shipped coefficients). Ti joins only if a published
   IRF set turns up; one alloy with sound coefficients beats two with one
   invented. `docs/analysis/exaca-inputs-irf.md`.
4. IN625 liquid properties wait on **Mills (from the supervisor)**:
   `grep -n 'BORROWED-IN718\|ASSUMED' materials/transportProperties.IN625`.

### Steel plan — PARKED (history; numbering kept for references)

0. **FEASIBILITY GATE — PASSED 2026-12-06.**
   `docs/analysis/ou-fig8-deposit-areas.md`. Table 2's fixed 63 mm/s holds
   for Fig. 8a only (Erratum 5); the macrographs give the wire feed per
   condition: **8a 60-62, 8b 89-108, 8c 94-100 mm/s**. Two independent
   readings agree. The plan proceeds with per-condition `wf`, not 63.
1. Replace Goldak with Ou's surface-Gaussian heat source (Ou 2021 Eq. 6 —
   one parameter `r_b` instead of four, with droplet enthalpy `H_d` subtracted
   from I*V*eta, and no depth distribution). **Committed in `b4e0cf2`;
   projected-area CSF weight and Eq. 9 momentum-flux form in `df32077`.
   H_d made an accounting identity (solver computes it) in `fad9b1b`.
   Run to 30 ms with three droplets on a scratch test case (placeholder r_b
   and droplet size), never yet in a real case.**
2. Build H13 and AISI 1040 property files. **H13 from Ou 2021 Table 1;
   AISI 1040 from Ou 2018 Table 1 ONLY** — there are no substrate properties
   anywhere in the 2021 paper. Apply the liquidus/solidus transposition fix.
   All values and all four errata: `docs/references/ou-tables-reference.md`.
   **DONE 2026-12-06** (`materials/make_transport_ou.py`), with the Ou
   conditions in the generator and H_d made an accounting identity in the
   solver: `docs/analysis/ou-hd-identity-and-materials.md`.
3. Validate against Ou 2018 **Figs. 7-8**. Fit `r_b` on **Fig. 8c (4400 W)**
   alone — see the Facts entry on H_d for why not 8a or 8b — and PREDICT the
   other five conditions. Pre-register the expected `r_b` range before fitting.
4. Phase 3 — inject the welding current.
5. **Microstructure.** The thesis title is flow AND microstructure, and the
   plan above never reaches grain structure. The ExaCA path exists
   (`tools/export_exaca.py`, `tools/exaca_coverage.py`, `results/exaca_*`,
   `docs/analysis/E1-ExaCA-Data-Explained.pdf`). ExaCA needs temperature data
   at its own cell size, so a resampling step is required. **Phase 3 is not
   finished until the field's effect reaches grain structure, not just
   velocity.**

### Immediate task

**AL-5MG RETIRED (user, 2026-12-06). The thesis alloys are Ti-6Al-4V
(validated against Ou 2021 Fig. 7 = Ayed et al. 2020, paper NOT yet in hand)
and IN625 (second alloy, for MHD and ExaCA).** The new mesh carries the
plate-end wall patch and ~12 mm headroom; no Al case gets patched. Property
files exist for both (`materials/transportProperties.{Ti64,IN625}`, two-branch
cp). Decisions, blockers and the new-mesh spec: `docs/analysis/ti64-start.md`.
Waiting on the supervisor for **Ayed** (Ti condition, plate) and **Mills**
(IN625 liquid properties). The Al text below is history.


**Ou steel validation PARKED (2026-12-06). Goldak comparison DROPPED.** The
thesis keeps Al-5Mg, 135 A / 16 V, 20 mm/s, 0.5 mm, discrete droplets. The Ou
surface Gaussian (r_b = 1.633 mm = b/sqrt(6)) is adopted on PHYSICAL grounds,
not benchmarked against Goldak: C1 showed Goldak's depth parameter is
unconstrained and decisive, and Phase 3 is a within-case field-on/field-off
comparison where the heat source cancels. **Case A** (Ou, darcy_A 1e6,
1073.8 W, copied from C1's inputs) is VERIFICATION: does the pool establish,
does energy conserve, is the renormalisation ~2.0, what geometry results.
That geometry is the Phase 3 baseline. darcy_A 1e9 (Carman-Kozeny) is a
separate later case. `docs/analysis/caseA-ou-swap-al.md`.
**Case A RAN 2026-12-06** (1.2 s, clean): pool 31/31 writes over 0.60-1.20 s,
w fuse 4.59, w liq max 2.19 mm, ONE CELL SHALLOWER than C1 (d liq 0.25),
renorm 1.99995 median, no drift. `docs/analysis/caseA-results-verification.md`.

### Decisions made — 2026-12-06 (by the user; do not reopen silently)

Ti-6Al-4V and IN625:
- **IN625, not IN718**, as the second alloy. Ou modelled no nickel alloy, so
  neither inherits anything from the validated paper; ExaCA ships IN625
  coefficients, and coefficients cannot be invented while properties can be
  improved. Stand-ins tagged `[BORROWED-IN718]` (L, mu, dgamma/dT, beta) and
  `[ASSUMED]` (liquid cp, k) for one-pass replacement from Mills.
- **eta = 0.77**, sensitivity **0.70 and 0.86** (Häelsig's measured band).
  `docs/analysis/eta-haelsig-decision.md`.
- **Droplets time-averaged** for both alloys (`droplet_momentum pressure`,
  Ou Eq. 9 momentum-flux form). **CODE GAP:** this averages the momentum
  only; mass and enthalpy still enter as discrete spheres of
  `droplet_radius_m`, which at Ou's Ti spray radius (0.3 mm) is smaller than
  one 0.5 mm cell. A time-averaged mass/enthalpy source does not exist yet.
- **Ti T_d = 2876 K**: steel's 2673 K superheat over a 1725 K liquidus
  (948 K) applied to Ti's 1928 K liquidus. A LOWER BOUND: Ti's resistivity is
  ~2x steel's, so more resistive heating. Not a free parameter.
- **Plate: all-Ti-6Al-4V, 6 mm thick, PROVISIONAL** pending Ayed.

Steel (Ou 2018 validation, PARKED):
- **eta = 0.67** (Ou 2018's own value), with **0.77** (Ou 2021) run as the
  sensitivity pair. 0.67 is unsupported by its citation (Erratum 8,
  `docs/references/ou-errata.md`); it stays only as Ou's value.
- **Droplet enthalpy: the STAGED integral**, ∫Cp dT from T_a to T_d plus
  latent heat, not the literal single-Cp reading of Ou 2018 Eq. A2. The
  literal form is a notation artifact, not an alternative interpretation:
  1. Ou's own Table 1 (2018 and 2021) gives SEPARATE solid and liquid Cp for
     every alloy. A single "C_P" in Eq. A2 cannot be one number without
     discarding half of Ou's own property data; it is shorthand for ∫Cp dT.
  2. Either literal choice contradicts Ou's table. Liquid Cp over the whole
     range gives cold solid H13 824 J/kg.K where Ou's polynomial gives 459
     (+80%). Solid Cp understates the melt instead. The ambiguity is itself
     the evidence that the symbol was never meant literally.
  3. Energy conservation. Our droplets enter at T_d carrying the solver's
     own ∫cp dT + L. For I*V*eta to be conserved, H_d must be that same
     integral. Any other reading creates or destroys energy by construction.
  Supporting, not decisive: Y&D's 2050 kJ/kg at 2673 K is closer to the
  staged integral of their properties (2.00 MJ/kg) than to the literal
  form (2.18).
  Consequence: in the budget, nothing goes negative at eta 0.67 (8a +12-15%,
  8b +8-25%, 8c +42-46% of net); see
  `docs/analysis/ou-droplet-temperature-and-budget.md`.
- **T_d = 2673 K, FIXED, at all three Fig. 8 currents.** It is the only value
  Ou's citation supplies (Y&D 1999, from a Tichelaar et al. measurement). It is
  an EXTRAPOLATION from 405 A streaming transfer to 100-200 A globular, with
  no current dependence. **It is NOT a free parameter.** With `r_b` free, a
  second free parameter kills the falsification test. Do not tune it.

### Decisions still open — do not let these be made silently

- **Ti: `darcy_A`** (1e6 default, Carman-Kozeny, or Ou's 1.6e11) and
  **vaporisation** (Ti boils ~3560 K; Ou-scale peaks ~2950 K).
- **Ti [CHOSEN] values** unverified: surface tension 1.5, emissivity 0.4/0.3,
  sigma_e 5.6e5 (matters in Phase 3).
- **How to time-average the droplet mass and enthalpy** (code gap above).
  DESIGN written 2026-12-10 (`docs/analysis/cavity-source-design.md`): K&B cavity
  r_e = h_e = a = 1.746 mm (s >> h, floor; Errata 13-15), S_V 9.86e10 W/m3; options
  A/B/C for mass. REVISED to C (sec. 6): A and C deliver the same net 666.5 W
  (superheat) to the same cylinder; A adds a crust risk. C needs a separate
  droplet_T_inject_K (T_d 2673 stays FIXED and still defines H_d). Not implemented.
- **Erratum 6 numbering** (assigned in `ou-errata.md`, confirm).
- **(Steel, parked) Resolve droplets during the Ou validation, or time-average as Ou does?**
  At Ou's 5 mm/s, droplet spacing is 0.06-0.23 mm at 63 mm/s feed, and
  SMALLER at the measured feeds: more volume per second at fixed droplet size
  means more droplets, so 0.227 mm at 63 mm/s becomes 0.143 mm at 100 mm/s
  (spacing ~ 1/wf). Far under any affordable cell either way. Ou does not resolve droplets at all. Resolving them means a mismatch
  could come from the heat source or from the droplets.
- **`darcy_A` for the parked Ou steel validation: 1e6, Carman-Kozeny, or
  Ou's 1.6e11?** (Al-5Mg is decided: 1e9, cases B/C.)
- **Which metal: H13 or AISI 1040?** The solver has ONE metal phase; Ou
  deposits H13 wire on a 1040 plate. Liquidus 1725 vs 1800 K; H_d 7%
  apart, through rho. `OU_MATERIAL` has no default.
- **Where in the measured A_d range?** `OU_AD_PICK` defaults to `mid`, a
  chosen point. 8b's range is the widest (8.6-24.3% of net across it).
- **Vaporisation.** Ou 2021 has evaporative heat loss but no recoil; the
  solver ties both to one Tvap factor, so Ou's combination needs a code
  change. Off in both steel files.
- **When does the remote PC come online?** It gates the 0.25 mm mesh
  sensitivity run and the ExaCA-ready production runs.

---

## Read these before substantive work

**Papers:** `docs/references/papers/` (gitignored — see
`docs/references/README.md` for the one-time setup, including
`sudo apt install poppler-utils`, without which no PDF in this repo is
readable). Every Ou number we use is transcribed in
`docs/references/ou-tables-reference.md`; prefer it over re-reading the PDF,
because it records four errata the papers get wrong.

In `docs/analysis/`:

| file | what it settles |
|---|---|
| `ti64-start.md` | **Ti/IN625 state: decisions, blockers, new-mesh spec — read first** |
| `../references/ou-errata.md` | **all nine Ou errata in one place (a thesis result)** |
| `eta-haelsig-decision.md` | eta 0.77 (0.70/0.86); why Ou's 0.67 is unsupported |
| `mukherjee-crosscheck-ti64-in625.md` | Ti values vs Ou's source; IN625 sourcing and tags |
| `exaca-inputs-irf.md` | ExaCA IRF form, inputs, shipped alloys, pipeline mismatches |
| `ou-feasibility-check.md` | is Ou replicable at all (steel) |
| `C1-goldak-depth-c1p6.md` | why the heat source is changing |
| `validation-scorecard-G2.md` | where we stand against Zhao, tier by tier |
| `zhao-2021-vs-our-model-differences.md` | the nine errata |
| `droplet-model-derivation.md` | droplet radius/velocity/frequency from first principles |
| `plan-remote-pc-0p25mm-exaca-ready.md` | the 0.25 mm / remote-PC decision — see Mesh below |
| `E1-ExaCA-Data-Explained.pdf` | what ExaCA consumes and the resampling step |
| `M4-1512W-literal-eta-and-the-calibrated-heat-source.md` | why Goldak c=4mm fails |
| `M3-darcy-sweep-and-the-creep-artifact.md` | why a 10x A_Darcy change is not the lever |
| `Status-and-Plan-Rev5.pdf` | **STALE** — 11 Oct, predates the switch to Ou |

---

## Facts that stop repeated mistakes

- **`marangoni_mushy true` in EVERY case (user rule, 2026-12-21).** Upstream zeroes Marangoni below the
  liquidus; the switch defaulted to false only for bit-identity. Top level of transportProperties, never
  inside metal { } (silently ignored there). The generator writes it.
- **`div(rhoPhi,epsilon1) Gauss upwind` in EVERY case (2026-12-20).** Upstream's linear scheme drives
  trace-metal cells below 0 K (both Zhao crashes). The generator writes it. `crash-root-cause-latent-scheme.md`.

- **`momentumPredictor no`** (`fvSolution` line 128). The `fvc::reconstruct`
  block in `UEqn.H` never executes. **Surface-pressure terms go in `phig` in
  `pEqn.H`; body forces go in the `UEqn` matrix**, which reaches the solution
  through `UEqn.H()` in `pEqn.H`.
- **Ou's `A/V` is a PROJECTED area, not a true one.** The 2021 symbol list
  defines A as "Top-surface area of control volume", so `A/V = 1/dz` and the
  power per column is `Jh*dx*dy` whatever the surface tilt. A CSF weight of
  `|grad alpha|` integrates to TRUE area instead and over-delivers to every
  tilted surface, and gives a droplet its whole sphere, `4*pi*R^2`. The
  faithful weight is `max(-d(alpha)/dz, 0)`, which integrates to the column's
  projected area and gives a sphere `pi*R^2`, its shadow.
- **A height gate on the arc flux cannot work.** Droplets spawn 0.5 mm above
  existing metal, so spawn height tracks the bead crown and no fixed z
  separates droplet from pool. `arc_q_zmax_m` was built and abandoned for this.
- **cp is TWO-BRANCH (solver `28a5eb3`, files `57eebd4`).** `poly_cp_solid` /
  `poly_cp_liquid`, blended by the T-derived liquid fraction like kappa;
  H_d uses the same blend (`cpMetalIntegral`). Branches are written EXACTLY
  from the source; error lives only inside the mushy band (blend vs linear
  ramp: H13 0.96%, Al 0.90%, IN625 0.50%, Ti 0.02%). Old single fits were
  H13 deg 4 5.19% at 1725 K, Al deg 7 1.34% at 906 K. Legacy `poly_cp`
  files run bit-identically (25/25 fields, case A inputs, 0.02 s).
  **Single-polynomial rule** (`materials/cp_fit.py`, fallback only): REJECT
  any degree with a real root below 5000 K, integral error >= 0.1%, or
  **local error >= 2% anywhere in the visited range (LOCAL_TOL)**; among
  those passing, take the best accuracy, lower degree if within 10%.
- **eta for Ti-6Al-4V = 0.77, sensitivity 0.70** (decided 2026-12-06 from
  Häelsig 2015; `docs/analysis/eta-haelsig-decision.md`). Ou 2018's 0.67 for
  steel is BELOW every calorimetric eta_eff in its own citation (a choice,
  not a derivation); it stays only for the parked steel validation.
- **ExaCA (master aaf79ed) needs temperature data AT THE CA CELL SIZE**
  (µm); our 0.5 mm data must be resampled, and the resampler does not exist.
  Material files ship for IN625 (cubic and quadratic), SS316 variants and
  AlSi10Mg; **none for Ti-6Al-4V or IN718**. `freezing_range` only sets the
  run length (`CAtemperature.hpp:826`), not growth. `tools/export_exaca.py`
  reads TL/TS from the case and the core from the mesh (2026-12-21); it drops tm = -1 restart events.
  `docs/analysis/exaca-inputs-irf.md`.
- **H_d is the solver's enthalpy integral on BOTH source paths** (2026-12-06).
  The Goldak path's old Zhu Eq. 9 constants omitted the mushy sensible heat:
  every Goldak case to date ran at effective eta 0.8685, not 0.85 (1113.7 W
  surface + 762 W droplets). Now 1073.8 W at eta 0.85 for Al-5Mg.
- **`H_d` eats most of the arc power at low current.** `H_d` scales with wire
  feed, which is NOT fixed across Fig. 8 (Erratum 5: 60-62 / 89-108 /
  94-100 mm/s). At T_d = 2673 K and the measured feeds, the surface-flux
  power `I*V*eta - H_d`, with the DECIDED staged enthalpy (H13, measured
  A_d range, blind-checked 2026-12-06), is:
  - eta 0.67: 8a 12.6-15.7%, 8b 8.6-24.3%, 8c 42.0-45.8% of net;
  - eta 0.77: 8a 23.9-26.6%, 8b 20.5-34.1%, 8c 49.5-52.9%.
  Nothing is negative. (Under the literal single-Cp reading, rejected, 8a/8b
  went to -14 / -115 W at 0.67.) **Calibrate `r_b` on Fig. 8c.** The solver
  now computes H_d itself from the injected droplets (`arc_Hd_W` is only a
  check). Details: `docs/analysis/ou-hd-identity-and-materials.md`,
  `docs/analysis/ou-droplet-temperature-and-budget.md`.
- **Ou's T_d is not calculated anywhere.** Ou 2018 Assumption 3 says T_d is
  "calculated based on net heat balance [29]", but [29] (Yang & DebRoy 1999)
  calculates no T_d: it imports "about 2673 K", 2050 kJ/kg, from a
  MEASUREMENT (Tichelaar et al., IIW Doc. 212-411-77) at 405 A, 1.6 mm
  wire, streaming transfer. Neither Ou paper prints T_d. 2673 K is the only
  value the citation supplies; using it at 100-200 A is an extrapolation.
  Y&D's own arc/droplet split is worded additively but its "40 pct" only
  works subtractively. Verified by a blind re-reading.
- **Ou 2018 Fig. 7a and Fig. 8c are the SAME photograph** (and the same
  computed contour) — one experiment, 200 A / 22 V / 5 mm/s. Table 2 gives
  it three different wire feeds, **83 (Figs. 3-5), 68 (Fig. 7), 63
  (Fig. 8)**, and none matches the 94-100 mm/s its measured deposit implies.
- **Erratum 7: Ou's computed sections do not match its own macrographs at
  200 A / 5 mm/s.** Fig. 7a = 8c: computed deposit 9.50 mm wide at the
  substrate vs 6.88 mm photographed (+38%), area +22-31%. 7b, 7c, 8b widths
  agree within error; 8a +12% wide, -15% high. Computed penetration exceeds
  the photographed fusion line in all six panels. Ou claims only "agreed
  well". `docs/analysis/ou-erratum7-computed-vs-experimental.md`,
  `tools/ou_plot_vs_photo.py`. Target the EXPERIMENT (per
  ou-feasibility-check.md), not Ou's computed width.
- **Ou 2018 Figs. 7-8 plot axes are anisotropic: 55.7 px/mm in width,
  63.5 px/mm in depth.** The photos are isotropic at their scale bars
  (64-67 px/mm), so the figures draw the experimental half ~15% wide relative
  to the computed half. **Read widths from the scale bar only, never the plot
  axes.** Erratum 10 (`ou-errata.md`).
- **Ou 2018 SIMULATED a 320x360x17 mm substrate; the EXPERIMENT was
  250x150x4 mm AISI 1040** (Table 2: "Experiment" row vs figure rows;
  Erratum 11). Fig. 7's computed contour is H13's 1585 K solidus. Our 4 mm
  1040 plate matches the experiment, which is the target. **7b fit targets
  are the MACROGRAPH values (user, 2026-12-08): width 7.42 +- 0.10, penetration
  2.80 +- 0.20, area 13.43; crown 2.76 +- 0.05, fused area below 10.08 +- 0.35
  (2026-12-10; d/w 0.394, dilution 42.9 %, `tools/section_shape.py`)**; Ou's curve over-predicts them by +4/+20/+15%.
  **`w fuse` is measured at 1585 K (H13 solidus): DECIDED 2026-12-11, setup doc
  sec. 23.1** (was OPEN; 1745 K, the 1040 solidus, sits 20 K above H13's liquidus
  in an all-H13 model and is reported alongside only).
- **Zhao's printed Eqs. 22-24 have the radial and axial expressions
  transposed**, plus a factor-2 error in Eq. 23. `updateArcLorentz.H` uses the
  derived form. F_r = 5.10e4 N/m3 (pinch), F_z = 1.48e4.
- **`droplet_v_impact_m_s = 0.9` is Zhao's INTERNAL CIRCULATION velocity**,
  not a translational impact speed, and it is an output of his simulation.
  Derived value is 0.711 m/s. See the derivation doc.
- **`darcy_A` IS a dictionary key**, `createFields.H:1059`,
  `lookupOrDefault<scalar>("darcy_A", 1.0e6)` — exposed by
  `tools/patch_darcy_expose.py`. Earlier notes called it hardcoded; that is
  out of date. **Ou 2021 publishes 1.6e11 for the same coefficient in the same
  equation with identical units (verified against `UEqn.H` 2026-12-06).** The
  1e6 default is upstream laserbeamFoam's, not a chosen value. M3 showed a 10x
  change does nothing — but 10x leaves the mush soft either way, and 1.6e11 is
  160,000x. Testable with no recompile.
- **M3's "A_Darcy is not the lever" holds ONLY for the range it tested.**
  Carman-Kozeny: darcy_A = 180*mu/d^2 (mu = 1.25e-3 for Al-5Mg). M3 swept
  1e6 -> 1e7, i.e. d = 474 -> 150 um: both structureless (474 um is the
  cell size; 1e6 is the upstream default, not a choice). WAAM Al SDAS
  5-20 um gives 9.0e9 .. 5.6e8. **1e9 (d = 15 um) is the Al-5Mg value
  (decided 2026-12-06)**, a thousand-fold move into a regime M3 never
  reached. Whether it behaves differently is an OPEN TEST, not a
  prediction. Generator: `DARCY_A = DARCY_A_CK` writes it explicitly with
  the arithmetic; default None writes nothing. Cases B and C only.
- **Energy does NOT close, in any case to date (found 2026-12-06).**
  `tools/energy_audit.py`, blind-checked: residual −8.5% of input at 1.2 s
  in case A, −7.9% in C1. Inputs are exact (arcSource 1073.849 W, droplets
  761.6 vs H_d 762.2 W); the loss is in the top 0.5 mm + deposit (deep
  substrate closes). NOT the plate-end defect: its 300 K-wall conduction was
  already counted, and metal enthalpy outflow adds 4.3 J (hard bound 28 J);
  residual −183.8 J, −8.35%. Cause unproven; suspect the temperature-form
  TEqn with volume-weighted mixture cp at the moving interface. Same TEqn
  runs every Ti case.
- **The substrate x-ends are on the open `outlet` patch.** inletOutlet T/alpha
  flip on round-off phi: a 300 K sink (~125 W late in the run, the largest
  loss channel) and a metal leak (16.7 mm³ by 1.2 s in A, 18.4 in C1, top
  layer at both ends). Pre-existing in every case built from this mesh.
- **The arc has no off-switch.** `x = arc_x0 + V*t` unconditionally, so
  `endTime` DEFINES the bead length. Running longer deposits past the plate edge.
- **`writeControl runTime` counts from `startTime`**, so after a restart the
  write grid is offset. This has corrupted two comparisons — an offset grid put
  a droplet boundary between two "matched" times and produced a 5% mass
  difference that looked like a physical result. **`adjustableRunTime` DOES
  TOO (tested 2026-12-11, Project erratum P2)**: it only adjusts deltaT to its
  own grid, counted from the restart time. Restarting from an OFF-grid time (a
  writeNow stop) offsets every later write. Use `tools/restart_aligned.sh`
  (two stages: run to the next grid point, then restart from it).
- **Zero-cell droplet spawns are BLOCKED SPAWNS** (message reworded in
  `2c95d7a`; older logs say "the mesh cannot resolve a 2.21 mm droplet",
  which is wrong). Cause in case A/C1: spatter frozen at the domain ceiling
  under the torch puts the centre above the domain.
- **"placed 0 mm3" droplet log lines are RETRIES, not lost metal.** A spawn
  blocked by tall metal under the torch is retried every step. All droplets are
  eventually placed (36 in G1's 1.2 s, 60 in G2's 2.0 s — the exact 30 Hz
  count). Droplet timing is irregular, not periodic.

## Tooling caveats — fix before quoting any number

- **`pool_width.py` `w liq max` — FIXED 2026-12-06.** It used to report the
  liquid width at the plane where `w fuse` peaks. It is now the true maximum
  over x-planes, with its x; the old quantity is printed as `w liq @fuse`.
  **Every `results/*.pool_width*.txt` written before the fix holds the
  @fuse value under the `w liq max` heading.** On C1 the true max is larger
  at 84 of 97 writes (mean 2.10 vs 1.52 mm over 0.60-1.20 s);
  `results/C1-c1p6.pool_width.2s.wliqfix.txt`. Solidus/liquidus are now
  read from the case's `constant/transportProperties` (metal block), or
  `--tsol=`/`--tliq=`; it refuses to run without them rather than default
  to Al's 815/906 K. G2's scorecard `w liq` restated 0.098 -> 0.314 mm.
- **`pool_stats_waam.py` E kept is NOT an energy budget**: constant cp 940,
  Zhu droplet enthalpy (722 W), no losses. Use `tools/energy_audit.py`.
- **`runstat.sh` picks the wrong log.** `ls ... | head -1` is alphabetical, not
  newest; use `ls -t`.
- **`ripple`** measures bead-scale non-uniformity, NOT droplet periodicity.
  Detrending does not help; A(x) is a ~30 mm hump. Adjacent-station variation
  is ~4%, not the reported 50%.
- **`E kept`** changed definition at rev 5 (alpha-weighted, latent included).
  The `.rev5` suffix does NOT reliably tell you which definition a file used —
  C1 and G2 files use rev5 without the suffix; `G1-gas.pool_stats.txt`
  genuinely uses the old one. Check the file, not the name.
- **Deposit length is threshold-sensitive**: 45.85 / 44.41 / 42.46 mm at
  h > 0.1 / 0.2 / 0.5 mm. Adopted criterion is **h > 0.2 mm**; quote it.
- **Window-mean A is not mid-bead A.** Quote the plane, not the mean.

---

## Frozen configuration

```
mesh        98 x 50 x 18 = 88,200 cells  (0.5 mm core)
            x[-15,+35] y[-15,+15] z[-4,+5] mm  = Zhao's 50x30x4 coupon
DECOMP      (6, 1, 1)   x-only: preserves exact mirror symmetry in y.
                        NEVER use scotch while y-symmetry is a diagnostic.
gravity     (0 0 -9.81) — written by the generator, never copied
maxCo 0.1   inherited from the Plate2D tutorial, not chosen. Untested.
```

Every case carries `SOLVER_COMMIT`. Keep doing that — and commit before
building, so the recorded hash contains the source that was compiled.

## Mesh — calibrate at 0.5 mm, document the dependence

`docs/analysis/plan-remote-pc-0p25mm-exaca-ready.md` (19 Sep) says production
runs move to a remote PC at 0.25 mm. **That shift has not happened.** The mesh
decision and the hardware decision are the same decision: 0.25 mm is 8x the
cells, and `maxCo 0.1` halves the timestep, so ~16x wall time — C1's 15.4 h
becomes ~10 days. Not feasible locally.

Calibrate `r_b` at 0.5 mm. Two reasons it is defensible rather than merely
expedient: Ou's own convergence study settled on 0.4 mm, so 0.5 is the closer
match of the two; and the 0.25 mm requirement came from ExaCA, which the same
plan says needs resampling anyway.

`r_b` calibration IS mesh-dependent — the CSF band thickness sets deposition
depth, ~4 cells per `r_b` flattens the Gaussian peak, and the Marangoni term
carries `mag(gradAlpha)` explicitly and is what sets pool width. So when the
remote PC is available, run ONE condition at 0.25 mm with `r_b` UNCHANGED and
report the shift as a mesh sensitivity. **Do not silently recalibrate** — that
hides the dependence inside a parameter that is supposed to be a physical arc
radius.

---

## Working habits that have caught real errors

**Verify before concluding.** Read the actual file, run the arithmetic. Claims
that did not survive checking in this project include the Lorentz force
magnitude (wrong by 6x and the wrong component), the A_Darcy direction (wrong
sign), "Zhao's 8.2 mm width" (not in the paper — it is a parabolic inversion of
Table 5, errata 1), and a "64x error in Ou's droplet kinetic energy" that was
really 1.4x, because KE is (1/2)mv^2 and the masses were not held fixed.

**Check the measurement before trusting the result.** Two findings here were
artefacts of how a number was computed, not physics: a droplet-count confound
from an offset write grid, and an `E kept` definition so dominated by the
substrate that it could not detect the effect it was being used to measure.

**Do not call a run early on a metric still in its transient.** A run was
killed at t = 0.12 s because `pool cells` read zero. The pool establishes at
t = 0.2676. That cost hours plus a follow-up experiment chasing a hypothesis
that only existed because of the premature stop.

**Do not invent comparison targets.** If a number is not in the text, a table,
or measurable from a figure, it does not exist. Mark inferences as inferences
and figure readings with their confidence.

**Verification must exercise the path it claims to verify.** The Ou heat source
passed a 20-step check that ran entirely before any droplet was airborne, so it
could not have caught the droplet-interception bug it was supposed to rule out.

**Pre-register before fitting.** With one free parameter and six conditions,
write the expected range down first, dated, in the case provenance. One free
parameter can hide almost anything if it is judged after the answer is visible.

**Write findings into `docs/analysis/` as they are found, not at session end.**
Long sessions compact and in-session reasoning is lost; the files survive.

**Verify thesis-bound results with a subagent (`/agents`) that has not seen the
work being produced.** The 64x droplet-energy error was derived and reported by
the same session, and was wrong by 15x.
