ExaCA thermal input from the H13 WAAM run ou7b-H13enh-rb2-prod  (exported 2026-12-21)
==================================================================================

PURPOSE. A first ExaCA input for setting up and testing the CA pipeline on a real WAAM
H13 bead. It is rebuilt from the CFD run's SAVED FIELDS, not from a per-time-step
recorder, so its time accuracy is limited (below). It is NOT a production-quality input.

FILES
  exaca_ou7b-H13enh-rb2-prod.csv       x,y,z,tm,tl,cr   every solidification event (3403)
  exaca_ou7b-H13enh-rb2-prod_fine.csv  same columns, only the 1282 events whose liquidus
                                       crossing AND 10 K cooling window are each bracketed
                                       by saves <= 0.02 s apart (USE THIS ONE)
  gr_ou7b-H13enh-rb2-prod.csv          x,y,z,tm,tl,cr,G,R,dt_tm,dt_tl,dt_cr
  summary.txt                          counts and a per-x coverage table
Units: x,y,z m (cell centres); tm, tl s; cr K/s; G K/m; R m/s; dt_* s (bracket widths).
Rows sorted by position (z, y, x) then tm, so each cell's events are consecutive and
chronological. One row per melt -> solidify event (a re-melted cell has two rows).

DEFINITIONS (liquid metal = metal fraction > 0.5 and T >= TL; TL = 1725 K, H13 liquidus)
  tm  melt time: TL crossing upward, linear between the two saves around it; if the
      metal arrived already molten, the midpoint of those two saves.
  tl  the TL crossing downward, linear between saves. Counts as solidification only once
      T has fallen 10 K below TL without re-melting first.
  cr  10 K / (time from TL to TL - 10 K). Same definition as the project's per-step recorder.
  G   |grad T| at tl (central differences on the 0.5 mm grid), R = cr / G.

GRID AND COORDINATES
  Regular 0.5 mm grid, 90 x 24 x 32 cells: centres x -11.75..32.75, y -5.75..5.75,
  z -3.75..11.75 mm. The plate top surface is z = 0 (a cell FACE): plate cells have
  centres at z <= -0.25 mm, deposit cells at z >= +0.25 mm. Set BaseplateTopZ explicitly.
  The arc moves along +x at y = 0 from x = -5 mm (t = 0) at 8.3 mm/s, reaching x = 25 mm
  at the end (3.614 s). Saves every 0.1 s up to 2.5 s, then every 0.02 s.

WHERE THE DATA IS GOOD
  Fine events exist from x ~ 9.75 mm on. The steady stretch where EVERY event is fine is
  x 14.25 .. 18.25 mm (cell centres; 62-76 events per 0.5 mm plane, cr ~ 134-138 K/s);
  x 11.75 .. 13.75 is mostly fine (50-64 of 68-72). Suggested CA domain: x 14.0..18.5,
  y -6..6, z -4..3 mm (cell faces). Beyond x ~ 18.5 mm the pool was still molten at the end
  (442 cells never solidified, not exported; the few events there are the pool's edges).
  Upstream of x ~ 10 mm the times come from 0.1 s saves: usable for tm/tl ordering, poor for cr.

KNOWN LIMITATIONS (read before quoting any grain result)
 1. RESOLUTION IN SPACE. ExaCA requires temperature data AT THE CA CELL SIZE. This file is
    at 0.5 mm; it must be resampled to the CA grid (no resampling tool exists in this
    project yet). Worse, 0.5 mm does not resolve the mushy band: about one cell per side
    is part-solid, so G and R are NOT mesh-converged (docs/analysis/exaca-inputs-irf.md
    sec. 5). Treat G, R and cr as order-of-magnitude.
 2. RESOLUTION IN TIME. Times are interpolated between saves; see dt_tl, dt_cr. A cell that
    filled with liquid and cooled below TL between two saves is invisible: 219 cells that
    end as metal have no event (ExaCA will treat them as never melted), mostly deposit cells
    just above the plate in the 0.1 s-save region. 1183 events were dropped because the
    metal left the cell (free-surface motion; 649 of them at z = +0.25 mm).
 3. MATERIAL. ExaCA ships no H13 (tool steel) material file (shipped: IN625, SS316 variants,
    AlSi10Mg). An H13 interfacial response function must be derived or borrowed (e.g. SS316,
    stated as a borrowing). freezing_range: H13 1725 - 1585 = 140 K (in ExaCA it only sets
    the run length).
 4. THE MODEL IS ALL-H13. The real experiment deposits H13 wire on an AISI 1040 plate; the
    CFD has one metal phase, so the plate is H13 too.
 5. NOT VALIDATED. At the bead midpoint this run misses the Ou 2018 Fig. 7b macrograph on
    bead width at the plate surface (+11.3 %) and penetration (+15.6 %), the project's
    pre-registered criterion (docs/analysis/ou-fig7-validation-setup.md sec. 23.27-23.28).

THE CFD RUN
  OpenFOAM v2506, laserbeamFoam fork, solver commit 4a019a1. Ou 2018 Fig. 7b condition:
  GMAW-DC, 200 A, 22 V, 8.3 mm/s, H13 wire (measured deposit 13.18 mm2), 60 x 30 x 4 mm plate.
  Total efficiency 0.77; surface Gaussian arc heat (Ou 2021 Eq. 6), r_b 2.0 mm, 1739.8 W;
  droplets 0.873 mm radius at 2673 K carry the remaining 1648.2 W; arc pressure and
  Lorentz force; Ou 2018 enhanced liquid k 304 W/m.K and viscosity 0.105 Pa.s; mushy-zone
  Darcy constant 1.6e11; Marangoni zeroed below the liquidus (this run predates the
  project's marangoni_mushy rule); H13 solidus 1585 K, liquidus 1725 K.
  Case: cases/ou-steel/ou7b-H13enh-rb2-prod (PROVENANCE.txt there).

Generated by tools/export_exaca_snapshots.py (run inside the case directory).
