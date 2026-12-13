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
| μ/k closure: Ou 2021 ×10 / ×8 (μ 0.05707, k 248.2) against 2018's ×18.4 / ×9.8 | PENDING, after the droplet change. The earlier plan to run it on the current droplet treatment is superseded |
| droplet mass + enthalpy time-averaging, as Ou 2021 sec. 2.2 | NEXT. Proposal written (step 4); nothing implemented |
| vaporisation, with accommodation a = 0.05 (Ou 2021) | OFF. Needs Tvap decoupled from recoil in the solver (Ou has the loss, not the recoil) |
| h = 80 W/m²K inside r_b (Ou 2021 sec. 2.1) | not representable: the solver takes one `h_conv_Wm2K` for the metal-gas surface (8) |
