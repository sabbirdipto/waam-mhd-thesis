# ExaCA: interfacial response function, inputs, and available alloys (2026-12-06)

Sources:
- J. Rolchigo et al., *ExaCA: a performance portable exascale cellular
  automata application for alloy solidification modeling*, Comput. Mater.
  Sci. 214 (2022) 111692 (`docs/references/papers/rolchigo 2022 exaca.pdf`).
- The ExaCA repository, github.com/LLNL/ExaCA, master at **aaf79ed**
  (2026-09-11; 2.2.0-dev; the last tag is 2.1.0). I read the repository
  contents and the source directly (`src/CAinputs.hpp`,
  `src/CAtemperature.hpp`).

Compared against `docs/analysis/E1-ExaCA-Data-Explained.pdf` (20 Sep) and
`tools/export_exaca.py`.

## 1. The interfacial response function (IRF)

Rolchigo 2022, Sec. 2.1.2: "The interfacial response function used by ExaCA
is a polynomial:

    V = A (ΔT)^3 + B (ΔT)^2 + C (ΔT) + D

where ΔT is the local undercooling inside of an active cell". Here V is the
growth velocity of the grain envelope, in m/s, and ΔT is in K.
- The paper uses Rai et al.'s coefficients, "a pure nickel interfacial
  response function that was adjusted to approximate solidification of an
  Inconel alloy". Table 1 gives A = −1.0302e-7 m/(K³·s),
  B = 1.0533e-4 m/(K²·s), C = 2.2196e-3 m/(K·s), D = 0, and ΔT0 (freezing
  range) = 210 K.
- **The current code is broader than the paper.** `function` in the
  material JSON is one of:
  - `cubic` (the paper's form);
  - `quadratic`;
  - `power` (A·ΔT^B + C);
  - `exponential`.

## 2. What ExaCA needs

From Rolchigo Table 1 and `CAinputs.hpp`:

| input | Rolchigo's OpenFOAM example | note |
|---|---|---|
| CA cell Δx | 1.667 µm | **temperature data must be at THIS resolution** (below) |
| Δt | 0.3 µs | |
| Nucleation density N0 | 1e13 m⁻³ | JSON `Nucleation.Density` is **in units of 1e12 m⁻³** (so 10) |
| Mean nucleation undercooling ΔT_N | 5 K | `Nucleation.MeanUndercooling` |
| Its standard deviation ΔT_σ | 0.5 K | `Nucleation.StDev` (not "StDevUndercooling") |
| Material file | IRF coefficients + `freezing_range` | `examples/Materials/*.json` |
| Substrate | grain size or orientation file; `BaseplateTopZ` | defaults to Z = 0 if absent |
| Orientations | Euler-angle or rotation-matrix file | shipped in `examples/Substrate/` |
| Temperature data | CSV `x,y,z,tm,tl,cr` (m, s, K/s), or binary `.catemp` | one row per melt event |

- **`freezing_range` is not used for growth.** `CAtemperature.hpp:826`:
  `solidus_time = t_liquidus + freezing_range / cooling_rate_cell`. It only
  sets the estimated last time step, which is how long the CA keeps
  running. A wrong value makes the run too short (truncated growth) or too
  long (wasted time). It does not change growth rates.
- **Resolution.** If `HeatTransferCellSize` is given, ExaCA prints: "Heat
  transport data cell size is no longer an input used in ExaCA, temperature
  data must be at the same resolution as the CA cell size". E1 found this
  too (Sec. 3.3). Our 0.5 mm data has to be resampled onto a µm grid.
  Rolchigo's own example had 5 µm heat-transfer data under 1.667 µm CA cells.
  **Our 500 µm data is 100× coarser than the coarsest CA data in the paper.**

## 3. Which alloys ship with coefficients

`examples/Materials/` on master:

| file | function | coefficients | freezing_range |
|---|---|---|---|
| `Inconel625.json` | cubic | A −1.0302e-7, B 1.0533e-4, C 2.2196e-3, D 0 | 210 |
| `Inconel625_Quadratic.json` | quadratic | A 7.2879e-5, B 4.939e-3, C −0.047024 | 210 |
| `SS316.json`, `SS316L_Austenite.json`, `SS316L_AusteniteFerrite.json` | | | |
| `AlSi10Mg.json` | | | |

- **IN625: present.** `Inconel625.json` is exactly Rolchigo's Table 1 set.
- **Ti-6Al-4V: absent.** A code search for "Ti64" returns 0 hits.
- **IN718: absent.** The search hits for "718" are digits inside other
  files.
- **Al-5Mg: absent.** It is retired anyway.

So **a Ti-6Al-4V IRF must be derived**, for example KGT from the alloy's
liquidus slope, partition coefficient, diffusivity and Gibbs-Thomson
coefficient, then fitted to one of the four forms. Ti-6Al-4V is a
multi-component alloy with a β-phase primary. Nothing has been derived yet.

**The freezing range for IN625 is 210 K in ExaCA and 60 K in the datasheet
(1290-1350 °C).** ExaCA's value is the non-equilibrium freezing range behind
Rai's adjusted IRF, not the equilibrium melting range. As noted above, it
only sets the run length, so the disagreement costs CA time and nothing
else. The CFD keeps the datasheet 60 K for the latent-heat release.

## 4. Pipeline against what E1 expects

| # | item | E1 / export_exaca.py | ExaCA master | action |
|---|---|---|---|---|
| 1 | resolution | E1 found it; "resampling tool" planned | must equal CA Δx | **write the resampler** (does not exist) |
| 2 | BaseplateTopZ | E1 Sec. 10: "plate top at z = 0, ExaCA's default, nothing to do" | default 0 | 0 is a cell FACE on our mesh, and the cell centres are ±0.25 mm. Set it explicitly (−Δx/2 after resampling) instead of relying on the default |
| 3 | cr | mean over the first 10 K below the liquidus (`DTCR = 10.0`) | read as the cooling rate at tl | deliberate (E1 Sec. 5); keep it, document it in the thesis |
| 4 | restart events | `tm = −1` events DROPPED | needs tm for every event | use tm = segment start rather than dropping (a subagent reports LLNL examples use tm = 0; not re-checked) |
| 5 | liquidus/solidus | **hard-coded `TL, TS = 906.0, 815.0`** (Al-5Mg), `export_exaca.py:37` | n/a | read them from the case's transportProperties, as `pool_width.py` now does |
| 6 | grid note | the README text says `HeatTransferCellSize = 500 um` | that key is ignored | rewrite the README (it also still describes M2/Zhao) |
| 7 | nucleation keys | E1 does not specify | `Density` ×1e12 m⁻³, `StDev` | write the input JSON from the code, not from the 2022 paper |
| 8 | material file | "derive the Al-5Mg IRF (Sec. 8.1)" | no Al-5Mg, Ti64 or IN718 file | Ti64 needs a derived IRF; IN625 can use the shipped one |
| 9 | coverage | E1: only 19% of the bead has records, because the recorder opens only above the liquidus | ExaCA treats missing cells as never melted | E1 Sec. 9 fix (open a record on mushy arrival) is still not implemented |

Items 2, 4, 5 and 6 are exporter bugs or stale text. Item 1 is the missing
tool. Item 8 is the material gap, and it is now the main reason to weigh
IN625 against IN718 (`mukherjee-crosscheck-ti64-in625.md`).

## 5. Mesh resolution needed for coupling (flagged for Phase 3, 2026-12-07)

**The 0.5 mm validation mesh does not resolve the mushy zone**, so it cannot
supply the solidification inputs ExaCA needs. Measured on Ou 7b (AISI 1040,
ΔT = 55 K), t = 1.5 s, top substrate layer:
- the pool edge falls 180 K across ONE cell, a gradient of 3.6–3.7e5 K/m;
- exactly one cell per side is mushy;
- the solidus-to-liquidus rim is 0.26–0.29 mm by interpolation;
- the physical width at the simulated gradient is about 0.15 mm, or 0.3 cells;
- the two cell pairs either side of the solidus give G = 4e4 and 3.6e5 K/m,
  a factor of 9.

Full record: `ou-fig7-validation-setup.md` sec. 7.3.

**Consequences.**
- G and R taken from the 0.5 mm runs are not mesh-determined.
- Resampling to the CA cell size (sec. 4) does not fix this. It interpolates
  a profile the CFD never resolved.
- Coupling needs a mesh that puts at least a few cells across the mushy band.
  At 3.6e5 K/m that means about 0.05 mm locally, far finer than the 0.25 mm
  of `plan-remote-pc-0p25mm-exaca-ready.md`.

For an H13 deposit (ΔT = 140 K, not 1040's 55 K; correction 2026-12-08) the
band at the same gradient is about 0.39 mm. "A few cells across it" then
means about 0.1 mm rather than 0.05. That is still well under 0.25 mm.

**The ExaCA mesh requirement is therefore set by the mushy band, not by
validation.** That makes it a Phase 3 and remote-PC question. The 0.5 mm
validation does not answer it and is not invalidated by it. Possible routes,
NOT yet evaluated:
- local refinement near the fusion line;
- a sub-model run in a box around the pool, with boundary conditions taken
  from the 0.5 mm run;
- an analytic G and R from the resolved isotherm geometry.

## 6. Snapshot export of the H13 production run (2026-12-21, user: for the thesis partner)

No steel run carries the exacaRecorder, so `tools/export_exaca_snapshots.py` rebuilds tm/tl/cr/G/R
from the saved fields (TL read from the case; recorder definitions, incl. cr = 10 K over the TL..TL-10
window; a one-bracket slope was rejected after a spot check: 845 vs 113 K/s on the same cell). Output
`results/exaca_ou7b-H13enh-rb2-prod/` (README lists every limitation): 3403 events, 1282 "fine"
(both brackets <= 0.02 s, the 2.5-3.614 s save stretch); fully fine steady stretch x 14.25-18.25 mm,
cr ~134-138 K/s, G median 3.8e4 K/m. 219 end-state metal cells have no event (filled and froze between
0.1 s saves). Items 1 (resampler), 8 (no H13 IRF) and sec. 5 (mushy band unresolved) still apply.
Spot check (x 14.75, y -0.25, z -1.25 mm): tm 2.3718 and tl 2.5760 reproduce the raw T series by hand.


## 7. export_exaca.py generalised (2026-12-21)

Metal TS/TL read from the case's transportProperties and checked against the recorder's TL in controlDict; uniform
core chosen by the mesh's nCells (179200 = Ou MESH_V2: faces x -12..33, y -6..6, z -4..12 mm; 88200 = frozen Zhao mesh),
or `--core`; raw centres carry up to 4e-5 cells (~20 nm) of round-off and are SNAPPED to (k+1/2)*0.5 mm (tolerance
1e-3 cells); README process text from caseParameters; `--notes FILE` appends case caveats. Tested on the local field-off
run's partial data (0.65 s): 286 events, 195 cells, tl <= tm 0. `cloudhpc.py download` now also fetches the plain
storage `postProcessing/` folder and `logs.tar.gz`, keeping the largest log.laserbeamFoam (the storage root copy was a
stale 0.0096 s copy on 96254); unpack tested offline.
