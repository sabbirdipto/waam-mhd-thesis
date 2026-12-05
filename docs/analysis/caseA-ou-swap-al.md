# Case A (Ou surface Gaussian on Al-5Mg): preparation, verification, and why it was NOT launched

**Date:** 2026-12-06, overnight session. **Commits:** `b511fde` (step 1),
`fd2db9f` (step 4), `2d08e25` (step 5), plus this document's commit.
**Scope:** the Al-5Mg thesis case (135 A / 16 V, 20 mm/s, 0.5 mm, discrete
droplets) with exactly two single-variable changes in play, in separate
cases: the arc heat source (Goldak → Ou) and darcy_A. The Ou steel
validation is parked.

## Outcome

**Case A was not built and not launched.** Two verification steps failed.
The rule for the session was not to launch on a failed verification, so
neither failure was patched over:

1. **Step 2, the energy-budget swap check, FAILS.** Goldak gives 1113.7 W,
   Ou gives 1073.7 W. The cause is not the two the brief anticipated
   (a double subtraction, or a wrong η default). The two paths compute the
   droplet enthalpy H_d differently. See §2. This needs a decision.
2. **Step 6, the Goldak bit-identity check, FAILS, as a direct consequence
   of step 4.** The Al-5Mg cp polynomial had to change (the old one has a
   real root at 2583 K). The only byte difference is that polynomial: §6.

Two further findings bear on how case A must be built:

3. **The generator cannot reproduce C1-c1p6.** C1 carries hand-added keys
   in caseParameters and transportProperties, and modified field files.
   Case A has to be built by copying C1's inputs (§7).
4. **Corrections to the brief's numbers.**
   - **C1's arc power is 1113.7 W, not 790 W.** 790 W is the η = 0.70 era:
     A1′, 2160 × 0.70 − 722. With η = 0.85 and Zhu's H_d = 722 W,
     2160 × 0.85 − 722 = 1113.7, which is what C1 ran (caseParameters
     `arc_power_W 1113.7`, log "renormalised … to 1113.7 W"). The brief's
     "−1046" does not appear anywhere.
   - **C1 is a FULL domain (`sym full`), not half.** The Ou
     renormalisation factor is still ~2.0, but for a different reason:
     the source is gated by the metal fraction, which takes the metal half
     of a symmetric interface band (`updateArcSource.H` header). In the
     30 ms steel test the line read "intercepted 99.5% of target, metal
     side 49.7%, renormalised ×2.01". Expect the same pair for A:
     intercepted near 100% and a factor near 2. Low "intercepted" means
     the source is off the workpiece; a factor far from 2 means the
     interface band is under-resolved.

## 1. Step 1: Ou η default (done, `b511fde`)

`ARC_ETA_OU = None` now means ETA_TOTAL, the same total efficiency the
Goldak path uses (0.85). 0.67 is available only as an explicit override.
An Ou steel case (`OU_CONDITION` set) refuses to build without it,
because there the aluminium default would be wrong in the other
direction.

`ARC_MODEL = "ou"` alone now swaps only the heat source and keeps every
Zhao/Al-5Mg condition. Before this change, Ou mode always required the
steel settings (condition, material, droplets), so an aluminium Ou case
could not be generated at all.

## 2. Step 2: the swap does NOT conserve the budget as the paths stand

Generator, everything identical except `ARC_MODEL`:

```
goldak  energy U*I 2160 W -> droplets (eta_2 0.334) 722 W at 1506 K
        arc source (eta_1 0.516) 1114 W                         = 1113.67 W
ou      Hd = rho*Vdot*[int cp dT 300->1506 K + L]
           = 2650 x 1.6965e-07 x 1.6958 MJ/kg = 762.3 W
        arc source Ou: I*U*eta 1836 W (eta 0.85) - Hd 762 W   = 1073.65 W
```

**Why they differ.** The brief's algebra is right: η₁·U·I and η·U·I − H_d
are the same expression, provided both use the same H_d. They do not:

- **Goldak path:** H_d is Zhu Eq. 9 with hand constants,
  `CP_S·(T_SOL − T_AMB) + CP_L·(DROP_T − T_LIQ) + LATENT`
  = 1050·515 + 1180·600 + 3.58e5 = **1.6068 MJ/kg**.
- **Ou path:** since `fad9b1b`, H_d is the accounting identity:
  ∫poly_cp dT from 300 to 1506 K plus L, on the solver's own polynomial
  = **1.6958 MJ/kg**. This is the energy the solver actually injects with
  each droplet. The solver recomputes it and refuses any other value, so
  the Ou path cannot be made to use Zhu's number.

The 89 kJ/kg gap (× 4.4956e-4 kg/s = 40.0 W):

| piece | Zhu constants | solver integral | difference |
|---|---|---|---|
| solid 300 → 815 K | 1050 × 515 = 540.8 kJ/kg | mean cp 1019.5 → 525.0 | −15.7 |
| mushy 815 → 906 K | **omitted** | 104.5 | **+104.5** |
| liquid 906 → 1506 K | 1180 × 600 = 708.0 | mean cp 1180.3 → 708.2 | +0.2 |
| latent | 358.0 | 358.0 | 0 |

**Zhu's form has no sensible heat across the 91 K freezing range.** It is
the same omission the blind check caught in `hd_budget.py`'s steel
enthalpy on 2026-12-06.

**What this says about C1 (a finding in its own right).** C1 subtracted
722 W for the droplets, but its droplets carried 762 W into the solver
relative to 300 K. Its workpiece therefore received 1113.7 + 762.3 =
1876 W = **0.869 · U·I, not 0.85**. Under-subtracting H_d raised the
effective η by 1.9 points. This does not invalidate C1, but it is what
"η = 0.85" meant in every Goldak case since the droplets went in.

**Options — this is a decision, not a fix I could make silently:**

- **(a) A at 1073.7 W** (the identity, η = 0.85 exactly). Against C1, A
  then changes the distribution AND the surface power (−40 W, −3.6%;
  total input 1836 vs 1876 W). Not single-variable against C1.
- **(b) A with η = 0.8685**, so that 1876 − 762.3 = 1113.7 W at the
  surface. Total energy is identical to C1, so the comparison is
  single-variable. But it carries Zhu's omission forward as an odd η.
- **(c) Put the Goldak path on the identity as well**, so both paths
  print 1073.7 W, and run a fresh Goldak reference ("C1′": c = 1.6,
  identity H_d, new cp) beside A. The swap is then exactly
  single-variable, and C1′–A is a clean pair. **Recommended**, because the
  cp change (§4) already forces a fresh Goldak reference, so (c) costs no
  extra run. It does change every future Goldak case's power, by the
  same 40 W.

## 3. Step 3: r_b = 1.633 mm (set in the generator; provenance text below)

No case was built, so there is no case provenance file yet. This is the
text to put in it, dated 2026-12-06, and it is also in the generator
comment beside `ARC_RB`:

- **Anchor 1, energy-equivalence to Goldak's transverse profile.**
  Goldak's exp(−3y²/b²) matched to Ou's exp(−y²/2r_b²) requires
  3/b² = 1/(2r_b²), so r_b = b/√6 = 4.000/2.449 = **1.633 mm**. This holds
  the lateral footprint fixed, so the only thing changing is the depth
  distribution.
  - **Caveat:** b = 4 mm was Zhao's choice, not a measurement, so this
    anchor inherits that choice.
- **Anchor 2, physical arc radius (the independent check).** Measured GMAW
  arc flux distribution radii at 100–200 A run roughly 1.5–3 mm. 1.633 mm
  is at the low end but inside the band.
- **What the swap changes besides depth.** Goldak is asymmetric in x:
  a_f = 3 mm, a_r = 6 mm, i.e. σ = a/√6 = 1.22 and 2.45 mm. Ou is
  circular (σ = 1.633 mm both ways). The swap therefore removes the depth
  distribution AND symmetrises the footprint along the travel direction,
  narrowing the rear lobe and widening the front. Both belong in the
  writeup.

## 4. Step 4: cp fits now carry a hard root constraint (done, `fd2db9f`)

`materials/cp_fit.py` is used by both generators:
- reject any degree with a real root in (0, 5000) K;
- reject if ∫cp dT from TRef to T_d is off the exact piecewise integral by
  ≥ 0.1%;
- take the lowest degree that passes.

Local error is reported but does not decide.

```
Al-5Mg: poly_cp degree sweep (int err = int cp dT 300->1506 K)
  deg  max local      at   int err max H(T) err  first root <5000 K  verdict
    1     12.71%    300K   -1.167%       10.66%                none  reject
    2      3.74%    907K   -0.019%        1.39%              3835 K  reject
    3      3.20%    300K   +0.019%        1.57%                none  PASS  <- chosen (lowest passing)
    4      2.35%    907K   +0.087%        0.81%                none  PASS
    5      1.63%    907K   +0.019%        0.20%              2583 K  reject   <- USED UNTIL NOW
    6      1.60%    907K   +0.015%        0.25%              2837 K  reject
    7      1.32%    907K   -0.016%        0.11%                none  PASS

H13: poly_cp degree sweep (int err = int cp dT 300->2673 K)
    1     12.05%   1725K   -1.312%       10.61%                none  reject
    2      7.94%    300K   -0.135%        6.39%                none  reject
    3      6.34%   1725K   +0.133%        0.84%              4416 K  reject
    4      5.19%   1725K   +0.045%        2.86%                none  PASS  <- chosen
    5      4.87%   1725K   +0.052%        0.48%                none  PASS
    6      4.40%   1725K   +0.022%        1.17%              4009 K  reject   <- used until now
    7      4.09%   1725K   -0.033%        0.32%              3372 K  reject

AISI1040: poly_cp degree sweep (int err = int cp dT 300->2673 K)
    1      0.30%   1745K   -0.009%        0.15%                none  PASS  <- chosen
    2-6    0.28-0.30%       <0.02%       <0.15%                none  PASS
    7      0.27%   1745K   +0.001%        0.02%              4140 K  reject
```

**THE ALUMINIUM cp POLYNOMIAL CHANGED: degree 5 → degree 3.**
- The degree-5 fit used by every Al case to date, C1 included, crosses
  zero at **2583 K**; cp(2583) = −2 J/kg·K.
- C1 never got near it: the hottest metal in any C1 write is 1505.8 K
  (droplet cells, t = 0.10 s), so its results are unaffected.
- A surface Gaussian concentrates the flux, though, so case A is exactly
  the case where the surface could approach it.
- **A fresh Goldak reference run is now required before anything is
  compared with C1.** A case with the new cp and C1 differ in two things.

Old vs new Al-5Mg enthalpy, kJ/kg above 300 K:

| T (K) | exact | old deg 5 | new deg 3 | new error |
|---|---|---|---|---|
| 400 | 92.3 | 92.3 | 90.8 | −1.57% (−1.5 kJ/kg) |
| 815 | 524.2 | 525.0 | 526.8 | +0.50% |
| 906 | 629.5 | 629.6 | 630.6 | +0.17% |
| 1200 | 976.4 | 976.3 | 974.9 | −0.16% |
| 1506 | 1337.5 | 1337.8 | 1337.8 | +0.02% |
| 2583 | 2608.4 | 2403.3 (cp < 0) | 2637.2 | +1.1% |

The new fit is worse locally in the 300–900 K band (up to 0.5% in H,
3.2% in cp). That is the price of "lowest degree": degree 7 also passes,
with a 0.11% enthalpy-curve error. The rule chose 3, as specified.
Whether to prefer the best passing degree over the lowest is worth a
second look before the fresh reference is run.

The brief said degree 4 had the best integral error in its H13 sweep.
Here degree 6 has the best integral error overall (+0.022%), but it is
rejected for its root. Degree 4 is the best of the passing degrees
(+0.045% vs +0.052%) and is chosen.

## 5. Step 5: darcy_A for Al-5Mg (done, `2d08e25`)

Carman–Kozeny: darcy_A = 180μ/d², with μ = ν·ρ = 4.71698e-7 × 2650 =
1.25e-3 Pa·s from the case file.

| darcy_A | d | |
|---|---|---|
| 1e6 (upstream default) | 474 μm | the cell size; not a physical choice |
| 1e7 (M3) | 150 μm | |
| 5.6e8 – 9.0e9 | 20 – 5 μm | the WAAM Al SDAS range |
| **1e9** | **15 μm** | **chosen** |

In the generator, `DARCY_A = DARCY_A_CK` appends an explicit entry with
this arithmetic, computing μ from the case file's own ν and ρ. Tested in
a scratch build. The default `None` writes nothing, so B and C get 1e9
and the default build is unchanged; it is never folded into the swap.
CLAUDE.md records that M3's "not the lever" covers 1e6–1e7 only, and that
1e9 is an open test.

**C1 already sets `darcy_A 1.0e6` explicitly**, by hand, together with
`darcy_q 1.0e-3` (see §7). Case B is therefore a one-line edit of C1's
copied transportProperties. A copied C1 file contains the OLD degree-5
cp, so B built that way inherits the 2583 K root. Whether B/C keep C1's
cp, for comparability with C1, or take the new one, which needs C1′, is
the same decision as §2 (c).

## 6. Step 6: Goldak bit-identity — FAILS, cause isolated to step 4

I built a Goldak case with the pre-session generator (`83fd163` and its
materials file) and another with HEAD, both in the scratchpad, then ran
`diff -r` over the whole case directory:

```
constant/transportProperties
<     // Max fit error 1.6% over 300-2000 K.
<     poly_cp  (1.092350e+03 -1.799618e+00 5.469633e-03 -5.762850e-06 2.611187e-09 -4.336337e-13 0 0);
>     // Degree 3, chosen by materials/cp_fit.py: ...
>     poly_cp  (5.744262e+02 1.209314e+00 -7.819197e-04 1.645375e-07 0 0 0 0);
```

That is the only difference, and the printed generator output is
identical. **The HEAD generator run against the OLD materials file
produces a byte-identical case directory**, so steps 1, 3 and 5 changed
nothing on the Goldak path. The failure is entirely the intended cp
change.

## 7. The generator does not reproduce C1-c1p6

A Goldak case built by the HEAD generator, compared file by file with C1's
inputs:

| file | |
|---|---|
| g, turbulenceProperties, fvSchemes, fvSolution, blockMeshDict, setFieldsDict, decomposeParDict | identical |
| caseParameters | C1 adds `arc_lorentz true`, `sigma_j_m`, `substrate_L_m`, `gas_Q_m3_s`, `gas_Rn_m`, `gas_Rw_m` (hand-added after the patch tools), and `goldak_c_m 0.0016` (set with foamDictionary) |
| transportProperties | C1 adds `marangoni_mushy true`, `h_conv_Wm2K 80`, `darcy_A 1.0e6`, `darcy_q 1.0e-3`, and `electromagnetics false` |
| controlDict | differs (endTime 2, startFrom latestTime, …) |
| U, p_rgh, T | differ: C1 holds `.gbak` copies from the shielding-gas patch |
| Allrun | differs by 6 lines |

CLAUDE.md said "everything else now lives in the generator". **For C1
that is not true.** Regenerating C1 from the generator would silently drop
the arc Lorentz force, the shielding gas, the mushy-zone Marangoni, the
surface convection and the Zhao darcy_q. **Case A must be built by
copying C1's input files**, not from the generator. This also means the
Goldak bit-identity check above verifies the generator, not C1's inputs.

## 8. Solver bit-identity against C1 itself — PASSES

**Question.** Does the solver built at HEAD (`fad9b1b` sources) reproduce
C1, which ran on `6612ce9`? Everything since then is supposed to be off on
the Goldak path: the Ou source, the projected CSF weight, droplet pressure
mode, the H_d identity and the droplet energy tally.

**Test.** I copied C1's own inputs (`0.orig`, `constant/` without
polyMesh, `system/`, `Allrun`) to the scratchpad and set endTime to 0.02.
The run used the same 6-rank (6 1 1) decomposition, ran 2000 steps and
ended cleanly. I then compared every field file in `processor*/0.02/`
against C1's own `processor*/0.02/`.

**Result: 150 of 150 files are byte-identical** (25 fields × 6
processors, `uniform/` excluded). The first arc line matches to the last
digit: "1091.752586 W in metal below the surface, renormalised
x1.020102919 to 1113.7 W".

The current binary is therefore a valid stand-in for C1's on the Goldak
path. A Goldak reference run today (C1′) differs from C1 only in what its
inputs change.

## 9. Recipe for case A, once §2 is decided

1. New directory, e.g. `cases/00-tutorials/waam-arc-01-A-ou-rb1p633`. Copy
   C1's `0.orig/`, `Allrun`, `constant/` (without polyMesh), `system/`.
   Not `--force`.
2. In `constant/caseParameters`:
   - delete `goldak_af_m`, `goldak_ar_m`, `goldak_b_m`, `goldak_c_m`;
   - add `arc_rb_m 0.001633`, `arc_eta <0.85 or 0.8685>`,
     `arc_voltage_V 16`;
   - set `arc_power_W` to I·U·η − H_d, which the solver checks to 0.1%.
     H_d is computed by the solver from the copied cp polynomial.
   - Keep everything else, including `arc_current_A 135`, which the Ou
     power needs.
3. In `system/controlDict`, set `endTime 1.2` and keep
   `writeControl adjustableRunTime`.
4. Write SOLVER_COMMIT (the built HEAD) and PROVENANCE with §3's text, then
   commit and push before launching.
5. Under option (c), A uses the NEW cp and C1′ is run beside it. Under (a)
   or (b), A keeps C1's copied cp (degree 5, root at 2583 K): watch max(T).
