# Is Ou replicable, or is it Zhao again?

Written 2026-12-06, before any Ou case was run. The point is to answer the
question in two hours of arithmetic instead of two weeks of simulation — the
check that would have closed Zhao 2021 months earlier than it did.

---

## The reframe that makes this different from Zhao

Zhao failed because the target was a **simulation output** whose governing
parameters (`darcy_A`, gas-phase properties, bead width) were never published.
There was nothing to converge on.

Ou 2018 Figs. 7 and 8 are **experimental macrographs** — etched cross-sections
of real beads. They are measurements, and they remain a valid target for OUR
solver even if Ou's model is as unreplicable as Zhao's.

So the question splits:

| question | status |
|---|---|
| Is Ou's paper internally sound? | Partly no — four errata in `ou-tables-reference.md`, plus Ou's own Sec. 4.2 admission that their droplet parameters overpredict penetration |
| Can our solver match Ou's experiments? | Independent of the above. This is the goal. |

**Target Ou's experiments, not Ou's simulation.** Never write a comparison
against an Ou computed value where an experimental one exists.

---

## Finding 1 — H_d eats most of the arc power at low current

Ou 2021 Eq. 6 numerator is `I*Va*eta - Hd`, with (Ou 2018 Eq. A2)

    Hd = rho * pi * rw^2 * wf * [ Cp*(Td - Ta) + dH ]

Ou 2018 Fig. 8 holds wire feed at 63 mm/s across all three arc powers, so **Hd
is the same number in all three cases** while `I*V*eta` varies by 2.4x.

At wf = 63 mm/s and rw = 0.6 mm the mass rate is 0.556 g/s. Then:

```
          Hd (W)      staged Cp     single Cp
Td=2300      842          1069
Td=2500      934          1161
Td=2800     1071          1298
```

"staged" integrates solid (2021 polynomial Cp = 394.8 + 0.2142T) from 298 K to
the solidus, then latent, then liquid Cp to Td. "single" uses liquid Cp across
the whole range, which is the literal reading of Ou's printed formula. The
literal reading overestimates Hd by about 20%.

Surface-flux numerator `I*V*eta - Hd`, and as a fraction of net arc power:

```
                   eta = 0.67                eta = 0.77
Fig 8a  1800 W     -92 .. +272   ( 0-23%)    +88 .. +452   ( 6-33%)
Fig 8b  3000 W    +712 .. +1076  (35-54%)   +1012 .. +1376 (44-60%)
Fig 8c  4400 W   +1650 .. +2014  (56-68%)   +2090 .. +2454 (62-72%)
```

**At Fig. 8a the arc delivers between nothing and a quarter of its net power to
the plate, and one combination goes negative** — an arc that cools the plate.

Two things follow:

1. **Calibrate r_b on Fig. 8c.** At the highest power the surface term is
   56-72% of net and comparatively insensitive to the unpublished Td and the
   Cp ambiguity. At Fig. 8a the surface term IS those unknowns.
2. **Do not settle eta on Fig. 8a**, even though it discriminates best (180 W
   between 0.67 and 0.77, against a ~270 W signal). It discriminates best
   precisely because it is the least trustworthy condition.

Reproduce with `tools/hd_budget.py` — or re-derive, it is four lines.

---

## Finding 2 — the fixed wire feed in Table 2 is suspect, and the figure can test it

Mass conservation fixes the deposited cross-section:

    A_d = pi * rw^2 * wf / US = pi*(0.6)^2*(63)/5 = 14.25 mm^2

If Table 2's "63 mm/s" applies to all three Fig. 8 conditions, **all three
macrographs must show the same deposit area, ~14.25 mm^2, regardless of arc
power.**

Reason to doubt it: in GMAW the burn-off rate tracks current. On the
constant-voltage Panasonic MIG/MAG that Ou describes you cannot hold 63 mm/s
while halving the current from 200 A to 100 A without the arc length running
away. "63" looks like a range collapsed to one table entry — the same failure
mode as the "68-143" printed in the Fig. 7 row.

### THE TEST — do this before writing any more code

Measure the deposit cross-sectional area of each of the three macrographs in
Ou 2018 Fig. 8 (the region above the original substrate surface), using the
figure's own scale bar.

- **All three ~14.25 mm^2** -> Table 2 is usable as printed. Proceed.
- **Areas scale with arc power** -> ERRATUM 5. Then recover wf per condition by
  inverting `wf = A_d * US / (pi * rw^2)` from the measured areas. This turns
  the problem from blocked into solved, and gives a per-condition Hd.

Record the measured areas and the scale-bar reading, with a confidence, per the
"do not invent comparison targets" rule in CLAUDE.md.

**RESULT (2026-12-06): ERRATUM 5.** 8a 13.5–14.0 mm² (matches 63 mm/s);
8b 20.2–24.4 and 8c 21.2–22.7 mm², i.e. wf 89–108 and 94–100 mm/s. Two
independent readings agree. Details, uncertainty and the downstream H_d
budget: `ou-fig8-deposit-areas.md`.

---

## The falsification test for the model

One free parameter, `r_b`, against six published conditions: three arc powers
in Fig. 8, three travel speeds in Fig. 7.

1. **Pre-register the expected range BEFORE fitting.** GMAW arc radius at
   100-200 A is roughly 2-4 mm. Write the number down first, in the case
   provenance, dated.
2. Fit `r_b` on **Fig. 8c alone**, against deposit WIDTH.
3. Predict the other five conditions. Do not touch `r_b`.
4. Predictions within ~15% -> the formulation works and `r_b` is a physical
   arc radius.
5. Fit outside 2-4 mm, OR a different `r_b` needed per condition -> `r_b` is
   absorbing discretisation and model error rather than measuring an arc, and
   **Ou fails the same way Zhao did.** Write it up as a finding and stop.

Step 1 is what separates a validation from a curve fit. One free parameter can
hide almost anything if it is judged after the answer is visible.

### What to compare on

- **Width — primary.** It is what Ou's own Fig. 9 says fluid flow controls
  (21% for H13) and what our Zhao attempt failed worst on (-38%).
- **Height — secondary**, and weak evidence: deposited area is fixed by
  wf/US, so matching height largely forces width. Same caveat as the Zhao
  scorecard.
- **Penetration — soft target only.** Ou 2021 Sec. 4.2 states their assumed
  droplet parameters overpredicted it. Do not tune to match a number the
  authors identify as wrong.

---

## Order of work

```
1. energy budget                   DONE (above)                 0 h
2. measure Fig 8 deposit areas     ruler + scale bar          ~1 h   <- GATE
3. projected-area CSF weight       only if 1-2 pass
4. materials + generator keys
5. fit r_b on Fig 8c, 0.5 mm mesh
6. predict Fig 8b and Fig 7
```

Steps 1-2 cost two hours and can redirect or kill the plan before two weeks go
into it. That is the lesson Zhao taught: the check that would have saved those
months was arithmetic on published numbers, not a simulation.

## Assumptions in this document, flagged

- `Td` 2300-2800 K is an assumed range. Ou computes it from the Yang & DebRoy
  1999 heat balance and never prints it. Narrowing it is worth doing —
  `1999MMTB_Yang.pdf` is in `docs/references/papers/`.
- `gamma` (surface tension) is not published by Ou; 1.2 N/m used where needed.
- The 2-4 mm pre-registered `r_b` range is from general GMAW arc physics, not
  from Ou. Replace it with a sourced value if one can be found.
