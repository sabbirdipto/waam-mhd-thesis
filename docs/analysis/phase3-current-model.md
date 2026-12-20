# Phase 3 welding-current model: solved current, Joule heating, body-force fix

Started 2026-12-21 (user: "i want current to flow in deposit as well since that is the place we
will do exaca runs ... we will start with constant magnetic field and changed direction first").
The Zhao run 1 (`zhao-spsl-a6-rb2`) stays on its own binary (`prod4a019a1tw`), untouched.
Phase 3 binary: `$FOAM_USER_APPBIN/phase3/laserbeamFoam` (built from the working tree + `twatch.H`).

## 1. What existed (dd395e2, in every production binary)

`updateArcLorentz.H`: analytical welding current, Zhao Eqs. 22-24 in the derived form, Gaussian
axial current `jz = -(I/(pi sj^2)) E f`, radial `jr`, self-field `B_theta` with the enclosed
current, **only in the plate slab z0-L..z0**. `arcLorentz = Jarc x (Bself + B_applied_T)`,
`B_applied_T` constant from caseParameters (default 0, never run nonzero).

## 2. Two findings

**Joule heating of the welding current was absent.** TEqn adds `Joulesource` only from the MTHD
module (`|J|^2/sigma` with J = curl H, the INDUCED current), and MTHD is off in every case
(`electromagnetics false`). The analytical arc current had no Joule term.

**The arc Lorentz force was DOUBLED.** UEqn applied `- arcLorentz*damper`. With
`damperSwitch true`, `damper = 2 rho/(rho1 + rho2)` = 1.9988 in metal. That factor is the CSF
interface weight (it averages to 1 across an interface) and is right for Marangoni, surface
tension, pArc, pDrop. `arcLorentz` is a BODY force already weighted by metal fraction, so the
factor doubles it. Affects every case with `arc_lorentz true`: all Ou production-model runs and
the Zhao runs (pinch ~2x Zhao's 5.1e4 N/m3). Not fixed retroactively; new switch below.
(The old impulse-mode `dropletForce*damper` has the same doubling; production uses the
time-averaged momentum via `phig`, which is an interface term and is right.)

## 3. New switches (caseParameters; all default OFF, so old cases are bit-identical)

| key | effect |
|---|---|
| `arc_current_deposit true` | the current continues down through the deposit: metal above z0 joined to the plate by contiguous metal (alpha >= 0.5 walking up each x-y column) carries the axial Gaussian column at the slab's top-face profile (continuous at z0), self-field from the full enclosed current; the first cell with alpha < 0.5 carries its alpha share and ends the column, so airborne droplets and spatter carry none. Decomposition-independent (one global sum of the alpha slots per step); needs a tensor mesh above z0 (refused otherwise). |
| `arc_joule true` | `|Jarc|^2 / sigma_e(metal)` added to TEqn (`arcJoule`, written) |
| `arc_lorentz_bodyforce true` | `arcLorentz` enters UEqn WITHOUT the damper (the doubling fix) |

## 4. Tests (2026-12-21, 150 steps / 0.0002 s from the open-ceiling 0.896 s state, Zhao mesh)

| test | result |
|---|---|
| switches off, vs `prod4a019a1tw` | T, U, alpha.metal, epsilon1, p_rgh BYTE-IDENTICAL (procs 0, 2, 4) |
| current through the plate top layer | 126.5623 A vs slab profile I(1 - 0.25/4) = 126.5625 A |
| current into the deposit's first layer | 78.1 A of 135 (the rest lands on bare plate, as before) |
| B = 0, body-force fix | max F 1.80e4 N/m3 (self-pinch, deposit) |
| B = (0, 0.05, 0) T | deposit Fx up to 2.65e5 N/m3, sign +x (jz < 0, DCEP downward; z x y = +x); expected 5.25e6 x 0.05 = 2.63e5. Fz = 0 in the deposit (correct for jz x B_theta). |
| B = (0, 0, 0.05) T | max F 6.16e4 (PLATE, from the radial current); deposit 1.80e4 = self-pinch only |
| Joule | 0.551 W total |
| crashes / min T | none |

Toe defect: 27 of 1045 metal cells (alpha > 0.5) above z0 got no current, all at z 0.75 mm over
a z 0.25 cell with alpha 0.32-0.47 (the bead toe, where the interface cuts the bottom cell).

## 5. LIMITATION THAT DECIDES THE AXIAL-FIELD CASE

A prescribed PURELY AXIAL deposit current gives **zero** force with an axial field:
`jz z x Bz z = 0`. In the real bead the current spreads radially from the arc attachment to the
fusion boundary, and that radial component is what an axial field stirs. With this model the
axial-field run would show no stirring in the deposit by construction, not by physics. The
transverse (y) and longitudinal (x) fields are fine (they act on jz).

Remedy (roadmap Route B): solve the current, `div(sigma grad phi) = -S`, sigma alpha-weighted
(metal 3.65e6, gas 3.65 S/m), the arc current entering as a Gaussian surface source on the metal
(the arc-flux projected weight), the plate bottom grounded. J = -sigma grad phi then spreads
radially in the bead and plate, conserves current exactly, carries none in detached droplets,
and needs no column walk. Cost: one Poisson solve per step.

## 6. Potential solve (user 2026-12-21: "yes use the potential solve") -- REPLACES sec. 3's column model

`arc_current_deposit` is withdrawn (the solver refuses it). New switch `arc_current_solve true`:

    div(sigma grad phiE) + S = 0,   J = -sigma grad phiE  (face currents, fvc::reconstruct)

- sigma = sigma_gas + (sigma_metal - sigma_gas) alpha (Elec_conductivity per phase: 3.65e6 /
  3.65 S/m for Al-5Mg/argon), faces HARMONIC so current does not leak into argon.
- S: the arc current, Gaussian exp(-r^2/sj^2) (sj = sigma_j_m = sqrt(2) r_b) over x-y columns,
  each column's share injected into its topmost cell joined to the plate by contiguous metal
  (alpha >= 0.5 walking up from 2 mm below z0); normalised so the total is exactly I.
- Ground: fixedValue 0 on `arc_ground_patch` (default `substrateBottom`, as Zhao's analytic
  current); all other patches zero flux. Built-in GAMG, tolerance 1e-9 (an fvSolution `phiE`
  entry overrides it).
- Self-field: ANALYTIC azimuthal B = -(mu0 I/2 pi r)(1 - E) g(z), g = 1 above z0, 1 - d/L in the
  slab, 0 below (approximate; ~1e4 N/m3). The applied field is exact.
- Joule: |J|^2 / sigma(cell).

### Tests (2026-12-21, Zhao open-ceiling state at 0.896 s, solver working tree = commit below)

| test | result |
|---|---|
| switches off vs `prod4a019a1tw`, 150 steps | T, U, alpha.metal, epsilon1, p_rgh BYTE-IDENTICAL (procs 0, 2, 4) |
| conservation | injected 135 A; out of substrateBottom 135.0000 A; through z = z0 75.187 A = injected above z0 75.190 A |
| phiE solve | 146 GAMG iterations cold, 10-13 per step warm, residual < 1e-9; max phiE 2.57 mV |
| cost | 0.485 s/step vs 0.42 s/step switches off (+15 %; both beside the running Zhao job) |
| B = 0 | max F 1.45e4 N/m3 (self-pinch, in the deposit); Joule 0.209 W |
| B = (0, 0, 0.05) T | max F 1.07e5 N/m3 in the deposit (radial current x axial field: the case the column model could not do) |
| B = (0, 0.05, 0) T | 1.82e5 max, 1.62e5 in the deposit |
| B = (0.05, 0, 0) T | 1.87e5 max, 1.12e5 in the deposit |
| deposit current (By case, 0.8962 s) | 1045 connected deposit cells, max |J| 2.97e6; horizontal max 2.11e6 = vertical max 2.10e6 (the current SPREADS) |
| Joule in gas | max 1.55e3 W/m3 (alpha < 1e-3) vs 3.64e6 in metal |
| airborne droplet (droplet 27, spawned 0.89921, snapshot 0.8993, one VOF cell above the pool, gap alpha 0.22) | max |J| 9.2e4 A/m2 (2.6 % of the pool's 3.5e6), max F 4.4e3 N/m3 (2.7 % of the deposit's): leakage through the smeared gap until contact, a few steps; fully detached metal gets sigma_gas E ~ 0 |
| crashes, min T | none |

The in-log "in airborne metal" figure (1.26e6) is a FALSE POSITIVE of a per-column test: 3-D
face connectivity (alpha >= 0.5) at 0.8962 s finds 0 detached cells; the flagged cells are bead-toe
metal joined sideways, which rightly carries current.

### Use
`make_waam_case.py --zhao --phase3 [--rb M] [--bfield Bx,By,Bz]` -> `cases/zhao-al/zhao-spsl-p3-rb2[-By50mT...]`,
binary `$FOAM_USER_APPBIN/p3<solver commit>`. AMENDMENT 7 (zhao-production-transfer.md): the Zhao
calibration runs on this model so its field-off case IS the Phase 3 baseline; it runs on cloudHPC
(user 2026-12-21), the old-model run 1 (`zhao-spsl-a6-rb2`) keeps running locally.

## 7. Cloud bundle (2026-12-21)

`python3 tools/make_cloud_bundle.py --commit=f2935e2 --out=cases/zhao-al/cloud --nproc=8 --only=zhao-cloud-p3-rb2`
-> `cases/zhao-al/cloud/zhao-cloud-p3-rb2.tar.gz` (3.29 MB): the generated case `zhao-spsl-p3-rb2`
exactly (differs from run 1 `zhao-spsl-a6-rb2` only by the six Phase 3 caseParameters lines), 2.0 s,
writes every 0.016 s, simple (8 1 1). `tools/verify_cloud_bundle.sh` in a clean environment: Allwmake
built from the bundle (0 unresolved libraries), decomposePar, 30 steps on 8 ranks, reconstructPar,
all exit 0; Phase 3 log line at the first step: 135 A injected, 135 A out of substrateBottom.
Estimate: 200,000 steps x ~0.20 s/step at 8 vCPU = ~11.2 h, ~90 vCPU-h.

**SUBMITTED 2026-12-21 (user: "i have 300 vcpu-hr on this token submit the run in cloud"): cloudHPC
simulation id 96220**, folder `zhao-cloud-p3-rb2`, 8 vCPU highcore, regular, openFoam-v2506;
estimate 89.7 vCPU-h (~11.2 h). New account (the old token's account had 34.5 vCPU-h left).
Download: `tools/cloudhpc.py download zhao-cloud-p3-rb2 --into=cases/zhao-al/zhao-cloud-p3-rb2
--bundle=cases/zhao-al/cloud/zhao-cloud-p3-rb2 --job=96220`.
