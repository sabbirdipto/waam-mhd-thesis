# Mukherjee 2018 against Ou 2021 (Ti-6Al-4V), and IN625 sourcing (2026-12-06)

Source: T. Mukherjee, H.L. Wei, A. De, T. DebRoy, *Heat and fluid flow in
additive manufacturing – Part II: Powder bed fusion of stainless steel, and
titanium, nickel and aluminum base alloys*, Comput. Mater. Sci. 150 (2018)
369-380 (`docs/references/papers/TMukherjee 2018.pdf`).
- This is Ou 2021's ref. [36]. Ou 2021 Table 1 is captioned "Thermo-physical
  properties and droplet parameters of Ti-6Al-4V and H13 tool steel
  [36,37]".
- [37] is Mills, Su, Li, Brooks, ISIJ Int. 44 (2004) 1661, which covers
  **stainless steel**.
- Mukherjee's Table 1 covers SS 316, Ti-6Al-4V, IN 718 and AlSi10Mg, cites
  Mills 2002 [23], and states: "T represents temperature in K ranging from
  ambient to the solidus temperature".

Values below were read from the PDF text layer and checked against the
table layout.

## 1. Ti-6Al-4V: Ou 2021 Table 1 against Mukherjee 2018 Table 1

| property | Ou 2021 | Mukherjee 2018 | |
|---|---|---|---|
| Liquidus | 1928 K | 1928 K | agree |
| Solidus | 1878 K | 1878 K | agree |
| k solid | 1.57 + 1.6e-2 T − 1e-6 T² | same | agree |
| cp solid | 492.4 + 2.5e-2 T − 4.18e-6 T² | same | agree |
| **k liquid** | **34.60** | **not given** | no source in [36] or [37] |
| **cp liquid** | **831.08** | **not given** | no source in [36] or [37] |
| **Latent heat** | **2.86e5 J/kg** | **2.84e5 J/kg** | **disagree, −0.7%** |
| Density | 4000 | 4000 | agree |
| Viscosity | 4.0e-3 | 4e-3 | agree |
| dγ/dT | −0.26e-3 | −0.26e-3 | agree |
| Volumetric expansion β | not given | **2.5e-5 /K** | Mukherjee only |

Findings:

1. **Latent heat: an erratum candidate, and immaterial.** Ou prints 2.86e5,
   while its cited source prints 2.84e5. The difference is 2 kJ/kg, which
   is 0.1% of the 1.92 MJ/kg droplet enthalpy at 2876 K. **Use Ou's
   2.86e5.** Ou is the model being replicated, and the number cannot move
   any result. The property file carries the note.
2. **Ou's liquid cp (831.08) and liquid k (34.60) have no traceable
   source.** Mukherjee's table stops at the solidus by its own caption, and
   [37] is a stainless-steel paper. They may come from Mills 2002, which is
   Mukherjee's own source (inference; Mills 2002 is not in hand). They are
   kept, tagged `[OU21]` with the provenance gap stated, because they are
   the values Ou's model ran with. **Recorded as Erratum 9**
   (`docs/references/ou-errata.md`).
   - These are the numbers that create the 58% cp step. Under the
     two-branch cp they are written exactly, so whether they are right is
     now a sourcing question, not a fitting one.
3. **β = 2.5e-5 /K, now taken from Mukherjee.** Ou 2021 gives no β. The
   earlier file used 5e-5 [CHOSEN]. Mukherjee labels it a "volumetric
   expansion coefficient", and the solver's Boussinesq term uses a
   volumetric β. Halving β halves the buoyancy, which is small next to
   Marangoni in any case.
4. **Everything else agrees** to the printed digit. Ou's Table 1 for Ti is
   Mukherjee's Table 1 plus two liquid values, with one latent-heat digit
   different.

## 2. IN625: the primary source does not contain it

**Mukherjee 2018 has no Inconel 625.** Its nickel alloy is **IN 718**. Ou
2021 has no nickel alloy at all: Table 1 is Ti-6Al-4V and H13 only. "Taking
Inconel from Mukherjee keeps us consistent with Ou" works for IN718, not for
IN625.

What exists for IN625:
- **Special Metals datasheet** (`inconel-alloy-625.pdf`, SMC-063). It gives:
  - ρ 8.44 g/cm³;
  - melting range 1290-1350 °C (1563-1623 K);
  - cp from −18 to 1093 °C (marked "calculated");
  - k from −18 to 982 °C;
  - electrical resistivity 129 µΩ·cm at 21 °C rising to 134 at 1093 °C;
  - permeability 1.0006 at 200 Oe, Curie point −196 °C (non-magnetic).
  - **No liquid data. No latent heat, viscosity or dγ/dT.**
- **ExaCA ships IN625 interfacial-response coefficients**
  (`examples/Materials/Inconel625.json`), and it ships none for IN718. See
  `exaca-inputs-irf.md`. This is the one argument for IN625 over IN718.

### What the provisional file does (`materials/transportProperties.IN625`)

| quantity | value | tag |
|---|---|---|
| ρ | 8440 | [SMC] (Mukherjee's IN718 is 8100) |
| Ts / Tl | 1563.15 / 1623.15 K | [SMC] melting range |
| cp solid | 338.938 + 0.243736 T (linear fit, worst 0.35%) | [SMC], extrapolated above 1366 K |
| cp liquid | 734.5 = solid fit at the liquidus | [ASSUMED] no step |
| k solid | 6.1567 + 1.17865e-2 T + 2.53e-6 T² (worst 1.40%) | [SMC], extrapolated above 1255 K |
| k liquid | 31.9 = solid fit at the liquidus | [ASSUMED] no step |
| σ_e | 7.46e5 S/m (134 µΩ·cm, 1093 °C) | [SMC], liquid not given |
| L | 2.09e5 | [BORROWED-IN718] Mukherjee |
| μ | 5e-3 | [BORROWED-IN718] Mukherjee |
| dγ/dT | −0.37e-3 | [BORROWED-IN718] Mukherjee |
| β | 4.8e-5 | [BORROWED-IN718] Mukherjee |
| γ | 1.8 N/m | [CHOSEN] |
| emissivity | 0.4 / 0.3 | [CHOSEN] |

Cross-checks against the datasheet: density, conductivity and melting range
all come FROM the datasheet, because there is no primary-source value to
check them against. Where the IN718 proxy can be compared:
- ρ is 8100 vs 8440 (IN718 is 4% lighter);
- the IN718 melting range is 1533-1609 K, 30 K lower and 16 K wider.

**Status: PROVISIONAL.** Five liquid or interfacial properties are proxies,
and the liquid cp and k are assumptions. Before IN625 is thesis-bound, it
needs a liquid-property source (Mills 2002 is the natural one, because it is
Mukherjee's own source).

**Decision (user, 2026-12-06): IN625, not IN718.** The case for IN718
rested on matching Ou's property source. But Ou never modelled a nickel
alloy, so neither choice inherits anything from the paper we validate
against. ExaCA coefficients cannot be invented; properties can be improved.
Mills (2002) is expected from the supervisor and likely covers IN625. Every
stand-in is tagged so it can be replaced in one pass:
- `[BORROWED-IN718]` for L, μ, dγ/dT and β;
- `[ASSUMED]` for liquid cp and k.

Find them with `grep -n 'BORROWED-IN718\|ASSUMED' materials/transportProperties.IN625`.
