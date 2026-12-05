# Ou 2018 Fig. 8: measured deposit areas — the feasibility gate

**Date:** 2026-12-06. **Source:** Ou et al. 2018, IJHMT 127, Fig. 8 (PDF page 7)
and Fig. 7a (page 6), extracted at native 300 ppi with `pdfimages`.
**Script:** `tools/macrograph_area.py` (pure Python; reproduces every number
below). **Question** (from `ou-feasibility-check.md`): is Table 2's fixed
63 mm/s wire feed real across the three Fig. 8 arc powers? If it is, mass
conservation fixes every deposit at

    A_d = pi * rw^2 * wf / US = pi * 0.6^2 * 63 / 5 = 14.25 mm^2

## Result

Two independent readings (this session's script, and a blind re-measurement
by an agent given only the PDF; see "Blind check" below):

| | arc power | reading 1 (outer outline) | blind: outer / face only / best | **adopted range** (mm²) | vs 14.25 | **implied wf** (mm/s) | confidence |
|---|---|---|---|---|---|---|---|
| 8a | 1800 W (100 A, 18 V) | 13.86 | 14.0 / 13.5 / 13.7 ±0.6 | **13.5 – 14.0** | −5 to −2% | **60 – 62** | high |
| 8b | 3000 W (150 A, 20 V) | 22.32 visible, 24.4 with extrapolated crown | 21.5 / 20.2 / 20.8 ±1.3 | **20.2 – 24.4** | +42 to +71% | **89 – 108** | low-medium |
| 8c | 4400 W (200 A, 22 V) | 22.68 (7a: 22.24) | 22.3 / 21.2 / 21.7 ±0.8 | **21.2 – 22.7** | +49 to +59% | **94 – 100** | high |

`wf = A_d * US / (pi * rw^2) = 4.42 * A_d` with A_d in mm², US = 5 mm/s.

**Erratum 5, confirmed: Table 2's 63 mm/s holds for Fig. 8a only.** Even
the smallest reading of the 3000 W and 4400 W deposits carries 1.4x the metal
that 63 mm/s can supply, and the readings span 1.4–1.7x — far outside any
measurement error, in both independent readings. The wire feed at 8b and 8c
was 89–108 mm/s. 63 is the bottom of the "Experiment" row's 63–143 range, which
fits the hypothesis in `ou-feasibility-check.md`: a range collapsed to one
table entry.

The areas do NOT scale smoothly with arc power: 8a → 8b rises ~1.7x, 8b → 8c
is flat within error. So "scales with arc power" is only half true, and a
burn-off model linear in current (which would give ~92 and ~123 mm/s at 150
and 200 A from 61 at 100 A) fits neither 8b nor 8c. Use the measured
per-condition wf, not a correlation.

## Calibration — scale bar, cross-checked twice

| panel | scale bar ("3mm") | px/mm |
|---|---|---|
| 8a | 196 px | 65.3 |
| 8b | 193 px | 64.3 |
| 8c | 192 px | 64.0 |
| 7a | 200 px | 66.7 |

Bar ends ±1 px each, so ±1% linear, ±2% area. Two independent checks:

1. **A mm ruler is visible** along the top of the 8a and 8b photos. Its
   graduations are ~68 px (8a) and ~65 px (8b) apart: 1.0–1.05 mm at the
   bar calibration. Agrees within 5% (the ruler may sit at a slightly
   different depth from the cut face).
2. **The plot's vertical axis** runs 63.5 px/mm (ticks 126–127 px per 2 mm),
   within 1–3% of the bars, so the photos were pasted at the plot's vertical
   scale and are not visibly stretched.

**The plot axes are anisotropic — this matters for every width comparison.**
x ticks are 111.5 px per 2 mm (55.7 px/mm) against 63.5 px/mm in y. The
photos sit at ~64 px/mm in both directions, so in Figs. 7–8 the experimental
half is drawn **~15% wider relative to the computed half** than it really is.
Where the two halves look matched in width, the real bead is narrower than
the computation by about that much. Read experimental widths from the scale
bar, never from the plot's Width axis.

## Method

Each photo is the right half of the bead, with its left edge at Width = 0.
Scanning each row from the crown down to the substrate line, the bead edge is
the first run of 3 non-background pixels met coming in from the right, then a
±3-row median filter. Background per photo: white card or blue backing (8a,
8b; in 8b also the dark shadow beside the flank, which is not the evenly lit
cut face), black backing (8c, 7a). **The substrate line** is the row where the
background ends beside the toe: rows 287 (8a), 945 (8b), 1618 (8c), 280 (7a).
Half-area is doubled. Every trace was checked by overlaying it on the photo;
the filter moves the totals by under 0.05 mm².

## Uncertainty, per panel

**The largest systematic: what counts as the section.** A band sits between
the polished cut face and the background: a dark crescent up to 15–25 px wide
on the 8b flank, a bright, ragged-textured rim on 8c, a dark ~7 px line on 8a.
Reading 1 traced the OUTER outline (band included). The blind reading notes a
thin highlight separating face from crescent in 8b and argues the band is the
bead's curved free surface seen behind the cut plane, so the FACE ONLY is the
true section. That argument is sound and the face-only values are the
physically preferred ones; the adopted ranges span both. Difference: 0.5,
1.3 and 1.1 mm² for 8a, 8b, 8c.


| | substrate line | scale bar | other |
|---|---|---|---|
| 8a | ±3 px → ±0.28 | ±0.28 | crown-top ambiguity at the photo's top-left, ≤0.2 |
| 8b | ±7 px → ±0.93 | ±0.46 | **crown hidden by the ruler** — see below |
| 8c | ±2 px → ±0.21 | ±0.48 | — |

**8b is a bracket, not a value.** At the ruler's lower edge the bead is
already 139 px (2.2 mm) wide in half-section: its top runs along the ruler's
straight, 2.5°-tilted edge for that whole distance. Two readings of that are
possible and the figure cannot separate them. (i) The ruler HIDES the crown:
a centreline circle fitted to the first 40/60/80 visible rows of the flank
adds 2.03–2.12 mm² (crown 4.0 mm instead of 3.28). Tested on 8c by hiding its
top 1.55 mm, the same extrapolation OVERestimated the hidden part by 4–7% of
total area. (ii) The crown is flat and meets the edge: the blind reading's
smooth fit hides only ~5 px, +0.2 mm². A curved crown coinciding with a
straight edge for 2.2 mm argues for (i), but that is an inference. The
adopted range runs from the blind face-only value with no hidden cap (20.2)
to reading 1 with the circle cap (24.4).

**Repeatability.** Fig. 7a is the same photograph as Fig. 8c (identical
outline, highlights and surface specks; the computed contour is identical
too), reproduced at a different scale (66.7 vs 64.0 px/mm). Measured
independently, it gives 22.24 against 22.68 mm²: **2%**, which is a direct
test of the method.

**An error in reading 1, caught by the blind check.** The first pass started
the 8c and 7a scans a few rows too high and counted the photo's dashed top
border as bead (widths 50–140 px in rows above the crown): 8c read 22.98 and
7a 22.35. The blind reading put the 8c crown at row 1377 against reading 1's
1356, which exposed it. Fixed in `tools/macrograph_area.py` (start rows 1364
and 18); corrected values 22.68 and 22.24. Heights: 3.84 mm (8c) against the
blind 3.74.

**Shared systematic, not quantifiable from the figure: the centreline.** The
doubling assumes the photo was cut at the bead's centreline and the bead is
symmetric. An offset δ changes the full area by about 2·δ·h_centre, i.e.
~0.6–0.8 mm² per 0.1 mm. Nothing in the figure tests this. It would have to
reach ~0.8 mm to make 8c look like 14.25 mm², which the photo does not allow
(the crown top in 8c is flat across the first ~1.2 mm).

## Second finding: one experiment, three wire feeds

Fig. 7a and Fig. 8c are the same macrograph and the same computed section,
for the same condition (200 A, 22 V, 5 mm/s). Table 2 gives that condition
three wire feeds: **83** (Figs. 3–5 row), **68** (Fig. 7 row, bottom of its
68–143 range), **63** (Fig. 8 row). The deposit in the photo implies
**94–100 mm/s**, matching none of them. The closest is 83 (A_d = 18.8 mm²),
still 11–17% short of the measured 21.2–22.7 mm².

## What this changes downstream

**Superseded by `ou-droplet-temperature-and-budget.md`**, which fixes T_d
at 2673 K and corrects the staged enthalpy (the table below omits the
mushy-range sensible heat, so its staged bounds overstate the surface term
by ~60–100 W).

**H_d is no longer the same in all three cases.** At the measured feeds
(`tools/hd_budget.py` model, Td 2300–2800 K, staged or single Cp), the
surface-flux numerator I·V·η − H_d becomes:

```
                 wf (mm/s)    eta = 0.67                 eta = 0.77
Fig 8a  1800 W   60-62      -69 .. +408  ( -6 .. +34%)   +111 .. +588  ( +8 .. +42%)
Fig 8b  3000 W   89-108    -213 .. +816  (-11 .. +41%)    +87 .. +1116 ( +4 .. +48%)
Fig 8c  4400 W   94-100    +880 .. +1695 (+30 .. +57%)  +1320 .. +2135 (+39 .. +63%)
```

- 8c is still the right calibration condition (the only one positive under
  every combination), but its surface term falls from 56–72% of net power
  (at 63 mm/s) to **30–63%**. It is now about twice as sensitive to the
  unpublished droplet temperature and the Cp reading as
  `ou-feasibility-check.md` assumed.
- **8b can now go negative at eta = 0.67** — an arc that cools the plate
  at 150 A. This bears on the open eta decision (CLAUDE.md); recorded here,
  not decided.
- Per-condition wf must go into the case generator (Hd, droplet frequency,
  wire volume rate), and 8b's wf carries the bracket above.

## Verdict on the gate

The plan does not proceed **as written** (63 mm/s for all three), but it is
**not blocked**: wf is recoverable per condition from the figure, as
`ou-feasibility-check.md` anticipated. 8a and 8c are measured to within
±4%; 8b only to a ±10% bracket, so 8b is the weakest of the three as a
prediction target, independently of its energy-budget problem.

## Blind check

An agent given only the PDF and the task, with no access to these numbers,
scripts or documents, measured all three panels from scratch with its own
pure-Python tracer and overlays:

| | scale bar (half-max ends) | substrate row | crown row | outer / face / best (mm²) | height | base width |
|---|---|---|---|---|---|---|
| 8a | 196.3 px, 65.4 px/mm | 289 ±4 | 80 (80–86) | 14.0 / 13.5 / 13.7 ±0.6 | 3.19 mm | 5.79 mm |
| 8b | 194.2 px, 64.7 px/mm | 946 ±8 | 735 | 21.5 / 20.2 / 20.8 ±1.3 | 3.26 mm | 8.47 mm |
| 8c | 193.2 px, 64.4 px/mm | 1618 ±3 | 1377 | 22.3 / 21.2 / 21.7 ±0.8 | 3.74 mm | 6.94 mm |

It independently found the anisotropic plot axes (width 55.5 px/mm, depth
63.0–63.5, "reading the photo off the width axis would overstate widths by
about 16%") and the ruler graduations (68.3 px in 8a, 65.6 px in 8b). On the
centreline it adds one point against reading 1's assumption: in 8c the
fusion line is still sloping where it meets the photo edge, so the true
centreline may lie slightly left of it, which would make every area here an
UNDERestimate.

Agreement on the outer outline, after the fix above: 8a 13.86 vs 14.0, 8c
22.68 vs 22.3, 8b (visible) 22.32 vs 21.5. The conclusion — 8a at ~14.25,
8b and 8c 40–70% above it — holds in both readings.
