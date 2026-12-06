# Ti-6Al-4V: starting state, blockers, decisions (2026-12-06)

Al-5Mg is retired (user, 2026-12-06). The thesis alloy is now Ti-6Al-4V,
validated against Ou 2021. The plate-end wall patch goes into a NEW mesh,
which Ti needs anyway for headroom; no aluminium case gets patched. Every
Ou number is in `docs/references/ou-tables-reference.md` (Ti section).

## What exists now

- **Ou 2021 Ti data transcribed:** Table 1, the Table 3 Ti rows, and a
  plan-grade reading of Fig. 7.
- **`materials/make_transport_ou.py` knows Ti64:** Ou's values, Ti
  vaporisation constants, a paramagnetic note, and per-alloy [CHOSEN]
  overrides. The overrides cover surface tension 1.5 N/m, beta 5e-5,
  emissivity 0.4/0.3 and sigma_e 5.6e5, and all of them are flagged for
  review. The H13 and AISI 1040 files regenerate byte-identical.
- **It REFUSES to write `transportProperties.Ti64`.** That is the first
  blocker, below.

## Blocker 1: Ou's Ti cp cannot be one polynomial

Ou's solid cp is 524.6 J/kg.K at the 1878 K solidus. The liquid is 831.08,
a 58% step across the 50 K mushy range. The solver takes cp as ONE
Polynomial<8>. The materials/cp_fit.py sweep (fit 300-3500 K, integral to
3000 K) gives:

| deg | worst local error | int err 300→3000 K | real root < 5000 K |
|---|---|---|---|
| 1 | 27.5% at 1878 K | −1.28% | none |
| 2 | 28.2% | −1.16% | none |
| 3 | 27.7% | −0.06% | 4457 K |
| 4 | 27.7% | −0.06% | 4462 K |
| 5 | 27.2% | +0.23% | none |
| 6 | 27.2% | +0.24% | none |
| 7 | 26.7% | +0.015% | 3761 K |

**Nothing passes.** Three more points:
- A fit stopped at 3000 K can "pass" (degree 2, 24.6% local error). It does
  so only because a least-squares fit integrates exactly to its own end
  point; at any other T_d the integral error is ~1%.
- **The rule has a gap.** It has no ceiling on local error, so a 25% cp
  error at the solidus would be accepted whenever the integral happens to
  line up. That error sits exactly where melting happens. The rule should
  reject it explicitly.
- The aluminium kink was small enough for one polynomial; Ti's is not.

Options, for decision:
- **(a) Piecewise cp in the solver:** `poly_cp_solid` / `poly_cp_liquid`
  blended by liquid fraction, the pattern `patch_kappa.py` already uses for
  kappa. H_d (`createFields.H`, `updateDropletSource.H`) must then use the
  piecewise integral, so the identity stays exact. This is faithful to Ou
  and is a code change. **Recommended.**
- **(b) Replace Ou's solid cp with a literature Ti-6Al-4V curve** whose
  step is small enough to fit. This departs from Ou's property set; Ou is
  the model being followed, though not the experiment.
- **(c) Accept a degree-2 fit.** It is 25% wrong at the solidus. Not
  recommended.

## Blocker 2: the experiment is only known through Ou

Fig. 7, deposit width and height against travel speed at 5-13 mm/s, is the
only Ti EXPERIMENT in Ou 2021. Its data are Ayed et al. 2020 (Springer
proceedings, doi 10.1007/978-3-030-24247-3_4), which we do not have.
- Ou lists one condition (150 A, 20 V, 13 mm/s, WFS 133) for nine speeds.
  The mass balance suggests WFS 133 throughout (inference;
  ou-tables-reference.md).
- Ayed's own current, voltage, wire, plate and shielding are unverified.
- After Ou 2018's Erratum 5, I would not build a validation on Ou's
  restatement alone. **Get the Ayed paper.**
- Fig. 7 also gives no fusion-zone depth and no macrographs: width and
  height only.

## Energy budget at the Ti conditions (η = 0.77, Ou's)

H_d = ρ·V̇·[∫cp + L]. These are the staged integrals of Ou's Table 1, so
they depend on the cp decision above.

| condition | I·U·η | V̇ (mm³/s) | surface power at T_d 2300 / 2673 / 3000 K |
|---|---|---|---|
| Fig. 7, 150 A 20 V, WFS 133 | 2310 W | 150.4 | 1444 / 1257 / 1094 W (62 / 54 / 47%) |
| Fig. 8 Ti, WFS 87.3 | 2310 W | 98.7 | 1741 / 1619 / 1512 W |
| Fig. 16a Ti, 200 A, WFS 86.7 | 3080 W | 98.1 | 2515 / 2394 / 2287 W |

Positive at any plausible T_d, unlike Ou 2018's 8a/8b. **T_d for Ti is not
published anywhere in Ou 2021.** The 2673 K steel value came from a steel
measurement and does not transfer.

## Droplets cannot be resolved at these conditions

V̇ = 150 mm³/s at WFS 133. For a globular droplet of R = 0.6-0.9 mm that
is 49-166 Hz:

| travel speed | droplet spacing |
|---|---|
| 13 mm/s | 0.08-0.26 mm |
| 5 mm/s | 0.03-0.10 mm |

Every case is sub-cell on a 0.5 mm mesh, and Ou's own spray estimate
(R = 0.3 mm) is worse. **The open "resolve droplets or time-average"
question is effectively forced for Ti:** discrete droplets would be a
continuous stream on this mesh.

## New mesh: requirements (not built)

**Headroom.** Experimental heights reach 5.2 mm at 5 mm/s.
- Spawn height is about crown + 0.5 mm + 2R.
- Case A also showed spatter freezing to the ceiling at only 5 mm of
  headroom.
- Proposal: top at **+12 mm**, i.e. 24 cells at 0.5 mm.

**Plate ends.** The substrate's x-end faces get their own wall patch (h like
farField, or adiabatic). `outlet` stays for z > 0 only. This fixes the 300 K
sink and the metal leak found in case A.

**Width.** Beads are 6-9.5 mm wide. ±15 mm is enough, and the farField walls
stay h = 88.

**Arc start.** Case A's arc started 5 mm from the x-min end. Start at
≥ 3·r_b plus the pool length from any boundary.

**Plate.** Thickness and material are unknown until Ayed is read. Ou's 2018
steel plate was 4 mm.

**Cost.** Going from 18 to 32 z-layers is about 1.8x the cells, about
157k. At 13 mm/s a 30 mm track is 2.3 s of simulated time. Expect roughly
C1's 15 h × 1.8 × (2.3/2) ≈ 30 h. The 5 mm/s end of Fig. 7 needs about
2.5x longer for the same length.

**Generator.** It does not reproduce C1's hand-added keys (CLAUDE.md). A Ti
case built from it must bring arc_lorentz, the gas_* keys, h_conv and so on
into the generator first, instead of copying an Al case.

## Carried over, still true for Ti

- **The energy residual (−8.35% in case A) is in the same TEqn.** Instrument
  it, or fix it, before Ti numbers are thesis-bound.
- darcy_A: 1e6 default, Carman-Kozeny, or Ou's 1.6e11. Not decided for Ti.
- Vaporisation: off. Ti boils at ~3560 K and Ou-scale peaks are ~2950 K, so
  this matters more than for Al.

## Decisions needed

1. cp: (a) piecewise in the solver, (b) a literature curve, or (c) accept the
   fit.
2. Obtain Ayed et al. 2020 before fixing the validation condition.
3. Droplets: time-averaged mass and enthalpy source (Ou's approach), or
   discrete?
4. T_d for Ti.
5. Plate material and thickness. All-Ti-6Al-4V is assumed until Ayed says
   otherwise.
