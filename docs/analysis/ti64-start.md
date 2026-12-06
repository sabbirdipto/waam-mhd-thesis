# Ti-6Al-4V and IN625: state, decisions, blockers (rev 2026-12-06, evening)

Al-5Mg is retired (user, 2026-12-06).
- **Thesis alloys.** Ti-6Al-4V is validated against Ou 2021 Fig. 7 (Ayed
  et al. 2020 experiments). IN625 is the second alloy, for MHD and ExaCA.
- **Plan.** Validate on Ti. Then run MHD on Ti AND IN625 at the same arc, so
  that `r_b` transfers. Run ExaCA on IN625, and on Ti too if a published IRF
  set turns up.
- **Mesh.** The plate-end wall patch goes into a NEW mesh. No aluminium case
  gets patched.
- **References.** Every Ou number is in
  `docs/references/ou-tables-reference.md`; every Ou erratum is in
  `docs/references/ou-errata.md`.

## What exists now

- **`materials/transportProperties.Ti64`**, from Ou 2021 Table 1 with
  two-branch cp (written exactly).
  - β = 2.5e-5 comes from Mukherjee 2018, Ou's ref. [36]. Ou gives none.
  - L stays at Ou's 2.86e5; Mukherjee prints 2.84e5.
  - The liquid cp and k are in neither of Ou's cited sources (Erratum 9).
  - Cross-check: `mukherjee-crosscheck-ti64-in625.md`.
- **`materials/transportProperties.IN625`**, PROVISIONAL.
  - Solid properties come from the Special Metals datasheet.
  - `[BORROWED-IN718]` (Mukherjee): L, μ, dγ/dT, β.
  - `[ASSUMED]`: liquid cp and k, continuous at melting.
  - All of these are to be replaced from Mills in one pass.
- **Two-branch cp in the solver** (`28a5eb3`). This resolves the old
  Blocker 1, Ou's 58% Ti cp step, which no single polynomial could fit.
  - The legacy single-cp path is bit-identical: 25/25 fields.
  - The solver's H_d and droplet enthalpy match the Python integral exactly
    (`handoff-2026-12-06.md`).
- **The η decision** (`eta-haelsig-decision.md`).

## Decisions made (user, 2026-12-06)

| item | decision |
|---|---|
| cp | two-branch in the solver (was option (a)); done |
| second alloy | IN625, not IN718 (ExaCA coefficients exist; Ou modelled no Ni alloy) |
| η | 0.77, sensitivity 0.70 and 0.86 (Häelsig's band) |
| droplets | time-averaged, `droplet_momentum pressure` (Ou Eq. 9 momentum-flux form), both alloys; **see the code gap below** |
| T_d (Ti) | 2876 K: steel's 948 K superheat (2673 − 1725) over Ti's 1928 K liquidus. Lower bound (Ti's resistivity ~2× steel's). Fixed, not fitted |
| plate | all-Ti-6Al-4V, 6 mm, PROVISIONAL pending Ayed |

## Blockers

1. **Ayed et al. 2020** (Springer proceedings, doi
   10.1007/978-3-030-24247-3_4). It is coming from the supervisor.
   - Fig. 7 is the only Ti experiment in Ou 2021, and we know it only
     through Ou's restatement.
   - Ou lists one condition (150 A, 20 V, 13 mm/s, WFS 133) for nine speeds.
     A mass balance suggests WFS 133 throughout (inference).
   - After Ou 2018's Errata 5-6, do not build a validation on Ou's
     restatement alone.
   - Ayed also fixes the plate thickness and material. **No validation case
     until it lands.**
2. **Mills (2002)** is coming from the supervisor. It fills the IN625
   liquid properties and probably settles Erratum 9 (the source of Ou's Ti
   liquid cp and k).
3. **Code gap: droplet mass and enthalpy are not time-averaged.**
   - `droplet_momentum pressure` replaces only the MOMENTUM with Ou's
     time-averaged Eq. 9 pressure. Mass and enthalpy still enter as discrete
     spheres of `droplet_radius_m` (`createFields.H` "Droplet: spheres",
     `updateDropletSource.H`).
   - At Ou's spray radius (0.3 mm, 0.11 mm³) a sphere is smaller than one
     0.5 mm cell (0.125 mm³).
   - At globular R = 0.6-0.9 mm, the spacing is 0.03-0.26 mm (table below).
     So "time-averaged droplets" as decided needs a time-averaged mass and
     enthalpy source, which does not exist.
   - **Decide how before building a Ti case.** The natural form is Ou's
     own: the wire volume rate added continuously on the arc footprint at
     T_d, with H_d still an identity.
4. **The energy residual (−8.35% in case A) is in the same TEqn** that every
   Ti case runs. Instrument it, or fix it, before Ti numbers are
   thesis-bound.

## Energy budget at the Ti Fig. 7 condition

150 A, 20 V, WFS 133 mm/s, 0.6 mm wire radius, so V̇ = 150.4 mm³/s. ρ is
4000. The staged ∫cp from 300 to 2876 K is 1.6325 MJ/kg (two-branch file),
and L is 0.286 MJ/kg. That gives **H_d = 1154 W**.

| η | I·U·η | surface power |
|---|---|---|
| 0.70 | 2100 W | 946 W (45%) |
| 0.77 | 2310 W | 1156 W (50%) |
| 0.86 | 2580 W | 1426 W (55%) |

Since T_d is a lower bound, H_d is a lower bound and the surface power an
upper bound. The power is positive at every η.

## Droplets cannot be resolved at these conditions

V̇ = 150 mm³/s at WFS 133. For globular R = 0.6-0.9 mm that is 49-166 Hz:

| travel speed | droplet spacing |
|---|---|
| 13 mm/s | 0.08-0.26 mm |
| 5 mm/s | 0.03-0.10 mm |

Every case is sub-cell on a 0.5 mm mesh. This is why time-averaging was
decided, and why Blocker 3 matters.

## New mesh: requirements (not built)

- **Headroom: top at +12 mm**, i.e. 24 cells at 0.5 mm.
  - Experimental heights reach 5.2 mm at 5 mm/s.
  - Spawn height is about crown + 0.5 mm + 2R.
  - Case A had spatter freezing to the ceiling at only 5 mm of headroom.
- **Plate ends: the substrate's x-end faces get their own wall patch.**
  `outlet` stays for z > 0 only. This fixes case A's 300 K sink and metal
  leak.
- **Plate: 6 mm, provisional.** Depth below z = 0 goes from 4 to 6 mm, i.e.
  12 cells, until Ayed says otherwise.
- **Width: ±15 mm**, with farField walls at h = 88. Beads are 6-9.5 mm wide.
- **Arc start: ≥ 3·r_b plus the pool length** from any boundary.
- **Cost.** About 1.8-2.1× case A's cells. At 13 mm/s a 30 mm track is
  2.3 s of simulated time: roughly 30-35 h. The 5 mm/s end needs about 2.5×
  longer for the same length.
- **Generator.** It does not reproduce C1's hand-added keys. A Ti case must
  get arc_lorentz, gas_*, h_conv and so on from the generator, not by
  copying an Al case.

## Still open

- `darcy_A` for Ti: 1e6 default, Carman-Kozeny, or Ou's 1.6e11.
- Vaporisation: off. Ti boils at ~3560 K and Ou-scale peaks are ~2950 K, so
  this matters more than it did for Al. Ou has the heat loss but no recoil,
  and this solver ties the two together.
- Ti64 `[CHOSEN]` values are unverified: γ 1.5 N/m, emissivity 0.4/0.3,
  σ_e 5.6e5 S/m. σ_e matters in Phase 3.
- A Ti-6Al-4V IRF for ExaCA: literature search under way. If nothing is
  published, ExaCA runs on IN625 alone.
