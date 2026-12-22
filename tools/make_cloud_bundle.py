#!/usr/bin/env python3
"""Build the cloudHPC (cloud.cfdfeaservice.it) bundle for the Ou Fig. 7b sweep.

    python3 tools/make_cloud_bundle.py [--out=cases/ou-steel/cloud] [--commit=99589cc]

WHY (user, 2026-12-10). Four 0.6 s cases run concurrently on the vendor's
platform, ~120 vCPU-h. Their pipeline is compile -> decompose -> solve ->
reconstruct with NO shell, NO Allrun, NO meshing and NO post-processing; a
failure is visible only as a log in a web UI. So every case is shipped
complete and was verified here first in a clean environment
(tools/verify_cloud_bundle.sh).

Each case = smoke5 (cases/ou-steel/ou7b-H13enh-rb2-smoke5) EXACTLY, except the
one input its definition names (CASES below), plus the cloud packaging:

  constant/polyMesh   built here by blockMesh (no meshing step there)
  0/                  fully populated (initial/ copied to 0/, then setFields) --
                      no initial/ folder, no Allrun
  system/controlDict  application laserbeamFoam; endTime 0.6; adjustableRunTime;
                      writeInterval 0.1 s (writes 0.1-0.6). The earlier
                      #include "writeSchedule" + timeActivatedFileUpdate switch
                      was flattened by the platform (job 95221: no 0.5 s
                      write); a plain interval cannot be. ASCII with
                      writeCompression on: our tools read .gz ASCII, not binary.
  system/decomposeParDict  smoke5's: method simple, simpleCoeffs n (6 1 1)
                      (CLAUDE.md: never scotch while y-symmetry is a diagnostic)
  solver/             git archive of the solver commit: src/MTHD,
                      src/laserHeatSource, applications/solvers/laserbeamFoam
                      -- the ONLY non-ESI code laserbeamFoam loads (checked on
                      the running production process: libMTHD.so and
                      liblaserHeatSource.so; everything else, including
                      immiscibleIncompressibleTwoPhaseMixture, is ESI v2506's)
  Allwmake            builds libMTHD, liblaserHeatSource, then laserbeamFoam,
                      into the platform's FOAM_USER_LIBBIN / FOAM_USER_APPBIN
                      (the app must be on PATH for 'application laserbeamFoam'),
                      with an rpath to FOAM_USER_LIBBIN so the run does not
                      depend on LD_LIBRARY_PATH. Skips the build when an
                      identical-source build is already installed (sha256 stamp).
  PROVENANCE.txt      solver commit and every input differing from smoke5

Output: <out>/<case>/ and <out>/<case>.tar.gz. Never touches cases it did not
create: refuses if <out>/<case> already exists.
"""
import hashlib, math, os, re, shutil, subprocess, sys, tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SMOKE5 = ROOT / "cases/ou-steel/ou7b-H13enh-rb2-smoke5"
flags = dict(a[2:].split("=", 1) for a in sys.argv[1:] if a.startswith("--") and "=" in a)
OUT = (ROOT / flags.get("out", "cases/ou-steel/cloud")).resolve()
COMMIT = flags.get("commit", "99589cc")
# MPI ranks = cloudHPC vCPU. The catalogue (GET /simulation/view-cpu, 2026-12-10) offers
# 1, 2, 4, 8, 16, ... -- NOT 6. Decomposition stays method simple, n (NPROC 1 1): x-only
# slabs keep the y-mirror (CLAUDE.md); the vendor preserves simple as-is but rewrites
# hierarchical, and scotch breaks the symmetry. 112 x-cells: 4 -> 28, 8 -> 14 each.
NPROC = int(flags.get("nproc", "6"))
SOLVER_DIRS = ["src/lbf-com/src/MTHD", "src/lbf-com/src/laserHeatSource",
               "src/lbf-com/applications/solvers/laserbeamFoam"]

# ---- the four cases (user, 2026-12-10). Everything else = smoke5. -----------
CASES = {
    "ou7b-cloud-preheat850": dict(T_sub=850.0, rb=None,
        what="substrate (z < 0) initialised at a uniform 850 K instead of 300 K",
        label="DELIBERATELY UNPHYSICAL FALSIFIER: uniform preheat, not a computed quasi-steady field"),
    "ou7b-cloud-preheat950": dict(T_sub=950.0, rb=None,
        what="substrate (z < 0) initialised at a uniform 950 K instead of 300 K",
        label="DELIBERATELY UNPHYSICAL FALSIFIER: uniform preheat, not a computed quasi-steady field"),
    "ou7b-cloud-rb1p3": dict(T_sub=None, rb=1.3e-3,
        what="r_b = 1.3 mm (arc_rb_m), with the existing coupling sigma_p = r_b, sigma_j = sqrt(2) r_b; no preheat",
        label="r_b sensitivity, inside the pre-registered sigma band [1, 3] mm"),
    # Option C (user, 2026-12-10; docs/analysis/cavity-source-design.md secs. 6-7).
    # Needs the option-C solver: build with --commit=<that commit> --only=ou7b-cloud-cavC.
    "ou7b-cloud-cavC": dict(T_sub=None, rb=None, T_inject=1725.0,
        what="cavity option C: spheres injected at the H13 liquidus (droplet_T_inject_K 1725; "
             "droplet_T_K 2673 still defines H_d and the arc power) + K&B/Ou cavity source "
             "(r = h = 2 r_d = 1.746 mm) releasing the superheat rho*Vdot*int_1725^2673 cp dT = 666.50 W",
        label="cavity option C, the heat-placement test; read against the pre-registration "
              "(PASS d/w >= 0.32 AND penetration >= 1.5 mm; FAIL d/w < 0.27)"),
    # Stage 4 of the option-C tests, on the cloud (user, 2026-12-10: local 2-rank tests
    # dragged production +20-60 %). Same inputs as cavC; 0.1 s, writes every 0.01 s; read
    # against smoke5's own 0.1 s audit write (-2.95 %), so no reference run is needed.
    "ou7b-cloud-cavC-st4": dict(T_sub=None, rb=None, T_inject=1725.0, endTime=0.1, writeInterval=0.01,
        what="cavity option C STAGE 4 TEST (0.1 s): spheres injected at the H13 liquidus "
             "(droplet_T_inject_K 1725; droplet_T_K 2673 still defines H_d and the arc power) + K&B/Ou "
             "cavity source (r = h = 2 r_d = 1.746 mm) releasing rho*Vdot*int_1725^2673 cp dT = 666.50 W",
        label="cavity option C stage 4: budget closure 3388.00 W, audit vs smoke5 at 0.1 s (-2.95 %), "
              "injected cells vs the mush (Darcy 1.6e11), cavity/droplet overlap"),
    # Two single-variable runs FROM OPTION C (user, 2026-12-11). Build with
    # --commit=ec0d217 (cavity_anchor_z_m) --only=<name>.
    "ou7b-cloud-cavC-pinned": dict(T_sub=None, rb=None, T_inject=1725.0, cav_anchor_z=0.0,
        what="option C (as ou7b-cloud-cavC) with the cavity slab PINNED to -h <= z <= 0 in every column "
             "(cavity_anchor_z_m 0): the flat-surface K&B/Ou cylinder, reaching the full h_e = 1.746 mm "
             "into the plate instead of ~0.85 mm below z = 0 when it tracks the deposit surface",
        label="option C single-variable test: cavity anchored at z = 0 (flat-plate geometry, Ou's assumption)"),
    "ou7b-cloud-cavC-klam": dict(T_sub=None, rb=None, T_inject=1725.0, k_liq=30.96,
        what="option C (as ou7b-cloud-cavC) with LAMINAR liquid conductivity poly_kappa_liquid 30.96 W/m.K "
             "(Ou 2021 Table 1, H13) instead of the enhanced 304.0 (Ou 2018 Table 1); enhanced viscosity "
             "0.105 kg/m.s KEPT for stability; solid branch unchanged (18.39 + 7.52e-3 T = 31.36 at 1725 K)",
        label="option C single-variable test: does Ou's ~9.8x enhanced k double-count mixing the solver resolves?"),
    # eta sensitivity pair of PRODUCTION (user, 2026-12-11; setup doc sec. 23.11, pre-registered
    # in bef171e before this bundle existed). Inputs copied from the production case, not smoke5.
    # Build with --commit=ec0d217 --nproc=8 --only=ou7b-cloud-eta0p67.
    "ou7b-cloud-eta0p67": dict(T_sub=None, rb=None, eta=0.67, endTime=3.614, writeInterval=0.02,
        src="cases/ou-steel/ou7b-H13enh-rb2-prod",
        prereg="23.11 (prediction, decision rule) and 23.9 (measurement protocol)",
        what="arc efficiency arc_eta 0.67 (Ou 2018's own value) instead of 0.77; arc_power_W follows "
             "(I U eta - H_d, the solver's 0.1 % cross-check); H_d 1648.209 W UNCHANGED (wire feed and "
             "T_d 2673 K, not eta)",
        label="eta SENSITIVITY PAIR of production (pre-registered 2026-12-06), like-for-like with Ou's model; "
              "0.67 is NOT our physical value (Erratum 8: below every calorimetric eta in its own citation, "
              "Haelsig); eta 0.77 remains ours. Prediction and decision rule: setup doc sec. 23.11"),
    # Zhao Phase 3 calibration run 1 (user 2026-12-21, AMENDMENT 7, zhao-production-transfer.md):
    # the generated case EXACTLY (make_waam_case.py --zhao --phase3), no input changed.
    # Build with --commit=f2935e2 --out=cases/zhao-al/cloud --nproc=8 --only=zhao-cloud-p3-rb2.
    "zhao-cloud-p3-rb2": dict(T_sub=None, rb=None, endTime=2.0, writeInterval=0.016,
        src="cases/zhao-al/zhao-spsl-p3-rb2",
        solver_note="the Phase 3 current model (solved welding current, Joule heating, body-force "
                    "Lorentz; docs/analysis/phase3-current-model.md) + print-only twatch",
        prereg_doc="docs/analysis/zhao-production-transfer.md (AMENDMENTS 1-7, 2b)",
        what="none: the generated case as built (B_applied_T 0, r_b 2.0 mm)",
        label="Zhao SPSL calibration run 1 on the Phase 3 current model (field off = the Phase 3 baseline)"),
    # Zhao Phase 3 eta 0.86 fit, run 2 (user 2026-12-21, AMENDMENT 8b): the generated case EXACTLY
    # (make_waam_case.py --zhao --phase3 --eta 0.86 --rb 0.0012), no input changed here.
    # Build with --commit=f2935e2 --out=cases/zhao-al/cloud --nproc=8 --only=zhao-cloud-p3-rb1p2-eta0p86.
    "zhao-cloud-p3-rb1p2-eta0p86": dict(T_sub=None, rb=None, endTime=2.0, writeInterval=0.016,
        src="cases/zhao-al/zhao-spsl-p3-rb1p2-eta0p86",
        solver_note="the Phase 3 current model (solved welding current, Joule heating, body-force "
                    "Lorentz; docs/analysis/phase3-current-model.md) + print-only twatch",
        prereg_doc="docs/analysis/zhao-production-transfer.md (AMENDMENTS 1-8, 2b, 8b)",
        what="none: the generated case as built (eta 0.86, r_b 1.2 mm, sigma_p 1.2, sigma_j 1.697 mm, B_applied_T 0)",
        label="Zhao SPSL eta 0.86 r_b fit, run 2 (AMENDMENT 8b; run 1 = r_b 2.0, local)"),
    # Ou 7b Phase 3 PAIR (user 2026-12-21): production's inputs on the Phase 3 current model, to 2.0 s; the
    # two cases differ ONLY in B_applied_T. make_waam_case.py --ou 7b --material H13enh --eta 0.77 --rb 0.002
    # --darcy 1.6e11 --phase3 --end 2.0 [--bfield 0,0,0.05]. Both MUST run with the same --nproc.
    # Build with --commit=f2935e2 --out=cases/ou-steel/cloud --nproc=8 --only=<name>.
    "ou7b-cloud-p3-off": dict(T_sub=None, rb=None, endTime=2.0, writeInterval=0.1,
        src="cases/ou-steel/ou7b-H13enh-eta0p77-rb2-p3",
        solver_note="the Phase 3 current model (solved welding current, Joule heating, body-force "
                    "Lorentz; docs/analysis/phase3-current-model.md) + print-only twatch",
        prereg_doc="docs/analysis/phase3-ou-pair.md",
        what="none: the generated case as built (B_applied_T 0)",
        label="Ou 7b Phase 3 pair: FIELD OFF (the steel Phase 3 baseline)"),
    "ou7b-cloud-p3-Bz50mT": dict(T_sub=None, rb=None, endTime=2.0, writeInterval=0.1,
        src="cases/ou-steel/ou7b-H13enh-eta0p77-rb2-p3-Bz50mT",
        solver_note="the Phase 3 current model (solved welding current, Joule heating, body-force "
                    "Lorentz; docs/analysis/phase3-current-model.md) + print-only twatch",
        prereg_doc="docs/analysis/phase3-ou-pair.md",
        what="none: the generated case as built (B_applied_T (0 0 0.05) T, axial)",
        label="Ou 7b Phase 3 pair: FIELD ON, axial 50 mT"),
    # ExaCA-ready Ou 7b Phase 3 pair (user 2026-12-21, option a): the same cases + --exaca (per-step exacaRecorder
    # inline in controlDict, TL 1725 K). Supersede ou7b-cloud-p3-* (stopped: no recorder).
    "ou7b-cloud-p3-exaca-off": dict(T_sub=None, rb=None, endTime=2.0, writeInterval=0.1,
        src="cases/ou-steel/ou7b-H13enh-eta0p77-rb2-p3-exaca",
        solver_note="the Phase 3 current model + print-only twatch; exacaRecorder coded function object",
        prereg_doc="docs/analysis/phase3-ou-pair.md",
        what="none: the generated case as built (B_applied_T 0, exacaRecorder TL 1725 K)",
        label="Ou 7b Phase 3 pair, ExaCA-ready: FIELD OFF"),
    "ou7b-cloud-p3-exaca-Bz50mT": dict(T_sub=None, rb=None, endTime=2.0, writeInterval=0.1,
        src="cases/ou-steel/ou7b-H13enh-eta0p77-rb2-p3-Bz50mT-exaca",
        solver_note="the Phase 3 current model + print-only twatch; exacaRecorder coded function object",
        prereg_doc="docs/analysis/phase3-ou-pair.md",
        what="none: the generated case as built (B_applied_T (0 0 0.05) T axial, exacaRecorder TL 1725 K)",
        label="Ou 7b Phase 3 pair, ExaCA-ready: FIELD ON, axial 50 mT"),
    # IN625 Phase 3 pair (user 2026-12-22, docs/analysis/in625-sources-review.md secs. 6-10): FIELD ON on the cloud,
    # field off local. Build with --commit=f2935e2 --out=cases/ou-steel/cloud --nproc=8 --only=ou7b-cloud-IN625-p3-exaca-Bz50mT.
    "ou7b-cloud-IN625-p3-exaca-Bz50mT": dict(T_sub=None, rb=None, endTime=2.0, writeInterval=0.1,
        src="cases/ou-steel/ou7b-IN625-eta0p77-rb2-p3-Bz50mT-exaca",
        solver_note="the Phase 3 current model + print-only twatch; exacaRecorder coded function object",
        prereg_doc="docs/analysis/in625-sources-review.md",
        what="none: the generated case as built (IN625, B_applied_T (0 0 0.05) T axial, exacaRecorder TL 1623.15 K)",
        label="IN625 Ou 7b Phase 3 pair, ExaCA-ready: FIELD ON, axial 50 mT"),
    "ou7b-cloud-rb3p0": dict(T_sub=None, rb=3.0e-3,
        what="r_b = 3.0 mm (arc_rb_m), with the existing coupling sigma_p = r_b, sigma_j = sqrt(2) r_b; no preheat",
        label="r_b sensitivity, inside the pre-registered sigma band [1, 3] mm"),
}

HDR = """/*--------------------------------*- C++ -*----------------------------------*\\
| =========                 |                                                 |
| \\\\      /  F ield         | OpenFOAM: The Open Source CFD Toolbox           |
|  \\\\    /   O peration     | Version:  v2506                                 |
|   \\\\  /    A nd           | Website:  www.openfoam.com                      |
|    \\\\/     M anipulation  |                                                 |
\\*---------------------------------------------------------------------------*/
"""

ALLWMAKE = r"""#!/bin/bash
# Allwmake (cloud bundle, generated by tools/make_cloud_bundle.py).
# Builds the two non-ESI libraries laserbeamFoam loads, in dependency order,
# then the solver. ESI OpenFOAM v2506 must be sourced (the platform does it).
#   libMTHD             <- solver/src/MTHD
#   liblaserHeatSource  <- solver/src/laserHeatSource
#   laserbeamFoam       <- solver/applications/solvers/laserbeamFoam
# Targets: $FOAM_USER_LIBBIN and $FOAM_USER_APPBIN (the app must be on PATH for
# 'application laserbeamFoam'); the app carries an rpath to $FOAM_USER_LIBBIN.
cd "${0%/*}" || exit 1
set -e
if [ -z "$WM_PROJECT" ]; then echo "ERROR: OpenFOAM is not sourced"; exit 1; fi
echo "Allwmake: $WM_PROJECT $WM_PROJECT_VERSION ($WM_OPTIONS), case $PWD"
echo "  FOAM_USER_LIBBIN=$FOAM_USER_LIBBIN"
echo "  FOAM_USER_APPBIN=$FOAM_USER_APPBIN"
[ "$WM_PROJECT_VERSION" = v2506 ] || [ "$WM_PROJECT_VERSION" = 2506 ] \
    || echo "WARNING: built and verified against v2506, this is $WM_PROJECT_VERSION"
SHA=$(cat solver/SOURCE_SHA256)
STAMP="$FOAM_USER_APPBIN/laserbeamFoam.bundle-sha256"
if [ -x "$FOAM_USER_APPBIN/laserbeamFoam" ] && [ -f "$FOAM_USER_LIBBIN/libMTHD.so" ] \
   && [ -f "$FOAM_USER_LIBBIN/liblaserHeatSource.so" ] && [ -f "$STAMP" ] \
   && [ "$(cat "$STAMP")" = "$SHA" ]; then
    echo "laserbeamFoam from identical source ($SHA) already installed: build skipped"
else
    mkdir -p "$FOAM_USER_LIBBIN" "$FOAM_USER_APPBIN"
    wmake libso solver/src/MTHD
    wmake libso solver/src/laserHeatSource
    wmake solver/applications/solvers/laserbeamFoam
    echo "$SHA" > "$STAMP"
fi
for f in "$FOAM_USER_LIBBIN/libMTHD.so" "$FOAM_USER_LIBBIN/liblaserHeatSource.so" \
         "$FOAM_USER_APPBIN/laserbeamFoam"; do
    [ -f "$f" ] || { echo "** BUILD ERROR: $f missing **"; exit 1; }
done
echo "on PATH: $(command -v laserbeamFoam || echo 'NOT ON PATH')"
echo "ldd laserbeamFoam (non-system part):"
ldd "$FOAM_USER_APPBIN/laserbeamFoam" | grep -E 'MTHD|laserHeatSource|not found' || true
if ldd "$FOAM_USER_APPBIN/laserbeamFoam" | grep -q 'not found'; then
    echo "** UNRESOLVED LIBRARY **"; exit 1
fi
echo "Allwmake: OK"
"""


SOLVER_NOOP = """#!/bin/bash
# Intentionally empty (cloud bundle). cloudHPC runs the case-root Allwmake, which builds
# everything under solver/, and then "each subfolder's Allwmake, or wmake if none".
# This no-op stops that second step from running a bare wmake in solver/ (no Make/ here).
echo "solver/Allwmake: no-op (everything was built by the case-root Allwmake)"
exit 0
"""


def run(cmd, cwd, log):
    with open(cwd / log, "w") as f:
        r = subprocess.run(cmd, cwd=cwd, stdout=f, stderr=subprocess.STDOUT, shell=True,
                           executable="/bin/bash")
    if r.returncode:
        sys.exit(f"FAILED ({r.returncode}): {cmd} in {cwd}, see {log}")


def foam_env(cmd):
    return f"set +u; . /usr/lib/openfoam/openfoam2506/etc/bashrc > /dev/null 2>&1; {cmd}"


def sub1(path, pat, repl):
    s = path.read_text()
    s2, n = re.subn(pat, repl, s, count=1, flags=re.M)
    if n != 1:
        sys.exit(f"pattern not found once in {path}: {pat}")
    path.write_text(s2)


def export_solver(dest):
    """git archive of the solver commit, the three trees only, layout kept
    (the app's Make/options includes ../../../src/MTHD/lnInclude)."""
    tmp = dest / "_export"
    tmp.mkdir()
    p1 = subprocess.Popen(["git", "archive", COMMIT] + SOLVER_DIRS, cwd=ROOT, stdout=subprocess.PIPE)
    subprocess.run(["tar", "-x", "-C", str(tmp)], stdin=p1.stdout, check=True)
    if p1.wait():
        sys.exit("git archive failed")
    sol = dest / "solver"
    (tmp / "src/lbf-com").rename(sol)
    shutil.rmtree(tmp)
    # editor backups are tracked in git but never compiled: drop them
    junk = [p for p in sol.rglob("*") if p.is_file()
            and re.search(r"\.(\w*bak|orig)$", p.name)]
    for p in junk:
        p.unlink()
    for p in sol.rglob("Make/linux64*"):
        shutil.rmtree(p)
    # rpath: the run must not depend on LD_LIBRARY_PATH carrying FOAM_USER_LIBBIN
    opt = sol / "applications/solvers/laserbeamFoam/Make/options"
    sub1(opt, r"^(EXE_LIBS = \\\n)", r"\1    -Wl,-rpath,$(FOAM_USER_LIBBIN) \\\n")
    h = hashlib.sha256()
    for p in sorted(q for q in sol.rglob("*") if q.is_file()):
        h.update(str(p.relative_to(sol)).encode()); h.update(p.read_bytes())
    (sol / "SOURCE_SHA256").write_text(h.hexdigest() + "\n")
    return len(junk), h.hexdigest()


def build(name, spec):
    dest = OUT / name
    if dest.exists():
        sys.exit(f"{dest} exists: refusing to overwrite (move it aside yourself)")
    dest.mkdir(parents=True)
    SRC = ROOT / spec["src"] if spec.get("src") else SMOKE5
    # *.to3p0 etc.: hand backups beside live dictionaries in a restarted case, never inputs
    skip = shutil.ignore_patterns("polyMesh", "*.to[0-9]*", "*.bak", "*.orig", "*~")
    for d in ("constant", "system"):
        shutil.copytree(SRC / d, dest / d, ignore=skip)
    shutil.copytree(SRC / "initial", dest / "0", ignore=skip)
    diffs = []
    # --- the case's one input change --------------------------------------
    if spec["T_sub"] is not None:
        sub1(dest / "system/setFieldsDict", r"^(\s*)volScalarFieldValue alpha\.metal 1\n",
             rf"\g<0>\g<1>volScalarFieldValue T {spec['T_sub']:g}   // substrate preheat (cloud sweep)\n")
        diffs.append(f"system/setFieldsDict: T {spec['T_sub']:g} in the substrate box (-1 -1 -1)..(1 1 0) "
                     f"= every z < 0 cell; gas stays 300 K; walls' ambient Ta unchanged (300 K)")
    if spec["rb"] is not None:
        rb = spec["rb"]; sj = math.sqrt(2) * rb
        cp = dest / "constant/caseParameters"
        sub1(cp, r"^(arc_rb_m\s+)[0-9.eE+-]+;", rf"\g<1>{rb:g};")
        sub1(cp, r"^(sigma_p_m\s+)[0-9.eE+-]+;", rf"\g<1>{rb:g};")
        sub1(cp, r"^(sigma_j_m\s+)[0-9.eE+-]+;", rf"\g<1>{sj:.6g};")
        diffs.append(f"constant/caseParameters: arc_rb_m {rb:g}, sigma_p_m {rb:g} (= r_b), "
                     f"sigma_j_m {sj:.6g} (= sqrt(2) r_b); was 0.002 / 0.002 / 0.00282843. "
                     f"Arc power unchanged (I U eta - H_d does not depend on r_b)")
    if spec.get("T_inject") is not None:
        cp = dest / "constant/caseParameters"
        sub1(cp, r"^(droplet_T_K\s+[^\n]*\n)",
             rf"\g<1>droplet_T_inject_K     {spec['T_inject']:g};   // spheres placed here (option C); droplet_T_K above still DEFINES H_d and the arc power\n"
             rf"cavity_source          true;   // K&B/Ou S_V cylinder, r = h = 2 r_d, P_cav = rho Vdot int_Tinject^Td cp dT (solver-derived)\n")
        diffs.append(f"constant/caseParameters: + droplet_T_inject_K {spec['T_inject']:g}, + cavity_source true "
                     f"(r = h = 2 x droplet_radius_m = 1.746 mm, P_cav derived by the solver: 666.50 W at 1725 K); "
                     f"droplet_T_K 2673, H_d 1648.21 W and arc 1739.79 W UNCHANGED. Solver {COMMIT}")
    if spec.get("cav_anchor_z") is not None:
        cp = dest / "constant/caseParameters"
        sub1(cp, r"^(cavity_source\s+[^\n]*\n)",
             rf"\g<1>cavity_anchor_z_m      {spec['cav_anchor_z']:g};   // slab pinned to z_anchor - h .. z_anchor in every column (flat-plate cylinder), not the local free surface\n")
        diffs.append(f"constant/caseParameters: + cavity_anchor_z_m {spec['cav_anchor_z']:g} (slab "
                     f"{spec['cav_anchor_z']*1e3 - 1.746:.3f} .. {spec['cav_anchor_z']*1e3:g} mm in every column). Solver {COMMIT}")
    if spec.get("eta") is not None:
        cp = dest / "constant/caseParameters"
        txt = cp.read_text()
        val = lambda k: float(re.search(rf"^{k}\s+([0-9.eE+-]+);", txt, re.M).group(1))
        I, U, Hd, eta0, P0 = (val("arc_current_A"), val("arc_voltage_V"), val("arc_Hd_W"),
                              val("arc_eta"), val("arc_power_W"))
        eta = spec["eta"]; P = I * U * eta - Hd
        if abs(P0 - (I * U * eta0 - Hd)) > 1e-3 * P0:
            sys.exit(f"source arc_power_W {P0} != I U eta - Hd = {I*U*eta0 - Hd}: source case inconsistent")
        sub1(cp, r"^(arc_eta\s+)[0-9.eE+-]+;", rf"\g<1>{eta:g};")
        sub1(cp, r"^(arc_power_W\s+)[0-9.eE+-]+;", rf"\g<1>{P:.3f};")
        diffs.append(f"constant/caseParameters: arc_eta {eta:g} (was {eta0:g}); arc_power_W {P:.3f} "
                     f"= {I:g} x {U:g} x {eta:g} - {Hd:.3f} (was {P0:.3f}); arc_Hd_W {Hd:.3f} UNCHANGED")
    if spec.get("k_liq") is not None:
        tp = dest / "constant/transportProperties"
        sub1(tp, r"^(\s*poly_kappa_liquid\s+)\(3\.040000e\+02 ",
             rf"\g<1>({spec['k_liq']:.6e} ")
        diffs.append(f"constant/transportProperties: poly_kappa_liquid {spec['k_liq']:g} W/m.K (laminar, Ou 2021 "
                     f"Table 1) instead of 304.0 (enhanced, Ou 2018 Table 1); viscosity 0.105 kept")
    # --- mesh and fields, with smoke5's own (uncompressed) controlDict ------
    run(foam_env("blockMesh"), dest, "log.blockMesh")
    run(foam_env("setFields"), dest, "log.setFields")
    # --- cloud controlDict --------------------------------------------------
    cd = dest / "system/controlDict"
    # Plain writeInterval 0.1 s (writes 0.1 ... 0.6). cloudHPC REWRITES controlDict
    # before the run and flattened the old '#include "writeSchedule"' + time-activated
    # switch into a literal 0.2 s, so job 95221 never wrote 0.5 s (setup doc 21.5).
    # Nothing here can be flattened; two extra ~16 MB writes (0.1, 0.3) are the cost.
    ET, WI = spec.get("endTime", 0.6), spec.get("writeInterval", 0.1)
    k_last = math.floor(ET / WI + 1e-6); t_last = round(k_last * WI, 10)
    # ESI v2506 does not write an off-grid endTime under stopAt endTime (setup doc 23.11)
    wnote = (f"writes {WI:g}-{ET:g} s" if abs(ET - t_last) < 1e-9 else
             f"writes {WI:g}-{t_last:g} s; endTime {ET:g} is OFF the write grid, last write {t_last:g}")
    sub1(cd, r"^writeInterval\s+[^;]+;", f"writeInterval   {WI:g};   // {wnote}; no #include (the platform flattens them)")
    sub1(cd, r"^writeCompression\s+\w+;", "writeCompression on;")
    for k, v in (("application", "laserbeamFoam"), ("startFrom", "startTime"), ("startTime", "0"),
                 ("stopAt", "endTime"), ("endTime", f"{ET:g}"), ("writeControl", "adjustableRunTime"),
                 ("writeFormat", "ascii")):
        sub1(cd, rf"^{k}\s+[^;]+;", f"{k:<16}{v};")
    # --- solver + Allwmake ----------------------------------------------------
    njunk, sha = export_solver(dest)
    (dest / "Allwmake").write_text(ALLWMAKE)
    (dest / "Allwmake").chmod(0o755)
    # The platform runs the root Allwmake, then "each subfolder's Allwmake, or wmake if
    # none". solver/ holds no Make/: give it a no-op so that step does nothing.
    (dest / "solver/Allwmake").write_text(SOLVER_NOOP)
    (dest / "solver/Allwmake").chmod(0o755)
    # decomposition: simple, x-only slabs, NPROC ranks
    dp = dest / "system/decomposeParDict"
    sub1(dp, r"^numberOfSubdomains\s+\d+;", f"numberOfSubdomains  {NPROC};")
    sub1(dp, r"^(\s*n\s+)\(\s*\d+\s+1\s+1\s*\);", rf"\g<1>({NPROC} 1 1);")
    if NPROC != 6:
        diffs.append(f"system/decomposeParDict: numberOfSubdomains {NPROC}, simple n ({NPROC} 1 1) "
                     f"({SRC.name}: 6, (6 1 1)); x-only slabs, y-mirror kept; cloudHPC offers no 6-vCPU size")
    for log in dest.glob("log.*"):
        log.rename(dest / ("bundle-" + log.name))       # keep, but not as solver logs
    # --- provenance -----------------------------------------------------------
    pv = (SRC / "PROVENANCE.txt").read_text()
    pv = pv.split("\n=== SMOKE5")[0] if SRC == SMOKE5 else pv
    pv += f"""

=== CLOUD CASE {name} (bundle built {__import__('datetime').date.today().isoformat()}) ===
{spec['label']}.
Built by tools/make_cloud_bundle.py from {SRC.name} (inputs byte-identical
except the lines below). Solver: git {COMMIT} ({spec.get('solver_note') or ('smoke5' + chr(39) + 's solver; the phase-change package, setup doc sec. 15' if COMMIT == '99589cc' else '99589cc physics plus option C (droplet_T_inject_K, cavity_source, cavity_anchor_z_m); identical to it when those keys are absent')}),
source sha256 {sha}.
INPUT DIFFERING FROM {SRC.name} (physics): {spec['what']}
""" + "".join(f"  - {d}\n" for d in diffs) + f"""PACKAGING DIFFERENCES (no physics):
  - constant/polyMesh pre-built (blockMesh); 0/ populated (initial/ + setFields);
    no initial/, no Allrun
  - controlDict: endTime {ET:g}, writeInterval {WI:g} s ({wnote}), no #include (cloudHPC
    flattens them, setup doc 21.5); writeCompression on (ASCII)
  - solver/ = git archive {COMMIT} of src/MTHD, src/laserHeatSource,
    applications/solvers/laserbeamFoam; {njunk} tracked editor backups
    (*bak, *.orig) dropped; app Make/options gains -Wl,-rpath,$(FOAM_USER_LIBBIN)
  - Allwmake at the case root (libMTHD, liblaserHeatSource, laserbeamFoam); solver/Allwmake
    is a no-op for the platform's per-subfolder compile step
Run with {NPROC} MPI ranks = {NPROC} vCPU, machine type highcore (no hyper-threading),
REGULAR (not spot). decomposeParDict: simple, n ({NPROC} 1 1).
Analysis is local: download the reconstructed time directories.
Pre-registered interpretation: {spec.get("prereg_doc") or ("docs/analysis/ou-fig7-validation-setup.md sec. " + spec.get("prereg", "20"))}.
"""
    (dest / "PROVENANCE.txt").write_text(pv)
    (dest / "SOLVER_COMMIT").write_text(COMMIT + "\n")
    with tarfile.open(OUT / f"{name}.tar.gz", "w:gz") as tf:
        tf.add(dest, arcname=name)
    return dest


if __name__ == "__main__":
    only = [a for a in sys.argv[1:] if not a.startswith("--")]
    OUT.mkdir(parents=True, exist_ok=True)
    ONLY = [x for x in flags.get("only", "").split(",") if x]
    for name, spec in CASES.items():
        if ONLY and name not in ONLY:
            continue
        if only and name not in only:
            continue
        d = build(name, spec)
        print(f"{name}: {d}  archive {(OUT / (name + '.tar.gz')).stat().st_size/1e6:.2f} MB")
