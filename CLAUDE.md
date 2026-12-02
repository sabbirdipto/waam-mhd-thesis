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
Everything else now lives in the generator; do not hand-set dictionary values
with `foamDictionary` and expect them to survive.

---

## Status

**The Zhao 2021 replication is CLOSED AS A FINDING, not a success.** Nine
documented errata; the parameters that decide the answer (`darcy_A`, gas-phase
properties, bead width) are never published. Every creep-immune quantity fails:
`w fuse` -38%, `w liq` -97%, creep 7.9x too large. The conclusion, which is a
thesis result in its own right: **a faithful replication of Zhao 2021 is not
specified by Zhao 2021.**

**Current plan**

1. Replace Goldak with Ou's surface-Gaussian heat source (Ou 2021 Eq. 6 —
   one parameter `r_b` instead of four, with droplet enthalpy `H_d` subtracted
   from I*V*eta in the formulation, and no depth distribution)
2. Build H13 and AISI 1040 property files (Ou 2021 Table 1; note Ou 2018
   Table 1 prints liquidus BELOW solidus for all three steels — use 2021)
3. Validate against Ou 2018 Figs. 7-8, which publish fusion-zone macrographs
   across travel speed (5-11.7 mm/s) and current (100-200 A). Calibrate `r_b`
   on one condition, PREDICT the rest.
4. Phase 3 — inject the welding current

**Immediate task:** `tools/droplet_params.py` per §8 of
`docs/analysis/droplet-model-derivation.md`.

---

## Read these before substantive work

In `docs/analysis/`:

| file | what it settles |
|---|---|
| `Status-and-Plan-Rev5.pdf` | current state and next steps |
| `validation-scorecard-G2.md` | where we stand against Zhao, tier by tier |
| `zhao-2021-vs-our-model-differences.md` | the nine errata |
| `droplet-model-derivation.md` | droplet radius/velocity/frequency from first principles |
| `M4-1512W-literal-eta-and-the-calibrated-heat-source.md` | why Goldak c=4mm fails |
| `M3-darcy-sweep-and-the-creep-artifact.md` | why A_Darcy is not the lever |

Papers are in the Claude project, not the repo (copyright): Zhao 2021,
Ou 2018, Ou 2021, Kumar & Bhaduri 1995, Yang & DebRoy 1999.

---

## Facts that stop repeated mistakes

- **`momentumPredictor no`** (`fvSolution` line 128). The `fvc::reconstruct`
  block in `UEqn.H` never executes. **Surface-pressure terms go in `phig` in
  `pEqn.H`; body forces go in the `UEqn` matrix**, which reaches the solution
  through `UEqn.H()` in `pEqn.H`.
- **Zhao's printed Eqs. 22-24 have the radial and axial expressions
  transposed**, plus a factor-2 error in Eq. 23. `updateArcLorentz.H` uses the
  derived form. F_r = 5.10e4 N/m3 (pinch), F_z = 1.48e4.
- **`droplet_v_impact_m_s = 0.9` is Zhao's INTERNAL CIRCULATION velocity**,
  not a translational impact speed, and it is an output of his simulation.
  Derived value is 0.711 m/s. See the derivation doc.
- **A_Darcy = 1e6 is hardcoded** in `createFields.H` as `DarcyConstantlarge`,
  not read from a dictionary. Carman-Kozeny puts the physical value at 1e7-1e8,
  so 1e6 is already 100x softer than reality. M3 showed a 10x change does
  nothing to the pool.
- **The arc has no off-switch.** `x = arc_x0 + V*t` unconditionally, so
  `endTime` DEFINES the bead length. Running longer deposits past the plate edge.
- **`writeControl runTime` counts from `startTime`**, so after a restart the
  write grid is offset. This has corrupted two comparisons — an offset grid put
  a droplet boundary between two "matched" times and produced a 5% mass
  difference that looked like a physical result. Use `adjustableRunTime`.

## Tooling caveats — fix before quoting any number

- **`ripple`** measures bead-scale non-uniformity, NOT droplet periodicity.
  Detrending does not help; A(x) is a ~30 mm hump. Adjacent-station variation
  is ~4%, not the reported 50%.
- **`E kept`** changed definition at rev 5 (alpha-weighted, latent included).
  `results/*.txt` without a `.rev5` suffix are NOT comparable to those with it.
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

Every case carries `SOLVER_COMMIT`. Keep doing that.

---

## Working habits that have caught real errors

**Verify before concluding.** Read the actual file, run the arithmetic. Claims
that did not survive checking in this project include the Lorentz force
magnitude (wrong by 6x and the wrong component), the A_Darcy direction (wrong
sign), and "Zhao's 8.2 mm width" (not in the paper — it is a parabolic
inversion of Table 5, errata 1).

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
