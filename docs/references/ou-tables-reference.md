# Ou 2018 / Ou 2021 — transcribed tables, errata, and what is not published

Transcribed directly from the PDFs. Keep the PDFs in `docs/references/papers/`
(gitignored — see `docs/references/README.md`); this file is the greppable
version so no PDF reader is needed for the numbers.

- Ou, Mukherjee, Knapp, Wei, DebRoy, *Int. J. Heat Mass Transf.* **127** (2018) 1084-1094
- Ou, Knapp, Mukherjee, Wei, DebRoy, *Int. J. Heat Mass Transf.* **167** (2021) 120835

**All errata (1-9) are listed in ONE place: `ou-errata.md`.** Errata 1-4
are also written out in full below, next to the tables they correct.

---

## WHICH PAPER FOR WHICH ALLOY

**H13 -> Ou 2021 Table 1. AISI 1040 substrate -> Ou 2018 Table 1 ONLY.**

Ou 2021 Table 1 contains H13 and Ti-6Al-4V and nothing else (Ti section below). There are no
substrate properties anywhere in the 2021 paper. An earlier version of
CLAUDE.md said "use 2021, not 2018" because of the liquidus/solidus transposition
below; that is right for H13 and impossible for AISI 1040.

---

## ERRATUM 1 - liquidus and solidus are transposed in Ou 2018 Table 1

Ou 2018 Table 1 as printed:

| | AISI 1040 | H13 | ER70S-6 |
|---|---|---|---|
| Liquidus temperature (K) | 1745 | 1585 | 1712 |
| Solidus temperature (K)  | 1800 | 1725 | 1766 |

All three rows place the solidus **above** the liquidus, which is impossible.

Confirmed transposed by three independent checks:

1. **The same paper's own body text.** Sec. 4: "the mushy zone, is bounded by the
   solidus temperature (1585 K) and liquidus temperature (1725 K) isotherms."
   Fig. 9 discussion: "a sudden change in slope between the liquidus (1725 K)
   and solidus (1585 K) temperatures." Fig. 7 caption: "the solidus temperature
   (1585 K) isotherm."
2. **Ou 2021 Table 1**: H13 liquidus 1725 K, solidus 1585 K.
3. **Eq. 12 context**, 2018: "dT_E is the range of equilibrium solidification
   temperatures (140 K for H13)" -- and 1725 - 1585 = 140.

**Therefore AISI 1040 is liquidus 1800 K, solidus 1745 K.** Consistent with a
0.40 %C plain carbon steel.

## ERRATUM 2 - wire feed rate unit, Ou 2021 Table 1

Header reads "Feeding rate (m/s)" with values 86.7 (Ti-6Al-4V) and 64.9 (H13).
Table 3 lists the same numbers under "WFS(mm/s)". The correct unit is **mm/s**.

## ERRATUM 3 - convection coefficient units, Ou 2021 Sec. 2.1

Printed as `hc = 8 W m-2`, `hc = 80 W m-2`, `hc = 8.4 W m-2`. Missing `K-1`.

## ERRATUM 4 - droplet impact pressure, Ou 2021 Eq. 9

As printed:

    Pd = rho * v_d * f_d / (pi * r_d^2) * exp(-2(xb^2 + yb^2)/r_d^2)

Dimensionally: kg m-3 . m s-1 . s-1 . m-2 = kg m-4 s-2. Pressure is kg m-1 s-2.
Off by m-3.

It is dimensionally correct only if `f_d` is a VOLUMETRIC rate rather than a
frequency, in which case the expression reads mass-rate x velocity / area =
momentum flux, which is what an impact pressure should be. The published form
is missing the droplet volume:

    Pd = rho * v_d * (V_d * f_d) / (pi * r_d^2) * exp(...)

**Implement the momentum-flux form, not the printed one.**

---

## H13 tool steel - Ou 2021 Table 1

```
Liquidus                1725        K
Solidus                 1585        K
k_solid(T)              18.39 + 7.52e-3*T       W/m.K
Cp_solid(T)             394.8 + 0.2142*T        J/kg.K
k_liquid                30.96       W/m.K
Cp_liquid               823.96      J/kg.K
Latent heat of fusion   2.74e5      J/kg
Density                 7800        kg/m3
Viscosity               5.7e-3      kg/m.s
dgamma/dT              -0.43e-3     N/m.K
Arc efficiency          0.77
Wire radius             0.6e-3      m
Feeding rate            64.9        mm/s    (see Erratum 2)
Droplet radius          0.3e-3      m    "(estimated)"  -- do NOT use, see below
Droplet velocity        4.5         m/s  "(estimated)"  -- do NOT use, see below
```

Cross-check confirming 2018 and 2021 share one property source: evaluating the
2021 polynomials at the solidus, 1585 K, gives k = 30.31 (2018 prints 30.4) and
Cp = 734.3 (2018 prints 734.3 exactly). 2018's "solid" values are the 2021
polynomials frozen at the solidus.

## AISI 1040 substrate - Ou 2018 Table 1, with Erratum 1 applied

```
Liquidus               1800     K     <- table prints 1745
Solidus                1745     K     <- table prints 1800
k_solid                 25.3    W/m.K
k_liquid                34.0    W/m.K
k_liquid enhanced      253.0    W/m.K
Cp_solid               696.3    J/kg.K
Cp_liquid              700.4    J/kg.K
Density               7290      kg/m3
Viscosity                6.4e-3 kg/m.s
Viscosity enhanced      29.6e-3 kg/m.s
dgamma/dT               -0.40e-3 N/m.K
Arc efficiency           0.67
Latent heat            NOT PUBLISHED  (~2.7e5 J/kg for plain 0.4%C steel;
                                       record as OUR value, not Ou's)
```

## Other model constants, Ou 2021 Sec. 2.1

```
Carman-Kozeny C         1.6e11   N.s.m-4     <- see the Darcy note below
Carman-Kozeny B         1e-10    (numerical regulariser)
hc, metal-gas surface      8     W/m2.K      (natural convection)
hc, within arc radius     80     W/m2.K      (forced, shielding gas)
hc, domain boundary        8.4   W/m2.K
Gas boundary temperature 298     K
Accommodation coeff. a    0.05   (vaporisation recondensation)
Enhancement: k_liquid x 8, viscosity x 10, averaged over the whole pool
Mesh: fine-mesh size 0.4 mm found adequate by convergence study
```

### The Darcy comparison - VERIFIED AGAINST SOURCE 2026-12-06

Ou 2021 Eq. 2 momentum source:

    S = ... - C[(1-f_l)^2 / (f_l^3 + B)] u_j + ...

`UEqn.H` lines 12-14 and 83:

```cpp
DC = DarcyConstantlarge*Foam::pow((1.0 - epsilon1), 2)
   /(Foam::pow(epsilon1, 3) + DarcyConstantsmall);
...
fvm::Sp(DC, U)
```

Same algebraic form term for term. `epsilon1` IS the liquid fraction: `TEqn.H:95`
has `Tcorr = (TLiquidus - TSolidus)*epsilon1 + TSolidus`, the inverse of the
linear f_l(T) ramp, clamped to [0,1] by the enthalpy-porosity update.

Units match exactly:

    solver   dimensionSet(1,-3,-1,0,0)  =  kg.m-3.s-1
    Ou       N.s.m-4 = (kg.m.s-2).s.m-4 =  kg.m-3.s-1

`DarcyConstantsmall` = 1e-12 vs Ou's B = 1e-10; both only prevent division by
zero at f_l = 0, so the difference is immaterial.

**Ou publishes 1.6e11. The solver default is 1.0e6. Factor of 160,000.**

Cheap to test: it enters as `fvm::Sp`, an implicit diagonal sink, so a large
value is numerically stable -- it locks the mush rather than destabilising the
solve. And `createFields.H:1059` already exposes it as a dictionary key:

```cpp
transportProperties.lookupOrDefault<scalar>("darcy_A", 1.0e6)
```

So `darcy_A 1.6e11;` in transportProperties tests it with no recompile.
(CLAUDE.md said this was hardcoded. It was; `tools/patch_darcy_expose.py`
exposed it. The 1e6 is the upstream laserbeamFoam default, not a chosen value.)

---

## Ti-6Al-4V - Ou 2021 Table 1 (added 2026-12-06)

Transcribed from the PDF text layer and checked against the rendered page.

```
Liquidus                1928        K
Solidus                 1878        K
k_solid(T)              1.57 + 1.6e-2*T - 1e-6*T^2      W/m.K
Cp_solid(T)             492.4 + 2.5e-2*T - 4.18e-6*T^2  J/kg.K
k_liquid                34.60       W/m.K
Cp_liquid               831.08      J/kg.K
Latent heat of fusion   2.86e5      J/kg
Density                 4000        kg/m3     (near the liquid value; RT solid ~4400)
Viscosity               4.0e-3      kg/m.s
dgamma/dT              -0.26e-3     N/m.K
Arc efficiency          0.77
Wire radius             0.6e-3      m
Feeding rate            86.7        mm/s    (Erratum 2: printed "m/s")
Droplet radius          0.3e-3      m    "(estimated)"  -- spray-sized, as for H13
Droplet velocity        4.5         m/s  "(estimated)"
```

- **Cp step.** The solid polynomial gives 500 J/kg.K at 300 K and 524.6 at
  the solidus. The liquid is 831.08, a **58% step across the 50 K mushy
  range**.
  - No single poly_cp of degree 1-7 represents it: each is 25-30% wrong at
    the solidus.
  - **RESOLVED 2026-12-06** by two-branch cp in the solver (`28a5eb3`).
    `materials/transportProperties.Ti64` writes both branches exactly.
- **Liquid cp 831.08 and liquid k 34.60 are in neither cited source**
  ([36] Mukherjee 2018 stops at the solidus; [37] is stainless steel).
  This is Erratum 9. Ou's L 2.86e5 differs from [36]'s 2.84e5 (−0.7%,
  immaterial). See `ou-errata.md`.
- **Not published:** substrate material, droplet temperature T_d, surface
  tension, beta, emissivity, electrical conductivity, r_b.

### Ou 2021 Table 3, Ti rows (all 1 hatch / 1 layer except Figs. 15, 17)

```
Fig 7  (Ti64)        150 A  20 V  13.0 mm/s  133.0 mm/s WFS   -- vs Ayed et al. 2020 experiments
Fig 8  (Ti64)        150 A  20 V   5.0 mm/s   87.3 mm/s WFS
Fig 15,17 (Ti64)     150 A  23 V   6.7 mm/s  182.0 mm/s WFS   2 hatch, 2 layer
Fig 16a (Ti64)       200 A  20 V   5.0 mm/s   86.7 mm/s WFS
```

### Fig. 7: the only Ti EXPERIMENT in Ou 2021

Single-track Ti-6Al-4V deposit height and width against travel speed, 5 to
13 mm/s. The experimental points are **Ayed et al. 2020**, ref [33]:
Springer, *Advances in Materials, Mechanics and Manufacturing*, pp. 26-35,
doi 10.1007/978-3-030-24247-3_4. **That paper is NOT in
docs/references/papers.** Its process conditions are therefore known only
through Ou.

Ou's Table 3 lists ONE condition for Fig. 7 (13 mm/s, WFS 133), but the
figure has nine speeds. A mass balance supports WFS 133 for the whole sweep.
This is an inference, not a published value:
- A_d = pi.rw^2.133/U;
- the parabolic-cap area (2/3)wh read from the points follows it within
  -6 to +9% at all nine speeds;
- there is no 8b/8c-style mismatch.

Experimental points, read VISUALLY from the page rendered at 300 ppi, about
±0.15 mm. Plan-grade: re-measure with a script and a blind reading before
using them as a target.

```
U (mm/s)       5     6     7     8     9     10    11    12    13
width (mm)    9.5   8.65  8.13  7.25  7.0   6.56  6.27  6.04  5.97
height (mm)   5.2   4.11  3.98  3.64  3.54  3.63  3.19  3.00  2.87
```

---

## Process conditions - Ou 2018 Table 2

```
                 I(A)      V(V)    speed(mm/s)   WFS(mm/s)   wire(mm)
Experiment       100-200   18-22   5-11.7        63-143      1.2
Figs 3-5         200       22      5             83          1.2
Fig 6            200       22      11.7          133         1.2
Fig 7            200       22      5-11.7        68-143      1.2
Fig 8            100-200   18-22   5             63          1.2
Fig 9a           200       22      5, 11.7       83, 143     1.6
Fig 9b           250       30      10            60          1.6
Fig 10           250       15      8.3           60-100      1.0-1.36
```

Substrate, EXPERIMENTS (Table 2 "Experiment" row; Sec. 3): 250 x 150 x 4 mm
AISI 1040. Deposits 120 mm long.
Substrate, SIMULATIONS (Table 2, last column): 320 x 360 x 17 mm for Figs. 3-8
and 10-12; 400 x 340 x 10 mm for Figs. 9a-b. Material not stated; the Fig. 7
caption contours the H13 solidus (1585 K). The computed halves of Figs. 7-8
are therefore a 17 mm plate set against a 4 mm experiment: Erratum 11
(`ou-errata.md`). (Corrected 2026-12-08; this line used to give only the
experimental plate, as if it were the simulated one.)
Shielding: high-purity argon, 15 L/min.

**Recommended validation target: Fig. 8.** It is the only single-variable sweep --
travel speed fixed at 5 mm/s and wire feed fixed at 63 mm/s, so the deposited
cross-section is constant and only arc power changes. The labelled powers
back-solve to (100 A, 18 V) = 1800 W, (150 A, 20 V) = 3000 W, (200 A, 22 V) =
4400 W. These are gross I*V; at eta = 0.67 the net inputs are 1206 / 2010 / 2948 W.

Fit r_b on one condition, PREDICT the other two.

Caution: the 200 A / 22 V / 5 mm/s condition appears in Table 2 three times with
three different wire feed rates -- 83 (Figs 3-5), 68 (Fig. 7 row, inferred from
its range), 63 (Fig. 8 row). Use 63 when targeting Fig. 8 and say so.

**SUPERSEDED 2026-12-06 — Erratum 5.** The Fig. 8 macrographs show 63 mm/s
holds for 8a only; 8b and 8c deposits imply 89–108 and 94–100 mm/s. Fig. 7a
and Fig. 8c are the same photograph. Use the measured per-condition wf:
`docs/analysis/ou-fig8-deposit-areas.md`.

## Process conditions - Ou 2021 Tables 2 and 3

Experiments (Table 2): 100 mm long, 5 hatches, 1 and 2 layers, H13 wire on
250 x 150 x 4 mm AISI 1040. All six samples 150 A, 23 V, 6.7 mm/s, hatch
spacing 4.67 / 5.44 / 6.22 mm. Contact tip to workpiece 10 mm. Argon 15 L/min.

Simulations (Table 3), selected rows:
```
Fig 5        H13   200 A  20 V   5.0 mm/s   64.9 mm/s WFS   1 hatch  1 layer
Fig 6        H13   200 A  22 V   8.3 mm/s  203.7 mm/s WFS   1 hatch  1 layer
Fig 8        H13   150 A  20 V   5.0 mm/s   64.3 mm/s WFS   1 hatch  1 layer
Fig 9        H13   200 A  20 V   6.7 mm/s  132.0 mm/s WFS   1 hatch  1 layer
Figs 10-12   H13   150 A  23 V   6.7 mm/s  132.0 mm/s WFS   5 hatch  3 layer
```

---

## Do NOT inherit Ou 2021's droplet parameters

2021 Table 1 lists droplet radius 0.3e-3 m against a wire radius of 0.6e-3 m.
A droplet of half the wire radius has 1/8 the volume per unit length, implying
~630 Hz at 63 mm/s feed -- spray-transfer frequency.

Ou 2018 Assumption 3 states the opposite: "Because the arc current in the WAAM
process is higher than 100 A, metal transfer mode is assumed to be globular-type."

2021 marks both droplet numbers "(estimated)" and identifies them as the source
of its own error, Sec. 4.2:

> "The main difference between the simulations and experiments is the penetration
> depth of the molten pool. This is likely a consequence of having to use assumed
> droplet parameters due to unavailability of experimentally measured droplet
> parameters for this particular material and process parameter combination. In
> this case, approximation of the droplet parameters overpredicted the depth of
> the fusion zone."

Read that as: **Ou's 0.3 mm / 4.5 m/s pair is a self-consistent SPRAY droplet.
The contradiction is with their own stated globular assumption, not within the
arithmetic.**

**Consequences for validation:** target deposit width and height; treat Ou's
penetration depth as a soft target, because Ou identifies it as wrong. Derive
droplet radius and velocity from Kumar & Bhaduri (1995) per
`docs/analysis/droplet-model-derivation.md` -- 2018 Assumption 3 cites exactly
that paper for droplet velocity, so the K&B derivation is *more* faithful to Ou
than copying 2021's estimate.

### How big is Ou's droplet error, really

Not 64x. Kinetic energy is (1/2)mv^2 and the masses do not hold fixed -- Ou's
0.3 mm droplet is 1/28 the volume of a 0.917 mm one:

```
m_Ou      = 7800 x (4/3)pi(0.3e-3)^3   = 8.83e-7 kg
m_derived = 7800 x (4/3)pi(0.917e-3)^3 = 2.52e-5 kg

KE_Ou      = 0.5 x 8.83e-7 x 4.5^2   = 8.94e-6 J
KE_derived = 0.5 x 2.52e-5 x 0.711^2 = 6.37e-6 J      ratio 1.40
```

Per droplet the kinetic energies are within 40% of each other. The 64x figure is
the ratio of v^2 alone, which equals the KE ratio only if the masses match.

Through the cavity-depth formula (2018 Eq. A10), with gamma = 1.2 N/m (an
assumption -- Ou never publishes surface tension):

```
h_c = -2g/(a.rho.g) + sqrt[ (2g/(a.rho.g))^2 + a.v_d^2/(6g) ]

Ou       a = 0.600 mm, v = 4.500 m/s  ->  h_c = 1.94  mm
derived  a = 1.834 mm, v = 0.711 m/s  ->  h_c = 0.454 mm      ratio 4.3x
```

In the small-velocity limit this collapses to `h_c ~ a^2.rho.v^2/(24.gamma)`, so
cavity depth goes as (a.v)^2 and Ou's smaller `a` partly cancels its larger `v`.

**4.3x on penetration, not 64x.** Still large, still the right direction to
explain Ou's own Sec. 4.2 admission -- but the magnitude matters if it is quoted.

OPEN: before asserting a velocity erratum against Ou, re-run Kumar & Bhaduri
(a) INCLUDING the plasma-drag gain, K&B Eqs. 20-22, which is what 2018
Assumption 3 says they used, and (b) at OU's conditions (200 A, 1.2 mm wire,
63 mm/s feed), not ours. Drag acceleration goes as area/mass ~ 1/R, so Ou's
smaller droplet should accelerate HARDER than ours, not less.

### Droplet resolution at Ou's conditions - a strategic problem

Volume rate `pi.r_w^2.w_f` = 71.25 mm3/s at Ou's 0.6 mm wire radius and
63 mm/s feed. Frequency is that over droplet volume; spacing is U/f.

```
                              f (Hz)   spacing = U/f
Zhao, nominal 30 Hz, 20 mm/s    30       0.667 mm    resolvable on 0.5 mm
Zhao, derived 53 Hz, 20 mm/s    53       0.377 mm    marginal
Ou Fig. 8, R_d = 0.917, 5 mm/s  22       0.226 mm    sub-cell
Ou Fig. 8, R_d = 0.6,   5 mm/s  79       0.064 mm    hopeless
```

Ou travels four times slower than Zhao, so droplet spacing is four times
tighter. **At Ou's conditions discrete droplets are not resolvable on any mesh
we can afford.**

Ou does not resolve them. 2021 Sec. 2.2: "the volume addition rate from the wire
is averaged over time rather than considering individual droplets." The droplet
heat enters as S_V, a time-averaged source in a cylindrical cavity, and the free
surface is a single-valued height function with no airborne metal in the domain
at all.

**DECISION NEEDED:** if we resolve droplets during the Ou validation we are not
running Ou's model, and any mismatch could come from the heat source or from the
droplets. Time-averaging for the validation cases and switching discrete droplets
back on for Phase 3 would isolate the variable. Not yet decided.

---

## Arc efficiency - SETTLED 2026-12-06 (Erratum 8)

2018 gives eta = 0.67 for H13 and for AISI 1040, crediting Haelsig et al.
calorimetry. 2021 gives eta = 0.77 for H13 and Ti-6Al-4V, citing nothing for the
change. Same group, same rig, same alloy, unexplained.

**0.67 is below every plate efficiency Häelsig measured (Erratum 8).** Ti:
eta = 0.77, with 0.70 and 0.86 as the sensitivity pair (Häelsig's measured
band). The parked steel validation keeps 0.67 as Ou 2018's own value,
flagged. See `../analysis/eta-haelsig-decision.md`.

## Not published in either paper

- `r_b`, the arc radius in Jh (2018 Eq. 4 / 2021 Eq. 6) -- THIS IS THE CALIBRATION TARGET
- `sigma_b`, the arc-pressure standard deviation in 2021 Eq. 8
- emissivity `epsilon`
- surface tension `gamma` (only its temperature derivative is given)
- latent heat of fusion for AISI 1040
- droplet temperature `T_d` (Ou says "calculated based on net heat balance
  [29]", never printed). **CORRECTION 2026-12-06:** [29], Yang & DebRoy 1999,
  calculates no T_d; it imports ~2673 K (2050 kJ/kg) from a measurement at
  405 A. See `docs/analysis/ou-droplet-temperature-and-budget.md`.

---

## Heat-source note: Ou's A/V is a PROJECTED area, not a true one

Ou 2021 symbol list: "A -- Top-surface area of control volume". Eq. 5 applies the
surface flux as `Jh * A / V`. For a Cartesian cell containing the surface,
A = dx*dy and V = dx*dy*dz, so A/V = 1/dz. The power delivered to a column is
`Jh * dx * dy` REGARDLESS of how tilted the interface inside it is.

A CSF implementation using `|grad alpha|` integrates to TRUE SURFACE AREA
instead. The two agree for a flat plate and diverge everywhere else:

- tilted bead flank or crater wall: `|grad alpha|` over-delivers by 1/cos(theta)
- a droplet in flight: `|grad alpha|` gives 4*pi*R^2, the whole sphere, including
  the bottom hemisphere which cannot see the arc

The faithful CSF weight is

    w = max(-d(alpha)/dz, 0)

because along any vertical line through a single-valued surface,
`integral of -d(alpha)/dz dz = alpha(bottom) - alpha(top) = 1`, so integrating
over a column returns its projected area -- exactly Ou's `A`. For a sphere it
returns pi*R^2, the shadow. The max(...,0) clips downward-facing surfaces.

This replaces the `arc_q_zmax_m` height gate, which cannot work: droplets spawn
0.5 mm above existing metal, so spawn height tracks the bead crown and no fixed
z separates droplet from pool.
