ExaCA input from OpenFOAM case ou7b-cloud-p3-exaca-Bz50mT
====================================================

FILES
  exaca_ou7b-cloud-p3-exaca-Bz50mT.csv   ExaCA temperature file: x,y,z,tm,tl,cr
  gr_ou7b-cloud-p3-exaca-Bz50mT.csv      solidification map:    x,y,z,tl,cr,G,R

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
                 current solved: true, applied field B = (0 0 0.05) T.

SUMMARY
case ou7b-cloud-p3-exaca-Bz50mT
  metal TS 1585 K, TL 1725 K (recorder TL 1725 K); core: Ou MESH_V2 (x -20..40, y -15..15, z -4..12 mm)
  4 file(s), 2152 raw events, 0 malformed lines
  dropped: 0 with unknown tm (restart), 0 outside the uniform core
  kept   : 2152 events in 1677 cells (263 cells melted more than once)
  lattice: worst raw offset 4.00e-05 cells (snapped; tolerance 0.001)
  tl <= tm: 0   (must be 0)
  domain (cell centres) mm: x -6.75..13.75  y -3.25..3.75  z -1.25..2.75
  tm s    min    0.05642  median     0.8842  max       1.99
  tl s    min    0.05974  median      1.176  max      1.992
  cr K/s  min       41.1  median      168.1  max  1.147e+04
  G  K/m  min  1.374e+04  median  5.227e+04  max  5.409e+05
  R  m/s  min  0.0003402  median   0.005088  max    0.02971
  ExaCA cells for this box at  5 um:   5677.7 M
  ExaCA cells for this box at 10 um:    710.7 M
  per-x steady-state check (1 mm bins):
      x mm    events  cells   median cr K/s   median G K/m   median tl s
      -7..-6       23     14          706.8      1.511e+05       0.1427
      -6..-5       84     58          241.7       9.08e+04       0.4010
      -5..-4      127    100          191.3      6.149e+04       0.5851
      -4..-3      141    118          173.6       4.71e+04       0.7247
      -3..-2      157    130          159.4      4.406e+04       0.8203
      -2..-1      178    134          168.8      4.566e+04       0.9025
      -1..0       165    138          153.4      4.046e+04       1.0555
       0..1       169    138          152.8       4.21e+04       1.1676
       1..2       171    143          144.7      4.112e+04       1.2902
       2..3       162    140          143.3      3.676e+04       1.4260
       3..4       184    140          152.4      4.313e+04       1.4983
       4..5       180    141          149.7      4.229e+04       1.6302
       5..6       142    108          156.9      5.071e+04       1.6986
       6..7        92     64            176      7.241e+04       1.7144
       7..8        63     42          250.8      9.744e+04       1.6947
       8..9        36     16           1099      1.539e+05       1.6625
       9..10       27     15           1252      1.836e+05       1.7397
      10..11       24     15           1283      1.871e+05       1.8428
      11..12       19     15           1427      2.298e+05       1.9375
      12..13        5      5           2316      1.394e+05       1.8889
      13..14        3      3           3577      1.819e+05       1.9396

CASE NOTES
RUN              FIELD ON: applied axial field Bz = 50 mT (uniform, constant). Phase 3 model (welding
                 current solved through plate and deposit, Joule heating, arc Lorentz as a body force).
                 Ou 2018 Fig. 7b process: 200 A / 22 V, 8.3 mm/s, eta 0.77, r_b 2.0 mm, all-H13.
                 Ran on cloudHPC (job 96254, 8 ranks) to t = 2.0 s. Its partner (FIELD OFF, same
                 inputs, B = 0) runs locally on 6 ranks: platform, build and decomposition differ,
                 so round-off differences between the pair are not separated from the field effect.

USABLE RANGE     The run stops at t = 2.0 s with the arc at x = 11.6 mm. Cells near and behind the
                 arc had not cooled through the liquidus yet (485 cells still molten or cooling at
                 2.0 s) and have NO event. The bead start (x < -4 mm) is the start-up transient.
                 Steady stretch, by the per-x table above: about x = -4 .. +5 mm (median cr
                 143-191 K/s, median G 3.7-6.1e4 K/m). x > 6 mm holds only a partial, fast-cooling
                 fringe (cr > 250 K/s) and should not be used as bead. Suggested ExaCA slab:
                 x -4 .. +5 mm (cut with --xmin/--xmax, or in ExaCA).
                 This is the EARLY bead: in the 3.6 s production run penetration kept growing
                 along the track, so these thermal histories are not the full-length steady state.
