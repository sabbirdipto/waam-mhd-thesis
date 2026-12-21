# Deck brief for Claude Projects: progress report, Dec 2026 (pptx)

Build a 10-slide .pptx from THIS folder only. Every number comes from `REPORT-DATA.md` (section given per slide);
every figure from `fig/`. Do not compute, round differently, or add numbers that are not in REPORT-DATA.md.
Do not pull content from other repo docs: the report covers ONLY the heat-source change and the Ou 7b comparison.

## Rules
- Never write "validated", "validation passed" or "agrees well". Write "3 of 5 metrics within Ou's own error; width
  and penetration outside (2 documented misses)".
- Every table states its plane and time: "bead midpoint x = 10 mm, t = 3.614 s" (or "x = 2.75-3.75 mm, t = 2.0 s").
- Colours, consistent with the figures: ours blue #257de0, Ou computed orange #f47230, macrograph black #191919.
  In tables, mark our misses in bold, not in red.
- Units: mm, mm², %, W, K. Percent errors with sign, one decimal.
- Keep slides sparse: one figure or one table per slide, at most 4 short bullets.

## Slides
1. **Title.** "CFD model of GMAW-WAAM: Gaussian heat source and comparison with Ou et al. (2018)". Subtitle: condition
   200 A / 22 V / 8.3 mm/s, H13, η 0.77 (REPORT-DATA sec. 1). Date: December 2026.
2. **Why Goldak was replaced** (sec. 2). Bullets: four coupled shape parameters, none published for this arc; the depth
   semi-axis c alone decides whether a pool forms (C1: c 4.0 → 1.6 mm, surface melted width +27 %); a cross-section
   cannot identify the semi-axes. Put the Goldak formula from sec. 2 small at the bottom.
3. **The Ou surface Gaussian** (sec. 3). Formula Jh = (I·U·η − H_d)/(2π r_b²)·exp(−(x²+y²)/(2 r_b²)) large. Bullets:
   one parameter r_b (2.0 mm); heat enters the free surface, by projected area (a droplet gets πR², not 4πR²); the
   same r_b sets arc pressure and current spread. Figure: `fig/fig1_heat_source.png`.
4. **Energy split** (sec. 4). A simple three-box diagram or bar: η·U·I 3388 W = droplets H_d 1648.2 W + arc surface
   flux 1739.8 W. One bullet: H_d is computed by the solver from the injected droplets (T_d 2673 K).
5. **How the comparison is measured** (sec. 5). Four bullets: target = macrograph; benchmark = Ou's own computed
   section, its error is the bar; plane x = 10 mm (bead midpoint), peak-temperature section, 1585 K boundary; width =
   bead width at the plate surface. PLACEHOLDER box labelled "insert Ou 2018 Fig. 7b macrograph here (by hand)".
6. **Comparison table** (sec. 6, first table, exactly as given). Footer: "3 of 5 within Ou's own error; supervisor
   accepted for Phase 3 with the two misses documented."
7. **Cross-section** (sec. 6 second table + sec. 7 finding). Figure: `fig/fig2_section_midpoint.png`. Bullets: bead
   above 0.75 mm matches the photo within 1 % (Ou +15-25 %); excess width is a spread foot in the bottom 0.5 mm;
   below the plate ours is a full bowl, the photo a dish + narrow finger.
8. **Width at every height** (sec. 7). Figure: `fig/fig3_width_vs_height.png`. One bullet each for above / below plate.
9. **Penetration grows along the track** (sec. 8). Figure: `fig/fig4_penetration_along_bead.png`. Bullets: 2.59 mm at
   2.0 s vs 3.24 mm at the midpoint; the small 4 mm plate loses almost no heat (84 J of 12,228 J); width settled by
   2.0 s, depth not.
10. **Limitations and next steps** (secs. 9-10). Left column limitations (four bullets from sec. 9, shortened), right
   column next: Phase 3 magnetic field on/off; ExaCA microstructure; final runs on IN625.
