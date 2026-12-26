ExaCA input from OpenFOAM case yu26-IN625-eta0p77-rb2-p3-By8mT-exaca
===============================================================

FILES
  exaca_yu26-IN625-eta0p77-rb2-p3-By8mT-exaca.csv   ExaCA temperature file: x,y,z,tm,tl,cr
  gr_yu26-IN625-eta0p77-rb2-p3-By8mT-exaca.csv      solidification map:    x,y,z,tl,cr,G,R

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
                 current solved: true, applied field B = (0 0.008 0) T.

SUMMARY
case yu26-IN625-eta0p77-rb2-p3-By8mT-exaca
  metal TS 1563.15 K, TL 1623.15 K (recorder TL 1623.15 K); core: Yu 2026 mesh, 10 mm plate (x -20..40, y -15..15, z -10..12 mm; graded below z -5)
  3 file(s), 498 raw events, 0 malformed lines
  dropped: 0 with unknown tm (restart), 0 outside the uniform core
  kept   : 498 events in 439 cells (45 cells melted more than once)
  lattice: worst raw offset 4.00e-05 cells (snapped; tolerance 0.001)
  tl <= tm: 0   (must be 0)
  domain (cell centres) mm: x -6.25..5.75  y -3.25..3.25  z -0.75..1.25
  tm s    min     0.1789  median     0.7366  max      1.909
  tl s    min     0.3695  median      1.386  max       1.96
  cr K/s  min      15.23  median      117.6  max       7048
  G  K/m  min  4.075e+04  median  2.232e+05  max  5.597e+05
  R  m/s  min  8.317e-05  median  0.0006202  max    0.02486
  ExaCA cells for this box at  5 um:   1755.5 M
  ExaCA cells for this box at 10 um:    220.1 M
  per-x steady-state check (1 mm bins):
      x mm    events  cells   median cr K/s   median G K/m   median tl s
      -7..-6       11      6          589.6      3.012e+05       0.5616
      -6..-5       52     39          241.2      2.665e+05       0.8393
      -5..-4       72     68          120.8      1.856e+05       1.1882
      -4..-3       63     61          108.3      1.928e+05       1.1463
      -3..-2       54     50          76.99          2e+05       1.2746
      -2..-1       47     42          88.35      1.824e+05       1.4200
      -1..0        46     46          100.8      1.627e+05       1.4909
       0..1        39     38          92.13      2.034e+05       1.5321
       1..2        36     32          122.3      2.328e+05       1.5840
       2..3        26     24          119.8      2.399e+05       1.6598
       3..4        23     18          268.7      2.838e+05       1.6351
       4..5        19     10          641.7      3.202e+05       1.7408
       5..6        10      5          668.8      3.684e+05       1.7470

CASE NOTES
IN625, FIELD ON (8 mT across the track, +y: pushes the metal forward), process settings of Yu et al. 2026 (140 A, 18 V, 35 cm/min, wire 324 cm/min), single straight bead, 10 mm plate.
Pair partner: yu26-IN625-eta0p77-rb2-p3-exaca (same inputs, no field).
READ BEFORE USE
- NOT A STEADY BEAD. At 2.0 s the arc is at x = +6.7 mm and the pool reaches back to about x = -4.3 mm; it was still lengthening.
  683 cells were still molten or cooling and have NO event here. Only the bead for x below about -5.5 mm had fully solidified; events
  further forward are mostly the early-freezing edges and bottom of the pool. Do not take a steady mid-bead window from this file.
- For an off/on comparison use the SAME cells in both files (389 cells have events in both) or the same x range.
- cr is the CFD cooling rate over the first 10 K; 0.5 mm grid, G is not mesh-converged and is unreliable at the free surface.
- ExaCA needs data at the CA cell size: resample first. IN625 interface coefficients ship with ExaCA.
- Not in the CFD, so not in this data: dendrite fragmentation, extra nucleation, solute transport.
- Run on Modal, interrupted once and resumed from 0.5 s with the recorder state restored: no gap in the events.
