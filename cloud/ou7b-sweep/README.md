# Ou Fig. 7b cloud sweep (cloudHPC, 2026-12-10)

Four cases, smoke5 exactly except one input each. Pre-registered interpretation and
bundle design: `docs/analysis/ou-fig7-validation-setup.md` sec. 20.

| archive (cases/ou-steel/cloud/, not in git) | change vs smoke5 |
|---|---|
| `ou7b-cloud-preheat850.tar.gz` | substrate 850 K (DELIBERATELY UNPHYSICAL FALSIFIER) |
| `ou7b-cloud-preheat950.tar.gz` | substrate 950 K (DELIBERATELY UNPHYSICAL FALSIFIER) |
| `ou7b-cloud-rb1p3.tar.gz` | r_b = sigma_p = 1.3 mm, sigma_j = 1.838 mm |
| `ou7b-cloud-rb3p0.tar.gz` | r_b = sigma_p = 3.0 mm, sigma_j = 4.243 mm |

Regenerate: `python3 tools/make_cloud_bundle.py` (refuses to overwrite).
Verify (clean env, the platform's pipeline): `tools/verify_cloud_bundle.sh ARCHIVE WORKDIR NSTEPS [yes]`.
Checksums of the verified archives: `SHA256SUMS`. Per-case provenance: `*.PROVENANCE.txt`.

On the platform: 6 cores per case (decomposeParDict numberOfSubdomains 6, simple (6 1 1)).
Download the reconstructed 0.2/0.4/0.5/0.6 directories (~16 MB each, gzip ASCII) and
`log.laserbeamFoam`; analyse here after `postProcess -func writeCellCentres -time 0` and
`-func writeCellVolumes -time 0`.
