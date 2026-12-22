# Backward flow in the melt pool: what Wang et al. 2016 shows, and what it does and does not clear

User, 2026-12-22: "backward flow of molten was flagged as a defect. i have added a paper that shows the backward flow is a
real physical event." Paper: L. Wang, J. Chen, C. Wu, J. Gao, *Backward flowing molten metal in weld pool and its influence
on humping bead in high-speed GMAW*, J. Mater. Process. Technol. 237 (2016) 342-350, doi 10.1016/j.jmatprotec.2016.06.028
(`docs/references/papers/backward flowing molten metal.pdf`, read in full).

## 1. The paper

- Bead-on-plate GMAW, Q235 mild steel 200 x 50 x 3 mm, ER70S-6 1.2 mm, 92 Ar + 8 CO2 20 L/min, **280-290 A, 33-34 V,
  travel 1.77-2.25 m/min (29.5-37.5 mm/s)** (Table 1). Electromagnet under the plate, poles perpendicular to the welding
  direction: a **TRANSVERSE horizontal field** (98 mT measured in the work-piece before welding at Ie 1.44 A).
- High-speed camera (400 fps) + SiC tracer particles (0.5-1 mm, floating) on the pool surface; longitudinal particle
  velocity relative to the work-piece v_x = x/t - v (Eq. 2).
- **Backward surface flow is measured, not inferred.** The particles accelerate backward in the front of the pool (arc
  force drag + droplet impact), decelerate in the middle (solid-liquid friction, gravity, surface tension) and plateau
  (Fig. 10). A **forward recirculation** at the tail meets the backward flow mid-pool (slag gathers where they converge).
- **Humping is the defect, and it needs a threshold.** Peak particle velocity rises with travel speed. At 1.77 m/min the
  peak is ~400 mm/s and the bead is sound (Fig. 9a); at 2.01 and 2.25 m/min it is higher and the bead humps. ~400 mm/s is
  their humping threshold. Mechanism (with Nguyen 2005): arc force + droplet impact gouge the front of the pool, a thin
  liquid layer cannot absorb the incoming momentum, a high-momentum backward jet piles metal at the tail, the thin channel
  freezes and chokes the forward recirculation.
- **The field fixes it**: J_z(down) x B_transverse = a FORWARD Lorentz force, concentrated in the front of the pool where the
  downward current is; at 2.25 m/min it brings the peak back to ~400 mm/s and humping disappears.

## 2. Our runs against it (measured 2026-12-22, 1.0 and 2.0 s writes; surface = topmost metal cell, liquid = T >= 1725 K)

| run | peak backward surface u_x | mean surface u_x | volume-mean u_x of the liquid |
|---|---|---|---|
| production `ou7b-H13enh-rb2-prod` | 160 / 174 mm/s | -60 / -60 mm/s | +0.3 / -2.8 mm/s |
| Phase 3 field off | 150 / 160 | -57 / -53 | +1.3 / +0.2 |
| Phase 3 field on (axial 50 mT) | 297 / 270 | -51 / -46 | -5.7 / +0.8 |
| (7b run 1, 2026-12-08, sec. 9.2) | - | - | **-17 / -45 / -24 mm/s** (2.0 / 2.4 / 3.6 s) |

## 3. What this settles

1. **Backward SURFACE flow is physical** and expected in a GMAW pool. In production and the Phase 3 pair the surface runs
   backward (mean -46 to -60 mm/s) while the volume-mean is ~0: the return flow underneath carries it forward again, the
   same backward-jet + forward-recirculation picture as the paper's. This flow is NOT a model defect. Our peaks (160-300
   mm/s) sit below the paper's 400 mm/s no-humping level; that comparison is cross-condition (mild steel, 280 A, 30-37 mm/s,
   tracers that lag the flow), qualitative only.
2. **What sec. 9 flagged (7b run 1) was something else: NET backward transport** (the whole liquid's mean u_x -17 to -45
   mm/s, 2-5 x U_S) that built a 5.25 mm, ~30 mm2 hump at the track start and gouged a trough under the arc. That is the
   paper's HUMPING morphology, and the paper calls humping "a severe geometric weld defect" that appears only ABOVE a
   threshold: sound beads at 29.5 mm/s and 280 A. Ou 7b runs at 8.3 mm/s and 200 A, 3.5x slower and at lower current, and its
   macrograph is a normal bead. **So the paper does not clear run 1's hump; it confirms it is a real phenomenon in the wrong
   regime, i.e. still a model-vs-experiment mismatch.** It does support the leading suspect of sec. 15 (arc pressure +
   droplet momentum gouging the front of the pool), because that is the paper's mechanism.
3. **The production start pile** (~17 mm2 at x = -1.25 vs 13.43 macrograph, sec. 23.2 2E) is a start-of-track effect; the
   paper studies steady humping and says nothing about starts. Unchanged by this paper; the 23.16 midpoint protocol stays
   clear of it.

## 4. Relevance to Phase 3 (suggestion, not a decision)

The paper is a measured precedent for an external field controlling pool flow in GMAW. Its geometry differs from ours: a
TRANSVERSE field acts on the DOWNWARD current to push the front of the pool FORWARD (against the backward jet); our AXIAL
field acts on the RADIAL current to spin the pool, and it RAISED the peak backward surface speed (160 -> 270 mm/s at 2.0 s).
In our sign convention (current into the plate, J_z < 0), F_x = -J_z B_y, so B = (0, +B_y, 0) gives a forward force:
`make_waam_case.py ... --phase3 --bfield 0,0.05,0`. Not run; the user's call.
