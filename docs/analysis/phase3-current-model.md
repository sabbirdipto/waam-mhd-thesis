# Phase 3 welding-current model: deposit current, Joule heating, body-force fix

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
