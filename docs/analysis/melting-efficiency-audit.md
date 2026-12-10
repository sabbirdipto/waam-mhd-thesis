# Melting-efficiency audit: where the arc's 2406 W goes (option C, 0.6 s)

2026-12-11. Asked by the user: with option C's energy audit closing to -0.29 %, partition the
heat available to the plate into buckets, and compare each with what the macrograph's geometry
implies. The macrograph fuses 10.08 mm² of plate; option C fuses 2.61 mm² at 0.6 s (widest
1745 K plane). Which bucket takes the energy that the real weld spends on melting?

The tool is `tools/melt_audit.py`, which imports `tools/energy_audit.py`, so the definitions are
the same: LATENT=alpha, two-branch cp. The buckets add up to the audit's stored energy plus
losses (2018.84 vs 2018.91 J at 0.6 s). Outputs:
- `results/ou7b-cloud-cavC.melt_audit.T{1745,1725,1585}.txt`;
- production cross-check `results/ou7b-H13enh-prod.melt_audit.T{1745,1585}.txt`.

## 1. Inputs

- Option C, whole domain:
  - arc 1739.79 W + cavity 666.50 W = **2406.29 W** available to the plate;
  - spheres at 1725 K carry 981.71 W, i.e. the wire's enthalpy;
  - total 3388.00 W.
- Cumulative to 0.6 s: 1443.78 J (arc + cavity) + 581.07 J (spheres).
- Energy needed to bring a plate cell from 300 K to the 1745 K isotherm, molten, in the model's
  metal (H13): **1167.0 kJ/kg** = 893.0 sensible + 274.0 latent.

## 2. Partition of the 2406 W, and what the macrograph implies

The plate is every cell below z = 0; the deposit is every cell above. "Fused" means T >= 1745 K
now. "Resolidified" means the cell reached 1745 K at an earlier write and is now below it.
The deposit is reported net of the enthalpy the spheres brought, which is the wire's own.

| bucket | cumulative to 0.6 s, J (% of 1443.8) | rate 0.3-0.6 s, W (% of 2406) | macrograph implies (steady), W (% of 2406) |
|---|---|---|---|
| plate latent (eps1 L) | 76.2 (5.3 %) | 123.0 (5.1 %) | 178.8 (7.4 %) latent of the fused zone |
| plate fused zone, sensible | 55.6 (3.9 %) | 77.8 (3.2 %) | 582.8 (24.2 %) sensible to 1745 K |
| plate melted then resolidified, sensible | 30.7 (2.1 %) | 85.1 (3.5 %) | (in the two rows above) |
| **melting subtotal** | **162.6 (11.3 %)** | **285.9 (11.9 %)** | **761.6 (31.7 %)** = rho A_fus U h |
| plate never fused, sensible | **1258.0 (87.1 %)** | **2091.9 (86.9 %)** | **~1600 (~67 %)**, by difference |
| -- 300-500 K | 156.2 | 175.1 | |
| -- 500-800 K | 249.1 | 444.7 | |
| -- 800-1200 K | 296.2 | 568.3 | |
| -- 1200-1585 K | 259.8 | 445.7 | |
| -- 1585-1745 K | 296.7 | 458.0 | |
| deposit, net of sphere enthalpy | +13.5 (0.9 %) | +3.3 (0.1 %) | ~0 (wire-set, same feed by construction) |
| gas | 0.9 | 1.5 | ~0 |
| radiated | 2.3 (0.16 %) | 5.4 (0.22 %) | ~25-40 W, <= 2 % (inference: 2-3x the pool surface, T^4 at ~2200 K) |
| convected | 0.45 (0.03 %) | 1.0 | a few W |
| walls + open patches | 0.07 | ~0.2 | ~0 (plate edges >= 75 mm away) |
| residual (unaccounted) | 5.9 (0.41 %) | 17.2 (0.72 %) | 0 |

Melting rate from the growth of the fused-zone envelope, at 1745 K:
- 0.3-0.6 s: 23.3 mm³/s, which is 2.8 mm² laid per unit travel and 212 W;
- 0.5-0.6 s: 3.6 mm² and 273 W.

Macrograph: 83.7 mm³/s, i.e. 10.08 mm² and 762 W. The envelope comes from 0.1 s writes, so it
is a lower bound. The melting subtotal in the table is the independent check: 286 W.

## 3. Reading

**Nothing outside the plate is anomalous.** Radiation, convection, boundaries, the deposit's net
gain and the residual together come to about 28 W (1.2 %). The melting gap is 762 - 286 =
**~476 W**. No combination of non-plate buckets can hold it, and the residual is 30 times too
small.

**The anomalous bucket is plate sensible heat below fusion: 2092 W (87 %) against ~1600 W
(~67 %).** The plate takes all of the 2406 W, because the deposit only holds the wire's own
enthalpy. About 490 W more of it stays below 1745 K than in the real weld.

**Where inside the plate:** just below the isotherm. The 1200-1745 K band holds 904 W of the rate,
38 % of the 2406 W and more than the macrograph's whole melting budget. The 1585-1745 K band
alone holds 458 W. Peak plate temperature is only 1831 K at 0.6 s.

**That band is H13's melting range.** The solver has one metal. H13 melts between 1585 and 1725 K,
so the 1745 K isotherm (the 1040 plate's SOLIDUS, the user's measurement choice, setup doc
sec. 8.2) sits 20 K ABOVE the model metal's liquidus. In the model, reaching 1745 K takes the full
latent heat plus 20 K of liquid superheat. In the real 1040 plate, 1745 K is where melting
starts. Measured at the model metal's own melting onset (1585 K, widest plane, 0.6 s):

| | A fus | w | d | d/w |
|---|---|---|---|---|
| option C @1585 K | 9.59 mm² | 7.52 mm | 1.77 mm | 0.235 |
| option C @1745 K | 2.61 | 4.06 | 0.85 | 0.208 |
| macrograph (1745 K in 1040) | 10.08 | 7.10 | 2.80 | 0.394 |

So the AMOUNT of plate the model brings to melting is already about the macrograph's (-5 % in
area, +6 % in width). What is wrong is the SHAPE (-37 % in depth) and the GRADIENT across the
melting range:
- between the 1585 and 1745 K contours there are 1.73 mm laterally on each side
  ((7.52 - 4.06)/2), and 0.92 mm in depth;
- 160 K over 1.7 mm is about 1e5 K/m;
- a 0.5 mm cell cannot sharpen it.

The 1745 K measurement then cuts off most of a broad, nearly isothermal mushy band. This is not
reopened here: 1745 K stays the measurement isotherm. But the 3-4x "melting deficit" at 1745 K
is mostly this band. At 1585 K there is no deficit in amount, only in shape.

**Start-up transient: about half the 0.6 s deficit at 1745 K.** Production (smoke5 inputs, no
cavity; residual -2.9 %, so a looser closure) lays down the following at 1745 K:
- 3.0, 4.5, 5.1, 4.8, 4.8 mm² over successive 0.1 s windows from 0.9 to 1.4 s;
- widest-plane A fus@1745 = 4.73 mm² at 1.4 s, against 2.25 at 0.6 s.

That is still about half the macrograph by 1.4 s. At 1585 K, production lays 13-15 mm² from
1.0 to 1.5 s.

## 4. Conclusion

The deficit is not in the energy budget:
- the budget closes to 0.3-0.7 %;
- losses are 0.3 %;
- the deposit holds exactly the wire's enthalpy;
- the plate receives all of the 2406 W.

It is in how the plate's heat is DISTRIBUTED near the melting temperature: wide, shallow
isotherms with a weak gradient across 1585-1745 K. Two things set that:
1. **Heat transport in and around the pool:** liquid conductivity, the flow field and the
   heat's placement in depth. Both submitted runs probe this: cavC-klam (k 304 -> 30.96) and
   cavC-pinned (cavity heat 1.05 mm deeper).
2. **The single-metal measurement:** a 1745 K contour in an H13 model is a liquid-superheat
   contour, not a solidus.

Point 2 is a decided measurement choice. It is flagged with its size here, not changed.
