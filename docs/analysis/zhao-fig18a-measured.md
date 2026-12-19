# Zhao 2021 Fig. 18a measured: the SPSL experimental section (2026-12-19)

**Why.** Zhao's Table 5 gives only height and length. Every earlier Zhao document
(`validation-scorecard-G2.md` sec. 1) said bead width and penetration were "never
published", and that is true for the TEXT. But **Fig. 18a overlays the etched experimental
macrograph** of the SPSL bead at X = 25 mm (right half) on the plot axes, next to the
simulated profile (left half, red). The etch (20 % HF, Zhao sec. 2) shows the weld metal
grey against the blue plate, so the fusion line is visible below the surface. We had
never measured it. Found while answering the user's question "why not bead width at plate
surface and bead depth".

Tool: `tools/zhao_fig18a.py` (page 18 at 500 dpi, pixel classification; no judgement by eye).

## Scale

- There is no scale bar on the photo. The only scale is the plot axes.
- The axes are isotropic: 78.71 px/mm across and 78.50 px/mm vertical, 0.3 % apart. So
  Erratum 10, Ou's anisotropic axes, does not apply here.
- The photo's plate surface lies 0.045 mm below the axis line z = 4.

## Results

| quantity | value | how |
|---|---|---|
| **bead width at the plate surface** | **7.23 mm** (half 3.61) | Deposit edge just above the surface at h = 0.025-0.10 mm (3.57-3.45), extrapolated to h = 0. **Full width = 2 x half: assumes a symmetric bead** (only the right half is shown). |
| **penetration** (fusion line below the photo surface, near the centreline) | **0.97-1.01 mm** (about 1.0) | Weld-metal/plate boundary on B-R (grey 55-65, plate 90-100), threshold swept 70-86. Taken at y = 0.3-0.5 mm; the column at y ≈ 0.1 sits on the seam between the two halves and is excluded. Measured from the axis z = 4 instead: +0.045 mm. |
| fusion-line depth profile | 0.85 at y 1.0, 0.65 at 1.5, 0.50 at 2.0, 0.31 at 2.5, 0.19 at 3.0 mm; meets the surface near the toe | same |
| crown | 1.74 mm | **Check:** Table 5 gives 1.80 (-3.4 %). This bounds the photo's placement on the axes at about 3-4 %. |
| Zhao's SIMULATED toe (red curve) | 7.70 mm (half 3.85) | Matches his printed simulated width of 7.76 mm (Fig. 16). |

## What it means

- **Zhao's own simulation is 6.5 % too wide** (7.70 vs 7.23), and the experiment is
  inside his 15 % claim.
- **Zhao's simulation is much too deep.** His Fig. 11 fused depth of 1.60 mm (a live pool at
  0.832 s, a different plane) is about 60 % deeper than the experimental fusion line at
  about 1.0 mm.
  - Fig. 18 compares the deposit outline only and never shows the simulated fusion line.
  - This is the same pattern as Ou's Erratum 7: computed penetration exceeds the photograph.
  - This is a reading, not a like-for-like comparison.
- **Width and penetration ARE measurable experimental targets for Zhao SPSL.** They can
  replace the old "never published" statements, with these caveats:
  - the full width assumes a symmetric bead;
  - the photo's scale rests on the axes, cross-checked to 3-4 % by the crown.

**Not yet blind-checked by a subagent** (CLAUDE.md working habit for thesis-bound numbers).
