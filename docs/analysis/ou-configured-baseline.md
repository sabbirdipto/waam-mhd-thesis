# The Ou-configured baseline: what "following Ou" means here

**Written 2026-12-13 (user's specification; every number checked against the files named).** Complete
replication of Ou 2018/2021 is NOT possible. This file states what we copy from Ou, what we cannot copy
and why, and which gaps remain. It defines the 7b baseline that the next runs are compared against.
Current state: `STATUS.md`. History: `ou-fig7-validation-setup.md` sec. 23.x. Errata: `../references/ou-errata.md`.

---

## (a) Why not a replication

**The decisive fact.** `../references/ou-tables-reference.md`, "Not published in either paper":

> `r_b`, the arc radius in Jh (2018 Eq. 4 / 2021 Eq. 6) -- THIS IS THE CALIBRATION TARGET

- Ou's computed sections depend on a radius Ou never prints. Matching Ou's computed curves would mean
  fitting a free parameter to another model's output.
- `ou-feasibility-check.md` (2026-12-06, before any Ou case) diagnosed exactly that failure for Zhao:

  > Zhao failed because the target was a **simulation output** whose governing parameters (`darcy_A`,
  > gas-phase properties, bead width) were never published. There was nothing to converge on.

- The same document's answer stands: **target Ou's EXPERIMENTS (the macrographs), not Ou's simulation.**
- r_b has since been fitted against the 7b macrograph and **falsified**: no r_b reaches the width window
  (setup doc sec. 23.21). Even a perfect copy of the rest of Ou's model would leave this hole.

## (b) The holes: parameters Ou uses but never gives

| # | quantity | Ou | our value | source / status |
|---|---|---|---|---|
| 1 | **r_b**, arc radius (2018 Eq. 4 / 2021 Eq. 6) | never published | 2.0 mm (production). Pre-registered [1, 3] | **falsified as a fit parameter**, sec. 23.21 |
| 2 | **σ_b**, arc-pressure radius (2021 Eq. 8) | never published | σ_p = r_b; σ_j = √2·r_b for the Lorentz current | one-column-radius decision (user, 2026-12-07) |
| 3 | **emissivity ε** | in the symbol list and Assumption 4 only | emS 0.4 / emL 0.1 | [CHOSEN], upstream laserbeamFoam steel tutorial |
| 4 | **surface tension γ** | only dγ/dT (−0.43e-3 N/m·K) | 1.2 N/m | Y&D 1999 Table IV (same dγ/dT), K&B 1995; sensitivity 1.8 / 1.9 |
| 5 | **latent heat, AISI 1040** | not published | not used: the model is all-H13 (H13 L 2.74e5, Ou 2021 Table 1). Run 1 (all-1040) used 2.70e5 [CHOSEN] | `ou-tables-reference.md` |
| 6 | **droplet temperature T_d** | "calculated based on net heat balance [29]", never printed; [29] calculates none | 2673 K, FIXED | Y&D 1999, imported from a 405 A streaming-transfer measurement (Tichelaar); an extrapolation to 200 A |
| 7 | **section location** | never stated (Erratum 16) | fixed midpoint x = +10 mm, planes 9.25-10.75 | setup doc sec. 23.16 |
| 8 | **underside condition** | never stated (Erratum 17) | 4 mm plate, h 8.4 W/m²K to 300 K (near-adiabatic); 25 mm bracket parked | setup doc secs. 23.13-23.14 |
| 9 | **β**, volumetric thermal expansion | **CHECKED: unsourced.** Ou 2021 lists β in its symbol table and uses ρgβ(T − T_L) in Eq. 2, but gives no value (pdftotext of both papers, 2026-12-13) | 1e-4 /K | [CHOSEN], typical liquid steel; buoyancy is "to a much lesser extent" (Ou 2018) |

Also unusable rather than missing: Ou 2021's droplet radius and velocity (0.3 mm, 4.5 m/s, "estimated").
They are spray-regime values at a globular current (Erratum 13), and a 0.3 mm droplet occupies zero cells on
a 0.5 mm mesh. We use K&B 1995 at 200 A: 0.873 mm and 0.575 m/s.

## (c) The structural blocker

- **Ou's model** (Ou 2021 sec. 2.2; `ou-tables-reference.md`): the free surface is a **single-valued
  height function**, placed by surface-energy minimisation.
  - There is **no airborne metal in the domain**.
  - "The volume addition rate from the wire is averaged over time rather than considering individual
    droplets."
  - The droplet heat enters as **S_V**, a time-averaged volumetric source in a cylindrical cavity.
- **laserbeamFoam** is **VOF** (isoAdvector, MULES as fallback) with a resolved argon phase.
  - Its interface is a volume fraction, so it can fold, detach and carry droplets in flight.
  - Mass enters as discrete spheres of liquid metal.
- **These are different classes of model.** No dictionary entry converts one into the other.
- "Ou-configured" therefore means Ou's EQUATIONS and INPUTS inside our VOF solver, with the following
  made as close as the solver allows:
  - the heat source (Eq. 6, projected-area weight);
  - the droplet momentum (Eq. 9, time-averaged pressure);
  - the mass and enthalpy delivery (time-averaged: the step-4 proposal).

## (d) The self-contradictions that make "faithful" undefined

| item | Ou 2018 | Ou 2021 | used |
|---|---|---|---|
| enhanced liquid viscosity, H13 | 105e-3 (×18.4 of 5.7e-3; the other two steels in the same table ×4.63) | "×10" (→ 57e-3) | 2018 (Fig. 7 is a 2018 figure) |
| enhanced liquid k, H13 | 304 (×9.8 of 31.0) | "×8" (→ 248) | 2018 |
| arc efficiency η | 0.67 (unsupported by its citation, Erratum 8) | 0.77 | 0.77; 0.67 run as the pair (sec. 23.17) |
| wire feed for the 7a/8c experiment | 83 (Figs. 3-5), 68 (Fig. 7), 63 (Fig. 8): one experiment, three feeds (Erratum 6) | — | ~97 mm/s from the measured deposit (A_d 13.18 mm²) |

Plus **18** Ou errata in all (`ou-errata.md`; the request said 17, but Erratum 18 was added 2026-12-13).
Where the papers disagree with each other, no single setting is "Ou's".

## (e) Why a successful replication would be a bad outcome

Ou's own computed sections do not match Ou's own macrographs. From the **user's 2026-12-13 remeasurement**
from clean per-panel figure images (not held in the repo; it reproduced Erratum 7 within 1.1 % on the
twelve Fig. 7 computed quantities):

- **width at 5 mm/s: +34 %.** Erratum 7's 300 ppi reading gives +38-39 % (7a = 8c, 9.48-9.50 vs
  6.81-6.88 mm). Either way it is far outside any agreement claim.
- **penetration over-predicted in all six panels.** Consistent with Erratum 7 (by 0.26-0.69 mm). For 7b
  the experimental value is itself a lower bound (Erratum 18).
- **crown under-predicted in all six.** Consistent with Erratum 7's heights: 7a 3.68/3.79, 7b 2.69/2.72,
  7c 2.79/3.04, 8a 2.72/3.20, 8b 3.19/≥3.28, 8c 3.68/3.84.
- **all four metrics within 13 % in only 1 panel of 6.**
  - The 13 % is Ou 2018's own yardstick (its Fig. 6 discussion): "When the calculation is done ignoring convection, the
    width of the pool is 13 % smaller than the experimental value". Ou presents that as the error that
    shows convection matters. Calling it a threshold is our reading.
  - On Erratum 7's numbers, only 8b can pass all four.
  - 7b itself fails on deposit area: +17 % against Erratum 7's 13.1, +13.9 % against the 13.43 we use.

Reproducing Ou's computed sections would reproduce these errors. The target remains the experiment.

## (f) The substrate is NOT a blocker (new finding, 2026-12-13)

Thermal diffusion length over the run:

| material | α = k/(ρ cp) | √(α t) at t = 3.614 s |
|---|---|---|
| near-solidus H13, k 31, ρ 7800, cp 700 (user's numbers) | 5.68e-6 m²/s | **4.53 mm** |
| H13 at 300 K, k 20.6, cp 459 (Ou 2021 polynomials) | 5.75e-6 | 4.56 mm |
| H13 at 1000 K, k 25.9, cp 609 | 5.45e-6 | 4.44 mm |
| AISI 1040, Ou 2018 Table 1 (k 25.3, ρ 7290, cp 696) | 4.98e-6 | 4.24 mm |

**Recomputed: the user's numbers are right**, and robust (4.2-4.6 mm across the plausible properties).

| plate | thickness / diffusion length | reading |
|---|---|---|
| our 4 mm plate | **0.88** | saturates; hence the hot underside, 1577 K 9 mm behind the arc (STATUS sec. 3.2) |
| Ou's simulated slab, 17 mm | 3.75 | semi-infinite |
| our parked 25 mm case | **5.5** | semi-infinite |

- A slab behaves as thermally semi-infinite at about 2-3 diffusion lengths, i.e. 9-14 mm: the
  temperature rise at depth x scales as erfc(x/2√(αt)), which is 0.16 at 2 lengths and 0.03 at 3.
- So **the 25 mm case is already thermally indistinguishable from Ou's 17 mm slab** over a run this short.
- **Ou's 320 × 360 × 17 mm is 272× our 60 × 30 × 4 mm plate by volume.** That ratio is irrelevant, because
  the heat never reaches most of that mass.
- Laterally, our plate edges are about 15 mm from the track (y ±15; x ends 15 mm beyond the track ends),
  i.e. 3.3 diffusion lengths. That is semi-infinite too, though less comfortably.

**One tension to keep in view.** The TARGET experiment was ALSO a 4 mm plate (250 × 150 × 4 mm AISI 1040,
Erratum 11).
- The thick-slab baseline follows Ou's SIMULATION.
- The 4 mm plate follows Ou's EXPERIMENT. With an unpublished underside (Erratum 17), its saturation may
  be physical.
- The 25 mm case is the thick end of the bracket, not a replacement for the experiment's geometry.

## (g) Remaining formulation gaps

| gap | status |
|---|---|
| 25 mm substrate (Ou-like slab) | case parked at 1.0 s, resumable; ~36 h to 3.614 s |
| ~~μ/k closure: Ou 2021 ×10 / ×8 (μ 0.05707, k 248.2) against 2018's ×18.4 / ×9.8~~ | ~~PENDING, after the droplet change~~. **SUPERSEDED 2026-12-13 (user)** by the k-only test in the next row |
| **μ/k closure, re-sourced: liquid k ×9.8 → Y&D-sourced value, μ UNCHANGED** (single variable) | PENDING, after the droplet change. See the note below the table |
| droplet mass + enthalpy time-averaging, as Ou 2021 sec. 2.2 | NEXT. Proposal written (step 4); nothing implemented |
| **droplet enthalpy PLACEMENT: at the surface (ours) vs Ou's sub-surface cylinder, ~49 % of power** (added 2026-12-13, user) | OPEN, a gap in its own right. See the note below the table |
| vaporisation, with accommodation a = 0.05 (Ou 2021) | OFF. Needs Tvap decoupled from recoil in the solver (Ou has the loss, not the recoil) |
| h = 80 W/m²K inside r_b (Ou 2021 sec. 2.1) | not representable: the solver takes one `h_conv_Wm2K` for the metal-gas surface (8) |

**Droplet enthalpy placement (2026-12-13).**
- Ou 2018 App. A, Eq. A1: S_V = H_d/(π h_e r_e²), "distributed uniformly in a cylindrical cavity inside
  the work piece", in the ENERGY equation.
  - r_e = a, the droplet DIAMETER (Eq. A3; K&B: "the radius of the volumetric heat source is equal to the
    droplet diameter"; Y&D Table V: drop radius 0.4 mm, source radius 0.8 mm).
  - h_e = a, by the Erratum 14 floor (the cavity refills between droplets).
  - For our K&B droplet, r_e = h_e = 1.746 mm: V = 16.72 mm³ (~134 cells of 0.5 mm), S_V = 9.86e10 W/m³
    (`cavity-source-design.md` sec. 2).
- H_d = 1648.21 W is **48.6 %** of I U η = 3388.00 W.
- Production delivers all of it at the free surface, as hot spheres. **This placement gap is now the
  leading candidate for the fill-factor failure.**
- Sizing it honestly:
  - The heat that is relocated NET, beyond melting the new metal itself, is the superheat, **666.5 W**
    (19.7 % of power), whichever way the mass enters (`cavity-source-design.md` sec. 6).
  - The other 981.7 W must melt the new metal wherever that metal is created.
- Partly tested already:
  - option C put the 666.5 W in the cylinder, tracking the deposit surface (cloud 95327): no shape change;
  - cavC-pinned anchored it at z = 0 (95338) and moved d/w at 0.6 s **+0.10 off the r_b line**, the only
    input so far to do so (setup doc sec. 23.7).
  - Neither run was converged.
- Yang & DebRoy 1999, using this source at 405 A (streaming transfer), reproduce finger penetration.

**Viscosity and conductivity enhancement: the sourcing (Yang & DebRoy 1999, Ou 2018's own ref. [29]).**
- Y&D compute the turbulent enhancement with a K-ε model at 405 A / 31 V / 5.29 mm/s. Verbatim: "The
  maximum dimensionless viscosity (μt/μ) and thermal conductivity (kt/k) values were found to be 18 and
  4.5, respectively".
  - These are MAXIMA, in the middle of the pool, falling towards a laminar sublayer at the fusion
    boundary.
  - They are TURBULENT-to-molecular ratios: Y&D define μ_eff = μ + μt and k_eff = k + kt, so the
    effective maxima are ×19 and ×5.5.
- Against Ou 2018's assumed constants: μ ×18.4 is close to Y&D's maximum μt/μ = 18. **k ×9.8 exceeds even
  Y&D's maximum effective k (×5.5). So the conductivity is the unsupported one.**
- **The better-sourced single-variable test (user, 2026-12-13):** liquid k ×9.8 → **×4.5** (k_liq 31.0 →
  139.5 W/m·K), μ unchanged. It supersedes the Ou 2021 ×10 / ×8 pair.
- **Flag, for the pre-registration: decide 4.5 vs 5.5 before the run.** ×4.5 is Y&D's kt/k as printed.
  The effective maximum by Y&D's own definition is 1 + 4.5 = **×5.5** (k_liq 170.5). Both are maxima, so a
  pool-average enhancement would be lower still.
- Y&D's condition (405 A, streaming, 1.6 mm wire) is not 7b's (200 A, globular). The ratios are the best
  SOURCED values available, not values for our condition.

