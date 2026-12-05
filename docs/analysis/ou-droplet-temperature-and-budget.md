# Droplet temperature T_d: what Yang & DebRoy 1999 actually provides, and the Fig. 8 budget at it

**Date:** 2026-12-06. **Sources:** Ou et al. 2018 (IJHMT 127) Sec. 2.1 and
Appendix A; Yang & DebRoy 1999 (MMTB 30B 483–493) [Ou's ref. 29]; Ou et al.
2021. **Script:** `tools/hd_budget.py`.

## The task, and why it cannot be done as specified

The plan was to compute T_d for each Fig. 8 condition from the heat balance
in Yang & DebRoy 1999, which Ou 2018 cites for it. Ou 2018 Assumption (3):

> "Due to difficulties with the measurement, droplet temperature is
> calculated based on net heat balance [29]."

**Yang & DebRoy 1999 contains no heat balance, or any equation, from which a
droplet temperature is calculated.** Its only statement on droplet
temperature (p. 486):

> "Under the conditions of the present experiments, the droplets, at a
> temperature[35] of about 2673 K, carry an energy of 2050 kJ/kg. From the
> wire feed rate and the diameter of the wire, the volume of the metal
> droplets is estimated to be 22.5 × 10⁻⁸ m³/s corresponding to a droplet
> delivering rate of 1.73 × 10⁻³ kg/s. Thus, the energy transported by the
> metal droplets is approximately 3550 J/s, which accounts for about 40 pct
> of the total energy absorbed by the workpiece."

Its ref. 35, as printed (pdftotext): "G.W. Tichellar, G. Jelmorini, and
G.J.P.M. vander Henvel: Droplet Temperature Measurement in Arc Welding, IIW
Document 212-411-77, International Institute of Welding, France, 1977." (the
spellings may be OCR or typesetting errors; the title is unambiguous). **The
2673 K is a measured value imported from that report, not a calculation.**
It applies to Y&D's own weld: HSLA-100 plate, 405 A, 31.3 V (text and
Table I; 31 V in Table V), 1.6 mm wire diameter, 112 mm/s feed, Ar-5%CO₂,
streaming transfer. The wire alloy is not stated.

The only "balance" in Y&D is the split of absorbed power into an arc part and
a droplet part, and its own text is ambiguous:

> "The total energy absorbed by the workpiece in the GMAW process consists of
> two parts: energy transfer from the arc and transport of sensible heat of
> the metal droplets. The former is the product of the voltage, current, and
> efficiency of the process (approximately 8873 J/s)."

Read as written, that is ADDITIVE: arc 8873 + droplets 3550 = 12423 J/s.
Then the droplets are 28.6% of the total, not the "40 pct" stated, and the
workpiece absorbs 98% of V·I (12423 / 12676). "40 pct" holds only if 8873 is
the TOTAL (3550/8873), i.e. the SUBTRACTIVE split that Ou 2021 Eq. 6 uses,
`I·V·η − H_d`. Their η on that reading is 8873/(405 × 31.3) = 0.70. Either
way, the balance takes T_d as an input; it does not produce it. **This is the
same additive-vs-subtractive question as Zhao errata 5**, and Y&D, the
source Ou cites, does not settle it. Ou 2021 Eq. 6 is explicitly
subtractive.

**Neither Ou paper prints T_d** (searched: text, tables, appendices, the 2021
symbol list). `docs/references/ou-tables-reference.md` repeats Ou's
description ("computed from the Yang & DebRoy 1999 heat balance"); that is
Ou's claim, not something [29] supports.

**Consequence.** There is no per-condition T_d to compute from Ou's cited
source. The only droplet temperature it supplies is a single 2673 K,
measured at 405 A in streaming transfer, and Ou's own conditions are
100–200 A, below the transfer-mode threshold (I* = 174 A for 1.2 mm H13,
`droplet-model-derivation.md` sec. 4). Applying 2673 K to Fig. 8 is an
extrapolation in current and transfer mode, with no current dependence. If
Ou computed per-condition values by some other balance, the method is not
in either paper.

Internal consistency of Y&D's own numbers (both readers agree):
- **Volume rate:** π(0.8 mm)² × 112 mm/s = 2.252 × 10⁻⁷ m³/s ✔.
- **Mass rate:** 1.73 × 10⁻³ / 2.252 × 10⁻⁷ implies ρ ≈ 7680 kg/m³, not the
  7200 kg/m³ of their Table IV. At 7200 the rate would be 1.62 × 10⁻³ kg/s.
- **Energy rate:** 1.73 × 10⁻³ × 2.050 × 10⁶ = 3547 W ✔.
- **"40 pct":** holds only on the subtractive reading (above).
- **Electrode size:** Table IV lists 1.6 × 10⁻³ m as the electrode *radius*,
  against a 1.6 mm *diameter* in Table V. The volume rate above uses the
  diameter.
- **2050 kJ/kg is consistent with 2673 K for steel:** the blind reading
  finds 2.00 MJ/kg staged and 2.18 MJ/kg literal with Y&D's properties.

## Inputs for the budget

| input | value | source |
|---|---|---|
| T_d | 2673 K | **Y&D 1999**, adopted from Tichelaar et al. (measured, 405 A) |
| droplet energy, direct | 2050 kJ/kg | **Y&D 1999** (their HSLA steel, at 2673 K) |
| ρ (H13) | 7800 kg/m³ | **Ou 2021 Table 1** |
| ΔH | 2.74 × 10⁵ J/kg | **Ou 2021 Table 1** |
| C_p liquid | 823.96 J/kg·K | **Ou 2021 Table 1** |
| C_p solid | 394.8 + 0.2142 T | **Ou 2021 Table 1** |
| T_s / T_l | 1585 / 1725 K | **Ou 2021 Table 1** (2018 Table 1 transposes them, Erratum 1) |
| T_a | 298 K | chosen |
| r_w | 0.6 mm | **Ou 2018 Table 2** (1.2 mm wire) |
| w_f | 60–62 / 89–108 / 94–100 mm/s | **measured**, `ou-fig8-deposit-areas.md` (Erratum 5) |
| I, V | 100/18, 150/20, 200/22 | back-solved from Fig. 8's 1800/3000/4400 W and Table 2's ranges (`ou-tables-reference.md`) |
| η | 0.67 / 0.77 | **Ou 2018 / Ou 2021** — open decision |
| H_d formula | ρπr_w²w_f[C_p(T_d − T_a) + ΔH] | **Ou 2018 Eq. A2** |

Three readings of the droplet heat content at 2673 K, because Eq. A2 has a
single C_p and H13's C_p is temperature-dependent:

| reading | MJ/kg | basis |
|---|---|---|
| staged | 1.932 | solid polynomial to T_s, + mushy-range sensible heat (mean C_p, chosen), + ΔH, + liquid C_p from T_l |
| single C_p (literal A2) | 2.231 | liquid C_p over 298–2673 K |
| Y&D direct | 2.050 | Y&D's stated 2050 kJ/kg (their steel, not H13) |

## Result: surface-flux power I·V·η − H_d at T_d = 2673 K

The range in each cell spans the measured wire-feed range.

```
eta = 0.67    net I*V*eta   wf     | staged Cp               | single Cp (literal A2)  | Y&D 2050 kJ/kg direct
  8a  1800 W     1206 W   60-62    |  +149.. +183 W (12-15%) |   -14..  +25 W (-1..2%) |   +85.. +121 W ( 7-10%)
  8b  3000 W     2010 W   89-108   |  +169.. +493 W ( 8-25%) |  -115.. +258 W (-6..13%)|   +57.. +401 W ( 3-20%)
  8c  4400 W     2948 W   94-100   | +1244..+1346 W (42-46%) |  +980..+1098 W (33-37%) | +1140..+1248 W (39-42%)

eta = 0.77
  8a  1800 W     1386 W   60-62    |  +329.. +363 W (24-26%) |  +166.. +205 W (12-15%) |  +265.. +301 W (19-22%)
  8b  3000 W     2310 W   89-108   |  +469.. +793 W (20-34%) |  +185.. +558 W ( 8-24%) |  +357.. +701 W (15-30%)
  8c  4400 W     3388 W   94-100   | +1684..+1786 W (50-53%) | +1420..+1538 W (42-45%) | +1580..+1688 W (47-50%)
```

These are total surface powers. The peak flux of Ou Eq. 6 is this divided by
2π r_b², and r_b is not yet fixed.

**Does anything still go negative?**
- **eta = 0.77: no.** Every condition is positive under every reading. The
  minimum is 8b at +185 W (8% of net) under the literal single-C_p form.
- **eta = 0.67: yes, but only under the literal single-C_p reading.** 8a
  reaches −14 W (−1%) and 8b −115 W (−6%), both at the high end of their
  wire-feed range. Under the staged and Y&D-direct readings, everything is
  positive at 0.67 too.
- **8c is robust**: 33–53% of net power across both η and all three
  readings.
- At 0.67 the literal-A2 surface term at 8a is −1 to +2% of net. That is
  effectively an arc delivering nothing to the surface, with every watt in
  the droplets.

What fixing T_d buys. The earlier 2300–2800 K sweep gave the 8c surface
term as 30–63% of net. At 2673 K it is 33–53%. The remaining spread is
mostly the C_p reading and η, not T_d. The C_p reading is now the largest
unknown that is not a decision: staged against literal moves 8c by about
250 W.

**Correction to earlier budgets.** Before 2026-12-06, `h_staged` in
`tools/hd_budget.py` went straight from solidus to liquidus and omitted the
sensible heat across the 140 K mushy range (~0.109 MJ/kg; caught by the blind
check). Every "staged" figure in `ou-feasibility-check.md` and in the
downstream table of `ou-fig8-deposit-areas.md` therefore UNDERstates H_d by
roughly 60–100 W, and overstates the surface term by the same. The
single-C_p (most negative) bounds in those tables are unaffected.

## What is chosen, flagged

- **T_d = 2673 K at all three currents.** This is the value Ou's citation
  supplies, applied without a current dependence because the source has
  none. It is not a computed per-condition value, and none exists in the
  cited source.
- **T_a = 298 K.**
- **The staged C_p reading** is physically the correct integral. The literal
  single-C_p form is what Ou printed. Both are shown; neither is adopted
  here.

## Blind check

An agent given only the three PDFs and the questions, not this document or
its reading, independently found:
- No T_d calculation in Y&D: its only equations are the flow equations and
  Eqs. [13]–[15] (cavity depth, slug travel, droplet radius).
- 2673 K / 2050 kJ/kg imported from ref. 35 (Tichelaar et al., a measurement).
- No T_d value anywhere in Ou 2018 or Ou 2021.
- The same Y&D arithmetic as above.
- H13 heat content at 2673 K: 2.231 MJ/kg (literal), 1.823 MJ/kg (staged
  without the mushy range).

It caught two errors in the first version of this document:
- **The missing mushy-range sensible heat** in the staged enthalpy (fixed
  above: 1.823 → 1.932 MJ/kg).
- **The "40 pct" inconsistency.** The first version stated Y&D's split as
  subtractive without noting that their own wording is additive.

Its H_d table (W, 1.2 mm wire, T_d = 2673 K):

| wf (mm/s) | literal | staged w/o mushy | Y&D 2050 kJ/kg |
|---|---|---|---|
| 60 | 1181 | 965 | 1085 |
| 62 | 1220 | 997 | 1121 |
| 89 | 1752 | 1431 | 1610 |
| 94 | 1850 | 1512 | 1700 |
| 100 | 1968 | 1608 | 1808 |
| 108 | 2126 | 1737 | 1953 |

These agree with `tools/hd_budget.py` for the literal and Y&D columns, and
for staged before the mushy-range fix.
