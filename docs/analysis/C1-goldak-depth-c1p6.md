# C1: heat-source depth decides whether the substrate holds a liquid pool

**Date:** 2026-12-02. **Case:** `cases/00-tutorials/waam-arc-01-C1-c1p6`
(provenance in its `PROVENANCE.txt`). **Baseline:** `waam-arc-01-G1-gas`.

## The result in one paragraph

Changing one parameter, the Goldak depth semi-axis `c`, from 4.0 mm to
1.6 mm turns an intermittent, mostly mushy surface melt into a liquid pool
that exists in the substrate at every write. Over the same time window,
the melted width at the plate surface grows by 27% and the plate underside
runs about 35 K cooler. The heat input (1113.7 W), its footprint (`a_f`,
`a_r`, `b`), the droplets, the Lorentz force, the mesh and the solver are
all unchanged. In this solver, **how deep the source puts its energy is a
first-order control on the pool, not a fitting detail.**

This is a result about the solver's mechanism. It is not scored against
any external measurement.

## The test

| | G1-gas (baseline) | C1-c1p6 |
|---|---|---|
| `goldak_c_m` | 0.004 | **0.0016** |
| every other input | — | byte-identical to G1, except `endTime` (1.2 → 2.0) and `SOLVER_COMMIT` (see PROVENANCE) |

G1 ends at t = 1.2 s, so the single-variable comparison uses the window
**t = 0.60–1.20 s (31 writes each)**. By t = 0.60 s the arc is 12 mm down the
track and both cases have had a pool for more than 0.4 s.

C1 continues to t = 2.0 s. Its second half is compared with
`waam-arc-01-G2-yopen`, which has `c` = 4.0 mm but also open air side faces.
Over the shared window, G2 and G1 agree to within their own scatter (table
below). The side faces therefore do not move these metrics, and C1 vs G2 at
late times is effectively a test of `c` alone. That last step is an
inference from the 0.60–1.20 s agreement.

## Measurements

Means over every write in the window, with the standard deviation where it
is meaningful. Sources: `results/{G1-gas,C1-c1p6,G2-yopen}.pool_width.*`,
`results/*.pool_stats.*`. The files are listed under Reproduction.

### t = 0.60–1.20 s (single variable: G1 vs C1)

| quantity | G1, c = 4.0 | **C1, c = 1.6** | G2, c = 4.0, open sides |
|---|---|---|---|
| `w fuse`, max over x (mm) | 3.13 ± 0.13 | **3.96 ± 0.14** | 3.15 ± 0.23 |
| writes with liquid in the substrate (`d liq` > 0) | 6 / 31 | **31 / 31** | 8 / 31 |
| writes with `w liq` > 0 at the `w fuse` plane | 5 / 31 | **26 / 31** | 5 / 31 |
| `w liq` at the `w fuse` plane, mean (mm) | 0.12 | **1.52** | 0.14 |
| `d sol`, mushy-zone depth (writes at 0.75 / 1.25 / 1.75 mm) | 0 / 19 / 12 | **5 / 26 / 0** | 0 / 14 / 17 |
| bottom T at t = 1.20 (K) | 740.5 | **704.7** | 742.8 |
| pool cells above solidus, mean | 264 | **345** | 288 |

### t = 1.22–2.00 s (C1 vs G2, 40 writes each)

| quantity | G2, c = 4.0 | **C1, c = 1.6** |
|---|---|---|
| `w fuse`, max over x (mm) | 3.37 ± 0.20 | **4.17 ± 0.11** |
| writes with liquid in the substrate | 10 / 40 | **40 / 40** |
| `w liq` at the `w fuse` plane, mean (mm) | 0.03 | **2.09** |
| `d sol` (writes at 1.25 / 1.75 mm) | 2 / 38 | **40 / 0** |
| bottom T, start → end of window (K) | 743.1 → 753.2 | **705.2 → 711.6** |

## What changed, and why

**1. A sustained liquid pool, where c = 4 mm had only transient melting.**
At c = 4 mm, liquid appears in the substrate in only 19–26% of writes. In
the rest, the only liquid metal is in the deposit or in a droplet in flight
(`d liq` ≤ 0). The surface melt is mushy, and laserbeamFoam applies no
Marangoni drive below the liquidus. At c = 1.6 mm the substrate holds
liquid at all 71 writes from t = 0.60 to 2.00 s, typically two cell layers
deep (`d liq` = 0.75 mm in 55 of 71 writes). This is the qualitative
change: the c = 4 mm case is not a smaller version of the same pool, it is
a different regime.

**2. Wider fusion at the surface.** `w fuse` rises by 0.83 mm (+27%) at
t = 0.60–1.20 s and by 0.80 mm (+24%) at t = 1.22–2.00 s. Both shifts are
four to seven times the write-to-write standard deviation (0.11–0.23 mm).

**3. Shallower mushy zone and a cooler underside.** The depth to the
solidus moves from mostly 1.75 mm to 1.25 mm, i.e. one 0.5 mm cell. The
underside runs 36–42 K cooler, and its climb slows: +6 K over the last
0.8 s in C1 against +10 K in G2.

All three changes follow from where the source puts its energy. The Goldak
depth profile goes as `exp(-3 z²/c²)`. Integrated analytically over the
4 mm plate (the source is renormalised to the target power, per the solver
log line `power 1113.7 W, domain full -> target 1113.7 W`):

| share of the depth distribution | c = 4.0 mm | c = 1.6 mm |
|---|---|---|
| top 0.5 mm (first cell layer) | 24% | **56%** |
| top 1.0 mm | 47% | **87%** |
| below 2.0 mm | 21% | **0.2%** |
| relative peak intensity at z = 0 (∝ 1/c) | 0.25 | **0.625** (2.5×) |

At c = 4 mm, half the arc power is released more than 1 mm into solid
plate, and a fifth of it below 2 mm. That energy conducts away into the
substrate without ever raising the surface above the liquidus, which also
explains the warmer underside. Moving the same power upward is what creates
the liquid pool.

## What this means for the plan

The Goldak source has four shape parameters (`a_f`, `a_r`, `b`, `c`), and
C1 shows that one of them, `c`, decides by itself whether a liquid pool
exists. No measurement constrains `c` directly; it is a free knob with a
first-order effect. Any validation built on it measures how `c` was chosen
as much as it measures the physics.

**This is the empirical justification for moving to Ou's surface-Gaussian
source (Ou 2021, Eq. 6).** That source has no depth distribution: all of
`I·V·η − H_d` enters at the surface, with one radius `r_b` setting the
footprint. It removes the parameter that C1 shows to be controlling, so
the depth of the pool becomes an output of conduction and convection rather
than an input. That makes the planned test meaningful: calibrate `r_b` on
one Ou 2018 condition, then predict the fusion zones at the others.

**The risk C1 also exposes.** Pulling energy toward the surface shortened
the mushy-zone depth by one cell. A pure surface source is the limit of
that trend, so if the solver's downward heat transport (conduction plus
the pool's convection) is too weak, the surface source will under-penetrate.
Ou 2018 Figs. 7–8 are fusion-zone macrographs, so they test depth as well
as width. Read depth first when the Ou runs come in.

## Measurement caveats

- **`d liq` and `d sol` are quantised to the 0.5 mm z-cells.** They are the
  depths of the deepest qualifying cell centre (−0.25, −0.75, ... mm).
  `d liq` = 0.25 means liquid in the top layer only. `d liq` ≤ 0 means no
  liquid below the plate surface; negative values are liquid in the deposit
  or in a droplet above it.
- **`w fuse`** is measured in the substrate layer at z = −0.25 mm, on graded
  y-cells about 0.6 mm wide. The C1–G1 difference is about 1.4 cells, but it
  holds in every comparison and exceeds the write-to-write scatter several
  times over.
- **`pool_width`'s time-series column `w liq max` is mislabelled.** It is the
  liquid width at the x-plane of maximum `w fuse` (`pool_width.py` line 256,
  `best[2]`), not the maximum over planes. The per-plane maximum is larger:
  at t = 2.0 s, C1 reads 1.90 mm in the column and 2.12 mm per plane. The
  tables above use the column and say so.
- **Single writes are droplet-noisy.** A droplet lands about every 33 ms, so
  `T metal` at 1505 K in a row means a droplet in flight. That is why every
  number here is a window statistic.
- **`E kept`** in all files used here is the rev5 definition.

## Reproduction

```
# reconstruct (done 2026-12-02; time dirs are git-ignored)
cd cases/00-tutorials/waam-arc-01-C1-c1p6 && reconstructPar -newTimes   # 0.86-2.0
cd cases/00-tutorials/waam-arc-01-G1-gas  && reconstructPar -newTimes   # 0.02-1.2

# in each case directory
python3 tools/pool_stats_waam.py   > results/<case>.pool_stats.<tag>.txt
python3 tools/pool_width.py        > results/<case>.pool_width.<tag>.txt
python3 tools/bead_profile.py      > results/<case>.bead_summary.<tag>.txt
```

| case | files |
|---|---|
| G1-gas | `G1-gas.pool_stats.1.2s.txt`, `G1-gas.pool_width.1.2s.txt` (full run, 0.02–1.2) |
| C1-c1p6 | `C1-c1p6.{pool_stats,pool_width,bead_summary}.2s.txt` (full run, 0.02–2.0) |
| G2-yopen | `G2-yopen.{pool_stats,pool_width,bead_summary}.2s.txt` (unchanged) |

The window statistics are means over the rows of those files with
t in [0.60, 1.20] and [1.22, 2.00].
