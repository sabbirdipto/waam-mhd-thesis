# Phase 3 on Ou 7b: the field-off / field-on pair (user 2026-12-21)

**User:** "i want to start Ou production run with magnetic field on" -> production is NOT a valid field-off partner
(below); "the field that stirs the meltpool. im leaning towards 2s run. run on the cloud."

## 1. Why production (`ou7b-H13enh-rb2-prod`) is not the baseline

Verified by diffing a fresh build against production's inputs (2026-12-21): production differs from a Phase 3 case in
(1) solver 4a019a1 vs f2935e2; (2) prescribed slab current vs current SOLVED through plate and deposit; (3) arc Lorentz
through the CSF damper (doubled, AMENDMENT 7 of zhao-production-transfer.md) vs body force; (4) no Joule heating;
(5) `marangoni_mushy` absent (sec. 24 of the setup doc) vs true; (6) `div(rhoPhi,epsilon1) Gauss linear` vs upwind.
A field-on run against production would mix all six with the field. Every other input is identical (caseParameters,
transportProperties, fvSolution, setFieldsDict, initial/, decomposition).

## 2. The pair

| case | build | differs from its partner |
|---|---|---|
| `ou7b-H13enh-eta0p77-rb2-p3` (FIELD OFF, the steel Phase 3 baseline) | `make_waam_case.py --ou 7b --material H13enh --eta 0.77 --rb 0.002 --darcy 1.6e11 --phase3 --end 2.0` | - |
| `ou7b-H13enh-eta0p77-rb2-p3-Bz50mT` (FIELD ON) | same + `--bfield 0,0,0.05` | `B_applied_T (0 0 0.05)` only (diff -r verified) |

Cloud bundles `cases/ou-steel/cloud/ou7b-cloud-p3-{off,Bz50mT}` (8 ranks, simple (8 1 1), writes 0.1 s, solver
f2935e2): `diff -r` = the B line and provenance only. **Both runs must use the same platform and rank count.**

- **Field:** axial (z), 50 mT. Axial is the stirring field: it acts on the RADIAL part of the solved current
  (J_r x B_z -> azimuthal force, rotation about the arc axis). 50 mT is the only value tested on the Phase 3 model
  (phase3-current-model.md: 1.07e5 N/m3 in the Zhao deposit). Sign +z; reversing it reverses the rotation.
- **Ground:** `substrateBottom` (Ou publishes no ground position; assumed, same as the Zhao Phase 3 runs).
- **End 2.0 s** (user): arc x = +11.6 mm. Not the sec. 23.16 midpoint (that needs 3.614 s).

## 3. Start-up test (2026-12-21, scratch copy of the FIELD-ON case, serial, 20 steps to 2e-4 s)

`Phase 3: arc current SOLVED (potential), ground 'substrateBottom', sigma metal 770000 gas 0.77 S/m`;
`B_applied_T (0 0 0.05)`; max |F| 1.43e5 N/m3 at t = 1e-5 (plate only, radial current x B_z); Joule 2.06 W.
No fatal error. The deposit current path was verified on the Zhao mesh (phase3-current-model.md sec. 6), not here.

## 4. What will be compared (PROPOSED by Claude; to be confirmed by the user before launch)

Field-on minus field-off, both at t = 2.0 s, in the 2.0 s window planes of setup doc sec. 23.21 (x 2.75-3.75):
bead surface width (`bead_toe.py`), penetration and fused area at 1585 K (envelope), crown, deposit area, fill
factor; pool: liquid volume, max surface speed, mean azimuthal velocity about the arc axis in the pool; peak T;
energy residual. **Noise floor unknown:** identical-input runs diverge locally from round-off (sec. 23.22.3: six
metrics identical across decompositions, fields differ locally), so a field effect at the level of a few % in a
single metric is not distinguishable without a repeat. Disclosed with every number.

## 5. Status

Gate: production failed the sec. 23.24 gate (2 misses). **RESOLVED 2026-12-21 ~22:30: the supervisor judged production
satisfactory to move on to Phase 3 (user report; setup doc sec. 23.29).** Disclose the two misses and that production is
not this pair's baseline (sec. 1). Cost estimate ~95-105 vCPU-h per run on 8 vCPU (production 17.4 h to 2.0 s on 6 local
cores, Phase 3 ~1.15x, cloud ~1.75x faster); the cloud account had ~192 vCPU-h after 96242 was stopped.

**LAUNCHED (user 2026-12-21 ~16:10: "push magnetic field on run to cloud and magnetic field off run to this machine.
stop any current run on this machine").** FIELD ON = cloudHPC job 96253 (8 vCPU, estimate 94.1 vCPU-h, ~11.8 h).
FIELD OFF = local `cases/ou-steel/ou7b-H13enh-eta0p77-rb2-p3`, 6 ranks, started 16:10, ~20-23 h. **The pair now
differs in platform, compiler build and decomposition (8 vs 6 ranks) as well as B** (Claude advised against the split;
user's choice). Round-off-level differences grow into local field differences; their size is unknown, so a small
field effect cannot be separated from them without a repeat (e.g. a cloud field-off run). Disclose with every number.
Stopped to free the machine: `zhao-spsl-p3-rb2-eta0p86` at t = 0.1389 s (stopAt writeNow, reconstructed; resumable,
restore `system/controlDict.before-stop`, restart via tools/restart_aligned.sh: off the 0.016 s grid).

## 6. BOTH RUNS STOPPED: not ExaCA-ready (user 2026-12-21: "i need the runs to be ready to export to exaca")

Neither launched case carried the per-step `exacaRecorder` (E1's coded function object), and the cloud job's
controlDict cannot be edited in flight. Stopped: cloud 96253 (soft stop, ~16:40, ~4 vCPU-h, no result read) and
local `ou7b-H13enh-eta0p77-rb2-p3` at t = 0.01088 s (stopAt writeNow). Both superseded, kept.

`make_waam_case.py --exaca` (new): writes the recorder INLINE in controlDict `functions` (the cloud platform flattens
#include), TL = the case metal's Tliquidus read from the built case (H13: 1725 K), cr window 10 K; case name +
`-exaca`. Recorder source `tools/exacaRecorder.template` = E1's, only TL parameterised. Reads T and alpha.metal
only: physics unchanged. Builds without the flag stay byte-identical (Ou default, Zhao p3, Ou p3 field-on: verified
by diff -r against the previous generator). Start-up test (scratch, serial, 10 steps, p3f2935e2): the coded object
compiled at run time and printed `recording from t = 1e-05 (TL 1725 K, cr window 10 K)`. NOT yet exercised on a
melt -> solidify event (needs ~0.05 s of run; the logic is E1's, alloy-independent apart from TL). Cloud risk: the
coded object compiles on the cloud node at start (wmake must be available there; it is, since the platform compiles
the solver): check the job's log for the recording line before trusting the run.
Known recorder limits (E1): cells that only reach the mushy band get no event; restart segments give tm = -1 for
cells molten at the restart. `tools/export_exaca.py` still hard-codes Al (TL 906, Zhao core box): adapt before export.

## 7. RELAUNCHED ExaCA-ready (user 2026-12-21, option a: project rules kept: marangoni_mushy on, upwind)

- FIELD ON: cloudHPC job **96254** (`ou7b-cloud-p3-exaca-Bz50mT`, 8 vCPU, estimate 94.1 vCPU-h). The bundle's
  controlDict survives the platform's rewrite: tested locally by `foamDictionary -expand` then a solver start
  (recorder compiled, recording). On the cloud node, log fetched after `cloudhpc.py sync` (t = 0.00963 s):
  `exacaRecorder: recording from t = 1e-05 (TL 1725 K, cr window 10 K)`, B_applied_T (0 0 0.05).
- FIELD OFF: local `cases/ou-steel/ou7b-H13enh-eta0p77-rb2-p3-exaca`, 6 ranks, started ~16:17; log shows the same
  recording line and B_applied_T (0 0 0).
- 96253 (no recorder) used 1.42 vCPU-h in the end. Account after 96254: ~97 vCPU-h.
- `tools/cloudhpc.py download` now also fetches POSTPROCESS.tar.gz and unpacks postProcessing/ (the recorder's
  events_p*_from*.csv). Archive layout NOT yet seen with content: check at the next sync.

## 8. Gates dropped; ExaCA export next (2026-12-21 ~23:00)

**ALL PHASE 3 GATING DROPPED (user, 2026-12-21 ~23:00):** "drop all the phase 3 gate. tomorrow we will extract the exaca data from the two
H13 runs and give it to my thesis partner. then we will move on to runs with IN625." Dropped: the sec. 23.24 gate as a
condition for Phase 3, the proposed field-off-vs-production section check (sec. 23.29 last bullet), and the Zhao
η 0.86 r_b-calibration sequence (amendments 8, 8b, 9: local `zhao-spsl-p3-rb2-eta0p86` stays stopped at 0.1389 s,
96242 stays stopped, no run 3, no literal-heat-input run). Disclosure of production's two misses (sec. 23.29) stands.
NEXT: (1) 22 Dec, ExaCA export of the Ou 7b Phase 3 pair (96254 field on, local field off) for the thesis partner
(`tools/export_exaca.py`, generalised 2026-12-21: metal TL/TS from the case, Ou MESH_V2 core, lattice snapping);
(2) IN625 runs.

## 9. Production at 2.0 s, the comparison window is NOT solid (2026-12-21, user question)

Window x = 2.75/3.25/3.75 (cell-centre planes, centre 3.25 = midpoint of the bead laid by 2.0 s, 7.9-8.9 mm behind the
arc). Live T at 2.0 s: no cell at or above the liquidus 1725 K (since 1.9 s), but 106-110 metal cells per plane are
still at or above the solidus 1585 K (x 3.25: z -2.25..+2.75, |y| <= 3.25, 1585-1702 K): the bead and the fused core are
MUSHY. Even x = 0.25 has 84 such cells. The 1585 K depth envelope there still grew 2.3-6.5 % over 1.7-2.0 s (conduction
into the near-adiabatic 4 mm plate). So at 2.0 s the deposit shape (width, crown, area) is liquid-free and Darcy-damped,
but penetration is NOT final. Same caveat for the Phase 3 pair read at 2.0 s.

## 10. No extension past 2.0 s (user, 2026-12-21)

"if 2s run is not a blocker for exaca there is no point in extending the run." ExaCA needs only tm, tl (downward
liquidus crossing) and cr; it extrapolates T linearly from tl and uses the solidus only for the run length, so the
mushy state at 2.0 s (sec. 9) does not block it. Expected complete-event range at 2.0 s (from production's live T: all
metal < TL - 10 K up to x = 3.75): x ~ -5..4 mm, steady-width stretch ~0..4 mm. Disclosed in the README: early-bead
(plate still heating), not the steady cooling of a long bead; valid for the field-on vs field-off comparison at equal x, t.

## 11. FIELD ON result at 2.0 s, and its ExaCA export (2026-12-22)

Cloud 96254 COMPLETED (ended ~02:43 +06, 82.97 vCPU-h), clean to t = 2.0 s (no FATAL/NaN), 20 writes, downloaded to
`cases/ou-steel/ou7b-cloud-p3-exaca-Bz50mT` (fields gzipped; `bead_trajectory.py` now accepts `T.gz`, a file-check fix only).

**Bead geometry vs Ou 7b at 2.0 s, window x 2.75-3.75** (`results/ou7b-p3-Bz50mT.vs-ou.t2p0.txt`; errors vs the macrograph):
surface width 8.104 (+9.2 %; production 2.0 s 8.248, +11.2 %), penetration 2.695 (-3.7 %; prod 2.590), crown 2.720 (-1.4 %;
prod 2.869), deposit area 14.68 (+9.3 %; prod 14.73), d/w 0.333 (prod 0.314), fused width at -0.25 7.877 (prod 7.738).
Field-on vs production: width -1.7 %, penetration +4.1 %, crown -5.2 %, deposit -0.3 %. **This is NOT the field effect**:
production differs from the Phase 3 model in six ways (sec. 1). The field effect is field-on minus the local FIELD OFF
run (due ~13:00 22 Dec), with the platform/decomposition noise floor still unknown (sec. 5). Early-bead window, not the
3.614 s midpoint protocol; the window is not final at 2.0 s (sec. 9).

**ExaCA export** (`results/exaca_ou7b-cloud-p3-exaca-Bz50mT/`, + `.tar.gz`): 2152 events in 1677 cells (263 re-melted),
0 restart drops, 0 outside the core, tl <= tm 0, worst lattice offset 4e-5 cells. Steady stretch by the per-x table:
x ~ -4..+5 mm (median cr 143-191 K/s, G 3.7-6.1e4 K/m); x > 6 mm is a partial fast-cooling fringe (485 cells still
molten/cooling at 2.0 s). README carries these caveats (`--notes`).

## 12. Is there stirring? Yes (2026-12-22, user question; `tools/stirring_check.py`, `results/ou7b-p3-pair.stirring.txt`)

Pool = metal > 0.5 and T >= 1725 K; u_theta about the arc axis (x_a = -5 + 8.3 t mm, y = 0), + = counter-clockwise from
above. Without a field the model is mirror-symmetric in y, so the mean u_theta must vanish up to round-off.
FIELD OFF (local, writes 0.1-1.0 s, reconstructed for this check): <u_th> |<= 1e-4| m/s, swirl ratio <u_th>/<|u_h|> |<= 0.005|,
F_theta ~1e-7 N/m3 (round-off), y-asymmetry of pool cells |<= 0.015|.
FIELD ON (cloud, 0.1-2.0 s): <u_th> -0.05 to -0.12 m/s (CLOCKWISE from above, the sign F_theta = -J_r Bz predicts for current
spreading outward under the arc), swirl ratio -0.48 to -0.88 (half or more of the horizontal flow is rotation), F_theta
-7e4 to -9.6e4 N/m3 near the arc (almost all of the horizontal Lorentz force, |F_h| 7.5e4-9.8e4), mean horizontal speed
0.098 vs 0.058 m/s off at 1.0 s (x1.7), pool 433 vs 515 cells at 1.0 s (-16 %), pool skewed to y > 0 (asymmetry +0.03..+0.18).
The signal is ~600x the field-off round-off level, so the platform/decomposition difference cannot produce it. This is the
model's prediction (Phase 3 current model), not a measurement; the pool is ~8 cells across at 0.5 mm.

## 13. FIELD OFF finished (2026-12-22 ~13:00): geometry, ExaCA export, and the field effect

Local `ou7b-H13enh-eta0p77-rb2-p3-exaca` ran clean to 2.0 s (74,289 s wall, no NaN/FATAL), reconstructed in full (20 writes).
Recorder: 2061 events, 512 cells still molten or cooling at 2.0 s.

**Geometry at 2.0 s, window x 2.75-3.75** (`results/ou7b-p3-off.vs-ou.t2p0.txt`, same tools as sec. 11): surface width 8.342
(+12.4 % vs the 7b macrograph), fused width -0.25 7.757, crown 2.839, penetration 2.600 (-7.1 %), deposit 14.73, d/w 0.312.
**The Phase 3 baseline reproduces production at 2.0 s** (8.248 / 2.590 / 14.73): the six model differences move width +1.1 %,
penetration +0.4 %, deposit 0.0 %. Field on minus off: surface width -2.9 %, crown -4.2 %, penetration +3.7 %, fused width
+1.5 %, deposit -0.3 %, d/w +6.7 %. **All within a few %, and the noise floor (cloud 8 ranks vs local 6) is unknown.**

**ExaCA export** (`results/exaca_ou7b-H13enh-eta0p77-rb2-p3-exaca/`, + `.tar.gz`, README with `--notes`): 2061 events in 1671
cells (238 re-melted), 0 restart drops, 0 outside the core, tl <= tm 0, worst lattice offset 4e-5 cells. Steady stretch x -4..+5
(median cr 136-170 K/s, G 3.5-5.3e4 K/m), the same stretch as the field-on export.

**Stirring, full run** (`results/ou7b-p3-pair.stirring.txt`, field-off rows now 0.1-2.0 s): field off <u_th> |<=| 9e-4 m/s, swirl
|<=| 0.009 at every write (mirror symmetry to round-off); field on -0.05..-0.12 m/s, swirl -0.5..-0.9 (sec. 12).

**Solidification conditions, steady stretch x -4..+5 mm** (medians over events; per-1-mm table below):

| | events | cr K/s | G K/m | R mm/s | G/R K s/mm2 | events y>0 / y<0 |
|---|---|---|---|---|---|---|
| FIELD OFF | 1414 | 147.1 | 4.01e4 | 4.63 | 10.60 | 708 / 706 |
| FIELD ON | 1507 | 153.8 | 4.21e4 | 5.25 | 10.90 | 796 / 711 |
| on/off | +6.6 % | +4.6 % | +5 % | +13 % | +3 % | +12 % on the y>0 side |

Per bin: R higher with the field in 8 of 9 bins (+9..+20 %, one -0 %); cooling rate higher in 9 of 9 (+2..+12 %); G mixed
(-11..+24 %). The y>0 excess appears in every bin with the field (off: within +-1 event in every bin), so the side asymmetry is a
field signature, not round-off (the rotation is clockwise from above). sec. 12's "G -16 %, R +19 %" (x -4..-3 only, partial
off data) is superseded: that bin now reads G -11 %, R +16 %.
**What it implies (Kurz-Fisher scaling, inference):** G/R barely moves (+3 %), so the columnar/equiaxed tendency is unchanged;
spacing ~ G^-0.5 R^-0.25 falls by ~5 %. The H13 50 mT axial field refines the predicted spacing by ~5 %, not the ~3x of Wang
2021 (CMT, transverse 20 mT, IN625). Whether ExaCA resolves a side tilt from the 12 % asymmetry is for the partner's runs.

```
#  x mm    n_off n_on   cr_off  cr_on   d%   G_off     G_on    d%   R_off R_on   d%   | y>0/y<0 off   on
 -4..-3    147   141   169.6  173.6    +2  5.293e+04 4.710e+04   -11   4.14  4.80   +16   |  73/74    81/60 
 -3..-2    153   157   155.9  159.4    +2  4.306e+04 4.406e+04    +2   5.08  5.07    -0   |  76/77    82/75 
 -2..-1    167   178   150.7  168.8   +12  3.858e+04 4.566e+04   +18   4.63  5.57   +20   |  84/83    90/88 
 -1..0     160   165   143.9  153.4    +7  3.608e+04 4.046e+04   +12   4.56  5.28   +16   |  80/80    85/80 
  0..1     174   169   144.1  152.8    +6  3.948e+04 4.210e+04    +7   4.51  5.36   +19   |  87/87    86/83 
  1..2     153   171   139.7  144.7    +4  3.641e+04 4.112e+04   +13   4.64  5.18   +12   |  77/76    89/82 
  2..3     147   162   135.8  143.3    +6  3.488e+04 3.676e+04    +5   4.60  5.00    +9   |  74/73    86/76 
  3..4     144   184   136.0  152.4   +12  3.486e+04 4.313e+04   +24   4.90  5.44   +11   |  72/72   100/84 
  4..5     169   180   144.9  149.7    +3  4.611e+04 4.229e+04    -8   5.09  5.63   +11   |  85/84    97/83 
```

**Bead asymmetry with the field (2026-12-22, user question "is the bead tilting to +y correct").** At 2.0 s, planes x 2.75/3.25/3.75:
field-on deposit centroid y = +0.83/+0.81/+0.76 mm (deposit cells y -3.25..+4.25; field off +0.001, -3.75..+3.75), while the
1585 K fusion line keeps the same lateral extent and is slightly DEEPER on -y (column-summed depth difference -0.5..-1.5 mm, 1-3
cells). Direction check, field-on pool r 0.3-3 mm at t = 1 and 2 s: J_z -2.4..-2.5e6 A/m2 (downward, electrode positive), J_r
+1.8..+1.9e6 (spreading outward, 100 % of cells), F_th = -J_r Bz exactly (-9.1e4 / -9.5e4 N/m3), u_th -0.06..-0.07 m/s: clockwise
from above. Clockwise + travel +x sweeps liquid toward +y at the pool REAR (where the deposit freezes) and toward -y at the
FRONT (where the substrate melts): crown displaced to +y, fusion slightly deeper on -y, consistent with both observations.
Consistent with the model's physics; the side FLIPS with field direction or polarity. Not modelled: the field acting on the arc
plasma (a real arc rotates/deflects; ours is a fixed Gaussian). 0.8 mm = 1.6 cells on a pool ~8 cells wide: sign robust, size coarse.

## 14. Production vs the Phase 3 FIELD-OFF baseline: solidification conditions and grain (user 2026-12-22)

"compare the production run and field off run of H13 and predict grain." Production has no per-step recorder (its ExaCA file
was rebuilt from 0.1 s saves: cr poor upstream of x ~ 10 mm), so the two exports are NOT compared directly. Instead
`tools/front_gr.py` evaluates BOTH runs the same way from the saved fields at 1.0 / 1.5 / 2.0 s: trailing liquidus front
(metal, |T - 1725| <= 25 K, <= 12 mm behind the arc, dT/dx > 0), quasi-steady cr = U_S dT/dx, G = |grad T|, R = cr/G.
Output `results/ou7b-prod-vs-p3off.front_gr.txt`.

**Method check** against the field-off per-step recorder (sec. 13, steady stretch medians cr 147.1 K/s, G 4.01e4, R 4.63 mm/s):
front method at 2.0 s gives cr 147, G 3.45e4, R 4.71: cr and R agree, G 14 % low (different cell populations). Good enough
for RELATIVE comparisons.

**Production vs field off (medians, 2.0 s):** cr 153 vs 147 K/s, G 3.53 vs 3.45e4 K/m, R 4.76 vs 4.71 mm/s; all classes and
times within ~5 % (bottom class at 1.0 s +12 %, n = 40). Implied relative spacing change <= ~2-4 % (lambda2 ~ cr^-1/3,
lambda1 ~ G^-1/2 R^-1/4). **Same solidification conditions, so the same predicted grain structure**, as expected: the two runs
share the process and differ only in the six model details (geometry within ~1 %, sec. 13). A 2-4 % difference is below what
a 0.5 mm grid resolves (G not mesh-converged).

**Grain prediction (both runs; qualitative, from G and R):**
- Fusion line (z < -0.5 mm): G ~7.3e4 K/m, R ~2.1 mm/s, G/R ~32-34 K s/mm2. Upper pool / deposit: G ~3.0e4, R ~5.2-5.4
  (R -> U_S cos theta), G/R ~6. G/R falls ~5-6x from fusion line to top; cr ~120-150 (bottom) and ~150-175 K/s (top).
- Planar-front limit G/R >= dT0/D_l: with the model's 140 K freezing range and an ASSUMED typical liquid diffusivity
  ~1e-9 to 5e-9 m2/s, the limit is ~3e4 to 1.4e5 K s/mm2, three to four orders above ours: **dendritic everywhere**.
- Expected structure: epitaxial columnar dendritic grains from the fusion line, tilting toward the arc (travel) direction
  and toward the bead top as R rises; the lower G/R near the top favours equiaxed/finer structure there, but whether a CET
  occurs needs nucleation parameters (density, undercooling) we do not have for H13: ExaCA decides.
- Absolute spacings and grain sizes are NOT predicted here (no H13 spacing correlation adopted; ExaCA gives the grains).
  Room-temperature H13 is martensitic after solid-state transformation; ExaCA predicts the solidification grains only.
- For the partner, the FIELD-OFF per-step export is the better H13 baseline than production's save-based export.

## 15. Field ON vs field OFF: grain (user 2026-12-22, "compare grain with field on case")

Same method as sec. 14 (`tools/front_gr.py`, now also split by side y>0 / y<0), off vs on at 0.5-2.0 s:
`results/ou7b-p3-off-vs-on.front_gr.txt`; growth direction (unit grad T at the front) `results/ou7b-p3-off-vs-on.growth_direction.txt`.

**Overall scale: no resolvable change.** At 1.5-2.0 s (pool developed) the whole-front medians move cr -1 %, G -1..+1 %, R +3 %,
G/R -3..-7 %: implied spacing change < 1 %. That is inside the ~5 % spread between production and field off (sec. 14, model
details only), so it cannot be called a field effect. (The recorder comparison of sec. 13 gave R +13 %, cr +5 %, G +5 %:
different population, same verdict: a few %.) At 0.5-1.0 s, while the pool forms, larger swings (R +20 %, G/R -25..-29 %).

**The field breaks the left-right symmetry: this is the robust effect.** Field off is mirror-symmetric to the digit (identical
y>0 / y<0 numbers at every time, a check on the method). Field on, consistently at 1.0, 1.5 and 2.0 s:
- y<0 side: cr +12..+21 %, G +11..+18 %: finer (lambda2 -4..-6 %, lambda1 -5..-10 %), G/R +13 % at 1.5-2.0 s (more columnar-stable).
- y>0 side: G -10..-16 %, R +4..+22 %, G/R -14..-32 %: slightly coarser (lambda1 +4..+6 %) and lower G/R (more prone to an
  equiaxed transition, if one occurs at all).
- Front cells redistribute toward y>0 (2.0 s: 227 / 155 vs 186 / 186), the deposit shift of sec. 12-13.
- **Growth direction** (grains grow up grad T): field off leans 27 deg inward from vertical on both sides at 1.5-2.0 s; field on
  leans 33 deg on y>0 and 17-19 deg on y<0. The lean toward the arc (travel) is unchanged (34-37 deg both runs).
  Prediction: asymmetric columnar grains, steeper (more vertical) on -y and more inclined toward the centre on +y; the side flips
  with the field sign. Part of the +y lean is the deposit's +0.8 mm shift (the grains see the shifted geometry).
Caveats: 0.5 mm grid (G not mesh-converged); cloud 8 ranks vs local 6 (noise floor unknown, but it cannot create a consistent
mirror asymmetry in a symmetric case); absolute grain size and any CET need ExaCA with H13 nucleation inputs.

**Why the grain SCALE does not change (user question, 2026-12-22).** (1) The scale is set by G and R at the front. R ~ U_S cos(theta)
is fixed by the travel speed and the pool shape; G R is fixed by the heat input per length and conduction through the solid. The
field changes neither the heat input (3388 W both) nor the plate, and the pool shape moved only ~3 % (sec. 13). (2) In the H13enh
model the liquid's heat transport is mostly conduction: Ou's enhanced k 304 is 9.8x molecular (30.96) and mu is 18x, so with u ~
0.05 m/s and L ~ 3 mm the Peclet number is ~3 (molecular k: ~31; IN625: ~31) and Re ~11 (IN625 ~180). Doubling the peak speed
moves little heat. (3) Solidification happens in the mush, where darcy_A 1.6e11 gives a damping coefficient of 3.2e11 kg/m3s at
f_l 0.5 (2.2e9 at 0.9): a 1e5 N/m3 force drives 3e-7 (5e-5) m/s there, i.e. the stirring does not reach the dendrite tips.
(4) The routes by which real EM stirring refines grains (dendrite fragmentation, extra nucleation/CET, thermoelectric MHD) are not
in the model; only the thermal route (G, R into ExaCA) is. The IN625 pair (no enhancement, Pe ~10x, darcy_A 1.728e9) is the
stronger test of route (2)-(3).
