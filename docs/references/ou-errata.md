# Ou 2018 / Ou 2021: errata register

**This is the single list.** Each entry gives the statement, the evidence,
what we do about it, and where the full working lives. New errata are added
HERE first and referenced from elsewhere. The errata set is a thesis result
in its own right (user, 2026-12-06), alongside the Zhao 2021 finding.

- **Ou 2018:** W. Ou et al., Int. J. Heat Mass Transfer 127 (2018)
  1084-1094.
- **Ou 2021:** W. Ou, G.L. Knapp, T. Mukherjee et al., Int. J. Heat Mass
  Transfer 167 (2021) 120835.

| # | paper | where | kind | consequence |
|---|---|---|---|---|
| 1 | 2018 | Table 1 | liquidus/solidus transposed | fixed: 1040 is TL 1800 / TS 1745 K |
| 2 | 2021 | Table 1 | wire feed unit "m/s" is mm/s | fixed |
| 3 | 2021 | Sec. 2.1 | h_c units missing K⁻¹ | fixed |
| 4 | 2021 | Eq. 9 | impact pressure dimensionally wrong (missing droplet volume) | momentum-flux form implemented |
| 5 | 2018 | Table 2 | fixed 63 mm/s wire feed holds for Fig. 8a only | per-condition feed from macrographs |
| 6 | 2018 | Figs. 7a/8c, Table 2 | one experiment, three wire feeds | as 5 |
| 7 | 2018 | Figs. 7-8 | computed sections do not match its own macrographs | target the experiment, not Ou's computed width |
| 8 | 2018 | Table 1 | η = 0.67 not supported by its citation | Ti uses 0.77 (0.70/0.86); 0.67 kept only for parked steel |
| 9 | 2021 | Table 1 | Ti liquid cp and k in neither cited source | kept as Ou's model values, provenance gap stated |

---

## 1. Liquidus and solidus transposed (Ou 2018 Table 1)

All three alloys print the solidus above the liquidus. Three independent
checks confirm the transposition: Ou 2018's own text (1585 / 1725 K for
H13), Ou 2021 Table 1, and the Eq. 12 range of 140 K. AISI 1040 is
therefore TL 1800, TS 1745 K. Full text:
`ou-tables-reference.md`, "ERRATUM 1".

## 2. Wire feed unit (Ou 2021 Table 1)

"Feeding rate (m/s)", 86.7 and 64.9. Table 3 gives the same numbers as
WFS (mm/s). Full text: `ou-tables-reference.md`, "ERRATUM 2".

## 3. Convection coefficient units (Ou 2021 Sec. 2.1)

The values are printed as W m⁻². The missing factor is K⁻¹. Full text:
`ou-tables-reference.md`, "ERRATUM 3".

## 4. Droplet impact pressure (Ou 2021 Eq. 9)

As printed it has units kg m⁻⁴ s⁻². It is a pressure only if f_d is a
volumetric rate, i.e. mass rate × velocity / area. The momentum-flux form is
implemented (`df32077`). Full text: `ou-tables-reference.md`, "ERRATUM 4".

## 5. Wire feed per condition (Ou 2018 Table 2, Fig. 8)

Table 2 gives one wire feed, 63 mm/s, for all three Fig. 8 conditions. The
macrograph deposit areas give 8a 60-62, 8b 89-108 and 8c 94-100 mm/s. Two
independent readings agree. Full text: `../analysis/ou-fig8-deposit-areas.md`,
`../analysis/ou-feasibility-check.md`.

## 6. One experiment, three wire feeds (Ou 2018 Figs. 7a/8c, Table 2)

*Number assigned 2026-12-06 when this register was built. The finding was
already in CLAUDE.md, unnumbered, and no document used "Erratum 6". Confirm
or renumber.*

Fig. 7a and Fig. 8c are the same photograph with the same computed contour:
one experiment, 200 A / 22 V / 5 mm/s. Table 2 gives it three different wire
feeds: 83 mm/s (Figs. 3-5), 68 (Fig. 7) and 63 (Fig. 8). None of them
matches the 94-100 mm/s that its measured deposit implies (Erratum 5).

## 7. Computed sections against Ou's own macrographs (Ou 2018 Figs. 7-8)

At 200 A / 5 mm/s (Fig. 7a = 8c), the computed deposit is 9.50 mm wide at
the substrate against 6.88 mm photographed (+38%), and the area is +22-31%.
Computed penetration exceeds the photographed fusion line in all six panels.
Ou says only "agreed well". Full text:
`../analysis/ou-erratum7-computed-vs-experimental.md`, `tools/ou_plot_vs_photo.py`.

## 8. Arc efficiency 0.67 not supported by its citation (Ou 2018 Table 1)

**Statement.** The Table 1 caption reads: "Arc efficiencies are estimated
following Haelsig et al. [44]". It gives 0.67 for AISI 1040 and H13 and 0.82
for ER70S-6. **0.67 is below every plate (effective) efficiency Häelsig
measured.** The citation does not support the value.

**Evidence.** Häelsig, Kusch, Mayr, Weld. World 59 (2015) 191-199:
- Fig. 3 means are short arc 0.85, pulsed 0.77, spray 0.70. The lowest
  plotted point is ≈0.69 (spray, ≥ 10 m/min, figure reading).
- Over Ou's 100-200 A, Häelsig's η_eff is 0.77-0.86.
- The only Häelsig values near 0.67 are the pure-Ar pipe-electrode
  "accumulated" efficiencies, which average 0.69. Häelsig says that method
  under-reads against plate calorimetry (0.73).
- Häelsig studies steel only, with material not a variable. Yet Ou assigns
  0.67 and 0.82 to different steels from the same citation, 0.15 apart, with
  no stated reason.
- Ou 2021 then uses 0.77 for H13 and Ti with no citation.

**Consequence.**
- Ti: η = 0.77, sensitivity 0.70 and 0.86 (Häelsig's band).
- The parked steel validation would keep 0.67 as Ou's own value, flagged.

Full text: `../analysis/eta-haelsig-decision.md`.

## 9. Ti-6Al-4V liquid cp and k in neither cited source (Ou 2021 Table 1)

**Statement.** Ou 2021 Table 1 is captioned "[36,37]". It gives the Ti
liquid specific heat as 831.08 J/kg·K and the liquid thermal conductivity
as 34.60 W/m·K. **Neither value appears in either cited source.**
- [36] Mukherjee et al. 2018, Table 1, stops at the solidus by its own
  caption ("T ... ranging from ambient to the solidus temperature").
- [37] Mills et al. 2004, ISIJ Int., is a stainless-steel paper.

**Evidence and companion discrepancy.** Every other Ti entry matches
Mukherjee's Table 1 to the printed digit except the latent heat: Ou prints
2.86e5, Mukherjee 2.84e5 (−0.7%). That difference is immaterial: 0.1% of the
droplet enthalpy.

**Why it matters.** The liquid cp is what makes Ti's 58% cp step across the
50 K mushy range. Under the two-branch cp it is written exactly, so its
correctness is now purely a sourcing question. It may come from Mills 2002,
which is Mukherjee's own source (inference; Mills 2002 not yet in hand; it
is coming from the supervisor and should settle this).

**Consequence.** Kept as Ou's model values, tagged `[OU21]`, with the gap
stated in `materials/transportProperties.Ti64`. Ou's L (2.86e5) is kept as
well. Full text: `../analysis/mukherjee-crosscheck-ti64-in625.md`.
