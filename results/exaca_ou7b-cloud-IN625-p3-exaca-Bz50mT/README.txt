ExaCA input from OpenFOAM case ou7b-cloud-IN625-p3-exaca-Bz50mT
==========================================================

FILES
  exaca_ou7b-cloud-IN625-p3-exaca-Bz50mT.csv   ExaCA temperature file: x,y,z,tm,tl,cr
  gr_ou7b-cloud-IN625-p3-exaca-Bz50mT.csv      solidification map:    x,y,z,tl,cr,G,R

UNITS            x,y,z m | tm,tl s | cr K/s | G K/m | R = cr/G m/s

GRID             regular, spacing 500 um. Points are cell centres at
                 (k + 1/2) * 0.5 mm, snapped to that lattice (raw solver centres
                 differ by at most 20.0 nm). Only the uniform core of the mesh
                 is exported (Ou MESH_V2 (x -20..40, y -15..15, z -4..12 mm)).
                 Rows sorted by position, then time: a cell that melted more
                 than once has consecutive rows in chronological order.
                 ExaCA needs temperature data AT THE CA CELL SIZE: this 0.5 mm
                 data must be resampled first (no resampler in this project).

COORDINATES      z = 0 is the top of the plate (a cell FACE: plate cells have
                 centres z <= -0.25 mm, deposit cells z >= +0.25 mm; set
                 BaseplateTopZ explicitly). +z is the build direction, y = 0 the
                 bead centreline. The torch starts at x = -5 mm at t = 0
                 and travels +x at 8.3 mm/s.

DEFINITIONS      liquid metal : metal fraction > 0.5 and T >= 1623.15 K (liquidus)
                 tm : time the cell became liquid metal. Interpolated liquidus
                      crossing if it melted in place; arrival time if metal
                      arrived already molten (droplet)
                 tl : time it cooled back through the liquidus, interpolated
                 cr : 10 K / (time taken to cool from 1623.15 K to 1613.15 K),
                      the mean cooling rate over the first 10 K of undercooling.
                      A dip below the liquidus that re-melts before 1613.15 K
                      does not count as solidification.
                 G  : |grad T| at tl (unreliable at the free surface, where the
                      neighbouring cell is gas)
                 Recorded every solver time step (~1e-5 s), not from snapshots.
                 A cell that reached the mushy range (1563.15-1623.15 K) but never the
                 liquidus has NO event (ExaCA will treat it as never melted).

MATERIAL         Solidus 1563.15 K, liquidus 1623.15 K, freezing range 60 K
                 (ExaCA's freezing_range only sets the run length).

PROCESS          arc current 200 A, voltage 22 V, efficiency 0.77,
                 travel 0.0083 m/s, torch start x = -0.005 m,
                 current solved: true, applied field B = (0 0 0.05) T.

SUMMARY
case ou7b-cloud-IN625-p3-exaca-Bz50mT
  metal TS 1563.15 K, TL 1623.15 K (recorder TL 1623.15 K); core: Ou MESH_V2 (x -20..40, y -15..15, z -4..12 mm)
  4 file(s), 1322 raw events, 0 malformed lines
  dropped: 0 with unknown tm (restart), 0 outside the uniform core
  kept   : 1322 events in 1270 cells (36 cells melted more than once)
  lattice: worst raw offset 4.00e-05 cells (snapped; tolerance 0.001)
  tl <= tm: 0   (must be 0)
  domain (cell centres) mm: x -7.75..13.75  y -4.75..5.25  z -1.25..2.25
  tm s    min    0.07995  median     0.6859  max      1.925
  tl s    min    0.08788  median       1.28  max      1.947
  cr K/s  min       16.5  median      86.79  max       6344
  G  K/m  min       4030  median  1.152e+05  max  8.659e+05
  R  m/s  min  6.989e-05  median   0.001038  max    0.01413
  ExaCA cells for this box at  5 um:   7404.8 M
  ExaCA cells for this box at 10 um:    927.2 M
  per-x steady-state check (1 mm bins):
      x mm    events  cells   median cr K/s   median G K/m   median tl s
      -8..-7       42     40          135.9      1.666e+05       0.8817
      -7..-6      111    102          99.99      1.207e+05       1.0280
      -6..-5      153    147          80.88      7.717e+04       1.1671
      -5..-4      161    153          86.81      7.886e+04       1.1760
      -4..-3      147    145          77.29       6.87e+04       1.1600
      -3..-2      127    126          76.57      7.559e+04       1.1876
      -2..-1      113    111          72.28      7.988e+04       1.2237
      -1..0        97     95          69.89      8.773e+04       1.4120
       0..1        86     85          82.11      1.009e+05       1.4666
       1..2        72     70          92.03      1.365e+05       1.4695
       2..3        55     54          93.99      1.565e+05       1.4962
       3..4        46     43          121.5      1.842e+05       1.5345
       4..5        39     38          114.2      1.732e+05       1.6339
       5..6        35     26          175.7      2.453e+05       1.6187
       6..7        16     15          149.2      2.463e+05       1.8206
       7..8        12     11          241.9      2.905e+05       1.7568
       8..9         2      2          215.2      3.323e+05       1.8440
       9..10        2      2           1250       5.32e+05       1.7551
      10..11        4      3           1568      6.415e+05       1.6384
      12..13        1      1           3396      5.295e+05       1.8924
      13..14        1      1           1485      2.734e+05       1.9289

CASE NOTES
IN625, FIELD ON (axial Bz +50 mT), cloudHPC 96361, 2.0 s. NOT A STEADY BEAD: READ BEFORE USE.
- At 2.0 s the liquid pool is 19 mm long (x -5.25..13.75 mm) and still growing; 1295 cells were still molten or cooling, so they have
  NO event here. Most of the bead core for x > -5 mm is therefore missing; the events present there are the early-freezing edges.
- Deposit drains backward: section A is 21 mm2 at x -6..-2 mm and 0.6-2.3 mm2 at x 6..12 mm (fed: 13.2 mm2).
- There is no steady stretch in the per-x table (cr and G drift along x). Do not take a mid-bead steady window from this file.
- 0.5 mm CFD grid: G is not mesh-converged. The field-off partner run is still running (24 Dec 2026).
