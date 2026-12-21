# Progress report, Dec 2026: data pack (every number on the slides)

Scope (user, 2026-12-21): (A) the heat-source change, Goldak to Ou surface Gaussian; (B) the comparison of our
H13 production run against Ou et al. 2018 (IJHMT 127) Fig. 7b. Nothing else. Every value below was copied from
the source named beside it; none was recomputed for this file. Figures: `fig/` (made by `tools/report_figs_progress.py`).

## 1. The condition (Ou 2018 Fig. 7b)

- GMAW (DC MIG/MAG), 200 A, 22 V, travel 8.3 mm/s; H13 wire, AISI 1040 plate 4 mm thick (Ou 2018 Table 2).
- Our model: all-H13 (one metal phase; plate is H13 too), solidus 1585 K, liquidus 1725 K.
- Efficiency η = 0.77 (Häelsig 2015 band 0.70-0.86; `docs/analysis/eta-haelsig-decision.md`).
- Mesh 0.5 mm cells, 179,200 cells; run `ou7b-H13enh-rb2-prod` to 3.614 s (torch x = −5 → +25 mm, 30 mm bead).
- Source: `cases/.../caseParameters` as quoted in setup doc sec. 23; CLAUDE.md "Inputs for the H13 runs".

## 2. Why Goldak was replaced (source: `docs/analysis/C1-goldak-depth-c1p6.md`, `goldak-parameters-literature.md` sec. 5, `caseA-ou-swap-al.md`)

- Goldak double ellipsoid (Zhao 2021 Eq. 27), front quadrant:
  q_f = 6√3 f_f η U I / (a_f b c π√π) · exp(−3x²/a_f² − 3y²/b² − 3z²/c²); rear the same with a_r, f_r.
  Four shape parameters a_f, a_r, b, c (+ f_f, f_r). Values used before: a_f 3, a_r 6, b 4, c 4 mm (Zhao).
- The parameters are coupled: the prefactor holds a_f·b·c, so changing c changes the surface intensity too
  (surface intensity ∝ 1/c). A transverse section alone cannot identify the semi-axes (Monash 2024, cited in
  `goldak-parameters-literature.md` sec. 5).
- **C1 test (Al-5Mg, 1113.7 W, only c changed 4.0 → 1.6 mm):** an intermittent, mostly mushy surface melt became a
  liquid pool present at every write; melted width at the plate surface +27 %; plate underside ~35 K cooler.
  Conclusion in that doc: "how deep the source puts its energy is a first-order control on the pool, not a fitting
  detail", and c is unpublished.
- Decision (CLAUDE.md, 2026-12-06): adopt Ou's surface Gaussian on physical grounds; Goldak comparison dropped.

## 3. The Ou surface Gaussian as implemented (source: solver `updateArcSource.H` header, Ou 2018 Eq. 4 / Ou 2021 Eq. 6)

- Jh = (I·U·η − H_d) / (2π r_b²) · exp(−(x² + y²) / (2 r_b²))   [W/m²], a SURFACE flux.
- Applied through a surface delta weighted by PROJECTED area: arcSource = Jh · max(−∂α/∂z, 0) · clip(α, 0, 1).
  Reason: Ou 2021 defines A as the "top-surface area of control volume" (A/V = 1/dz), so each column receives
  Jh·dx·dy whatever the surface tilt; a droplet receives its shadow πR², not 4πR²
  (`docs/references/ou-tables-reference.md`, heat-source note).
- One parameter, r_b (unpublished in both Ou papers). Production: r_b = 2.0 mm. Matching Goldak's lateral shape:
  exp(−3y²/b²) = exp(−y²/2r_b²) gives r_b = b/√6 = 1.633 mm for b = 4 mm (`caseA-ou-swap-al.md`).
- Arc pressure and arc Lorentz force use the same column: σ_p = r_b = 2.0 mm, σ_j = √2·r_b = 2.83 mm.
- Fig. 1 (`fig/fig1_heat_source.png`): left, flux across the track at the same power (1739.8 W): Gaussian r_b 1.633
  and 2.0 mm vs Goldak (b 4 mm) summed over depth at x = 0. Right, share of the arc power deposited below a depth:
  Goldak c = 4 mm and 1.6 mm vs the Gaussian (all at the surface). Illustrative: Goldak never ran on the 7b condition.

## 4. Energy split for 7b (source: production `constant/caseParameters`, solver log)

- η·U·I = 0.77 × 22 V × 200 A = 3388 W.
- Droplet enthalpy H_d = 1648.209 W (wire melted and superheated to T_d = 2673 K: ∫cp dT + latent heat, computed by
  the solver from the droplets it injects).
- Arc surface flux = η·U·I − H_d = 1739.791 W.
- Droplets: radius 0.873 mm, impact speed 0.575 m/s (Kim & Basu), T_d 2673 K fixed (Yang & DebRoy 1999).

## 5. How the comparison is measured (source: setup doc secs. 23.6, 23.9, 23.16, 23.26-23.28)

- Targets: the 7b macrograph (experiment). Benchmark: Ou's OWN computed section vs the same macrograph.
  Bars = Ou's own error per metric (if we are within it, we are as good as Ou on that metric).
- Plane: the bead midpoint x = +10 mm, cross-section averaged over the four 0.5 mm planes x = 9.25-10.75.
- Each cell's peak temperature over the run (envelope); fused boundary = peak T ≥ 1585 K (H13 solidus), as Ou's
  computed contour. Width = bead width at the plate surface (deposit edge, extrapolated to z = 0).
- Penetration and d/w are judged two-sided (an overshoot is a miss).

## 6. Comparison table (production at 3.614 s, x = 10 mm midpoint; setup doc sec. 25, 25.1, 23.28)

Bars and Ou values: sec. 23.6 (re-derived 2026-12-13). Photo widths re-measured on the native PDF image (sec. 25).

| metric | macrograph | Ou computed | Ou error (= bar) | ours | our error |
|---|---|---|---|---|---|
| bead width at plate surface (mm) | 7.42 ± 0.10 | 7.66 | +3.2 % | 8.255 | **+11.3 %** |
| penetration at 1585 K (mm) | 2.80 (lower bound) | 3.12 | +11.4 % | 3.237 | **+15.6 %** |
| crown height (mm) | 2.76 ± 0.05 | 2.69 | −2.5 % | 2.810 | +1.8 % |
| deposit area above the plate (mm²) | 13.43 | 15.30 | +13.9 % | 13.368 | −0.5 % |
| d/w (penetration / surface width) | 0.3774 | 0.4073 | +7.9 % | 0.392 | +3.9 % |

Result: 3 of 5 within Ou's own error, 2 outside (width, penetration). Supervisor (2026-12-21): satisfactory to move
on to Phase 3. Wording: "accepted with two documented misses", never "validated".

Widths at other heights (sec. 25; same plane and time):

| plane | macrograph | Ou computed | Ou error | ours | our error |
|---|---|---|---|---|---|
| bead 0.75 mm above the plate | 6.17 | 7.09 | +14.9 % | 6.209 | +0.6 % |
| bead 0.25 mm above the plate | 7.03 | 7.46 | +6.1 % | 7.573 | +7.7 % |
| plate surface (criterion) | 7.42 | 7.66 | +3.2 % | 8.255 | +11.3 % |
| fused zone 0.25 mm below, 1585 K | 7.10 ± 0.12 | 7.33 | +3.2 % | 7.801 | +9.9 % |

Finding (sec. 25): our excess width sits in the bottom ~0.5 mm of the bead (a spread foot); at 0.75-1.25 mm above
the plate our bead matches the photo within 1 %, where Ou's computed bead is 15-25 % too wide. The surface value
is extrapolated across one 0.5 mm cell, so it is mesh-sensitive.

## 7. Width at every height (sec. 25.2; `fig/fig3_width_vs_height.png`, `fig/fig2_section_midpoint.png`)

z (mm) / macrograph / Ou computed / ours:
+2.25 / 3.20 / 3.83 / 2.801 · +1.75 / 4.44 / 5.43 / 4.059 · +1.25 / 5.14 / 6.43 / 5.133 · +0.75 / 6.17 / 7.09 / 6.209 ·
+0.25 / 7.03 / 7.46 / 7.573 · 0 / 7.42 / 7.66 / 8.255 · −0.25 / 7.10 / 7.33 / 7.801 · −0.75 / 4.6 / 6.24 / 7.112 ·
−1.25 / 3.4 / 4.88 / 6.141 · −1.75 / 3.1-3.3 (pore) / 3.11 / 4.872 · −2.25 / hidden / 2.06 / 3.570 · −2.75 / hidden / 1.53 / 2.103.
Below z = −2 the photo is covered by its scale-bar inset. Below the plate the photo shows a wide shallow dish
(7.1 mm at −0.25, 4.6 at −0.75) over a narrow finger (~3.2-3.4 mm wide, to at least 2.80 mm); both models make a
bowl, ours fuller (+55 to +81 % at −0.75 to −1.25 mm).

## 8. Penetration grows along the track (`fig/fig4_penetration_along_bead.png`; results/ou7b-H13enh-prod.protocol.t2p0.txt, .t3p614.txt; setup doc sec. 23.13, 23.28)

- At 2.0 s, early-bead window x = 2.75-3.75: penetration 2.590 mm (−7.5 %), surface width 8.248 (+11.2 %),
  crown 2.868, deposit area 14.73 mm² (`results/ou7b-H13enh-prod.bead_toe.t2p0.txt`, protocol t2p0).
- At 3.614 s along the finished bead: 2.105 mm (x 0.25) → 3.399 mm (x 13.25); midpoint 3.237.
- Cause (sec. 23.13 heat-sink audit): the 60 × 30 × 4 mm plate loses almost no heat (84 J out of 12,228 J), heat
  builds up in the wake; the experiment's plate was 250 × 150 × 4 mm. Width is already settled by 2.0 s
  (8.25 → 8.26); depth is not.

## 9. Limitations of this comparison

- Erratum 18: the 7b macrograph's field of view ends at 2.80 mm below the surface, so the experimental penetration
  is a lower bound (confirmed on the native image, sec. 25.1).
- Erratum 7: Ou's computed sections do not match its own macrographs exactly; we compare against both.
- All-H13 model: the real plate is AISI 1040 (melting from ~1745 K), the model plate is H13 (from 1585 K).
- r_b is unpublished; changing it cannot fix width and depth together (r_b 2.0 → 3.0: width −1.7 %, depth −26 %;
  sec. 23.21). It was not tuned.
- The measurement rules (plane, width definition, two-sided penetration) were fixed in steps between 2026-12-11 and
  2026-12-19, some after results were seen; each step is dated in the setup doc.

## 10. Status (one slide)

- Supervisor accepted production for Phase 3 (2026-12-21).
- Phase 3 (welding current solved, applied axial field 50 mT on/off) running; ExaCA demonstration data from H13 for
  the thesis partner; final runs on IN625.
