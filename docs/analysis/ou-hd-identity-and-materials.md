# H_d as an accounting identity; H13 and AISI 1040 property files; Ou conditions in the generator

**Date:** 2026-12-06. **Commits:** `fad9b1b` (sources, built), plus the
follow-up listed at the end. **Files:**
- `materials/make_transport_ou.py` writes `materials/transportProperties.H13` and `.AISI1040`
- `tools/make_waam_case.py` (Ou mode)
- solver `createFields.H` (Ou branch) and `updateDropletSource.H`

## 1. What changed, and why

Before this change, the Ou surface flux was `I·V·η − arc_Hd_W`, where
`arc_Hd_W` was a number the generator computed (Zhu Eq. 9, aluminium
constants) and the solver imported. Nothing tied it to the metal the
droplet block actually puts into the domain. If the droplet temperature,
wire rate, density or cp in the case changed, the subtracted H_d did not
follow. I·V·η was then conserved only if two separate pieces of code
happened to agree.

Now the solver computes H_d itself, from the same entries that drive the
injection:

    H_d = rho1 · Vdot · [ ∫_TRef^Td poly_cp(T) dT + LatentHeat ]

| factor | entry | also used by |
|---|---|---|
| rho1 | metal `rho` | droplet mass, TEqn |
| Vdot | `wire_volume_rate_m3_s` (FULL domain) | droplet owed-volume accumulator |
| Td | `droplet_T_K` | temperature the droplet cells are set to |
| poly_cp | metal `poly_cp` (`Polynomial<8>::integral`) | `cp` field, so TEqn's `rhoCp dT/dt` |
| LatentHeat | metal `LatentHeat` | released through epsilon1 in TEqn |
| TRef | `TRef` | ambient in the radiation and convection terms |

Relative to TRef, this is exactly the energy the injected metal carries in
the solver's own energy equation. What the droplets bring in is what the
surface flux gives up, so I·V·η is conserved by construction. It is the
staged integral (the decision in CLAUDE.md), evaluated on the solver's own
cp rather than on a separate hand calculation.

- **Mass rate.** In Ou mode the generator writes `Vdot = A_d · U_S`, with
  A_d the measured deposit area (`ou-fig8-deposit-areas.md`). This is
  identical to `π r_w² w_f` at the implied feed, by construction.
- **`arc_Hd_W` is now a check value.** The solver refuses it if it differs
  from its own H_d by more than 0.1%.
- **Droplets off.** H_d = 0, the log says so, and a nonzero `arc_Hd_W` is
  refused. The old code warned instead, and the energy was lost.
- **`arc_eta` is now required.** It used to default to 0.77; the decided
  value is 0.67, so a silent default would now be the wrong one.
- **Runtime tally.** `updateDropletSource.H` adds up the enthalpy of the
  metal actually placed: the argon fraction of each sphere's cells, at Td.
  It logs the run mean scaled to the full arc, next to the subtracted H_d.
  It also tallies, separately, metal ALREADY present that a sphere
  overlapped and reset to Td. That energy H_d does not account for; the
  standoff should keep it near zero.

The Goldak/Zhao path is unchanged. Its generator output is byte-identical
(CASE_PARAMS, fields, setFields, blockMesh compared against a dump taken
before the edit), and its solver numerics are untouched. The tally only
adds log lines.

## 2. Property files

Every value carries a tag in the file: [OU21], [OU18], [CHOSEN], [SWITCH]
or [FIT].

| | H13 | AISI 1040 |
|---|---|---|
| source | Ou 2021 Table 1 | Ou 2018 Table 1, Erratum 1 applied |
| ρ | 7800 | 7290 |
| T_s / T_l | 1585 / 1725 | 1745 / 1800 (printed transposed) |
| L | 2.74e5 | **2.7e5 [CHOSEN]**, not published |
| k solid / liquid | 18.39 + 7.52e-3 T / 30.96 (exact) | 25.3 / 34.0 (exact) |
| Cp | piecewise, **fitted** | piecewise, **fitted** |
| μ | 5.7e-3 (molecular) | 6.4e-3 (molecular) |
| dγ/dT | −0.43e-3 | −0.40e-3 |

Ou's enhancement factors (k ×8, μ ×10) are NOT applied, because we resolve
the flow.

**poly_cp fit.** The solver takes one `Polynomial<8>`, but Ou's Cp has a
kink at the liquidus. The fit runs over 300–3000 K, through a linear ramp
across the mushy range; the ramp is the same mushy-range sensible heat as
`hd_budget.py`.

| | degree | worst local error | ∫cp dT, 300→2673 K: poly vs exact | cp range, 250–3500 K |
|---|---|---|---|---|
| H13 | 6 | 4.40% at 1725 K | 1.65730 vs 1.65693 MJ/kg (+0.022%) | 414–849 |
| 1040 | 3 | 0.29% at 1745 K | 1.65600 vs 1.65601 (−0.001%) | 696–701 |

The local error sits at the kink. The integral, which is what the energy
balance uses, is good to 0.02%. Because the solver computes H_d from this
same polynomial, energy is conserved exactly against what the solver
integrates, whatever the fit error.

**Not published by Ou, chosen once, common to both steels.** None of these
is a fitting knob; r_b remains the only fitted parameter.

| quantity | value | basis |
|---|---|---|
| γ | 1.2 N/m | typical liquid steel |
| β | 1e-4 1/K | typical liquid steel; buoyancy is minor here |
| ε solid / liquid | 0.4 / 0.1 | upstream laserbeamFoam steel tutorial |
| σ_e | 7.7e5 S/m | liquid steel; unused while electromagnetics is off |
| h_conv | 8 W/m²K | **Ou 2021**; their 80 inside the arc radius cannot be represented |
| TRef | 300 K | Ou's gas boundary is 298 K; the difference is ~1 kJ/kg of ~1.93 MJ/kg |

## 3. Limitations recorded in the file headers (not decided here)

1. **One metal phase.** Ou deposits H13 wire on an AISI 1040 plate. A case
   is all-H13 or all-1040. The liquidus differs by 75 K, and H_d at 8c
   differs by 7% (below).
2. **Ferromagnetism.** Both steels are ferromagnetic below the Curie point
   (~1040 K), so μ0 is wrong for the cold solid. This is irrelevant until
   Phase 3, and Phase 3 must deal with it.
3. **Vaporisation off.** Ou 2021 includes vaporisation heat loss but
   ignores recoil. The solver ties both to one Tvap factor, so Ou's
   combination cannot be set from the dictionary.
4. **`darcy_A` not set**, so the solver default 1e6 applies. Ou publishes
   1.6e11; this is an open decision.

## 4. Generator, Ou mode

- `OU_CONDITIONS` holds 8a/8b/8c: I, V, 5 mm/s and the measured A_d range.
  8c uses the experimental 21.2–22.7 mm² (94–100 mm/s), not Ou's computed
  section (~123 mm/s, Erratum 7).
- These are REQUIRED, with no default, and the generator refuses an Ou case
  until each is set:
  - `OU_CONDITION`;
  - `OU_MATERIAL` (one-phase limitation);
  - `OU_DROP_R` and `OU_DROP_V` (the resolve-vs-time-average decision).
- `OU_AD_PICK` (lo/mid/hi in the measured range) defaults to **mid, a
  chosen point**.
- `ARC_ETA_OU` is 0.67. Droplet T is fixed at 2673 K. The 30 Hz Zhao guard
  is skipped. `sigma_e_gas` = 1e-6 × the material's own σ_e.

**H_d and surface power at η = 0.67** (generator output; TRef 300 K,
Td 2673 K; H13 h = 1.9313 MJ/kg, 1040 h = 1.9260 MJ/kg):

| | net I·V·η | A_d (mm²) lo/mid/hi | wf (mm/s) | H13: H_d → J_h (% net) | 1040: H_d → J_h (% net) |
|---|---|---|---|---|---|
| 8a | 1206 W | 13.50 / 13.75 / 14.00 | 59.7 / 60.8 / 61.9 | 1017–1055 → 189–152 W (15.7–12.6%) | 948–983 → 258–223 W (21.4–18.5%) |
| 8b | 2010 W | 20.20 / 22.30 / 24.40 | 89.3 / 98.6 / 107.9 | 1522–1838 → 489–172 W (24.3–8.6%) | 1418–1713 → 592–297 W (29.4–14.8%) |
| 8c | 2948 W | 21.20 / 21.95 / 22.70 | 93.7 / 97.0 / 100.4 | 1597–1710 → 1351–1238 W (45.8–42.0%) | 1488–1594 → 1460–1354 W (49.5–45.9%) |

The H13 column reproduces `hd_budget.py`'s staged result (8a 12–15%,
8b 8–25%, 8c 42–46%). The small offset comes from TRef 300 K vs T_a 298 K
and the polynomial cp. Nothing goes negative.

## 5. Blind check

An agent got only the inputs (Ou's property values, A_d ranges, Td, TRef,
η, the definitions) and the two dictionary files. It did not see this
document, the generator, `hd_budget.py` or `make_transport_ou.py`.
- **Staged h:** H13 1,930,931 J/kg, 1040 1,926,012 J/kg.
  - H13 breakdown: solid 766,738 + mushy 109,079 + liquid 781,114 +
    L 274,000.
- **H_d and J_h:** reproduces the table above at every A_d point, both
  alloys, to within 0.4 W. At η 0.77 (H13): 8a 23.9–26.6%,
  8b 20.5–34.1%, 8c 49.5–52.9%.
- **poly_cp:** the polynomial integral is +0.0225% (H13) and −0.0010% (1040)
  off the exact value. Worst local error −4.40% at 1725 K (H13). Positive
  over 250–3500 K.
- **Metal-block values:** all match their sources.
- **Caveat it disclosed:** it saw the fit-error lines in the file headers
  before recomputing them, so its Task B confirmation is not fully blind.
  Tasks A and C are.

It raised three points:
1. **The CLAUDE.md Facts entry on H_d was stale.** Its ranges mixed η values
   and C_p readings. It has been restated with the staged, η-separated
   numbers.
2. **The H13 poly_cp has a real root at 4009 K**, so cp goes negative above
   it. This is now printed by the generator script and recorded in the file
   header. Nothing caps T with vaporisation off, so max(T) must be watched.
   The 1040 fit's first zero is at 9220 K.
3. **H13 vs 1040 H_d differ by ~7%**, almost entirely through ρ (7800 vs
   7290). h differs by only 0.25%. That gap is the cost of the one-phase
   limitation in the energy budget.

## 6. Solver verification — exercising the path it claims to verify

**Test case.** A throwaway case built in the session scratchpad, not under
`cases/`, by the generator in Ou mode: 8c, H13, A_d mid 21.95 mm²,
η 0.67. Placeholders, TEST ONLY and not decisions: r_b 2 mm, droplet
r 0.6 mm, v 0.7 m/s. Run 30 ms, 6 ranks, three droplets injected.

**Startup.** The solver computed H_d = 7800 × 1.0975e-7 × 1,931,303.39 J/kg
= **1653.292267 W**. The generator wrote 1653.292 W and the 0.1% check
passed. Surface target 1294.708 W.

**Per droplet.** Energy per placed volume, 15.064 J / 1.000 mm³ =
1.5064e10 J/m³, equals ρ·h = 7800 × 1,931,303 exactly. The injected metal
carries exactly the specific enthalpy that H_d subtracts.

| droplet | t (s) | cells | placed (mm³) | new-metal energy (J) | overlapped-metal energy (J) | run mean (W) |
|---|---|---|---|---|---|---|
| 1 | 0.00825 | 8 | 1.00 | 15.064 | 3e-12 | 1826 |
| 2 | 0.01736 | 8 | 1.00 | 15.064 | 7e-10 | 1736 |
| 3 | 0.02647 | 6 | 0.75 | 11.298 | 1e-10 | 1565 |

**The run mean scatters around H_d (1653 W) because of mesh quantisation.**
Each sphere places a whole number of 0.125 mm³ cells against 0.905 mm³
nominal, and the owed-volume carry absorbs the difference. Check at
droplet 3: placed 2.75 mm³ plus carry 0.155 mm³ = 2.905 mm³ =
Vdot × t (1.0975e-7 × 0.02647). Mass, and therefore energy, is conserved
over time; the mean converges as the carry becomes small against the
total. Overlapped-metal energy is effectively zero: the standoff works.
Peak T at 30 ms is 2594 K, below the H13 cp root at 4009 K.

**Refusals**, each run as a startup-only test on a copy of the case:

| change to caseParameters | result |
|---|---|
| `arc_Hd_W 1661` (+0.47%) | FATAL: disagrees with the injected droplet enthalpy, 1653.29 W, with the breakdown printed |
| `arc_eta` removed | FATAL IO: entry 'arc_eta' not found |
| droplets removed, `arc_Hd_W` kept | FATAL: disagrees with 0 W (droplets are OFF) |
| droplets and `arc_Hd_W` removed | runs: "Hd = 0: DROPLETS OFF, the whole I*U*eta is surface flux", target 2948 W |
