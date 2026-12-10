# Droplet model: deriving radius, velocity and frequency from process parameters

**Date:** 2026-12-02. Sources: Kumar & Bhaduri, *Metall. Mater. Trans. B* **26B** (1995)
611–624 [K&B]; Yang & DebRoy, *Metall. Mater. Trans. B* **30B** (1999) 483–493 [Y&D];
Ou et al., *Int. J. Heat Mass Transfer* **127** (2018) 1084–1094 and **167** (2021)
120835; Zhao et al., *Weld. World* **65** (2021) 1571–1590.

Working script: `tools/droplet_params.py` (to be written from this document).

---

## 0. The problem this fixes

`constant/caseParameters` currently carries:

```
droplet_radius_m       0.001105;   // Zhao Eq. 30 from the wire feed
droplet_v_impact_m_s   0.9;        // measured after separation, not fed
```

**The velocity is the wrong physical quantity.** Zhao §4.1, verbatim:

> "the maximum flow velocity **within** droplet reaches 0.9 m/s after droplet
> separation, which will have a significant effect on the fluid flow in the
> molten pool."

0.9 m/s is the **internal circulation velocity inside the droplet** at pinch-off.
It is not a translational impact speed. The same paragraph gives the translational
figure separately — *"the velocity of droplet is small, about 0.3 m/s"* — before
necking. The speed at which the droplet strikes the pool is never published.

Two consequences:

1. The number is **an output of Zhao's simulation**, so using it as an input is
   circular. It cannot be carried to a different paper, a different alloy, or to
   the MHD cases where no reference simulation exists.
2. It is the wrong quantity even for Zhao's own conditions.

The radius is on firmer ground — Zhao Eq. 30 is a published correlation — but it
needs the droplet frequency `f_d = 30 Hz` as an input, which is itself a measured
quantity he does not derive. See §6.

---

## 1. The chain

Everything below reduces to: **current, voltage, wire radius, wire feed rate,
surface tension, density, arc length, arc radius.** No simulation output anywhere.

```
    I, R_w, gamma, R_arc  --[K&B Eqs. 4-7]-->   R_d        drop radius
    I, R_w, gamma, rho    --[K&B Eq. 19]-->     v_detach   velocity at detachment
    R_d, rho, L_a         --[K&B Eqs. 20-22]--> v_pool     velocity at the pool
    R_w, w_f, R_d         --[Ou Eq. A13]-->     D          transfer frequency
```

### 1.1 Drop radius — K&B Eqs. [3]–[7]

A liquid cylinder of radius R is unstable to a perturbation of wavelength

```
    lambda = 2 pi R_w / sqrt( 1 + mu0 I^2 / (2 pi^2 R gamma) )            [4]
```

(Eq. [3] with Kim & Eagar's modification: `R` in the numerator replaced by the
wire radius `R_w`.) Kim & Eagar further assume the most probable wavelength is

```
    lambda_p = lambda / 0.696                                             [7]
    pi R^2 lambda_p = (4/3) pi R_d^3                                      [5]
    R_d = 2R                                                              [6]
```

Substituting [6] into [5] gives `lambda_p = (16/3) R_d`, so the three collapse to
one implicit equation:

```
    3.712 * R_d * sqrt( 1 + mu0 I^2 / (2 pi^2 R gamma) ) = 2 pi R_w
```

solvable by bisection.

### 1.2 Detachment velocity — K&B Eqs. [16]–[19]

The Static Force Balance Theory (SFBT) postulates detachment when the detaching
forces exceed the retaining force:

```
    F_g     = (4/3) pi R_d^3 rho g                                        [8]
    F_em    = mu0 I^2 / (4 pi) * [ ln(R_d sin th / R_A)
                                   - (1/4 + 1/(1-cos th))
                                   + ln(2/(1+cos th))/(1-cos th)^2 ]      [9]
    F_d     = C_ds (1 - R_w^2/(2 R_d^2)) (rho_g v_g^2 / 2) pi R_d^2      [10]
    F_gamma = 2 pi R_w gamma                                              [11]
```

Integrating the equation of motion over the detachment interval gives, for SFBT:

```
    m (v_d^i - v_d^0) = (1/psi) (pi R_w^2 / I) sqrt(rho/mu0)
                        [ F_g + F_d + mu0 I^2/(4 pi) - (4/3) pi R_w gamma ]   [19]
```

Waszink & Piena report that **v_d^0 = 0** gives satisfactory results, so
`v_detach = RHS / m`.

**Note Eq. [19] does not use Eq. [9].** It substitutes `mu0 I^2/(4 pi)` for F_em
directly, which sidesteps the anode-spot radius `R_A` — a quantity K&B never give
a value for. It also uses `(4/3) pi R_w gamma` where Eq. [11] has `2 pi R_w gamma`.
Both substitutions are in the printed equation; they are not transcription errors
on our part, but they are not explained either.

Dimensional check: `(pi R_w^2 / I) sqrt(rho/mu0)` has units of seconds, times force
gives momentum. `psi` is dimensionless.

### 1.3 Gain in the plasma — K&B Eqs. [20]–[22]

After detachment the drop crosses the arc and is accelerated by plasma drag:

```
    F   = C_ds (rho_g v_g^2 / 2) pi R_d^2                                [20]
    a_d = F / m                                                          [21]
    v_d = sqrt( v_detach^2 + 2 a_d L_a )                                 [22]
```

We add gravity to `a_d`, which K&B omit; it is a 10-20% effect at these radii.

### 1.4 Frequency — Ou Eq. [A13]

```
    D = pi R_w^2 w_f / ( (1/6) pi a^3 ),      a = 2 R_d
```

i.e. volume conservation: wire volume rate divided by droplet volume.

---

## 2. Two ambiguities, resolved from K&B Table I

Both were blocking, and both are in a table the OCR mangles badly.

**`R` in the denominator of Eq. [4] is the ARC HEAT INPUT radius, not the drop or
wire radius.** K&B's nomenclature: *"R  effective radius of heat input through the
arc, signifying the area under which more than 95 pct of arc heat input is
falling."* Table I gives **R = 6 mm**.

**`psi` = 0.10.** Listed in Table I as `qJ = 0.10` after OCR. The nomenclature
calls it *"a dimensionless constant"* with no further explanation.

Full Table I (mild steel, K&B):

| | |
|---|---|
| rho | 7200 kg/m³ |
| gamma | 1.2 N/m |
| C_ds | 0.44 |
| rho_g | **0.06 kg/m³** |
| v_g | 100 m/s |
| theta | 150° |
| psi | **0.10** |
| R | **6 mm** |
| L_a | 5 mm (assumed) |
| eta | 60 pct |

**`rho_g = 0.06` confirms errata 9 against Zhao.** Zhao Eq. 20 prints
rho_f = 6e-6 kg/m³ for the plasma drag density. The value is 6e-2, and this is
where it comes from. At the printed value Zhao's plasma drag is five orders too
small and effectively absent.

---

## 3. Validation: the radius chain reproduces K&B's own Table III

K&B Table III gives volumetric heat source dimensions for two welds. The "Radius"
column under PIT is the drop radius.

| | computed R_d | K&B Table III | error |
|---|---|---|---|
| Weld A, 320 A, 1.6 mm wire | 0.981 mm | 0.82 mm | +20% |
| **Weld B, 280 A, 1.6 mm wire** | **1.041 mm** | **1.01 mm** | **+3%** |

Weld B agrees to 3%. Weld A is worse; the two welds differ in shielding gas
(Ar+15%CO2 vs Ar+10%CO2) which changes gamma, and we used 1.2 N/m for both.

**The radius branch is validated. The velocity branch is not** — see §7.

---

## 4. A result that falls out: the transfer-mode transition current

Eq. [19]'s bracket is `F_g + F_d + F_em - F_gamma`. Both `F_em = mu0 I^2/(4 pi)`
and `F_gamma = (4/3) pi R_w gamma` are **independent of R_d**, while `F_g ~ R_d^3`
and `F_d ~ R_d^2` grow with it. So there is a threshold current at which the
electromagnetic pinch alone overcomes surface tension:

```
    I* = sqrt( (4/3) pi R_w gamma / 1e-7 )
```

| | wire | gamma | **I*** | operating I | predicted mode |
|---|---|---|---|---|---|
| Zhao | 1.2 mm Al-5Mg | 0.85 | **146 A** | 135 A | below -> **globular** |
| Ou | 1.2 mm H13 | 1.2 | **174 A** | 150 / 200 A | 150 globular, **200 above** |
| K&B | 1.6 mm steel | 1.2 | **201 A** | 280 / 320 A | above -> streaming |
| Y&D | 3.2 mm steel | 1.2 | **284 A** | 405 A | above -> streaming |

Checked against what each paper states:

- **Zhao §5: "mode of droplet is globular."** 135 A against I* = 146 A. **Confirmed.**
- **Y&D: "subthreshold (<200 A), globular (200 to 250), streaming (>250)."** Their
  405 A against I* = 284 A is streaming, and they say so. **Consistent.**
- K&B apply PIT at 280 and 320 A, both above I* = 201 A. **Consistent.**
- **Ou 2018 Assumption 3** asserts globular *"because the arc current in the WAAM
  process is higher than 100 A"*. At 150 A that holds (I* = 174 A); **at 200 A it
  does not.** Their Fig. 6 validation case is 200 A.

This also explains why the two radius theories disagree. Below I* the drop must
**grow** until `F_g + F_d` closes the gap to `F_gamma - F_em`; above I* it detaches
as soon as the pinch instability develops. The smaller radius wins, because that
drop forms first:

| | R_d (PIT, Eqs. 4-7) | R_d (SFBT, Eq. 19 bracket = 0) | governing |
|---|---|---|---|
| Zhao 135 A | 0.917 mm | 0.873 mm | SFBT marginally |
| Ou 150 A | 0.928 mm | 1.056 mm | PIT |
| Ou 200 A | 0.873 mm | — (no root; F_em > F_gamma) | immediate |
| K&B 280 A | 1.041 mm | — | immediate |

**This threshold is our own algebra on their Eq. [19].** It is not stated in K&B,
Ou, Y&D or Zhao. It reproduces four independent mode classifications, which is
encouraging, but it has not been tested against a controlled experiment.

---

## 5. Results

Full chain, `psi = 0.10`, `R = 6 mm`, `L_a = 5 mm`, `v_detach^0 = 0`:

| case | R_d mm | F_g N | F_d N | F_em N | F_gam N | v_det | **v_pool** |
|---|---|---|---|---|---|---|---|
| K&B Weld A 320 A | 0.981 | 2.79e-4 | 2.66e-4 | 1.02e-2 | 4.02e-3 | 1.13 | **1.23** |
| K&B Weld B 280 A | 1.041 | 3.33e-4 | 3.16e-4 | 7.84e-3 | 4.02e-3 | 0.71 | **0.86** |
| Y&D 405 A | 1.730 | 1.53e-3 | 7.11e-4 | 1.64e-2 | 8.04e-3 | 1.02 | **1.10** |
| **Zhao 135 A Al-5Mg** | **0.917** | 8.39e-5 | 2.74e-4 | 1.82e-3 | 2.14e-3 | 0.02 | **0.71** |
| Ou 200 A H13 | 0.873 | 2.13e-4 | 2.41e-4 | 4.00e-3 | 3.02e-3 | 0.29 | **0.57** |
| Ou 150 A H13 | 0.928 | 2.56e-4 | 2.82e-4 | 2.25e-3 | 3.02e-3 | -0.05 | **0.49** |

Note F_em dominates in every case, 4-40x the drag. Our earlier estimate using
only Eqs. [20]-[22] (drag alone, 0.66 m/s for Zhao) happened to land close for
Zhao because his detachment velocity is near zero, but it is wrong in general.

### What changes in the Zhao case

| | current | derived |
|---|---|---|
| `droplet_radius_m` | 0.001105 | **0.000917** |
| `droplet_v_impact_m_s` | 0.9 | **0.711** |
| impulse time 2R/v | 2.04 ms | 2.58 ms |
| impact force | 3.78 mN | 2.36 mN |
| **peak impact pressure** | **1431 Pa** | **894 Pa** |

For scale, arc pressure is 227.8 Pa. **The droplet impact is still the largest
mechanical term in the model**, but 1.6x less so.

This bears on three measured results that were never explained: the 5.2x pool
velocity modulation at droplet arrival, the 51% ripple, and the 1.97 mm per-side
creep. All three would be smaller with a correctly scaled impact.

---

## 6. The frequency coupling, which is a problem

Radius and frequency are not independent — Ou Eq. [A13] ties them through volume
conservation. Changing the radius changes the frequency:

| source | R_d | D | spacing at 20 mm/s |
|---|---|---|---|
| Zhao Eq. 30, f_d = 30 Hz assumed | 1.105 mm | 30.0 Hz | 0.666 mm |
| K&B PIT | 0.917 mm | **52.6 Hz** | 0.380 mm |
| K&B SFBT | 0.873 mm | **60.9 Hz** | 0.328 mm |

**Zhao's 30 Hz and K&B's radius are mutually inconsistent.** Zhao's Eq. 30 takes
f_d = 30 Hz as given and returns 1.105 mm; K&B derive 0.917 mm from the force
balance, which implies 52.6 Hz for the same wire feed.

Adopting the derived radius therefore means adopting ~53 Hz, which changes:

- droplets per pool residence `N_d` from 8 to 14 — further into the time-averaged
  regime, where droplet discreteness matters less
- droplet spacing from 0.67 mm (1.3 cells at 0.5 mm) to 0.38 mm (0.76 cells) —
  **below one cell**, so discrete injection starts to lose meaning on this mesh

That second point is material for the MHD work: at 0.38 mm spacing the injector
degrades toward a continuous source whether or not we choose that.

**Unresolved.** Zhao's 30 Hz may be measured, in which case his radius is right
and K&B's correlation does not transfer to aluminium. Zhao does not say.

---

## 7. What is NOT validated

**The velocity branch does not reproduce Y&D's 5.5 m/s.** We get 1.10 m/s at their
405 A. Y&D say their value was *"extrapolated from the reported droplet
velocities[33] at relatively lower currents (232 to 300 A)"*, so it is not a
computed value either, and 405 A is well into streaming where the SFBT assumption
fails. But the disagreement is 5x and we cannot account for it.

**Ou's 4.5 m/s is reproduced, not contradicted — RETRACTED erratum (2026-12-06).**
An earlier revision of this section called Ou's 4.5 m/s unsupported, because the
K&B chain gave 0.49–0.57 m/s at Ou's 150/200 A. That calculation did include the
plasma-drag gain (Eqs. 20–22) and did use Ou's current and wire (1.2 mm), but it
used **K&B's** drop radius (0.873–0.928 mm, §1.1), not **Ou's own** r_d = 0.3 mm.
Eq. [19] gives v_detach = RHS/m with m ∝ R_d³, so the radius dominates. Rerun at
Ou's radius (rho 7800, gamma 1.2, the sec. 2 constants, L_a = 5 mm; the wire feed,
63 mm/s, does not enter the velocity):

| Ou 200 A, 1.2 mm wire | R_d | v_detach | a_d (drag + g) | **v_pool** |
|---|---|---|---|---|
| K&B radius (the old row, sec. 5) | 0.873 mm | 0.295 | 24.4 m/s² | 0.575 m/s |
| **Ou's radius** | **0.300 mm** | **4.825** | 52.1 m/s² | **4.88 m/s** |

4.88 m/s against Ou's 4.5 m/s: an 8% difference, which is within the spread of
the unknowns. Detachment dominates (v_detach = 4.83 m/s); the gain in the plasma
adds 0.05 m/s. **There is no velocity erratum against Ou.** What remains open is
the radius:

- r_d = 0.3 mm is **smaller than the wire radius** (0.6 mm). Eq. [10]'s factor
  (1 − R_w²/2R_d²) is then negative, so K&B's detachment drag is outside its
  domain (it is small here: −3.7e-5 N against F_em = 4.0e-3 N).
- At 63 mm/s feed, Ou Eq. [A13] gives D = **630 Hz** for r_d = 0.3 mm (26 Hz for
  the K&B radius). 630 Hz from a 1.2 mm wire is spray transfer, not the globular
  mode Ou's Assumption 3 asserts.
  **UPGRADED to a sourced erratum (2026-12-10): `ou-errata.md` #13.** K&B 1995 p. 611,
  Ou's own cited source: globular at 200-250 A, spray above 250 A; finger penetration
  is the spray signature. Ou 2021's 0.3 mm / 4.5 m/s are spray values at a globular
  current (967 Hz at the 7b feed).
- At 150 A (below I* = 174 A, sec. 4) the same chain at r_d = 0.3 mm gives a
  **negative** v_detach: the drop does not detach. If Ou used 4.5 m/s at 150 A,
  it is not from this chain.

**The kinetic-energy figure in the earlier revision was also wrong.** It squared
the 8x velocity ratio as if the mass were fixed. Ou's 0.3 mm droplet has 1/28 the
volume of a 0.917 mm one, so per-droplet KE, ½mv², differs by:

| Ou droplet (0.3 mm, 4.5 m/s) vs | KE ratio |
|---|---|
| Zhao-derived droplet (0.917 mm, 0.711 m/s), same density | 1.40x |
| the same, with densities (7800 vs 2650 kg/m³) | 4.1x |
| K&B at Ou's own 200 A (0.873 mm, 0.575 m/s) | 2.5x |

The resulting cavity-depth difference through Eq. [A10] has not been checked
here (Eq. A10 is not transcribed in this document).

Script: the chain above as run, pending `tools/droplet_params.py`.

**Arc length is assumed, not measured.** K&B take L_a = 5 mm; Zhao never states
it; Ou give CTWD = 10 mm, which includes the wire extension, so the arc is
shorter. Since v_pool ~ sqrt(L_a):

| L_a | v_pool, Zhao conditions |
|---|---|
| 3 mm | 0.551 m/s |
| 4 mm | 0.636 |
| **5 mm** | **0.711** |
| 6 mm | 0.779 |
| 8 mm | 0.900 |

A 3-8 mm range spans 0.55-0.90 m/s. **Quote the sensitivity, not a single value.**
That 0.9 at 8 mm coincides numerically with Zhao's internal circulation figure;
this is a coincidence and should not be used to justify the old input.

**`psi = 0.10` is unexplained.** K&B call it "a dimensionless constant" and give
no derivation. v_detach scales as 1/psi, so it sets the detachment velocity
directly. We cannot check it independently.

**`R = 6 mm` is K&B's own arc**, not a universal constant, and R_d depends on it.
For a different torch it would differ.

---

## 8. Implementation

Write `tools/droplet_params.py` exposing one function:

```python
droplet_params(I, V, R_w, w_f, gamma, rho, L_a=5e-3, R_arc=6e-3, psi=0.10)
    -> dict(R_d, v_pool, D, mode, I_star, v_detach, a_d)
```

and have `make_waam_case.py` call it rather than carrying hardcoded values, so the
droplet tracks whatever current and wire the case specifies. Print the mode and
I* in the build banner alongside the arc power, the same way the Goldak and kappa
gates are printed.

Keep the existing keys as explicit overrides, so a case can pin Zhao's 1.105 mm /
0.9 m/s for a back-comparison against the A1'/A2/M/G series, which were all run
with those values.

**Do not rerun the existing series.** Every run from A1' onward used
R_d = 1.105 mm and v = 0.9 m/s; they remain internally comparable. The derived
values apply from the next case forward and should be introduced as a labelled
change, with one back-to-back pair to measure what it moves.
