# Cavity heat source (K&B 1995 / Ou 2018 S_V): numbers and DESIGN

Status (2026-12-10): **design only, no solver code. RECOMMENDATION REVISED to (C)
after the user's check -- sec. 6 supersedes sec. 5.** The user asked for the
design and a recommendation on how mass is added. Option chosen: **open, the
user's call.** Recommendation in sec. 5.

Why this exists: smoke5 and the cloud preheat850 falsifier (setup doc secs.
19-21.5) put the droplet enthalpy H_d into spheres ABOVE the surface. The
pool ends up wide and shallow (d/w 0.20-0.23 against the macrograph's 0.394).
K&B and Ou instead put H_d into a cylinder BELOW the surface under the arc.
This branch tests whether heat placement is the missing lever.

Sources: K&B = Kumar & Bhaduri, Metall. Mater. Trans. B 26B (1995) 611-624
(Ou 2018's [30]). Ou 2018 App. A. Every number below was recomputed by a blind
subagent from the PDFs, without the user's or my numbers (2026-12-10; scripts
in the session scratchpad `kbcheck/scripts/`). Errata 13-15: `../references/ou-errata.md`.

---

## 1. Regime: globular, and the cavity refills between droplets

- **Transfer mode.** K&B p. 611: globular at 200-250 A, spray "at currents
  greater than 250 A"; finger penetration is the spray signature. So 7b
  (200 A) is globular, Ou 2018 Assumption 3 holds, and Ou 2021's
  0.3 mm / 4.5 m/s droplets (967 Hz at our feed) are spray values (Erratum 13).
- **Symbols.** K&B p. 612: `a` is the drop **diameter** (R_d = a/2), and the
  "cavity radius is assumed to equal to the drop diameter". The source
  cylinder has **radius a** and height (h - s) + a (Eq. [28]:
  Q' = q_c / [pi (2R_d)^2 (h_eff + 2R_d)]).
- **Our drop.** R_d 0.873 mm, so a = 1.746 mm; v_d 0.575 m/s; drop volume
  2.787 mm^3; D = 1.09394e-7 / 2.787e-9 = 39.25 Hz; t' = 25.48 ms.

| | K&B Eq. [1]-[2], gamma 1.2 | Ou A10/A12, gamma 1.2 | K&B, gamma 1.8 | Ou, gamma 1.8 |
|---|---|---|---|---|
| 2 gamma/(a rho g), mm | 17.96 | 17.96 | 26.95 | 26.95 |
| h (cavity height), mm | 0.530 | 0.271 | 0.359 | 0.181 |
| s at t' (refill), mm | 36.0 | 15.8 | 40.5 | 1.72 |
| s first equals h after | 1.8 ms | 0.9 ms | 1.0 ms | 0.5 ms |
| literal h - s + a, mm | -33.8 | -13.8 | -38.3 | (+0.21, cosine-phase coincidence) |

The cavity refills within 1-2 ms of a 25.5 ms interval under every form.
**K&B's floor applies (Erratum 14): h_eff = 0, so the height is a.**

## 2. The source for 7b

| quantity | value | check |
|---|---|---|
| radius r_e = a | **1.746 mm** (3.49 mm across) | blind: same |
| height h_e = a | **1.746 mm** | blind: same |
| V = pi a^3 | **1.672e-8 m^3** (16.72 mm^3) | blind: 16.722 mm^3 |
| H_d (solver identity, rho V_dot [int cp dT + L], 300 to 2673 K) | 1648.2 W | `arc_Hd_W`, log |
| S_V = H_d / V | **9.86e10 W/m^3** (98.6 W/mm^3) | blind: 9.857e10 |

The user's values (r_e = h_e = 1.746 mm, V 1.67e-8, S_V 9.9e10 with
H_d 1648 W) are confirmed. One correction: the cylinder is 1.746 mm in
RADIUS, so 3.49 mm across, not "1.75 mm across". On our mesh that is better
resolved than feared (sec. 3.2).

**K&B Table IV cross-check (200 A, R_w 0.6 mm: the same 1.2 mm wire, mild steel):**

| row | theory | R_d mm | v_d m/s | D /s | radius = height mm | density W/mm^3 | implied power |
|---|---|---|---|---|---|---|---|
| 1 | PIT | 0.194 as printed (a misprint for ~0.495: radius 0.99 = 2R_d) | 1.28 | 135 | 0.99 | 465 | 1418 W |
| 11 | SFBT | 1.54 | 0.51 | 4.5 | 3.08 | 15 | 1377 W |
| **ours** | K&B chain | 0.873 | 0.575 | 39.3 | **1.746** | **98.6** | 1648 W |

- **Density units.** The "Density x 10^2 (W/mm^3)" column must be read as the
  tabulated value x 100. Only that reading gives plausible powers (1377-2300 W
  over all 20 rows); the others give 14 W or 0.14 W.
- **Both 200 A rows have s > h**, so height = radius = 2R_d, exactly our case.
- **Ours sits between PIT and SFBT** in drop size and density. Our H_d is
  16-20% above their 200 A powers, because their numerator is the electrode
  heating q_c (Eq. [13]) and ours is the enthalpy identity at our measured feed.
- **K&B's table is not fully self-consistent.** Their implied power exceeds
  rho V_dot [H_m + c (T_d - T_m)] from their own R_d and D by 1.0-1.8x. This
  is recorded, not used.

## 3. Design

### 3.1 Anchoring: tracks the arc, follows the deformed surface

- **Axis.** (x_c, y_c) = (arc_x0_ + arcV_*t, arc_y0_): the SAME expression
  as `updateArcSource.H` and `updateDropletSource.H`. K&B Eq. [28] and Ou's
  moving frame centre the cavity on the arc axis. If the three disagree,
  heat lands off the hot spot.
- **Depth is measured from the local surface, column by column.** Ou
  assumes a flat surface while solving T and u. Ours is deformed: under the
  arc it is a trough, and the bead flanks are tilted. A rigid cylinder hung
  from one height would, on a tilted or troughed surface, put part of its
  volume into argon and push the rest deeper than a. Instead, each mesh
  column (i, j) whose footprint overlaps the disc r <= a gets the slab
  z_s(i,j) - a <= z <= z_s(i,j):
  - **z_s(i,j) is the top of PLATE-CONNECTED metal.** Scan the column upward
    from the substrate bottom and stop at the first cell with alpha < 0.5.
    Then z_s = z_face_below + alpha_cell * dz in that cell; this is the
    convention `tools/section_shape.py` uses for the crown.
  - Scanning from below excludes droplets in flight, spatter and overhangs,
    so the source never lands in detached metal (cf. the frozen-spatter
    blocked spawns, CLAUDE.md).
  - On a flat surface this reduces exactly to K&B's cylinder. On a deformed
    one, every column still gets depth a below ITS surface, and the volume
    stays pi a^2 a.
- **Rejected alternative:** a flat-topped cylinder hung from z_s on the axis.
  It is simpler, but on the trough's walls it heats argon (removed by the
  metal gate, then renormalised into fewer cells) or metal deeper than a.
  Both break the K&B geometry the test is meant to reproduce.
- **Columns are processor-local.** Decomposition is `simple (N 1 1)`, x-only
  slabs (sec. 21 of the setup doc; the only method cloudHPC keeps), so a
  vertical column never straddles processors. The per-column scan needs no
  communication, only a final reduce of the totals.
  - The code must ASSERT this at start-up: every column holds the global nz
    cells locally, else refuse with a message.
  - Column ids are built once from the structured mesh: cells grouped by
    (x, y) of the centre, rounded to 1e-7 m.

### 3.2 Discretisation at 0.5 mm

- **Mesh under the arc.** Uniform 0.5 mm cubes in x, y and z throughout the
  core (MESH_V2 blockMeshDict: 90 x 24 core cells in x, y; 0.5 mm in z both
  above and below z = 0). y = 0 is a cell face.
- **What the cylinder covers.**
  - Footprint pi a^2 = 9.58 mm^2, about **38 columns**.
  - Depth a = **3.49 cells**.
  - Volume = **134 cells**.
  - It is resolved, about as well as the r_b = 2 mm Gaussian arc.
- **Weights per cell.**
  - **f_xy**: the fraction of the column's x-y footprint inside the circle.
    Computed each step, because x_c moves continuously, by an 8 x 8
    sub-sample of the footprint. Exact for interior columns; error below
    ~0.5% at the rim.
  - **f_z**: the overlap of the cell's [z - dz/2, z + dz/2] with
    [z_s - a, z_s], divided by dz. This handles the fractional 3.49 cells.
  - **clip(alpha, 0, 1)**: the metal gate, as the arc uses.
  - The source is **q = S * f_xy * f_z * alpha**.
- **Renormalised to the target each step**, like the arc:
  q *= P_cav / sum(q V).
  - The raw fraction sum(q V)/P_cav is logged at write times; ~1.0 is
    expected, because the slab sits in metal by construction.
  - Below ~0.9 is a surface-finder failure: WARN.
  - No metal under the arc at all (impossible after t = 0): zero source, WARN.
- **Field.** A new volScalarField `cavitySource` (W/m^3), written at write
  times for inspection, added to the TEqn right-hand side next to `arcSource`.
  It is recomputed once per time step, from the alpha at the start of the
  step, at the place `updateArcSource.H` runs.
- **Expected effect, for scale.** Uniform S in a liquid cylinder, k_enh = 304:
  Delta T ~ S a^2/(4k) ~ 250 K above the surroundings. Heating rate in liquid:
  S/(rho cp) = 1.5e4 K/s, i.e. 0.15 K per 1e-5 s step.
  - Watch max T against 3134 K: vaporisation is off; setup doc sec. 10.
  - Mesh dependence: a 3.5-cell-deep source is calibration-relevant. At
    0.25 mm it becomes 7 cells, and the CLAUDE.md "do not silently
    recalibrate" rule applies.

### 3.3 Energy conservation against the H_d identity

Today: I U eta = P_arc + H_d, with P_arc = I U eta - H_d (renormalised
exactly to 1739.79 W) and H_d = rho V_dot [int_TRef^Td cp dT + L] = 1648.21 W.
The spheres deliver H_d through `hNew` (log: run mean 1626 W new against
1648 W, converging as the owed-volume carry shrinks).

New: **I U eta = P_arc + P_cav + P_mass**.
- **P_arc is unchanged** (I U eta - H_d).
- **H_d stays the solver's own identity**, unchanged in every option: it is
  the definition of the droplet enthalpy, not a new number.
- **P_mass** is the enthalpy, relative to TRef, carried by the metal the
  mass path creates (sec. 4). It is computed exactly, per step, with the
  same `cpMetalIntegral` + latent * liquid fraction, before the cells are
  overwritten (the existing `hNew`/`hClip` bookkeeping).
- **P_cav = H_d - P_mass**, enforced per step with an energy carry:
  E_cav,step = H_d dt - E_mass,step + carry, clipped at >= 0. Whatever
  cannot be delivered (e.g. no metal) is carried to the next step, never lost.
- **Proof obligations.** All are required before any result is quoted, and
  all must exercise the path they claim to verify (CLAUDE.md: the 20-step
  check that ran before any droplet was airborne).
  - **T1, budget closure.** Log per write: cumulative cavity energy,
    cumulative mass enthalpy, H_d * t. Required: |sum(E_cav) + sum(E_mass)
    - H_d t| / (H_d t) < 1e-6, from step 1.
  - **T2, global audit.** `tools/energy_audit.py` learns two input columns,
    cavity W and mass-enthalpy W (from the log), in place of "droplets".
    On a 0.05 s run from smoke5's inputs, the residual must equal the same
    run with the source switched off (same TEqn, same cells) to within
    0.1% of input. The known -2.7 to -2.8% residual is a TEqn property
    (CLAUDE.md "Energy does NOT close"); the new source must not add to it.
  - **T3, symmetry.** The y-mirror of `cavitySource`: max |q(y) - q(-y)| /
    max q < 1e-10 on the x-only decomposition. This is the CLAUDE.md
    diagnostic.
  - **T4, mass rate (option A/B/C).** Cumulative created metal volume / t
    = V_dot (1.09394e-7 m^3/s) within 0.1% after 0.05 s.
  - **T5, the source moves.** At three times, the centroid of
    `cavitySource` is at x_c to within half a cell.

## 4. How mass is added: three options

Context that decides between them:
- **Ou does not add mass to the flow equations at all.** Ou 2021 Eq. 3 is
  rho div u = 0, and Ou 2018 holds the surface flat while solving T and u.
- **The deposit enters Ou only as a shape.** The free surface is then
  fitted by minimising surface energy subject to "the volume change of the
  surface needing to equal the volume added by wire feeding in each time
  step" (Ou 2021 sec. 2.2), and the grid is refitted.
- **Deposit enthalpy.** In Ou's frame the new metal effectively enters at
  T_a, and H_d (A2: C_P (T_d - T_a) + dH) is everything above T_a. All of
  it goes into the cavity.
- **K&B** is a fixed-domain FE model with no mass at all.

### (A) Stop resolving droplets; deposit the mass continuously at the surface

- **Mass.** Continuous, volume-neutral conversion of gas into metal, at the
  rate V_dot.
  - **Where.** In each disc column, the cell that holds the plate-connected
    surface (the first cell with alpha < 1 above z_s), weighted by f_xy.
    Overflow past alpha = 1 goes to the cell above.
  - **When.** Once per step, before the PIMPLE loop, current AND old-time
    levels, exactly as `updateDropletSource.H` does already (the alpha
    prevIter and old-time traps are documented there).
  - **Size.** About 1.1e-12 m^3 per 1e-5 s step over ~38 columns: Delta alpha
    ~ 2e-4 per cell per step.
  - **No change to pEqn, alphaEqn or isoAdvector.** Gas destroyed equals
    metal created, so div u = 0 is untouched, as in Ou.
- **Temperature of the new metal: T_a = TRef = 300 K, i.e. zero enthalpy.**
  - Mixed into the cell, the cell's T is re-solved so that the cell enthalpy
    is conserved: alpha rho1 h1(T) + (1 - alpha) rho_g h_g(T), with latent
    via the liquid fraction, by Newton.
  - The destroyed gas's enthalpy (~0.2 W) is logged as a loss channel.
  - The mix drops the interface-cell T by ~0.5 K per step at steady state;
    it is not a lump.
  - **Hence P_mass = 0, and the cavity carries all of H_d = 1648 W**, which
    is K&B's and Ou's split exactly.
- **Momentum.** Already time-averaged: `droplet_momentum pressure` (Ou Eq. 9,
  momentum-flux form). Mass, enthalpy and momentum become consistently
  time-averaged, closing the CODE GAP CLAUDE.md lists under "Decisions still
  open: how to time-average the droplet mass and enthalpy".
- **Footprint choice (flagged).** The mass goes on the cavity disc r <= a.
  Ou gives the deposited volume no footprint (surface energy sets the
  shape). Surface tension redistributes 2e-4 per step at once; the
  alternative is the r_b Gaussian.
- **Rejected variant A'.** Mass created at the local cell T, with
  P_cav = H_d - P_mass. At an interface near 2400 K the mass would carry
  ~1.46 kW (h(2400 K) ~ 1.71 MJ/kg x 8.53e-4 kg/s), leaving ~190 W in the
  cavity. That defeats the experiment and is not Ou's split.
- **Cost.**
  - About 250 lines in two new include files (column map plus surface
    finder, shared with the cavity; the conversion plus enthalpy mix and
    carry). Logs and energy_audit.py changes.
  - The discrete-sphere path stays in the code behind a switch, for
    regression.
- **Risk.** Direct alpha writes in interface cells, outside the advector. The
  current spheres already do it; T4 plus the measured placed volume checks
  it. Interface smearing at Delta alpha 2e-4 per step needs watching on
  `alpha.metal` at the first writes.
- **What it removes.** Blocked/zero-cell spawns, the 39 Hz vs 0.5 mm
  question, and spheres intercepting the arc flux (the 'intercepted' > 100%
  signature).

### (B) Keep the spheres, inject them at 300 K; the cavity carries H_d

- **Energy-exact and trivial:** droplet_T_K 300, plus the cavity.
- **Kinematically broken.**
  - The sphere (2.79 mm^3, a 1.75 mm ball) spawns 0.5 mm ABOVE the metal
    (`droplet_standoff_m`), solid (epsilon 0).
  - Darcy darcy_A 1.6e11 over (eps^3 + 1e-3) gives a drag coefficient of
    ~1.6e14. Against rho g = 7.65e4 N/m^3 the terminal velocity is ~5e-10
    m/s: **the ball hangs in the argon.**
  - Melting it needs ~25 J (1.15 MJ/kg to liquidus x 2.18e-5 kg). Only the
    arc flux on its shadow (<= ~165 W) supplies that, so it takes >= 0.15 s.
  - Meanwhile 39 more arrive per second: ~6 frozen balls stack under the
    torch, intercept the arc, and block spawns.
  - Even spawned in contact, it is a rigid lump until conduction melts it.
- **Not recommended.**

### (C) Inject the spheres at the liquidus; only the superheat goes into the cavity

- droplet_T_K 1725 (H13 liquidus) plus the cavity at H_d - rho V_dot h(T_L):
  - **P_cav = 666.5 W** = 823.96 J/kg K (liquid cp) x 948 K x 8.533e-4 kg/s.
    This is **40.4%** of H_d.
  - **981.7 W** (1.15 MJ/kg) still enters as liquid mass at the surface.
- **Cheapest:** an input change plus the cavity code. The sphere path is
  untouched.
- **Weaknesses.**
  - Only 40% of the heat is moved down, so a null result cannot falsify the
    cavity hypothesis.
  - It is a hybrid that matches neither K&B nor Ou, so a positive result
    still needs (A) before any r_b fit.
  - Metal at exactly T_L goes mushy on losing any heat, and Darcy stiffens
    it on cooler surfaces (less of a problem under the arc, where the pool
    is > T_L).
  - It keeps every sphere artefact that (A) removes.

## 5. Recommendation: (A)

1. **It is the only option that is K&B's and Ou's model.** The test is
   whether placing H_d in a cylinder of depth a under the surface fixes the
   shape. Only (A) puts all of H_d there with the mass entering at T_a, and
   only (A)'s result transfers to an r_b fit that inherits Ou's model rather
   than a hybrid of it.
2. **(B) fails mechanically** (hanging frozen spheres, sec. 4B). **(C)
   cannot decide the question** (40% of the contrast; a null result
   falsifies nothing, and a positive one needs (A) anyway). Spending a
   ~21 vCPU-h cloud run on (C) buys a non-decisive answer.
3. **(A) closes an existing, documented code gap.** Momentum is already
   time-averaged; mass and enthalpy are the half that was missing. At 39 Hz
   and 8.3 mm/s droplets land every 0.21 mm of travel, under half a cell, so
   resolving them buys nothing the mesh can show.
4. **(A) is less invasive than "add mass volumetrically" suggests.**
   Volume-neutral conversion at the surface needs no pEqn or isoAdvector
   change. The hard parts (column map, surface finder, renormalisation,
   carry) are shared with the cavity source, which every option needs.

**Staging (each stage passes before the next starts):**
1. **Cavity source alone,** spheres unchanged but at P_cav = 0 (a no-op run
   proves bit-identity to smoke5 for 20 steps). Then cavity on, on a bare
   plate without droplets: T1, T3, T5.
2. **Mass conversion (A),** spheres off: T4 and the alpha-sharpness check.
3. **Both,** 0.05 s from smoke5's inputs: T2 (audit residual unchanged).
4. **One 0.6 s run**, cloud or local, read against a pre-registration the
   user writes first: d/w and half-width/r_b at 0.4/0.6 s against smoke5
   (0.94, 0.20), preheat850 (1.34, 0.233), and the macrograph (1.78, 0.394).

**Open decisions for the user (do not let these be made silently):**
- the option ((A) recommended);
- the mass footprint (cavity disc r <= a, or the r_b Gaussian);
- whether the 0.6 s check runs locally after production finishes, or on the
  cloud (~21 vCPU-h; 21.3 of the 300 used so far);
- the pre-registered expectation for d/w.


## 6. REVISION (2026-12-10, user's check): (A) and (C) deliver the same net heat; recommend (C)

**The user's argument, checked.** H_d splits, by the solver's own two-branch cp (this
integral reproduces the logged H_d to 1 mW: 1648.209 vs 1648.2088 W):

| part | kJ/kg | W at m_dot 8.5327e-4 kg/s |
|---|---|---|
| solid 300 -> 1585 K | 766.74 | 654.24 |
| mushy 1585 -> 1725 K (blend) | 109.78 | 93.67 |
| latent | 274.00 | 233.80 |
| **to the liquidus** | 1150.52 | **981.71 (59.6 %)** |
| **superheat 1725 -> 2673 K** | 781.11 | **666.50 (40.4 %)** |

In (A) the cavity releases 1648.2 W and the 300 K mass consumes 981.7 W of it reaching the
liquidus; in (C) the cavity releases 666.5 W and the mass arrives already molten. **Net heat
beyond melting the new metal: 666.5 W in both.** Sec. 4C's "only 40 % of the contrast" was
WRONG: 40 % is (C)'s share of H_d, not of the heat that reaches the plate. Relative to
smoke5 (spheres at 2673 K carrying all of H_d at the surface), BOTH options relocate
effectively the superheat, 666.5 W (38 % of the arc's 1739.8 W), into the cylinder. That is
the real size of the lever, whichever option is built.

**Does the overlap of the mass disc and the cavity change the 981.7 W bookkeeping? No --
the totals are scalar sums.** It changes only where the 981.7 W comes from. By
superposition, A = C + [ +981.7 W uniform in the cylinder, -981.7 W in the surface layer
of the same disc ], a short vertical dipole. Steady half-space conduction (uniform k,
insulated top, no flow, no phase change; ratios are independent of k), dipole as a
percentage of the arc + C-cavity field:

| point | surface layer 0.25 mm | 0.5 mm |
|---|---|---|
| axis, depth 0.25 mm | **-17.0 %** | -15 % |
| axis, depth 1.0 mm | +1.5 % | +0.9 % |
| axis, depth 1.75 mm (cylinder bottom) | **+7.4 %** | +7.0 % |
| axis, depth 2.8 mm (target penetration) | **+4.4 %** | +4.2 % |
| axis, depth 4.0 mm (plate bottom) | +2.5 % | +2.4 % |
| surface, r 2.67 mm / 3.71 mm | -3.3 % / -1.4 % | -3.0 % / -1.4 % |

So the overlap means the cancellation is partial: the cavity's top layer feeds the
deposit locally (the surface cell holds ~14 % of each column's cavity power, the next
cell ~29 %), and (A) ends up a few percent HOTTER than (C) at depth and cooler at the
surface on the axis. The "upward flow against the purpose" is real but it does not
reduce (A)'s deep heating below (C)'s; it cools (A)'s surface. Caveats: linear,
steady, no Marangoni or advection (Pe ~ 2 at 8.3 mm/s); for scale only.

**Crust risk in (A): real, by bistability.** Over the disc r <= a the deposit needs
1.03e8 W/m^2 to reach the liquidus; the arc's PEAK flux is 6.92e7 W/m^2 and it puts only
551 W inside r <= a, so ~430 W must come up from the cavity through the top cell. Through
LIQUID (k 304 enhanced) that takes 148 K/mm: easily sustained. Through SOLID H13 (k 30.4)
it takes 1478 K/mm: one 0.5 mm cell holds a ~740 K drop, so with ~2300 K liquid beneath,
the lid's top sits near 1560 K, below the 1585 K solidus -- a SELF-SUSTAINING solid lid,
Darcy-immobilised (darcy_A 1.6e11), which also stops Marangoni flow at the surface. (A)
starts on a 300 K plate with 300 K metal, i.e. on the crust branch. The per-step mixing
itself is harmless (~0.5 K per surface cell per step). A crust would change d/w for the
WRONG reason (no surface spreading), confounding exactly the measurement the cavity is
meant to test.

**Revised recommendation: (C).** Same net heat (666.5 W) in the same cylinder; (A)'s
dipole adds only ~4-7 % at depth, which does not justify (A)'s cost (~250 lines, direct
alpha writes, new mass path) or its crust risk. (C) is also the cleanest CONTROLLED
experiment: relative to smoke5 it changes exactly one thing -- 666.5 W moved from the
spheres into the cylinder -- with the mass path, momentum, spawn behaviour and every
artefact identical, so a change in d/w is attributable to heat placement alone.

**(C) implementation note (needed, or it silently breaks the energy budget):** the solver
derives H_d from `droplet_T_K` (createFields, `cpMetalIntegral(TRef, dropT_)`). Setting
droplet_T_K = 1725 would make H_d = 981.7 W and the arc 2406 W. (C) therefore needs a
SEPARATE injection temperature: keep droplet_T_K = 2673 (T_d stays FIXED, CLAUDE.md; it
still defines H_d and P_arc = 1739.79 W), add e.g. `droplet_T_inject_K 1725`, and set
P_cav = rho V_dot [h(T_d) - h(T_inject)] = 666.50 W by the same cpMetalIntegral. Budget:
I U eta = P_arc 1739.79 + spheres rho V_dot h(T_inject) 981.71 (logged hNew, converging
as now) + P_cav 666.50 = 3388.00 W. Proof obligations T1, T2, T3, T5 of sec. 3.3 apply
unchanged (T4: mass path unchanged, check only that the placed volume matches smoke5).
The cavity geometry and discretisation (secs. 3.1-3.2) are unchanged.

(A) stays documented as the faithful closure of the time-averaged mass/enthalpy code gap;
nothing here argues for it as the cavity test.

## 7. Why droplet_T_inject_K must be a separate key: the silent path (user, 2026-12-10)

createFields.H (Ou block, ~lines 540-590) DERIVES the arc power at runtime:
ouHspec = cpMetalIntegral(TRef, droplet_T_K) + LatentHeat1, arcHd_ = rho1*Vdot*ouHspec,
arcPower_ = I*U*eta - arcHd_. Its two guards -- arc_Hd_W (within 0.1 % of arcHd_) and
arc_power_W (within 0.1 % of arcPower_) -- compare the case files against that SAME
derivation. So:
- **hand-editing** droplet_T_K to 1725 trips both checks and aborts loudly -- safe;
- **regenerating** the case with T_d = 1725 writes arc_Hd_W 981.7 and arc_power_W 2406.3
  itself, both checks pass, and the run proceeds SILENTLY with 38 % too much arc power
  (1739.8 -> 2406.3 W).

A separate `droplet_T_inject_K` is therefore the only form of option (C) in which the
existing guard still protects us: droplet_T_K stays 2673 K and keeps defining H_d and the
arc power; the spheres take their temperature from the new key; P_cav is
rho*Vdot*[h(T_d) - h(T_inject)]. **Generator guard added** (`tools/make_waam_case.py`,
after the Ou overrides): it refuses any OU_DROP_T other than the decided 2673 K unless
OU_TD_OVERRIDE equals the new value, with a message that it would rewrite arc_power_W past
the solver's check. Tested on the guard block in isolation: 2673 passes; 1725 refused;
1725 with OU_TD_OVERRIDE=1725 passes. (The generator also lacked `import os`; added.)

**Stale comment fixed in the same function** (createFields.H, arc_eta read): it said "the
decided value is 0.67 (Ou 2018)"; the cases run 0.77 and CLAUDE.md decides 0.77 with 0.67
as the sensitivity. Now states 0.77 decided, 0.67 (and 0.70/0.86) sensitivity, with the
Haelsig reason. Comment-only: no recompile (the production run is live; the next build
picks it up, and its behaviour is unchanged because arc_eta is REQUIRED, never defaulted).

## 8. Implementation and staged tests (2026-12-10)

Solver `5745ce4` + compile fix `7fc76df` (`updateCavitySource.H`, keys in `createFields.H`,
`droplet_T_inject_K` in `updateDropletSource.H`, `+ cavitySource` in `TEqn.H`). Built in a clean
HOME (`env -i`, own FOAM_USER_APPBIN/LIBBIN, nice 19) from bundle `ou7b-cloud-cavC`
(`tools/make_cloud_bundle.py --commit=7fc76df --only=ou7b-cloud-cavC`); the installed binary
the production run uses was not touched. Stage cases: smoke5 inputs from that bundle, 2 ranks
x-only, `stage.py` / `cmpfields.py` (scratch).

Startup (8 ranks, verify run): P_cav = 7800 x 1.09394e-7 x int_1725^2673 cp dT = **666.5037 W**;
budget printed `I*U*eta 3388 = arc 1739.791217 + spheres 981.7050727 + cavity 666.5037106`.

| stage | test | result |
|---|---|---|
| 1 | new solver, no option-C keys, vs 99589cc reference, 20 steps | **PASS**: 26/26 fields byte-identical at steps 10 and 20; residual log identical |
| 1b | `cavity_source true`, T_inject = T_d (P_cav = 0) | **PASS**: 26/26 identical; extra `cavitySource` field (zero) |
| 2 | cavity on, 100 steps (before the first droplet, ~25 ms) | **PASS**: written field integrates to 666.5037 W; log energy = P_cav (t - t0) to 1e-16, 0 J undelivered; 52 columns x 4 layers below the flat plate top: 28.6 / 28.6 / 28.6 / 14.1 % (bottom layer overlap 0.492 = 0.246/0.5); gas cell above ~0 W; slab on mesh 16.75 vs pi r^2 h 16.72 mm3; y-mirror exact (2.6e-21 vs peak 3.98e10 W/m3); centroid on axis (x within 2 um); energy audit arc+cavity 2406.29 W, residual 0.01 % = reference's |
| 3 | `droplet_T_inject_K 1725`, cavity off, `droplet_T_inject_unbalanced_test true` | **PASS**: H_d 1648.208783 W, arc 1739.791217 W, identical to the reference; WARNING "budget SHORT by 666.5037 W"; fields at step 10 byte-identical (no droplet yet). Without the test key: FATAL (guard works) |
| 4 | both, 0.05 s | **NOT RUN**: see below |

**Stopped before stage 4: the 2-rank tests drag the production run.** Production s/step,
per 200 steps, mapped to wall clock: 0.295-0.325 during the compile (no drag); **0.365-0.495
while stages 1-3 ran (23:28-23:35, +20-60 %)**; 0.345 and falling once they ended. nice 19
does not protect it (6 + 2 ranks on 12 logical CPUs under WSL; shared cores and memory
bandwidth, as `solver-runs-sequential` found for 6 + 6). Stage 4 is ~5000 steps, ~90 min at 2
ranks. Not run, per the user's instruction to stop rather than push through.

The sphere temperature at injection (1725 K) is exercised only once a droplet lands (~25 ms),
so stage 4 is also the first test of that path.

### 8.1 Footprint check (user, 2026-12-10) and stage 4 on the cloud

**Question:** 52 heated columns = 13 mm2 at 0.25 mm2 each, vs pi r^2 = 9.58 mm2 -- are partially
covered cells included at full weight (effective r 2.03 mm, as wide as the arc)?
**Answer: no, coverage-weighted.** Each column's weight is f_xy = (8x8 sub-points inside r)/64.
From the stage 2 field (top layer, f_z = 1, alpha = 1): 24 columns at f_xy = 1, 28 partial at
0.125-0.984; **area-weighted footprint 9.602 mm2 (pi r^2 9.577, +0.25 %), effective radius
1.748 mm**; weighted rms radius 1.258 mm vs 1.235 for an ideal disc (+1.9 %, 0.5 mm cell
smear). Consistent with the logged slab volume 16.75 vs 16.72 mm3. "52 columns" was the
count of columns the disc touches at all, not an area. The cavity is narrower than the arc
(1.748 vs r_b 2.0 mm) as the pre-registration assumes; no code change, no revision.

**Stage 4 runs on cloudHPC** (local 2-rank tests drag production, sec. 8): bundle
`ou7b-cloud-cavC-st4` (same inputs and solver 7fc76df as cavC; endTime 0.1, writes every
0.01 s), verified clean (8 ranks, 0 deaths, budget line 3388), job **95319**, 8 x highcore
regular, estimate 4.1 vCPU-h at 0.15 s/step (3.6 at the measured 0.126). Read at 0.1 s against
smoke5's own audit write (-2.95 %). Watch: injected 1725 K cells entering the mush (Darcy
1.6e11); budget 3388.00 W; cavity/droplet overlap.

### 8.2 Stage 4 result (cloud job 95319, 2026-12-11): PASS on all three criteria, one transient

Job 95319: 10,000 steps, 0.143 s/step on 8 ranks, **4.53 vCPU-h (EUR 0.45)**. Results in
`cases/ou-steel/ou7b-cloud-cavC-st4`; `results/ou7b-cloud-cavC-st4.{energy_audit.LATENT-alpha,
mush_check}.txt`; `tools/cavity_stage4_check.py`. Three droplets (25.48, 50.62, 75.76 ms; the
4th is due at ~100.9 ms, past the end), each **24.68 J** of new metal = rho x 2.75 mm3 placed x
h(1725 K) (41.6 J at 2673 K); "reheating overlapped metal" ~1e-9 J.

**1. Budget.** Inputs = arc 1739.79 + cavity 666.50 + spheres at h(1725) (nominal 981.71) =
**3388.00 W**. Cavity log: delivered 66.6504 J at 0.1 s = P_cav x t (closure 1.6e-13), 0 J
undelivered at every step. Metal volume +8.25 mm3 = 3 x 2.75 exactly (smoke5 identical).
**Audit residual at 0.1 s: -0.05 % (-0.16 J of 314.67 J in), vs smoke5's -2.95 %** at the
same write; never worse than -0.19 % over 0.01-0.1 s.

> FINDING (tentative, one comparison at 0.1 s): moving the 948 K of droplet superheat from the
> spheres into a volumetric source removes almost all of smoke5's energy-audit residual. That
> points at the superheated-sphere injection into the temperature-form TEqn (the mixture-cp
> interface suspect in CLAUDE.md, "Energy does NOT close") as the residual's source. Check
> on the 0.6 s run, whose writes match smoke5's to 0.6 s (-2.80 %).

**2. Injected cells and the mush (Darcy 1.6e11).** Above the original plate top at 0.1 s
(cavC vs smoke5): alpha-weighted metal 8.25 vs 8.25 mm3, of it eps1 < 0.99 **2.51 vs 5.18 mm3
(30 vs 63 %)**; deposit min T 1680 vs 1589 K; max T 1851 vs 1780 K; liquid metal anywhere 11.5
vs 9.6 mm3; |U| in the mushy deposit 0.38 vs 0.05 mm/s. No droplet hangs: alpha > 0.5 cells
above the plate-connected surface appear only at the write right after a landing (0.03: 6
cells, 0.06: 10 cells, moving 520-735 mm/s, i.e. falling/merging, not damped) and are gone at
the next write. **Transient:** the FIRST droplet, landing at 25 ms on a plate with no pool
yet, was 64-82 % mushy at 0.04-0.05 s (|U| 0.1-6.7 mm/s) until the second droplet and the
cavity heat remelted it -- the flagged mode, once, at start-up. smoke5 has no writes before
0.1 s to say whether its first 2673 K droplet did better.

**3. Cavity / droplet overlap.** The slab follows the deposit as droplets land: heat centroid
z -0.891 (flat plate) -> -0.72 (0.03-0.05) -> -0.23..-0.51 (0.06-0.1 s); x on the arc axis
within 0.02 mm. Metal fraction of the slab 89-96 % after landings (the slab top cuts interface
cells of the rough deposit); the alpha gate and renormalisation raise the peak by at most
12 % (4.46e10 vs 3.98e10 W/m3). No undelivered steps, no hot spot (max T 1851 K, vaporisation
threshold 3134 K). y-mirror: max |T(y) - T(-y)| 282 K at 0.1 s vs smoke5's 609 K -- both
lose exact symmetry at the interface; the cavity does not add to it.

### 8.3 Before the 0.6 s result: the run differs from smoke5 in TWO ways (user, 2026-12-11)

Recorded before job submission, so before any part of the result exists.

**Decision:** the 0.6 s option C run is submitted UNCHANGED, `droplet_T_inject_K 1725`. The
stage 4 transient hit only the first droplet on a plate with no pool; every later droplet
stayed mobile (0.5-0.7 m/s); the 0.5-0.6 s window is 400 ms clear of it. Raising T_inject to fix
a start-up effect would edit a pre-registered input. Footprint settled (sec. 8.1). The
pre-registration stands: **PASS d/w >= 0.32 AND penetration >= 1.5 mm; FAIL d/w < 0.27; between
is partial; overshooting 0.394 while still too narrow is informative.**

**Two differences, not one.** Against smoke5, option C changes
(a) **the intended variable**: 666.5 W of droplet superheat relocated from the spheres into the
    K&B cavity; and
(b) **an unintended one**: the energy-audit residual, -2.95 % of input in smoke5 at 0.1 s,
    is -0.05 % in option C. About 2.9 % of 3388 W = **~98 W no longer lost, ~15 % of the
    666.5 W lever**. Any shape change in the 0.6 s comparison carries both; it is stated with
    the comparison, not afterwards.

**The improvement is more than proportional.** Injected sphere enthalpy fell 40.4 % (1648.2 ->
981.7 W); the residual fell 98 % (-8.79 J -> -0.16 J at 0.1 s). If the loss scaled with the
injected enthalpy, the expectation is -2.95 x 0.596 = **-1.76 %**, not -0.05 %. Either
(i) the error is SUPERLINEAR in the temperature jump at injection -- consistent with integrating
    the mixture cp across a 2373 K step (300 K gas -> 2673 K sphere) in a temperature-form
    TEqn, CLAUDE.md's standing suspicion; with T_inject = 1725 K the step is 1425 K, and if the
    error goes as the step squared (or worse, through cp(T) across the liquidus) the residual
    falls much faster than the enthalpy; or
(ii) something else is also at work (e.g. superheated sphere cells losing heat through the
    interface terms before they merge, which a 1725 K sphere barely has).
Submitted as cloud job **95327** (bundle `ou7b-cloud-cavC`, solver 7fc76df, 8 x highcore regular, estimate 20.8 vCPU-h), 2026-12-11 after this section was written. To be read on the 0.6 s run against **smoke5's -2.80 % at 0.6 s** (and -2.54..-2.95 % at
0.1-0.5 s), and to say which.

### 8.4 Result of the 0.6 s run (cloud job 95327, 2026-12-11): FAIL against the pre-registration

Job 95327: 60,000 steps to 0.6 s, no FATAL, 20.86 vCPU-h. Cavity delivered 666.50 W at every
write; Tmax 1851-1980 K (no vaporisation concern); deposit 15-23 % mushy (eps1 < 0.99) at
0.2-0.6 s; cavity centroid z -0.09..+0.15 mm, i.e. the slab spans roughly the plate top +-0.9 mm
under the arc (crown at the arc ~0.9 mm). Files: `results/ou7b-cloud-cavC.{section_shape,
section_shape.t0p5,energy_audit.LATENT-alpha,mush_check}.txt`; smoke5 re-audited with the z = 0
split, `results/ou7b-H13enh-smoke5.energy_audit.LATENT-alpha.zsplit.txt`.

**Shape at the widest 1745 K plane** (`tools/section_shape.py`):

| | t | half-width | half/r_b | d@1745 | d/w | crown | A above | A fus@1745 | d/w@1585 | audit res |
|---|---|---|---|---|---|---|---|---|---|---|
| smoke5 | 0.5 | 1.866 | 0.93 | 0.736 | 0.197 | 1.652 | 9.42 | 2.14 | 0.206 | -2.75 % |
| **option C** | 0.5 | 1.925 | 0.96 | 0.763 | 0.198 | 1.679 | 9.52 | 2.37 | 0.237 | -0.23 % |
| smoke5 | 0.6 | 1.883 | 0.94 | 0.768 | 0.204 | 2.083 | 11.34 | 2.25 | 0.213 | -2.80 % |
| **option C** | 0.6 | 2.030 | 1.02 | 0.845 | 0.208 | 2.042 | 11.13 | 2.61 | 0.235 | -0.29 % |
| preheat850 | 0.6 | 2.672 | 1.34 | 1.243 | 0.233 | 1.607 | 10.28 | 4.46 | 0.262 | -2.71 % |
| rb1p3 | 0.6 | 2.445 | 1.88 | 1.222 | 0.250 | 2.069 | 11.87 | 4.31 | 0.248 | -3.31 % |
| rb3p0 | 0.6 | 0.922 | 0.31 | 0.527 | 0.286* | 2.227 | 11.81 | 0.85 | 0.188 | -2.15 % |
| macrograph | | 3.55 | 1.78 | 2.80 | 0.394 | 2.76 | 13.43 | 10.08 | | |

(* rb3p0's 1745 K zone is about one cell deep; its d/w is unresolved.)

**Verdict against the pre-registration: FAIL.** d/w 0.208 < 0.27 and penetration 0.845 mm
< 1.5 mm. No overshoot; the shape is essentially smoke5's (+0.004 in d/w at 1745 K, +0.022 at
1585 K). Option C vs smoke5 at 0.6 s: half-width +7.8 %, penetration +10 %, A fus +16 %,
deposit unchanged (A above -1.9 %, crown -0.04 mm).

**Both differences are in that change, and the energy split says (b) is the size of it.**
(a) 666.5 W relocated into the cavity; (b) the residual fell from -2.80 % to -0.29 % of input,
2.51 % of 3388 W = **~85 W no longer lost at 0.6 s (~13 % of the 666.5 W lever)**; 98 W was the
0.1 s estimate. Partition at 0.6 s (whole domain, J; cum arc+cavity = 2406.29 W x 0.6 s = 1443.8 J):

| | E stored | dE above z=0 | dE below z=0 | arc+cavity deposited below z=0 | Q_down (conduction across z=0) | residual |
|---|---|---|---|---|---|---|
| smoke5 | 1960.0 | 596.6 | 1363.4 | 361.7 | 1002.8 | -56.5 |
| option C | 2016.1 | 595.5 | 1420.6 | 559.8 | 861.9 | -5.9 |

The cavity puts 198 J more directly below z = 0, and conduction across z = 0 falls by 141 J: the
droplet superheat that smoke5 carries in the spheres was ALREADY reaching the plate, by
conduction (Q_down/droplet enthalpy 1.03). The deposit holds the same energy in both runs
(595.5 vs 596.6 J). The plate gains +57 J, which is the same size as the energy no longer lost
(+50.6 J). Relocating the superheat changed where it enters the plate, not how much the plate
gets; the extra plate energy matches (b). The run cannot separate (a) from (b) inside the +57 J,
but there is no room for (a) to have moved the partition by more than a few joules.

**Why the shape barely moves.** The K&B cavity is h = 1.746 mm deep from the local free surface.
Under the arc the deposit stands ~0.9 mm above the plate, so the slab reaches only ~0.85 mm below
z = 0. That is the 1745 K penetration itself (0.845 mm). The macrograph's 2.80 mm needs heat
about 2 mm deeper than the cavity geometry places it.

**On one curve?** In (half/r_b, d/w), the three r_b = 2 mm runs lie on one line: smoke5
(0.94, 0.204), option C (1.02, 0.208), preheat850 (1.34, 0.233). The smoke5-preheat850 line
predicts 0.209 at 1.02, and option C gives 0.208. So option C behaves like a small preheat: more
heat in the plate, the same shape trend. All five do NOT fall on one curve:
- rb1p3 sits below the line (0.250 vs 0.272 predicted);
- rb3p0 is unresolved;
- the macrograph's x moves with r_b (setup doc sec. 21.7);
- the r_b = 2 mm line reaches 0.394 only at half/r_b 3.56.

**Audit residual at 0.6 s: -0.29 % vs smoke5's -2.80 %.** It fell 90 %, against a 40.4 % fall in
injected sphere enthalpy (975.6 -> 581.1 J). Proportional scaling predicts -2.80 x 0.596 =
**-1.67 %**. The residual is not constant: per 0.1 s it is -0.10, -0.50, -1.50, -1.66, -2.01 J,
growing as the pool grows, against smoke5's steady -8 to -10 J (about -2.6 J per droplet).

Which explanation does this support?
- **(i), read as stated, needs an implausibly steep law.** If the error goes as a power of
  the gas-to-sphere jump (2373 K -> 1425 K), the exponent is ln(2.80/0.29)/ln(2373/1425) =
  **4.4**. A mixture-cp integration error across the step should be roughly linear in the step,
  with an extra factor from cp(T) at most. Fourth power is not that.
- **A one-parameter fit works: the loss scales with the sphere's superheat above the
  liquidus** (948 K -> 0 K). That predicts near-zero droplet loss for option C, which is what
  is seen (-0.03 J per droplet early, against -2.6 J in smoke5). The small residual that
  remains grows with the pool, which the cavity superheats (Tmax ~1960 K).
- **The r_b pair points the same way.** With identical droplets, the residual runs -2.15 /
  -2.80 / -3.31 % for r_b 3.0 / 2.0 / 1.3. Option C, with the same arc at r_b 2, sits at
  -0.29 %. So the arc-only error at r_b 2 is at most ~0.3 %, and the r_b dependence has to
  come through the droplets: a tighter arc means the spheres land in hotter liquid and lose
  more.

**Answer: (ii), something else, not a power law in the temperature jump as such.** The data
fit an error carried by superheated liquid metal crossing the moving interface: the hot
sphere, and to a lesser degree the hotter pool it lands in. That is still a temperature-form,
mixture-cp interface error in kind (CLAUDE.md's suspicion), but its driver is the superheat
above T_L at the interface, not the 300 K -> T_d step.

Two points (948 K -> -2.80 %, 0 K -> -0.29 %) cannot distinguish a law linear in superheat
from a steep power of the jump. A third T_inject would: at 2199 K (half the superheat, cavity
333 W), linear-in-superheat predicts about -1.5 % and the jump^4.4 law about -1.0 %. That
would be a 0.1 s cloud test (~4.5 vCPU-h). It is not run and not pre-registered: the user's
call.

### 8.5 cavC-pinned: cavity_anchor_z_m (solver ec0d217, 2026-12-11) and two runs submitted

User, 2026-12-11: two cloud runs, ~42 vCPU-h, both single-variable from option C:
**cavC-pinned** (cavity anchored at z = 0, Ou's flat-surface geometry, reaching the full
h_e = 1.746 mm into the plate instead of ~0.85 mm) and **cavC-klam** (liquid k 304 -> 30.96, Ou
2021 Table 1 laminar; enhanced mu 0.105 kept for stability).

**Code (ec0d217).** The optional key `cavity_anchor_z_m` sets z_s = that value in every column, so
the slab is z_anchor - h .. z_anchor. The surface scan is skipped. It is FATAL if set without
cavity_source. When the key is absent, the code path is unchanged.

Tests (local; production had stopped by then, sec. 21.9 of the setup doc):
- **Clean-environment build + 10 steps at 8 ranks** (`tools/verify_cloud_bundle.sh`): OK. Pinned
  slab: 16.75 mm3 on the mesh (pi r^2 h = 16.72), 100 % metal, 52 columns, 666.50 W.
- **Key absent:** 27/27 fields BIT-IDENTICAL to stage 2 (old binary, option C, 100 steps).
- **Pinned on the flat plate at t = 0:** the same cylinder as tracking. Only cavitySource
  differs, by 2e-20 W/m3 (relative 5e-31); T and every other field are identical.
- **Restart from option C's 0.5 s state (a real deposit), 20 steps, 2 ranks:**

  | | slab centroid z | metal | delivered | closure |
  |---|---|---|---|---|
  | tracking | +0.158 mm | 93.1 % | 666.50 W | 4.6e-12 |
  | pinned   | -0.891 mm | 100.0 % | 666.50 W | 4.6e-12 |

  Pinning moves the heat 1.05 mm deeper, entirely into plate metal.

Bundles `ou7b-cloud-cavC-pinned`, `ou7b-cloud-cavC-klam` (`tools/make_cloud_bundle.py
--commit=ec0d217 --nproc=8`; each differs from `ou7b-cloud-cavC` only in its one input line).
Submitted 2026-12-11 as **jobs 95338 (pinned) and 95339 (klam)**, 8 x highcore regular, estimate
20.8 vCPU-h each (measured 0.15 s/step on 95315/95316/95327). To be read at 0.5 and 0.6 s against
the line d/w = 0.204 + 0.0725 (x - 0.94), x = half-width/r_b: does each move OFF it or slide along it?

### 8.6 Results: cavC-pinned (95338) and cavC-klam (95339), 0.6 s (2026-12-11)

Both runs COMPLETED (21.51 and 21.78 vCPU-h). Each carries exactly its one change, confirmed
in the log:
- **pinned:** "slab PINNED: -0.001746 <= z <= 0 m". The cavity delivered 666.50 of 666.50 W
  at every write, with 52 columns, 208 cells, 100 % metal and closure 2e-13 J at 0.6 s.
- **klam:** "slab tracks the local plate-connected free surface"; poly_kappa_liquid 30.96.

There are no FATAL errors. Shape: `tools/section_shape.py --levels=1745,1585`
(`results/ou7b-cloud-cavC-{pinned,klam}.section_shape*.txt`); the rows are in
`results/ou7b-cloud-sweep.shape_table.txt`.

| case | t | w@1745 | d@1745 | d/w@1745 | x = half/r_b | line | OFFSET | w@1585 | d@1585 | d/w@1585 | A fus@1585 | crown | residual |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| smoke5 | 0.6 | 3.766 | 0.768 | 0.204 | 0.942 | 0.204 | -0.000 | 7.444 | 1.586 | 0.213 | 8.34 | 2.083 | -2.80 % |
| cavC | 0.5 | 3.849 | 0.763 | 0.198 | 0.962 | 0.206 | -0.008 | 7.121 | 1.687 | 0.237 | 8.44 | 1.679 | -0.23 % |
| cavC | 0.6 | 4.060 | 0.845 | 0.208 | 1.015 | 0.209 | -0.001 | 7.523 | 1.767 | 0.235 | 9.59 | 2.042 | -0.29 % |
| **pinned** | 0.5 | 3.488 | 1.000 | **0.287** | 0.872 | 0.199 | **+0.088** | 6.783 | 1.988 | 0.293 | 9.43 | 1.739 | -0.00 % |
| **pinned** | 0.6 | 3.667 | 1.116 | **0.304** | 0.917 | 0.202 | **+0.102** | 7.100 | 2.127 | **0.300** | 10.17 | 2.214 | **-0.04 %** |
| klam | 0.5 | 5.211 | 1.043 | 0.200 | 1.303 | 0.230 | -0.030 | 6.623 | 1.222 | 0.184 | 5.93 | 1.294 | -0.93 % |
| klam | 0.6 | 5.428 | 1.055 | 0.194 | 1.357 | 0.234 | **-0.040** | 7.086 | 1.190 | 0.168 | 6.23 | 1.337 | -1.11 % |

The line is d/w = 0.204 + 0.0725(x - 0.94). The four other r_b = 2 points sit within
0.008 of it.

**cavC-pinned moves OFF the line, UPWARD: +0.10 in d/w at the SAME x, 12x the r_b = 2
scatter, at both times.** It is the first change in this project to move depth and width
in opposite directions at fixed r_b. Against cavC, its only difference:
- **at 1745 K:** width -9.7 %, depth +32 %;
- **at 1585 K:** width 7.523 -> 7.100 (-5.6 %), depth 1.767 -> 2.127 (+20 %), d/w 0.235
  -> 0.300, A fus 9.59 -> 10.17 mm².
- **Energy:** residual -0.04 %, the best of any run so far. Placing the superheat at fixed
  depth also removes the cavC loss.
- **Melting rate** (melt_audit T1585): the 1585 K envelope lays 13.1-13.25 mm² per mm of
  travel over 0.2-0.5 s, against cavC's 14.2 -> 10.2 (falling) and the macrograph's 10.08.
  `results/ou7b-cloud-cavC-pinned.melt_audit.T1585.txt`.

So the depth deficit is about WHERE the droplet enthalpy enters, not how much enters.
Delivering it 1.75 mm under the plate surface, rather than under the deposit's free
surface (which by 0.6 s sits up to ~2 mm above the plate), deepens the pool and narrows
it.

**cavC-klam moves OFF the line in the WRONG direction: -0.04, below it.**
- **At 1745 K:** width +34 %, depth +25 %, so the d/w at 1745 is flat.
- **At 1585 K:** depth FALLS 1.767 -> 1.190, d/w 0.168, and A fus is 6.23 (-35 %).
- The plate peaks at 2190 K, against 1819 K in cavC: liquid k 10x lower traps heat at the top.
- The envelope lays only 6.6-8.1 mm² per mm, and the residual worsens to -1.11 %.
- Laminar k is not the lever. It makes the pool hotter and shallower, the opposite of the
  macrograph.

**What 0.6 s does NOT settle.** Neither run is converged. Against the pre-registered
acceptance criterion (setup doc sec. 23.6), pinned at 0.6 s reads:
- w 7.100 (0.0 %);
- d 2.127 (-24 %);
- d/w 0.300 (-24 %);
- A fus 10.17 (+0.9 %).

Scaling by r_b 2.0's 0.6 -> 1.502 s growth factors (width 1.0446, depth 1.447, area 1.589)
would give:
- w 7.42 (+4.5 %, just over the 4.2 % bar);
- d 3.08 (+10 %, pass);
- d/w 0.415 (pass);
- A fus 16.2 (+60 %, FAIL).

**That projection is ILLUSTRATIVE ONLY.** The factors come from a run without the cavity
and with a different depth mechanism. The fused area is the metric most at risk: production
already reads +34 % at 1.6 s, and pinned adds sub-surface heat. Only a converged pinned run
decides the criterion.

