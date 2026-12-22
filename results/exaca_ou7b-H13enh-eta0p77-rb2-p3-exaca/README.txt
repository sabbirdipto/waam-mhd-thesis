ExaCA input from OpenFOAM case ou7b-H13enh-eta0p77-rb2-p3-exaca
==========================================================

FILES
  exaca_ou7b-H13enh-eta0p77-rb2-p3-exaca.csv   ExaCA temperature file: x,y,z,tm,tl,cr
  gr_ou7b-H13enh-eta0p77-rb2-p3-exaca.csv      solidification map:    x,y,z,tl,cr,G,R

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

DEFINITIONS      liquid metal : metal fraction > 0.5 and T >= 1725 K (liquidus)
                 tm : time the cell became liquid metal. Interpolated liquidus
                      crossing if it melted in place; arrival time if metal
                      arrived already molten (droplet)
                 tl : time it cooled back through the liquidus, interpolated
                 cr : 10 K / (time taken to cool from 1725 K to 1715 K),
                      the mean cooling rate over the first 10 K of undercooling.
                      A dip below the liquidus that re-melts before 1715 K
                      does not count as solidification.
                 G  : |grad T| at tl (unreliable at the free surface, where the
                      neighbouring cell is gas)
                 Recorded every solver time step (~1e-5 s), not from snapshots.
                 A cell that reached the mushy range (1585-1725 K) but never the
                 liquidus has NO event (ExaCA will treat it as never melted).

MATERIAL         Solidus 1585 K, liquidus 1725 K, freezing range 140 K
                 (ExaCA's freezing_range only sets the run length).

PROCESS          arc current 200 A, voltage 22 V, efficiency 0.77,
                 travel 0.0083 m/s, torch start x = -0.005 m,
                 current solved: true, applied field B = (0 0 0) T.

SUMMARY
case ou7b-H13enh-eta0p77-rb2-p3-exaca
  metal TS 1585 K, TL 1725 K (recorder TL 1725 K); core: Ou MESH_V2 (x -20..40, y -15..15, z -4..12 mm)
  3 file(s), 2061 raw events, 0 malformed lines
  dropped: 0 with unknown tm (restart), 0 outside the uniform core
  kept   : 2061 events in 1671 cells (238 cells melted more than once)
  lattice: worst raw offset 4.00e-05 cells (snapped; tolerance 0.001)
  tl <= tm: 0   (must be 0)
  domain (cell centres) mm: x -6.75..13.75  y -3.25..3.25  z -1.25..2.75
  tm s    min    0.05647  median     0.9107  max      1.967
  tl s    min    0.05983  median      1.257  max      1.972
  cr K/s  min      60.47  median      156.5  max   1.14e+04
  G  K/m  min  1.407e+04  median  5.201e+04  max  6.111e+05
  R  m/s  min  0.0004377  median   0.004714  max    0.02901
  ExaCA cells for this box at  5 um:   5302.9 M
  ExaCA cells for this box at 10 um:    664.2 M
  per-x steady-state check (1 mm bins):
      x mm    events  cells   median cr K/s   median G K/m   median tl s
      -7..-6       24     14          692.7      1.543e+05       0.1534
      -6..-5       76     58          225.8      8.575e+04       0.4531
      -5..-4      116     92          182.7       6.75e+04       0.6111
      -4..-3      147    118          169.6      5.293e+04       0.7678
      -3..-2      153    136          155.9      4.306e+04       0.9213
      -2..-1      167    148          150.7      3.858e+04       1.0213
      -1..0       160    150          143.9      3.608e+04       1.1417
       0..1       174    148          144.1      3.948e+04       1.2130
       1..2       153    142          139.7      3.641e+04       1.3592
       2..3       147    133          135.8      3.488e+04       1.4930
       3..4       144    138            136      3.486e+04       1.6099
       4..5       169    130          144.9      4.611e+04       1.6398
       5..6       129     92          164.3      6.446e+04       1.6525
       6..7       101     63          237.5      8.749e+04       1.6409
       7..8        71     40          306.3      9.354e+04       1.6861
       8..9        52     18          652.7      9.862e+04       1.7380
       9..10       26     12          963.5      1.055e+05       1.8184
      10..11       24     15           1245      1.752e+05       1.8829
      11..12       21     17           1456      2.332e+05       1.8889
      12..13        2      2          740.5      2.737e+05       1.9395
      13..14        5      5           3204      2.021e+05       1.9652

CASE NOTES
RUN              FIELD OFF (B = 0): the Phase 3 BASELINE. Phase 3 model (welding current solved through plate and
                 deposit, Joule heating, arc Lorentz as a body force). Ou 2018 Fig. 7b process: 200 A / 22 V,
                 8.3 mm/s, eta 0.77, r_b 2.0 mm, all-H13. Ran locally (6 ranks) to t = 2.0 s. Its partner (FIELD
                 ON, axial Bz = 50 mT, same inputs) ran on cloudHPC (job 96254, 8 ranks): platform, build and
                 decomposition differ, so round-off differences between the pair are not separated from the
                 field effect (noise floor unknown).

USABLE RANGE     The run stops at t = 2.0 s with the arc at x = 11.6 mm. Cells near and behind the arc had not
                 cooled through the liquidus yet (512 cells still molten or cooling at 2.0 s) and have NO event.
                 The bead start (x < -4 mm) is the start-up transient. Steady stretch, by the per-x table above:
                 about x = -4 .. +5 mm (median cr 136-170 K/s, median G 3.5-5.3e4 K/m), the same stretch as the
                 field-on export. x > 6 mm holds only a partial, fast-cooling fringe (cr > 230 K/s) and should not
                 be used as bead. Suggested ExaCA slab: x -4 .. +5 mm (cut with --xmin/--xmax, or in ExaCA).
                 This is the EARLY bead: in the 3.6 s production run penetration kept growing along the track,
                 so these thermal histories are not the full-length steady state.
