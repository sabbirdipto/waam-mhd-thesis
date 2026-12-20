# Root cause of the Zhao-run crashes (sigFpe, negative T): central-differenced latent-heat advection

2026-12-20. Both Zhao gas-jet runs crashed with sigFpe in `Foam::pow` (closed ceiling at 1.0435 s,
open ceiling at 0.9104 s). The user asked for the root cause and a fix, because the crash would
recur on HPC runs.

## 1. Symptom (certain, from the stack traces)

`TEqn.H` (4a019a1) evaluates the evaporation flux in EVERY cell, every corrector pass:
`Qv = ... /Foam::pow(2*M_PI*Mm*R*T, 0.5)`. With vaporisation switched off (Tvap 1e6) Qv is ~1e-50
and does nothing physically, but a single cell with T < 0 makes the square root invalid, and
OpenFOAM's FPE trap aborts the run. Qv is the messenger, not the cause.

## 2. Mechanism (measured with a diagnostic build)

Diagnostic build: 4a019a1 + `tools/diag/twatch.H` included after `TEqn.solve()` in TEqn.H (prints
the min-T cell with every term of the energy equation and its face neighbours whenever min T <
290 K; physics untouched). Binary `$FOAM_USER_APPBIN/dbgTwatch/laserbeamFoam`, scratch build.

**Open ceiling** (replay from 0.896 with the original write settings): cell x 7.25, y -0.25,
z 5.75 mm (rank 2, high in the arc plume), alpha1 0.0025 -> 0.0006 (trace metal being stripped,
~16 % per step), eps = eps_old = 0 (solid). T fell ~20 K per step from 297 K to 129.5 K at
t = 0.91042 s (the original run crashed at 0.91043 on rank 2: same cell, same moment; in the replay
it bottomed out above 0). Energy terms at the worst step: TRHS (latent sink) +6.5e9 W/m3 against
rhoCp 1720 J/m3K (gas-dominated cell); arc +1e5, conduction +1.3e9. Neighbours: x 7.75 eps 1.0 (981 K),
z 5.25 eps 0.34 (861 K).

**Closed ceiling** (replay from 1.04: deterministic, crashes at the same step as the original run):
cell x 22.75, y -0.75, z 3.25 mm, alpha1 0.0042, eps 0, neighbour eps 0.86; TRHS +7.2e9 W/m3, rhoCp
6700; T 17.1 -> 12.1 -> -0.70 K at t = 1.0435 -> sigFpe. Same mechanism.

**Why.** The latent term is TRHS = L rho1 [ddt(alpha1, eps) + div(metalPhi, eps)] (TEqn.H,
9d7685f, 2026-12-10). `div(rhoPhi,epsilon1)` is **Gauss linear** in fvSchemes (inherited unchanged
from upstream laserbeamFoam: every upstream tutorial ships it). With central interpolation, metal
LEAVING a cell carries the face value eps_f = (eps_c + eps_nb)/2, not the cell's own eps. A solid
(eps 0) trace-metal cell next to a liquid (eps 1) neighbour therefore pays latent heat
L rho1 F (eps_f - eps_c) > 0 for melting that never happened. Because eps_c is CLAMPED at 0, the
corrector cannot respond (the latent feedback that normally stops T at the solidus is switched off),
so the sink persists every step while the cell's heat capacity is nearly that of argon. T runs
away downward without bound. (The mirror image exists at the eps = 1 clamp: spurious HEATING of a
liquid cell exporting metal toward a solid neighbour.)

**Why the gas jet exposes it.** The jet strips trace metal (alpha 1e-3) off flakes and droplets and
carries it through the hot plume, where solid trace cells sit beside liquid ones. Without gas such
cells are rare: the no-gas runs (M2; Ou steel production, 3.6 s) never crashed. The defect is in
the scheme, not in the gas jet.

## 3. Fix: `div(rhoPhi,epsilon1) Gauss upwind;` (fvSchemes; no recompile)

With upwind, outflow carries the cell's own eps, so the outflow term vanishes against ddt by
continuity, and a cell clamped at eps 0 can only RECEIVE latent heat (inflowing liquid freezing),
never lose it. Inflow of solid into a liquid cell still costs latent heat, correctly, and is
self-limiting (eps_c falls, T stops at the melting range). Consistent with T, which is already
`Gauss upwind` (`div(rhophicp,T)`).

**Test (closed ceiling, deterministic crash):** replay 1.04 -> 1.056 s with upwind: passes 1.0435,
running min T over every corrector pass = **300.0 K** (zero cells below 290 K), vs -0.70 K and
sigFpe with linear.

**Test (open ceiling):** replay 0.896 -> 0.96 s with upwind: running min T over every corrector
pass = **300.0 K** in all four write intervals; the linear twin reached **127.08 K** at 0.91042 s
(same cell as the crash; it survived this time by round-off).

## 4. Effect of the fix on results (open ceiling, 0.896 -> 0.96 s, same start state)

| write | mean abs dT, metal cells | 99th pct | max | metal volume > 815 K, linear / upwind |
|---|---|---|---|---|
| 0.912 | 0.04 K | 0.6 K | 30 K | 34.12 / 34.25 mm3 (+0.4 %) |
| 0.928 | 0.04 K | 0.7 K | 32 K | 32.62 / 32.62 (0.0 %) |
| 0.944 | 0.09 K | 1.3 K | 36 K | 37.25 / 38.25 (+2.7 %) |
| 0.960 | 0.07 K | 1.6 K | 21 K | 36.25 / 36.12 (-0.3 %) |

Metal volume identical (143.50 / 148.98-149.00 mm3); liquid metal volume within 1 %; no cell's
alpha differs by > 0.5 except one. The differences include round-off divergence (no twin-noise
run), do not grow, and change sign: the fix does not move the bulk pool. 64 ms only: a whole-run
effect is not measured. Previous Ou steel results used the linear scheme; they never crashed and
this comparison says the bulk effect is small, but they were not re-run.

## 5. Not the cause (checked)

- Gas convection of T: `div(rhophicp,T)` is already upwind (bounded).
- Vaporisation constants: Al values, switched off (Tvap 1e6); Qv ~1e-47 to 1e-69 W/m3 in the crashing cells.
- Ceiling spatter at the open-ceiling crash: none near; flakes at z 6.25 take 0 W of arc.
- Ou leftovers in the numerics: fvSolution and fvSchemes are identical to Ou steel production
  apart from comments; `div(rhoPhi,epsilon1) Gauss linear` is upstream's, not Ou's.

## 6. Applied (user 2026-12-20, AMENDMENT 5 of the Zhao transfer run)

`tools/make_waam_case.py` rewrites the copied fvSchemes line to `Gauss upwind` for every case it
builds (it refuses if the donor has not exactly one such line). Zhao run 1 restarted from t = 0 as
`cases/zhao-al/zhao-spsl-a5-rb2` with the watchdog binary `prod4a019a1tw`, so the whole run reports
its minimum temperature over every corrector pass. Cases built before this (all Ou steel runs)
keep the linear scheme.
