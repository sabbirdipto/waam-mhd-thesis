# Erratum 7: Ou 2018 Figs. 7–8, the computed half does not match the experimental half at 5 mm/s, 200 A

**Date:** 2026-12-06. **Source:** Ou et al. 2018, IJHMT 127, Fig. 7 (PDF p. 6,
827x2058 image) and Fig. 8 (p. 7, 824x1979), both extracted at native 300 ppi with
`pdfimages`. **Script:** `tools/ou_plot_vs_photo.py` (pure Python). It reproduces
every number below, and `--overlay` writes the check images.
**Question:** did Ou's model quantitatively match Ou's own experiment? Each panel
places a computed section (left) beside a macrograph (right), so the two halves
can be measured separately and compared.

## Result

c = computed, read off the plot's own axes. e = experimental, read off the photo's
scale bar. Lengths in mm, areas in mm². Δ = c/e − 1.

| panel | condition | W at substrate c / e (Δ) | W max c / e | height c / e | penetration c: solidus (1300 K) / e | area above substrate c / e (Δ) |
|---|---|---|---|---|---|---|
| **7a** | 200 A, 5 mm/s | **9.48 / 6.81 ±0.15 (+39%)** | 9.48 / 7.14 (at z = 0.87) | 3.68 / 3.79 ±0.05 | 3.16 (3.86) / 2.81 ±0.10 | **27.7 / 22.2 ±0.8 (+25%)** |
| 7b | 200 A, 8.3 mm/s | 7.66 / 7.30 ±0.15 (+5%) | 7.66 / 7.30 (toe) | 2.69 / 2.72 ±0.05 | 3.12 (3.36) / 2.80 ±0.15 | 15.3 / 13.1 ±0.6 (+17%) |
| 7c | 200 A, 11.7 mm/s | 6.32 / 6.42 ±0.10 (−2%) | 6.32 / 6.42 (toe) | 2.79 / 3.04 ±0.05 | 2.37 (2.64) / 2.0 ±0.3 (low) | 13.8 / 13.2 ±0.5 (+4%) |
| 8a | 100 A, 18 V, 5 mm/s | 6.81 / 6.1 ±0.3 (+12%; +7 to +18%) | 6.81 / 6.2 (toe) | 2.72 / 3.20 ±0.10 (−15%) | 1.95 (2.53) / 1.3 ±0.3 (low, lower bound) | 14.2 / 13.5–14.0 (+2 to +5%) |
| 8b | 150 A, 20 V, 5 mm/s | 7.83 / 8.2 ±0.4 (−4%; −8 to +3%) | 7.83 / 8.5 (toe, outer) | 3.19 / ≥3.28 (4.0 if crown hidden) | 2.47 (3.13) / 2.21 ±0.15 | 19.6 / 20.2–24.4 (−3 to −20%) |
| **8c** | 200 A, 22 V, 5 mm/s | **9.50 / 6.88 ±0.15 (+38%)** | 9.50 / 7.19 (at z = 0.88) | 3.68 / 3.84 ±0.05 | 3.17 (3.86) / 2.85 ±0.10 | **27.75 / 22.7 (21.2–22.7) (+22 to +31%)** |

Computed-side uncertainty in every panel: ±0.05 mm on lengths, ±1% on areas
(tick-fit residuals ≤ 1.5 px, edges ±0.5 px).

**Verdict: Erratum 7.** Ou's computed section does not match Ou's own
macrograph at 200 A, 22 V, 5 mm/s. That condition appears twice, as Fig. 7a and
again as Fig. 8c (same photograph, same contour). The computed deposit is **38–39%
wider at the substrate surface** than the photograph shows (9.5 vs 6.8–6.9 mm). It
carries **22–25% more area** and reaches 11–12% deeper. Elsewhere the agreement is
mixed:

- **Agree within measurement error:** widths in 7b (+5%), 7c (−2%) and 8b (−4%).
- **8a:** 12% too wide and 15% too short.
- **Penetration:** overpredicted in all six panels, by 0.26–0.69 mm. The
  computed solidus is 11–12% deeper than the photographed fusion line in the four
  panels where that line is clear (7a, 7b, 8b, 8c).

The anisotropic axes partly hide the 5 mm/s mismatch. At true scale the computed
half-width is 316 px against the photo's 227 px. As printed it is 272 px, because the
Width axis is 57.5 px/mm and the photo 66.7 px/mm. The figure shows a 20%
mismatch, not 39%.

## Ou's claim, verbatim

Ou gives **no percentage or tolerance** for Figs. 7–8. Every statement is
qualitative:

- Sec. 4, p. 1089 (pdftotext lines 368–374): "Fig. 7(a–c) shows the effects of
  varying travel speed. The cross-section of the fusion zone decreases in size
  with increasing travel speed in both the theoretical calculations and the
  experimentally observed results. … Fig. 8(a–c) shows that the deposit sizes and
  fusion zone dimensions increase with arc power, which increases the heat input
  per unit length."
- p. 1089–1090 (lines 413–416, continuing on p. 1090): "The agreement of the
  calculated fusion zone geometry for various travel speeds (Fig. 7) and arc
  powers (Fig. 8), as well as agreement of thermal cycles (Fig. 9(b)) with
  corresponding experimental data provides confidence in using the model to
  investigate the roles of important process parameters on deposit shape and
  size, …"
- Abstract: "The calculated fusion zone geometries and cooling rates for various
  arc power and travel speed and thermal cycles considering convective flow of
  molten metal agreed well with the corresponding experimental data for H13 tool
  steel deposits."
- Conclusion (1): "The calculated dimensions of fusion zones and thermal cycles
  for various arc powers and travel speeds agreed well with the corresponding
  experimental results."

**Ou's own yardstick.** The only number Ou attaches to geometric agreement is in
Sec. 4, about Fig. 6 (line 355): "When the calculation is done ignoring
convection, the width of the pool is 13% smaller than the experimental value."
Ou takes this as proof that such a model "cannot predict the correct geometry of
the deposit". So by Ou's own standard, a 13% width error is a failed prediction.
Measured that way:

- 7a/8c (+38–39%) fails by 3x.
- 8a (+12%) is at the limit.
- 7b, 7c and 8b pass.
- The ordering claims ("decreases with travel speed", "increase with arc power")
  do hold in both halves.

## Method

**Computed half: plot axes, calibrated separately in every panel.** The script
finds the plot frame, then detects every major and minor tick on both axes. It
fits pixel = a + b·mm by least squares and prints the residuals. Minor ticks are
detected, not assumed: the Width axis has 4 subdivisions per 2 mm in every
panel, while the Depth axis has 5 in 7a and Fig. 8 but 4 in 7b and 7c.

On the image:

- Red (T > 1585 K) is R−G > 83, the half-level against white. Against green
  the half-level is R−G > 0.
- Only red connected to the centreline counts. This excludes the legend swatch.
- The original substrate surface is Depth = 17 mm. The flat shelf where the
  green band starts lies within 0.6 px (0.01 mm) of the fitted Depth-17 row in
  all six panels.

Measured quantities:

- Width: the red half-width at the shelf, doubled.
- Height: the top of the red region at the centreline.
- Penetration: the bottom of the red region at the centreline (solidus), and the
  bottom of the green region (the 1300 K boundary).
- Area: the red region above Depth 17, doubled.

**Experimental half: photo scale bar.** The outline is traced by
`tools/macrograph_area.py` (see `ou-fig8-deposit-areas.md`). That file supplies
the 7a/8a/8b/8c parameters. 7b and 7c were added here (substrate row from the
half-level of the plate-surface intensity step). The quantities:

- Width at substrate: the half-width at the last row above the substrate line,
  doubled.
- W max: from a despiked outline (±15-row running median), which removes 8b's
  excursion onto the blue backing.
- Height: from the substrate line to the crown.
- Fusion line: the column-averaged intensity profile in columns xc+4..xc+15. The
  line is the half-level crossing of the steepest light→dark drop below the
  substrate, inside a hand-set window.

Every trace was checked on overlays: `ovl_<panel>.png`, and `true_<panel>.png`,
which redraws the computed contour at the photo's px/mm over the photo.

## Scale calibrations

| panel | Width axis px/mm (n ticks, max resid px) | Depth axis px/mm (n, resid) | Depth/Width | Width = 0 column / photo edge | scale bar px per 3 mm → px/mm |
|---|---|---|---|---|---|
| 7a | 57.48 (10, 0.37) | 65.20 (20, 0.55) | 1.134 | 484.8 / 485 | 200 → 66.7 |
| 7b | 59.19 (11, 0.37) | 65.26 (16, 0.98) | 1.103 | 493.3 / 492 | 207 → 69.0 |
| 7c | 60.29 (11, 0.88) | 66.46 (16, 1.46) | 1.102 | 503.0 / 503 | 205 → 68.3 |
| 8a | 55.89 (11, 0.66) | 63.37 (20, 0.60) | 1.134 | 465.9 / 464 | 196 → 65.3 |
| 8b | 55.49 (11, 0.38) | 63.08 (20, 0.69) | 1.137 | 464.6 / 463 | 193 → 64.3 |
| 8c | 55.32 (10, 0.39) | 63.22 (20, 0.65) | 1.143 | 463.4 / 464 | 192 → 64.0 |

- **Every plot is anisotropic.** Depth runs 10–14% finer than Width.
- **The photos are not at either axis scale.** Each photo is 1–6% finer than its
  plot's Depth axis and 13–17% finer than its Width axis.
- **The photo edge sits at Width = 0** to within 1.5 px in every panel.
- **Bar ends:** ±1 px each (±1%). 7b and 7c were taken at the half-maximum ends
  (207.3 and 205 px).

**Repeatability (7a = 8c).** The two figures reproduce the same panel at
different pixel scales: Width 57.5 vs 55.3 px/mm, photo 66.7 vs 64.0. Measured
independently, the computed half gives 9.48/9.50 mm width, 3.68/3.68 height,
3.16/3.17 penetration and 27.69/27.75 mm² (0.2%). The photo gives 6.81/6.88,
3.79/3.84, 2.81/2.85 and 22.24/22.68 (2%). The axis calibration therefore holds
to well under the discrepancy being reported.

## Uncertainty notes, per panel

- **7a/8c.** Clean black background. The trace follows the outer bright rim,
  which is about 0.1 mm per side. A face-only width would be ~6.65 mm, which
  widens the gap. The fusion line is clear (a 38-grey-level drop) and flat near
  the photo edge.
- **7b.** Blurred photo, with the toe and crown read to ±3 px. The fusion zone is
  a finger: the light region descends steeply at |W| ≈ 1.6 mm, as in the computed
  section, and ends on a dark band at row 1164. That band could be unaffected
  substrate (the reading adopted here) or the mount. Confidence: medium.
- **7c.** The fusion line is faint (19-level drop) and still sloping where it
  meets the photo edge. Penetration 2.0 ±0.3. If the true centreline lies left of
  the edge, this is a lower bound.
- **8a.**
  - Toe width: 6.20 mm at the substrate row, 5.97 mm 3 rows up. The blind check
    in `ou-fig8-deposit-areas.md` read 5.79 mm. Adopted 6.1 ±0.3.
  - Crown: the top-left edge is against the ruler. Adopted 3.20 ±0.10 (blind
    reading 3.19).
  - Fusion line: faint, and still sloping at the edge.
- **8b.**
  - Toe width: a dark shadow sits beside the flank. The face ends at ~250 px
    (7.8 mm full width) and the outer outline at 273 px (8.5 mm). Adopted
    8.2 ±0.4.
  - Crown: hidden by the ruler. 3.28 mm is visible, and a circle extrapolation
    gives 4.0 (see `ou-fig8-deposit-areas.md`). The computed 3.19 is below both.
- **Centreline (all panels).** Doubling assumes the photo edge is the bead
  centreline. An offset δ shifts every experimental width by 2δ. To close the
  7a/8c gap, δ would have to be ~1.3 mm, which the flat crown at the photo edge
  rules out.

## Second finding: the computed deposits imply wire feeds Table 2 does not list

In steady state the model deposits A = π·rw²·wf/U, so the computed area implies
the wire feed Ou actually ran (an inference that relies on mass conservation in
Ou's model). For U = 5 mm/s that is wf = 4.42·A.

| panel | computed A | implied wf (mm/s) | Table 2 row | experiment (photo) A → wf |
|---|---|---|---|---|
| 8a | 14.22 | **62.9** | 63 | 13.5–14.0 → 60–62 |
| 8b | 19.61 | 86.7 | 63 | 20.2–24.4 → 89–108 |
| 8c = 7a | 27.7 | **122.5** | 63 (Fig. 8), 68 (Fig. 7), 83 (Figs. 3–5) | 21.2–22.7 → 94–100 |
| 7b | 15.34 | 112.6 | 68–143 | 13.1 → 96 |
| 7c | 13.79 | 142.6 | 68–143 | 13.2 → 137 |

- **8a confirms the method.** The computed area matches mass conservation at
  Table 2's 63 mm/s to 0.2%. So the plot axes are read correctly, and Ou's model
  does conserve wire mass.
- **8c used about 123 mm/s.** This is not 63, 68 or 83, and it is 23–30% more
  than the deposit in the photograph carries.
- **7c used about 143 mm/s,** the top of Table 2's Fig. 7 range.

A self-similar section with 22–25% more area would be only 11–12% wider. The
other ~26 points of the 8c width excess come from shape: the computed bead is
flatter and spreads to a vertical toe at 4.75 mm. That split is an inference, not
a measurement.

**Aside on Fig. 6.** Fig. 6 shows the 200 A, 22 V, 11.7 mm/s condition, the same
as 7c, at 133 mm/s per Table 2, on isotropic axes (78.9 px/mm both ways,
tick-measured). There, the convective computed half-width at Depth 17 is
3.59 mm (W ≈ 7.2). The experimental outline reaches a maximum half-width of
3.63 mm at Depth 16.34. In Fig. 7c, under the same nominal condition, the
computed W is 6.32 and the photo shows 6.42. Ou's two figures disagree with each
other by ~0.8 mm in both halves at this condition. These are pixel readings from
the rendered figure (±0.05 mm), not traced with the script.

## What this changes downstream

- **8c is still the calibration condition, but there are now two targets for
  it.** The macrograph gives W 6.9, h 3.8, p 2.85 mm and A 21.2–22.7 mm². Ou's
  model gave W 9.5, h 3.68, p 3.17 and A 27.7. A model that reproduces Ou's
  computed 8c is not one that reproduces the experiment, and the target must be
  chosen. Ou's model got there with ~123 mm/s of wire, about 25% more metal than
  the photograph shows.
- **Predict, don't calibrate, on 7b, 7c and 8b.** Ou's own model matches the
  experimental widths there to ±5%, so those panels are a fair test of whether
  our implementation reproduces Ou's.
- **Penetration.** Ou's model is systematically 0.3 mm deep against the
  photographs in every readable panel. Do not tune toward Ou's computed
  penetration, and expect any faithful re-implementation to be deep as well.
