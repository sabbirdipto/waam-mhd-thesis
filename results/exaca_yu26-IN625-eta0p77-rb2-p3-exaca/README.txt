ExaCA input from OpenFOAM case yu26-IN625-eta0p77-rb2-p3-exaca
=========================================================

FILES
  exaca_yu26-IN625-eta0p77-rb2-p3-exaca.csv   ExaCA temperature file: x,y,z,tm,tl,cr
  gr_yu26-IN625-eta0p77-rb2-p3-exaca.csv      solidification map:    x,y,z,tl,cr,G,R

UNITS            x,y,z m | tm,tl s | cr K/s | G K/m | R = cr/G m/s

GRID             regular, spacing 500 um. Points are cell centres at
                 (k + 1/2) * 0.5 mm, snapped to that lattice (raw solver centres
                 differ by at most 20.0 nm). Only the uniform core of the mesh
                 is exported (Yu 2026 mesh, 10 mm plate (x -20..40, y -15..15, z -10..12 mm; graded below z -5)).
                 Rows sorted by position, then time: a cell that melted more
                 than once has consecutive rows in chronological order.
                 ExaCA needs temperature data AT THE CA CELL SIZE: this 0.5 mm
                 data must be resampled first (no resampler in this project).

COORDINATES      z = 0 is the top of the plate (a cell FACE: plate cells have
                 centres z <= -0.25 mm, deposit cells z >= +0.25 mm; set
                 BaseplateTopZ explicitly). +z is the build direction, y = 0 the
                 bead centreline. The torch starts at x = -5 mm at t = 0
                 and travels +x at 5.83333 mm/s.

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

PROCESS          arc current 140 A, voltage 18 V, efficiency 0.77,
                 travel 0.005833333333333333 m/s, torch start x = -0.005 m,
                 current solved: true, applied field B = (0 0 0) T.

SUMMARY
case yu26-IN625-eta0p77-rb2-p3-exaca
  metal TS 1563.15 K, TL 1623.15 K (recorder TL 1623.15 K); core: Yu 2026 mesh, 10 mm plate (x -20..40, y -15..15, z -10..12 mm; graded below z -5)
  2 file(s), 506 raw events, 0 malformed lines
  dropped: 0 with unknown tm (restart), 0 outside the uniform core
  kept   : 506 events in 460 cells (36 cells melted more than once)
  lattice: worst raw offset 4.00e-05 cells (snapped; tolerance 0.001)
  tl <= tm: 0   (must be 0)
  domain (cell centres) mm: x -6.75..5.25  y -3.25..3.25  z -0.75..1.25
  tm s    min     0.1789  median      0.692  max       1.86
  tl s    min     0.3699  median      1.423  max      1.932
  cr K/s  min      12.97  median      116.7  max       7492
  G  K/m  min   1.88e+04  median  2.145e+05  max  6.265e+05
  R  m/s  min  8.546e-05  median   0.000654  max    0.02549
  ExaCA cells for this box at  5 um:   1755.5 M
  ExaCA cells for this box at 10 um:    220.1 M
  per-x steady-state check (1 mm bins):
      x mm    events  cells   median cr K/s   median G K/m   median tl s
      -7..-6       18     10          517.6       2.94e+05       0.5931
      -6..-5       55     44          236.5      2.232e+05       0.9776
      -5..-4       69     68          133.6      1.807e+05       1.1897
      -4..-3       63     60          102.1      1.769e+05       1.1489
      -3..-2       58     54          86.75      1.995e+05       1.2512
      -2..-1       54     54          76.88      1.791e+05       1.4582
      -1..0        49     49          91.35      2.002e+05       1.5513
       0..1        42     41            106      2.093e+05       1.6245
       1..2        33     32          116.6      2.204e+05       1.6572
       2..3        29     24          148.3      2.548e+05       1.6350
       3..4        21     15          366.8      2.859e+05       1.6867
       4..5        12      7          559.1      3.402e+05       1.7522
       5..6         3      2          717.3      3.607e+05       1.6937

CASE NOTES
IN625, FIELD OFF, process settings of Yu et al. 2026 (140 A, 18 V, 35 cm/min, wire 324 cm/min), single straight bead, 10 mm plate.
Pair partner: yu26-IN625-eta0p77-rb2-p3-By8mT-exaca (same inputs, 8 mT field across the track, +y).
READ BEFORE USE
- NOT A STEADY BEAD. At 2.0 s the arc is at x = +6.7 mm and the pool reaches back to about x = -4.3 mm; it was still lengthening.
  689 cells were still molten or cooling and have NO event here. Only the bead for x below about -5.5 mm had fully solidified; events
  further forward are mostly the early-freezing edges and bottom of the pool. Do not take a steady mid-bead window from this file.
- For an off/on comparison use the SAME cells in both files (389 cells have events in both) or the same x range.
- cr is the CFD cooling rate over the first 10 K; 0.5 mm grid, G is not mesh-converged and is unreliable at the free surface.
- ExaCA needs data at the CA cell size: resample first. IN625 interface coefficients ship with ExaCA.
- Not in the CFD, so not in this data: dendrite fragmentation, extra nucleation, solute transport.
