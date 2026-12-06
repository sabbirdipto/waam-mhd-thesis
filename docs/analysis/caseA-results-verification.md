# Case A results: Ou surface Gaussian on Al-5Mg (verification run)

**Date:** 2026-12-06. **Case:** `cases/00-tutorials/waam-arc-01-A-ou-rb1p633`
(SOLVER_COMMIT `fad9b1b`, built as `fd24f28`). Ou source, r_b = 1.633 mm,
surface power 1073.849 W (I·U·η − H_d at η = 0.85), darcy_A 1e6, full domain,
endTime 1.2. Copied from C1-c1p6's inputs; changes listed in its PROVENANCE.txt.
This is **verification**, not comparison. C1 columns below are context only.

## 0. Addendum (later on 2026-12-06): the plate-end defect is ruled out as the cause

Question: does the plate-end defect (heat through ends acting as a 300 K
wall, plus enthalpy leaving with the 16.7 mm³ of eroded metal) account for
the residual?

- **The 300 K-wall conduction was already in the audit.** It is the
  inlet/outlet conduction term, 125-150 W late in the run. The blind check
  got 125 J from it, and its end-column control volume closes to 0.3 J, so
  the sampling is adequate. The −188 J residual was AFTER this term.
- **Metal enthalpy advected out was missing.** Only argon outflow was
  counted. It is now added to `tools/energy_audit.py` (`2c95d7a`).
  - Sampled at writes, upwind α/T/ε1 on outflow faces, it adds 4.3 J by
    1.2 s. **Residual −188.0 → −183.8 J (−8.35%).**
  - Hard upper bound, independent of flux sampling: metal cannot flow back
    in (inletOutlet brings α = 0), so at most the 16.7 mm³ deficit left.
    The hottest metal ever seen in an outlet cell was 837 K, at t = 0.04,
    α 0.45, with h ≤ 637 kJ/kg including latent heat. So at most **28 J**
    left with the metal. Outlet-cell metal averages ≤ 40 kJ/kg (about
    340 K), which makes the realistic figure **1-2 J**.
  - The 22-60 J estimate assumed the eroded metal left near melting
    temperature. It left cold: the x = +35 end never warms, and the x = −15
    end sits at 340-480 K.
- Even at the bound the residual stays ≥ 156 J (7.1%). **The plate-end
  defect does not explain it.** The loss is in the near-surface interior
  (sec. 6), and the same TEqn will run every Ti case.

**Second finding: spatter frozen to the domain ceiling.** Metal reaches the
top cell layer (z = 4.25-4.75 mm), separated from the bead by a 1.5-2 mm gas
gap.
- At t = 0.18 it was a 1,452 K blob.
- By t = 0.74-1.20 it is cold (340 K), stationary metal at α 0.8-0.9 around
  x ≈ −7 mm. That is 1.05 mm³ above z = 3 mm at t = 1.0, plus a patch at the
  y = −15 edge.
- **This is what blocked the droplet spawns.** zTop is the highest metal
  within dropR_ of the torch axis. Whenever ceiling metal sat under the torch
  (writes 0.18, 0.24, 0.26, 0.38, 0.40, 0.44, 0.78, 0.80, 0.98), zTop was
  4.75 mm and the centre went to 6.355 mm, outside the domain.
- The log message now says so (sec. 7). The Ti mesh's extra headroom will
  reduce this, but metal reaching the ceiling at all is unexplained (upward
  gas velocities reach 3.5 m/s at 0.18 s).

## Run status

- Launched 05:44. The solver printed `End` and `Finalising parallel run` at
  13:13 after 27,225 s (7.56 h). Allrun then ran reconstructPar and the
  cell-centre/volume postProcess, so all 60 writes (0.02-1.20 s) are
  reconstructed.
- No FOAM FATAL, no floating-point trap, no NaN. The only warning is the
  harmless `reconstructionScheme` missing from fvSolution, inherited from C1.
- 36 droplets placed by t = 1.2 s, exactly 30.0 Hz × 1.2 s.

## Flags: read these before the numbers

1. **The energy budget does NOT close: −8.5% at t = 1.2 s.** The budget is
   stored enthalpy against input minus every loss channel I could identify:
   −188 J of 2,202 J input. Over 0.60-1.20 s it accrues at a steady −167 W
   (−9.1% of the 1,836 W input). The **input side is correct**:
   - the arc delivers 1073.849 W at every write;
   - the droplets deliver 761.58 W against H_d 762.15 W (−0.07%).

   The gap is on the storage/loss side. **It is not new.**
   - **C1 fails the same audit by the same amount:** −7.9% at 1.2 s, −146 W
     over 0.60-1.20 s.
   - So neither the Ou source nor the H_d fix caused it. It predates both,
     and every earlier run very probably carries it.
   - The first 0.02 s (arc only, no droplet, no flow, heat not yet at a
     boundary) closes to 0.03% in both cases, so the accounting method itself
     is sound.

   Cause **not identified**. Candidates are in sec. 3. A blind
   re-audit (sec. 6) gets −8.2% and localises the loss to the top 0.5 mm and
   the deposit.
2. **The substrate's x-end faces leak heat and metal (boundary artefact,
   pre-existing).** The `outlet` patch (x = −15 and +35 mm) spans the
   substrate as well as the gas. Both T and alpha are `inletOutlet` there.
   - On the metal faces phi is round-off (±1e-10 m³/s), so its sign flips
     from step to step.
   - **Heat.** Where phi < 0, T is fixed at 300 K. The x-min plate end, 5 mm
     behind the arc start, conducts into that sink: 74 W from the metal faces
     at t = 1.16 s, 52 W from the gas. Inlet/outlet loss averages 135 W over
     0.60-1.20 s. It is the largest loss channel in the run, larger than
     walls + radiation + convection together (24 W).
   - **Metal.** Inflow brings alpha = 0, outflow removes alpha ≈ 1. The case
     ends with **16.4 mm³ less metal than initial + placed** at 1.16 s, about
     8% of the deposited volume. 10.6 of the 13.9 mm³ of gas now inside the
     substrate sits in the two end cell-planes at each x-end, all in the top
     layer (z = −0.25 mm). That includes the cold x-max end, so it is
     mechanical, not thermal.
   - **C1 has the same leak: −18.4 mm³ at 1.2 s**, 10.8 mm³ of it at the
     ends.
   - Neither effect is large at the bead. But it is a free 300 K wall that
     nothing in the model intends, and a metal-volume error of the same order
     as two or three droplets.
3. **`pool_stats_waam.py`'s E kept is not a budget. Do not quote it.**
   - It uses constant cp = 940 and the old Zhu Eq. 9 droplet enthalpy
     (722 W).
   - Its denominator is therefore 1,796 W, not 1,836 W.
   - It has no loss terms.
   - It reads 85% for case A.

   The audit below replaces it. The script is unchanged so that its history
   stays comparable.
4. **The pool is one cell shallower than C1's.** `d liq` is 0.25 mm (top
   substrate layer only) in 29 of 31 writes over 0.60-1.20 s; C1 had 0.75 mm
   in 22 of 31. `d fuse` is 0.75 mm in 30 of 31; C1 had 1.25 mm in 26 of 31.
   - This is the under-penetration risk C1's write-up predicted for a pure
     surface source.
   - It is not a fault, but it is the headline geometric fact about the Phase
     3 baseline.
   - At 0.5 mm cells the pool's liquid core is one cell deep, so depth is
     mesh-limited.
5. **The arc heats droplets in flight.** At the 10 writes falling 0.4-4.8 ms
   after an injection:
   - intercepted power rises to 101-110% of target and the metal side to
     51-57%;
   - the renormalisation factor dips to 1.76-1.99;
   - T metal at those writes reaches 1,500-1,589 K, above the 1,506 K
     injection temperature.

   This is the projected-area weight working as designed: the droplet's upper
   hemisphere casts a shadow. But for a few ms of each 33 ms cycle, up to ~10%
   of the arc lands on the droplet instead of the pool. Ou's model has no
   resolved droplets, so this has no counterpart there.
6. **Misleading log warning, harmless.** 7,158 lines read `Droplet: WARNING
   only 0 cells in the sphere -- the mesh cannot resolve a 2.21 mm droplet`.
   - These are spawn retries: the centre sits at z = 6.355 mm, above the
     5 mm domain top, while the column under the torch is blocked.
   - They are not under-resolution, and all droplets are placed.
   - C1 printed 20,497 by 0.84 s. The warning text is wrong for this case and
     should be reworded.

## 1. Pool establishment

`d liq` > 0 (liquid in the substrate, the C1 criterion):

| | case A | C1 (c = 1.6) |
|---|---|---|
| first liquid in substrate | t = 0.14 s | t = 0.14 s |
| last write WITHOUT it | 0.56 s | 0.16 s |
| writes with it, 0.02-1.20 s | 50 / 58 (86%) | 53 / 57 (93%) |
| writes with it, 0.60-1.20 s | **31 / 31 (100%)** | 31 / 31 (100%) |

(Two early writes with no fused cell at all, 0.02 and 0.06, are absent from
pool_width's table, which is why the counts are 58 and 57, not 60.)

The pool establishes. It flickers more than C1's up to 0.56 s, then holds
continuously. In the gaps, at 0.16, 0.26, 0.32 and 0.56 s, the only liquid is
in the deposit.

## 2. Geometry over 0.60-1.20 s (31 writes)

| | **case A** | C1 (c = 1.6) |
|---|---|---|
| `w fuse` max over x (mm) | **4.59 ± 0.18** (4.16-4.87) | 3.96 ± 0.14 |
| `w liq max`, the fixed column (mm) | **2.19 ± 0.63** (0.39-3.18) | 2.10 ± 0.30 |
| `w liq @fuse` (mm) | 1.26 ± 1.07 | 1.52 ± 0.74 |
| x of `w liq max` behind the arc (mm) | 0.31 | 1.06 |
| x of `w fuse` behind the arc (mm) | 1.15 | 1.90 |
| `d fuse` = `d sol`, writes at 0.75 / 1.25 mm | **30 / 1** | 5 / 26 |
| `d liq`, writes at 0.25 / 0.75 mm | **29 / 2** | 9 / 22 |
| pool cells above solidus, mean | 292 | 345 |
| bottom T at end of run (K) | 686.1 (1.20 s) | 704.7 (1.20 s) |

Wider at the surface, about as wide in liquid but noisier, one cell
shallower, and centred closer under the arc. The cooler underside follows
from no energy being placed below the surface. Depths are cell-centre
quantised (centres at −0.25, −0.75, −1.25 mm).

## 3. Energy budget

`tools/energy_audit.py` (new; `results/A-ou-rb1p633.energy_audit.txt`)
works in the solver's own terms:
- stored metal enthalpy from the poly_cp integral, latent heat from
  epsilon1, and argon sensible heat;
- arc power integrated from the written `arcSource` field;
- droplet energy from the solver's `Droplet energy` log lines;
- losses from walls (h = 88 on substrateBottom and farField), the exact TEqn
  interface radiation, convection and Qv terms (with gradAlpha and
  thermalDamper), argon enthalpy outflow, and conduction through inlet/outlet
  faces.

| t (s) | stored ΔE (J) | cumulative in (J) | cumulative losses (J) | residual (J) | % of input |
|---|---|---|---|---|---|
| 0.02 | 21.46 | 21.48 | 0.01 | −0.01 | −0.03 |
| 0.20 | 325.6 | 365.3 | 14.0 | −25.7 | −7.0 |
| 0.60 | 951.5 | 1100.2 | 60.9 | −87.9 | −8.0 |
| 1.00 | 1560.1 | 1834.1 | 122.1 | −151.9 | −8.3 |
| 1.20 | 1857.6 | 2201.6 | 156.0 | −188.0 | −8.5 |

Rates over 0.60-1.20 s:
- input 1,835.7 W (arc 1,073.85 + droplets 761.8);
- storage 1,510.2 W;
- losses 158.6 W (in/out 134.8, walls 11.8, interface 11.9);
- **residual −166.9 W, −9.1%**. C1 over the same window: −145.6 W, −7.7%.

**Answer: no, it does not reconcile against 1,836 W.** About 9% of the input
is unaccounted for, in this case and in C1 alike. The residual grows in
every 20 ms interval:
- with a droplet: mean −3.7 J;
- without: mean −2.4 J.

So most of it is continuous, and each droplet adds roughly another 1.3 J,
about 5% of its 24.7 J.

**Candidates, none tested.**
- (a) The temperature-form TEqn uses ρ_mix·cp_mix with **volume-weighted**
  cp. In an α = 0.5 cell its heat capacity is ~24% below the
  α·ρ1·cp1 + (1−α)·ρ2·cp2 this audit counts, and the convective flux uses
  interpolated mixture cp times rhoPhi. So the form is not
  enthalpy-conservative where metal moves through interface cells, and the
  surface source puts all of its power in exactly those cells.
- (b) The inlet/outlet conduction flickers step to step. Write-time samples
  could misestimate it, though 31 samples should average out a random flicker.
- (c) The epsilon1 loop's last update is not fed back into T. The blind
  check bounds this at ≤ 4.7 J, so it is ruled out.

A discriminating test would be a solver-side per-step integral of ρ·h and of
each source, logged every step, rather than this write-time audit.

## 4. Maximum temperature and the cp polynomial

- Max T metal over all 60 writes is **1588.8 K at t = 0.30 s**, 3 ms after
  droplet 10.
- Of the 14 writes above 1,500 K, 12 fall within 5 ms of an injection: arc
  heating of a fresh 1,506 K droplet.
- The other two, 0.14 s and 0.68 s (8 and 16 ms after), reach 1,548 and
  1,525 K, so metal resting under the torch also passes the injection
  temperature.
- At most other writes the hottest metal is 1,050-1,150 K.
- C1's maximum at any write was 1,505.8 K.

**The degree-7 polynomial has no positive real root.** Its only real root is
at −40.7 K; the other six are complex. So there is no first root to approach.

Its real hazard is different: above ~2,000 K it diverges upward, against the
real liquid cp of ~1,180 J/kg·K:

| T (K) | 2000 | 2100 | 2200 | 2300 | 2500 |
|---|---|---|---|---|---|
| error | +0.7% | +6.7% | +25% | +70% | +329% |

That direction makes T read low, not run away. 1588.8 K is ~400 K below
where the fit departs.

Caveat: only write times are sampled; the log carries no per-step T max.

## 5. Renormalisation factor, all 60 writes

`results/A-ou-rb1p633.renorm.txt`.
- Median **1.99995**, mean 1.985, range 1.760-2.0014.
- The power delivered after renormalisation is 1073.849348 W at every write.
- At the 50 writes not just after a droplet the factor is 1.99997 (median),
  with no trend as the bead builds. The median by window:

  | window (s) | 0-0.3 | 0.3-0.6 | 0.6-0.9 | 0.9-1.2 |
  |---|---|---|---|---|
  | median factor | 1.99998 | 1.99996 | 1.99999 | 1.99995 |

- The intercepted fraction drifts from 100.08% to ~100.3-100.4% as the bead
  surface roughens, and the metal-fraction gate absorbs it.
- The 10 dips (1.76-1.99) are all the droplet-shadow writes in flag 5.

So the factor of ~2 from the metal half of the interface band is stable. The
departures are droplets, not bead growth.

## 6. Blind check

An agent given only the case, the solver source and the two questions, and
barred from this script, this document and the A results files, wrote its
own parsers and audit. Its scripts are kept in the session scratchpad only.

| | this audit | blind |
|---|---|---|
| metal missing at 1.2 s (mm³) | 16.4 (at 1.16 s) | **16.7** (8.2% of 203.2 placed) |
| of which at the x-end columns, top layer | 10.6 | 10.5, equal at the cold x = +35 end |
| arc input to 1.2 s (J) | 1288.6 | 1288.62, 1073.849 W at all 60 writes |
| droplet input (J) | 913.0 | 913.00 |
| outlet conduction (J) | in the 135 W mean | **125.1** |
| total losses (J) | 156.0 | 159.6 |
| **residual** | **−188 J, −8.5%** | **−181 J, −8.2%** (per-phase storage); −200 J, −9.1% (solver ρ_mix·cp_mix storage); −143 J, −6.5% at its upper estimate of metal enthalpy outflow |

It confirms both flags, and adds four things:
- **Where the residual is.** Separate control volumes close:
  - the end columns to 0.3 J, which independently confirms the outlet sink;
  - the deep substrate to −0.4 J below z = −2 mm and −2.4 J below
    z = −0.5 mm. Conduction in matches storage plus losses.

  **So the unexplained loss is in the top 0.5 mm of substrate, the deposit
  and the gas: the moving free surface.** It starts with the first droplets
  and runs at ~150 W from 0.3 s on.
- **Not the epsilon1 lag.** Summing the final-iteration residuals from the
  log bounds that at ≤ 4.7 J. This removes candidate (c) in sec. 3.
- **Spurious latent in thin-metal cells.** Cells with α < 0.05 take the gas
  solidus/liquidus (1 K / 10 K, `updateProps.H`), so ε1 = 1 even in cold
  thin-metal cells. Latent stored is 26.4 J counted per-phase against 20.0 J
  counted the solver's way.
- **`alphaPhi0.metal` is written as uniform 0**, so the boundary metal flux
  cannot be audited from the output.

Its leading suspect is the same as candidate (a), still unproven: the
temperature-form TEqn transports enthalpy with an interpolated mixture cp
and uses ρ_mix·cp_mix as the heat capacity, which under-carries hot metal's
enthalpy into interface cells.

## 7. What would fix or settle each flag (not done; for decision)

- **x-end leak.** Give the substrate's end faces their own wall patch, h = 88
  like farField, or adiabatic, and keep `outlet` for z > 0 only. That needs a
  blockMesh change, so it is a new case, and C1 has the same defect. Moving
  arc_x0 further from x = −15 would reduce the thermal part only.
- **Energy residual.** A per-step solver-side log of ∫ρh dV and of every
  source and boundary flux. That locates the loss without write-time
  sampling, and needs a small code addition.
- **Droplet warning text. DONE (`2c95d7a`).** Zero-cell spawns now print
  `Droplet: spawn BLOCKED, retrying next step (not a resolution problem ...)`
  with zTop, the centre z and the domain top. The resolution warning is kept
  for 1-3 cells only. Binary rebuilt.

## 8. Per write

Sources: `results/A-ou-rb1p633.{pool_width,pool_stats,renorm}.txt`.
- Arc x = −10 + 20t mm.
- `—` marks a write with no fused substrate (no pool_width row).
- `d liq` ≤ 0 means no liquid below z = 0.

| t (s) | arc x (mm) | w fuse (mm) | w liq max (mm) | x liq (mm) | d fuse = d sol (mm) | d liq (mm) | T metal max (K) | intercept (%) | renorm factor |
|---|---|---|---|---|---|---|---|---|---|
| 0.02 | -9.6 | — | — | — | 0.00 | 0.00 | 628.7 | 99.93 | 2.0014 |
| 0.04 | -9.2 | 0.830 | 0.000 | - | 0.25 | 0.00 | 833.2 | 99.97 | 2.0006 |
| 0.06 | -8.8 | — | — | — | 0.00 | 0.00 | 784.8 | 99.99 | 2.0002 |
| 0.08 | -8.4 | 1.964 | 0.000 | - | 0.25 | 0.00 | 896.5 | 100.00 | 2.0001 |
| 0.10 | -8.0 | 1.668 | 0.000 | - | 0.25 | -0.75 | 1517.9 | 106.30 | 1.8250 |
| 0.12 | -7.6 | 2.659 | 0.000 | - | 0.25 | -0.25 | 1021.8 | 100.00 | 2.0000 |
| 0.14 | -7.2 | 2.977 | 1.862 | -8.25 | 0.75 | 0.75 | 1548.3 | 100.59 | 1.9991 |
| 0.16 | -6.8 | 2.893 | 0.000 | - | 0.25 | -0.25 | 1043.7 | 100.08 | 2.0000 |
| 0.18 | -6.4 | 3.565 | 1.861 | -6.75 | 0.75 | 0.25 | 1451.8 | 100.04 | 2.0000 |
| 0.20 | -6.0 | 3.279 | 1.309 | -6.25 | 0.25 | 0.25 | 1561.1 | 100.53 | 1.9940 |
| 0.22 | -5.6 | 3.724 | 1.182 | -5.75 | 0.75 | 0.25 | 1101.0 | 100.74 | 1.9981 |
| 0.24 | -5.2 | 3.796 | 2.579 | -5.25 | 0.75 | 0.25 | 1286.5 | 100.74 | 1.9997 |
| 0.26 | -4.8 | 3.675 | 0.000 | - | 0.25 | -0.25 | 1067.1 | 100.59 | 2.0000 |
| 0.28 | -4.4 | 3.913 | 1.856 | -4.75 | 0.75 | 0.25 | 1141.3 | 100.86 | 2.0000 |
| 0.30 | -4.0 | 3.769 | 2.834 | -4.75 | 0.75 | 0.25 | 1588.8 | 102.84 | 1.9642 |
| 0.32 | -3.6 | 3.910 | 0.000 | - | 0.75 | -0.25 | 1096.8 | 100.44 | 2.0000 |
| 0.34 | -3.2 | 4.000 | 2.760 | -3.75 | 0.75 | 0.25 | 1146.8 | 100.28 | 2.0000 |
| 0.36 | -2.8 | 4.020 | 0.474 | -2.75 | 0.25 | 0.25 | 1071.4 | 100.16 | 2.0000 |
| 0.38 | -2.4 | 4.034 | 2.067 | -2.75 | 0.75 | 0.25 | 1260.0 | 100.36 | 1.9999 |
| 0.40 | -2.0 | 4.029 | 0.140 | -2.25 | 0.25 | 0.25 | 1142.2 | 100.27 | 2.0000 |
| 0.42 | -1.6 | 3.721 | 2.213 | -2.25 | 0.75 | 0.25 | 1570.8 | 101.42 | 1.9897 |
| 0.44 | -1.2 | 3.910 | 1.072 | -1.25 | 0.75 | 0.25 | 1064.0 | 100.59 | 1.9972 |
| 0.46 | -0.8 | 3.842 | 2.413 | -0.75 | 0.75 | 0.25 | 1576.8 | 102.64 | 1.9555 |
| 0.48 | -0.4 | 4.500 | 2.509 | -0.25 | 0.75 | 0.25 | 1101.2 | 100.62 | 1.9998 |
| 0.50 | 0.0 | 4.343 | 3.318 | -0.25 | 0.75 | 0.25 | 1539.7 | 100.43 | 1.9998 |
| 0.52 | 0.4 | 4.642 | 1.975 | 0.25 | 0.75 | 0.25 | 1075.0 | 100.16 | 1.9999 |
| 0.54 | 0.8 | 4.595 | 2.421 | -0.25 | 0.75 | 0.25 | 1136.9 | 100.10 | 2.0000 |
| 0.56 | 1.2 | 4.423 | 0.000 | - | 0.75 | -0.25 | 1063.9 | 100.05 | 2.0000 |
| 0.58 | 1.6 | 4.158 | 2.419 | 1.75 | 0.75 | 0.25 | 1068.3 | 100.03 | 2.0000 |
| 0.60 | 2.0 | 4.239 | 0.786 | 1.75 | 0.75 | 0.25 | 1533.5 | 102.10 | 1.9270 |
| 0.62 | 2.4 | 4.156 | 2.280 | 2.25 | 0.75 | 0.25 | 1057.3 | 100.01 | 2.0000 |
| 0.64 | 2.8 | 4.485 | 2.273 | 2.75 | 0.75 | 0.25 | 1109.3 | 100.29 | 1.9991 |
| 0.66 | 3.2 | 4.355 | 1.815 | 2.75 | 0.75 | 0.25 | 1082.9 | 100.33 | 2.0000 |
| 0.68 | 3.6 | 4.710 | 2.267 | 3.25 | 0.75 | 0.25 | 1524.8 | 101.04 | 1.9975 |
| 0.70 | 4.0 | 4.615 | 1.326 | 3.75 | 0.75 | 0.25 | 1530.8 | 108.95 | 1.8163 |
| 0.72 | 4.4 | 4.695 | 1.583 | 4.25 | 0.75 | 0.25 | 1055.5 | 100.89 | 1.9985 |
| 0.74 | 4.8 | 4.874 | 2.798 | 4.25 | 0.75 | 0.25 | 1125.3 | 100.39 | 2.0000 |
| 0.76 | 5.2 | 4.686 | 1.494 | 4.75 | 0.75 | 0.25 | 1057.7 | 100.22 | 2.0000 |
| 0.78 | 5.6 | 4.665 | 2.637 | 5.75 | 0.75 | 0.25 | 1074.9 | 100.24 | 2.0000 |
| 0.80 | 6.0 | 4.672 | 1.541 | 5.75 | 0.75 | 0.25 | 1058.6 | 100.15 | 2.0000 |
| 0.82 | 6.4 | 4.337 | 2.675 | 5.75 | 0.75 | 0.25 | 1493.1 | 100.94 | 1.9932 |
| 0.84 | 6.8 | 4.257 | 2.284 | 6.25 | 0.75 | 0.25 | 1166.8 | 100.56 | 2.0000 |
| 0.86 | 7.2 | 4.407 | 1.597 | 7.25 | 0.75 | 0.25 | 1057.8 | 100.49 | 2.0000 |
| 0.88 | 7.6 | 4.413 | 2.465 | 6.75 | 0.75 | 0.25 | 1108.3 | 100.45 | 2.0000 |
| 0.90 | 8.0 | 4.518 | 0.391 | 7.75 | 0.75 | 0.25 | 1518.1 | 110.00 | 1.7597 |
| 0.92 | 8.4 | 4.698 | 2.685 | 8.25 | 0.75 | 0.25 | 1092.2 | 100.39 | 2.0000 |
| 0.94 | 8.8 | 4.727 | 2.619 | 8.75 | 0.75 | 0.75 | 1138.5 | 100.38 | 1.9998 |
| 0.96 | 9.2 | 4.724 | 2.157 | 8.75 | 0.75 | 0.25 | 1078.3 | 100.35 | 2.0000 |
| 0.98 | 9.6 | 4.774 | 2.740 | 9.25 | 0.75 | 0.25 | 1095.0 | 100.23 | 1.9999 |
| 1.00 | 10.0 | 4.730 | 1.591 | 9.75 | 0.75 | 0.25 | 1542.6 | 101.45 | 1.9817 |
| 1.02 | 10.4 | 4.671 | 2.814 | 10.25 | 0.75 | 0.25 | 1061.4 | 100.62 | 2.0000 |
| 1.04 | 10.8 | 4.696 | 2.939 | 10.25 | 0.75 | 0.25 | 1143.2 | 100.41 | 2.0000 |
| 1.06 | 11.2 | 4.697 | 2.425 | 10.75 | 0.75 | 0.25 | 1079.7 | 100.30 | 2.0000 |
| 1.08 | 11.6 | 4.804 | 3.180 | 11.25 | 0.75 | 0.25 | 1066.3 | 100.26 | 2.0000 |
| 1.10 | 12.0 | 4.743 | 2.489 | 11.25 | 0.75 | 0.25 | 1557.5 | 101.30 | 1.9601 |
| 1.12 | 12.4 | 4.587 | 2.798 | 12.25 | 0.75 | 0.25 | 1087.6 | 100.21 | 2.0000 |
| 1.14 | 12.8 | 4.595 | 2.439 | 12.25 | 1.25 | 0.75 | 1207.5 | 100.32 | 1.9996 |
| 1.16 | 13.2 | 4.523 | 2.420 | 12.75 | 0.75 | 0.25 | 1098.0 | 100.24 | 1.9999 |
| 1.18 | 13.6 | 4.668 | 2.452 | 13.75 | 0.75 | 0.25 | 1108.0 | 100.29 | 1.9996 |
| 1.20 | 14.0 | 4.708 | 2.060 | 13.75 | 0.75 | 0.25 | 1546.5 | 101.94 | 1.9470 |
