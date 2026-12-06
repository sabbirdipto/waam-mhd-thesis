# Arc efficiency η: what Häelsig 2015 supports (2026-12-06)

Closes the open η item for Ti-6Al-4V. Source: A. Haelsig, M. Kusch, P. Mayr,
*Calorimetric analyses of the comprehensive heat flow for gas metal arc
welding*, Weld. World 59 (2015) 191-199 (`docs/references/papers/haelsig.pdf`).
Ou 2018 Table 1 says: "Arc efficiencies are estimated following Haelsig et al.
[44]", and gives 0.67 for AISI 1040 and H13, and 0.82 for ER70S-6. Ou 2021
Table 1 gives 0.77 for both Ti-6Al-4V and H13, and cites nothing for it.

I checked every quotation below against the PDF text layer myself. Readings
from Fig. 3 points are marked as figure readings; they come from a subagent
and I have not re-read them pixel by pixel.

## What Häelsig measured

- **Material: steel only.** "filler and base material steel" in every
  caption, 1.0 or 1.2 mm G3Si1 wire. There is no titanium and no aluminium,
  and material dependence is not studied at all.
- **Effective efficiency η_eff (plate calorimetry, Fig. 3).** It includes the
  droplet enthalpy, so it is the η of `I*U*η` in Ou's Eq. 6. Shielding gas
  was 95% Ar + 5% CO2. Fig. 3 prints three means:
  - **short arc η_eff = 0.85**;
  - **pulsed arc η_eff = 0.77**;
  - **spray arc η_eff = 0.70**.
- Points read from Fig. 3 (figure reading, ±0.01):
  - short arc 0.86 / 0.86 / 0.84 / 0.83 at 2-8 m/min;
  - pulsed 0.83 → 0.74 at 2-12 m/min;
  - spray 0.73 → 0.69 at 10-16 m/min.
- **Table 1 (1.2 mm wire).** The wire feed maps to current: 2 / 4 / 6 / 8 /
  10 / 12 / 14 m/min ↔ 85 / 138 / 188 / 230 / 280 / 309 / 396 A. The
  measured power P_W is 1.5-6% below I×U, for example 2445 W against
  138 × 18.8 = 2594 W. Häelsig's η is therefore on the P_W basis. Applied to
  a nominal I×U, it overstates the delivered power by those few percent.
- **Split into arc and droplet (Figs. 11, 13).** These came from a
  copper-pipe electrode with a droplet calorimeter, using **pure Ar**
  ("shielding gas flow 15 l/min Ar"), pulsed, 1 mm wire.
  - "the average accumulated efficiency is 69 % compared to the effective
    efficiency of 73 % determined by the calorimetric experiments given
    above." Häelsig attributes the shortfall to extra losses of the pipe
    method. In other words, the method reads LOW by its authors' own
    account.
  - Against stick-out, the accumulated value rises "from 72 to 76 %"
    (η_arc 0.48 → 0.43, η_dr 0.24 → 0.33).
- **Gas direction.** From the abstract: efficiency rises "using carbon
  dioxide shielding gas", and falls with higher current or voltage.

## Does Ou's 0.67 for steel follow from it? No. It is a choice.

- Ou 2018's Fig. 8 runs at 100-200 A and 18-22 V with a 1.2 mm wire, in a
  mode that Ou assumes is globular (Ou 2018 Table 2 and text).
- Häelsig's η_eff over 85-230 A is 0.83-0.86 (short arc) or 0.77-0.83
  (pulsed). **0.67 is below every calorimetric η_eff in Fig. 3.** The
  lowest is ≈0.69 (spray, ≥ 10 m/min, ≥ 280 A, figure reading).
- **0.67 appears in Häelsig only near the bottom of the pure-Ar
  accumulated (pipe-electrode) values, about 0.69 on average.** Häelsig
  itself says that method under-reads. Ou does not say which number it took
  or how.
- **Ou's other value, 0.82 for ER70S-6, lies inside the η_eff band.** So the
  same paper, citing the same source, gives two values 0.15 apart with no
  stated reason. Material is not a variable in Häelsig.
- **Conclusion.** Häelsig supports a band of about 0.70-0.86 for steel
  GMAW, depending on the transfer mode. 0.67 is outside it. It is a choice
  Ou made, not something derived from the paper Ou cites. If the parked
  steel validation resumes, 0.67 stays as "Ou 2018's own value" (we
  replicate the model), labelled as unsupported by its citation.

## Titanium: decision

**η = 0.77 for Ti-6Al-4V, with 0.70 and 0.86 as the sensitivity pair**
(user decision, 2026-12-06: the pair spans Häelsig's measured band rather
than a single low value).

Reasoning:
1. **0.77 is the value of the model we validate against.** Ou 2021
   Table 1 uses it for Ti. Replicating Ou's model means using Ou's
   parameters unless they are shown to be wrong.
2. **It sits inside Häelsig's band.** It equals the pulsed-arc η_eff mean
   exactly. That is probably where Ou 2021 took it from, though Ou 2021
   does not cite it (inference).
3. **Nothing in Häelsig is specific to titanium.** The transfer to Ti is an
   assumption under any choice. Häelsig does give the DIRECTION for one
   difference that applies to Ti: Ti is shielded with pure Ar, and Häelsig
   says CO2 raises efficiency. The steel numbers are therefore an upper side
   for Ti (inference about direction, not magnitude).
4. **0.70 and 0.86 as the sensitivity pair: the measured band.**
   - 0.70 is Häelsig's spray η_eff mean, and it is close to the pure-Ar
     accumulated measurement (0.69 average). It covers point 3 from below.
   - 0.86 is the top of Häelsig's plate calorimetry: the short-arc points at
     2-4 m/min (figure reading), against a printed short-arc mean of 0.85.
   - Häelsig gives a measured band, not a point, so the sensitivity spans
     the band.
   - This replaces "0.67 / 0.77" for Ti. 0.67 has no support in the source
     (Erratum 8, `docs/references/ou-errata.md`).
5. **Not a free parameter.** η stays fixed while `r_b` is fitted. Any η
   change is reported as a sensitivity, never tuned (the same discipline
   as T_d).

## Consequence for the Ti energy budget

At the Fig. 7 condition (150 A, 20 V, WFS 133 mm/s, 0.6 mm wire, so
V̇ = 150.4 mm³/s): ρ = 4000; staged ∫cp from 300 to 2876 K = 1.6325 MJ/kg
(the two-branch file); L = 0.286 MJ/kg. That gives
**H_d = 4000 × 150.4e-9 × 1.9185e6 = 1154 W.**

| η | I·U·η | surface power I·U·η − H_d |
|---|---|---|
| 0.77 | 2310 W | 1156 W (50%) |
| 0.70 | 2100 W | 946 W (45%) |
| 0.86 | 2580 W | 1426 W (55%) |

Positive in all three cases. T_d = 2876 K is a lower bound (CLAUDE.md, Ti
decisions), so H_d is a lower bound and the surface power an upper bound.

## Status of the earlier "0.67 primary" decision

The decision of 2026-12-06 (η = 0.67 primary, 0.77 sensitivity) was made for
the **Ou 2018 steel validation**, which is now parked. It is unchanged for
steel. For Ti, the decision is the one above.
