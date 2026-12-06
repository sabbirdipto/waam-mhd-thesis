#!/usr/bin/env bash
# remote_benchmark.sh -- build, VERIFY and benchmark the WAAM solver on a new
# machine. No arguments, no interaction. After cloning:
#
#     bash waam-mhd-thesis/tools/remote_benchmark.sh
#
# What it does, in order (any failure ABORTS with a message):
#   1. Reports the machine: OpenFOAM version, cores, RAM, free disk.
#      Refuses anything but OpenFOAM v2506 (ESI, openfoam.com).
#   2. Builds the vendored solver (src/lbf-com) with wmake.
#   3. VERIFIES the build: a Goldak case (C1-c1p6's committed inputs) is run
#      for 200 steps and compared with a reference made on the author's
#      machine (tools/remote_benchmark_ref/). Bit-identical, or within 1e-9
#      relative on every field statistic, or it aborts.
#   4. Benchmarks the Ou Fig. 7a case at (6,1,1), then at two or three
#      x-only decompositions picked from the physical core count. NEVER
#      scotch: y-mirror symmetry is a diagnostic.
#   5. Prints a summary (seconds per step, projected wall-clock for the full
#      7a run) and writes it to benchmark-<host>-<date>.txt in the repo root.
#
# Nothing under cases/ is touched; all runs happen in ~/waam-bench-<date>/.
set -uo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
STAMP="$(date +%Y%m%d-%H%M)"
HOSTN="$(hostname -s 2>/dev/null || hostname)"
OUT="$REPO/benchmark-$HOSTN-$STAMP.txt"
WORK="$HOME/waam-bench-$STAMP"
REF="$REPO/tools/remote_benchmark_ref"
C1="$REPO/cases/00-tutorials/waam-arc-01-C1-c1p6"
C7A="$REPO/cases/ou-steel/ou7a-AISI1040-eta0p77-rb2"

# Benchmark window: steps 101..400. The first 100 are excluded (start-up:
# first-touch allocation, solver warm-up, any timestep ramp).
NSTEP=400; SKIP=100
DT=1e-5                      # maxDeltaT of the 7a case: the step is pinned there
FULL_7A_END=6.0              # 7a endTime (s): 30 mm track at 5 mm/s
# Late-run factor: per-step cost over a WHOLE run / cost in this early window.
# Early steps have no melt pool and no droplets (the first 7a droplet is due at
# t = 25 ms, step ~2540). Measured on case A (author's machine): 0.2002 s/step
# whole-run mean vs 0.1526 in steps 101-400 = 1.31. Applied to BOTH machines
# alike; an estimate, not a measurement of 7a.
LATE=1.31

mkdir -p "$WORK"
: > "$OUT"
log()  { echo "$@" | tee -a "$OUT"; }
die()  { echo | tee -a "$OUT"; echo "!!!!!! ABORT: $*" | tee -a "$OUT";
         echo "!!!!!! (full log: $OUT ; work dir: $WORK)" | tee -a "$OUT"; exit 1; }
hr()   { log "--------------------------------------------------------------------"; }

hr; log "WAAM solver remote benchmark   $(date)   host $HOSTN"; hr

# ---------------------------------------------------------------- 1. machine
if [ -z "${WM_PROJECT:-}" ]; then
    for rc in /usr/lib/openfoam/openfoam2506/etc/bashrc \
              /opt/openfoam2506/etc/bashrc \
              "$HOME/openfoam/openfoam2506/etc/bashrc" \
              /opt/OpenFOAM/OpenFOAM-v2506/etc/bashrc \
              "$HOME/OpenFOAM/OpenFOAM-v2506/etc/bashrc"; do
        if [ -f "$rc" ]; then
            set +u; . "$rc" > /dev/null 2>&1; set -u
            log "sourced $rc"; break
        fi
    done
fi
[ -n "${WM_PROJECT:-}" ] || die "OpenFOAM is not installed or not found. This needs
  OpenFOAM v2506 from openfoam.com (ESI), e.g. the Ubuntu package
  'openfoam2506-default'. Looked in /usr/lib/openfoam/openfoam2506 and
  ~/OpenFOAM/OpenFOAM-v2506."

API=""
[ -f "$WM_PROJECT_DIR/META-INFO/api-info" ] && \
    API="$(sed -n 's/^api=//p' "$WM_PROJECT_DIR/META-INFO/api-info")"
log "OpenFOAM        $WM_PROJECT $WM_PROJECT_VERSION  (api ${API:-none})  $WM_PROJECT_DIR"
case "$WM_PROJECT_VERSION" in v2506|2506) ;; *)
    die "OpenFOAM version is '$WM_PROJECT_VERSION', not v2506. The vendored solver is
  built and verified against ESI v2506 only and may not compile or may compute
  differently on another version. Install openfoam2506 (openfoam.com)." ;; esac
[ "$API" = "2506" ] || die "This is not the ESI (openfoam.com) distribution: no META-INFO/api-info
  with api=2506. The Foundation fork (openfoam.org, versions 10/11/12) is a
  different code base. Install openfoam2506 from openfoam.com."

LOGICAL="$(nproc)"
PHYS="$(lscpu -p=core,socket 2>/dev/null | grep -v '^#' | sort -u | wc -l)"
[ "${PHYS:-0}" -gt 0 ] || PHYS="$LOGICAL"
log "CPU             $(lscpu | sed -n 's/^Model name:[[:space:]]*//p' | head -1)"
log "cores           $PHYS physical, $LOGICAL logical"
log "RAM             $(free -g | awk '/^Mem:/{print $2" GB total, "$7" GB available"}')"
log "disk (work dir) $(df -h "$WORK" | awk 'NR==2{print $4" free of "$2" on "$6}')"
log "MPI             $(mpirun --version 2>&1 | head -1)"
log "repo commit     $(git -C "$REPO" rev-parse --short HEAD 2>/dev/null || echo unknown)"
command -v mpirun > /dev/null || die "mpirun not found (OpenMPI is part of the openfoam2506 package)."
[ "$PHYS" -ge 6 ] || die "only $PHYS physical cores; the reference decomposition needs 6."
FREE_GB="$(df -Pk "$WORK" | awk 'NR==2{print int($4/1048576)}')"
[ "$FREE_GB" -ge 5 ] || die "only $FREE_GB GB free under $HOME; the benchmark needs ~5 GB."

# ---------------------------------------------------------------- 2. build
# Author-side switches (environment only; the remote run uses neither):
#   REF_ONLY=1   run the verification and WRITE tools/remote_benchmark_ref/, then stop
#   SKIP_BUILD=1 use the installed binary (the author's machine, mid-production)
if [ "${SKIP_BUILD:-0}" != 1 ]; then
hr; log "BUILD  (src/lbf-com, wmake; takes several minutes)"
T0="$(date +%s)"
export WM_NCOMPPROCS="$PHYS"
( cd "$REPO/src/lbf-com" && ./Allwmake ) > "$WORK/log.build" 2>&1
BIN="$FOAM_USER_APPBIN/laserbeamFoam"
[ -x "$BIN" ] || die "build failed: $BIN not produced. Last lines of $WORK/log.build:
$(grep -iE 'error|Error' "$WORK/log.build" | head -15)"
[ "$(stat -c %Y "$BIN")" -ge "$T0" ] || die "$BIN is OLDER than this build: wmake did
  not relink it, so it is not proven to come from this checkout. See $WORK/log.build"
[ "$(command -v laserbeamFoam)" = "$BIN" ] || die "'laserbeamFoam' on PATH is $(command -v laserbeamFoam),
  not the binary just built ($BIN)."
log "built           $BIN  ($(( $(date +%s) - T0 )) s)"
else
log "SKIP_BUILD=1: using installed $(command -v laserbeamFoam)"
fi

# helpers -------------------------------------------------------------------
setdict() { foamDictionary -entry "$2" -set "$3" "$1" > /dev/null || die "cannot set $2 in $1"; }
decomp()  { # case n
    setdict "$1/system/decomposeParDict" numberOfSubdomains "$2"
    setdict "$1/system/decomposeParDict" method simple
    setdict "$1/system/decomposeParDict" simpleCoeffs/n "($2 1 1)"
    ( cd "$1" && rm -rf processor* && decomposePar -force > log.decomposePar 2>&1 ) \
        || die "decomposePar ($2 1 1) failed in $1"
}
runsolver() { # case n logname
    ( cd "$1" && mpirun -np "$2" laserbeamFoam -parallel > "$3" 2>&1 )
    grep -q '^End' "$1/$3" || die "solver run in $1 ($2 ranks) did not reach End:
$(grep -iE 'FATAL|error' "$1/$3" | head -8)"
}
prep() { # src dst  -- copy committed inputs only, then mesh and initialise
    mkdir -p "$2"
    cp -r "$1/system" "$1/constant" "$2/"
    rm -rf "$2/constant/polyMesh"
    if [ -d "$1/0.orig" ]; then cp -r "$1/0.orig" "$2/0"; else cp -r "$1/initial" "$2/0"; fi
    ( cd "$2" && blockMesh > log.blockMesh 2>&1 && setFields > log.setFields 2>&1 ) \
        || die "blockMesh/setFields failed in $2"
}

# ---------------------------------------------------------------- 3. verify
hr; log "VERIFY the build: Goldak case C1-c1p6 inputs, 200 steps at (6 1 1)"
[ -d "$C1" ] && { [ "${REF_ONLY:-0}" = 1 ] || [ -f "$REF/C1-200steps.stats" ]; } || die "verification inputs missing ($C1 or $REF)."
V="$WORK/verify-C1"
prep "$C1" "$V"
setdict "$V/system/controlDict" startFrom startTime
setdict "$V/system/controlDict" endTime 0.002
setdict "$V/system/controlDict" writeInterval 0.002
decomp "$V" 6
runsolver "$V" 6 log.laserbeamFoam
ARC_HERE="$(grep -m1 'renormalised' "$V/log.laserbeamFoam")"
ARC_REF="$(cat "$REF/C1-arcline.txt" 2>/dev/null || echo '(being written)')"
log "arc line here   $ARC_HERE"
log "arc line ref    $ARC_REF"
# Field statistics (sum, sum of squares, min, max over every value of every
# field file, per processor) -- same awk as made the reference.
fieldstats() {
    for f in "$1"/processor*/0.002/*; do
        [ -f "$f" ] || continue
        awk -v name="${f#$1/}" '
          /^internalField[ \t]+uniform/ { l = $0; sub(/.*uniform/, "", l); gsub(/[();]/, " ", l);
              k = split(l, w, " "); for (i = 1; i <= k; i++) { v = w[i] + 0; s += v; q += v*v;
              if (n == 0 || v < mn) mn = v; if (n == 0 || v > mx) mx = v; n++ } exit }
          /^internalField/ { on = 1; next }
          on && /^\(/ { inl = 1; on = 0; next }
          inl && /^\)/ { exit }
          inl { gsub(/[()]/, ""); for (i = 1; i <= NF; i++) { v = $i + 0;
                s += v; q += v*v; if (n == 0 || v < mn) mn = v; if (n == 0 || v > mx) mx = v; n++ } }
          END { printf "%s %d %.12e %.12e %.12e %.12e\n", name, n, s, q, mn, mx }' "$f"
    done | sort
}
fieldstats "$V" > "$WORK/C1-200steps.stats"
( cd "$V" && find processor*/0.002 -maxdepth 1 -type f -exec md5sum {} + 2>/dev/null | sort -k2 ) > "$WORK/C1-200steps.md5"
if [ "${REF_ONLY:-0}" = 1 ]; then
    mkdir -p "$REF"
    cp "$WORK/C1-200steps.stats" "$WORK/C1-200steps.md5" "$REF/"
    echo "$ARC_HERE" > "$REF/C1-arcline.txt"
    log "REFERENCE written to $REF ($(wc -l < "$REF/C1-200steps.stats") field files)"; exit 0
fi
if cmp -s "$WORK/C1-200steps.md5" "$REF/C1-200steps.md5"; then
    VERDICT="BIT-IDENTICAL to the reference (every field file, every processor)"
else
    # Each statistic is compared RELATIVE TO THE FIELD'S OWN SCALE
    # F = max(|min|,|max|) of the reference (n*F for the sum, n*F^2 for the
    # sum of squares), so near-zero statistics of a large field cannot fail
    # spuriously and a field that is identically zero must stay zero.
    MAXREL="$(paste "$WORK/C1-200steps.stats" "$REF/C1-200steps.stats" | awk '
      function ab(x) { return x < 0 ? -x : x }
      $1 != $7 || $2 != $8 { print "MISMATCH " $1 " vs " $7; bad = 1; exit }
      { F = ab($11); if (ab($12) > F) F = ab($12); n = $8;
        den[3] = n*F; den[4] = n*F*F; den[5] = F; den[6] = F;
        for (k = 3; k <= 6; k++) { d = ab($k - $(k+6));
          r = (den[k] > 0) ? d/den[k] : d; if (r > mr) mr = r } }
      END { if (!bad) printf "%.3e\n", mr }')"
    case "$MAXREL" in MISMATCH*|"") die "verification FAILED: field set differs from the reference
  ($MAXREL). This build does not reproduce the author's solver. Do NOT run
  production on it." ;; esac
    awk -v r="$MAXREL" 'BEGIN{ exit !(r + 0 <= 1e-9) }' || die "verification FAILED: max relative
  difference in field statistics $MAXREL > 1e-9 after 200 steps. This build
  computes differently from the author's. Do NOT run production on it."
    VERDICT="NOT bit-identical, but every field statistic within $MAXREL relative (limit 1e-9).
                Expected across compilers/CPUs: last-bit rounding, not physics."
fi
[ -n "$ARC_HERE" ] || die "verification FAILED: no arc renormalisation line in the log."
log "VERIFIED        $VERDICT"
rm -rf "$V"/processor*

# ---------------------------------------------------------------- 4. benchmark
hr; log "BENCHMARK: Ou Fig. 7a case, $NSTEP steps per configuration, timing steps $((SKIP+1))-$NSTEP"
B="$WORK/bench-7a"
prep "$C7A" "$B"
NCELLS="$(sed -n 's/^ *nCells: *//p' "$B/log.blockMesh" | head -1)"
[ -n "$NCELLS" ] || NCELLS="$(checkMesh -case "$B" 2>/dev/null | sed -n 's/^ *cells: *//p' | head -1)"
log "mesh            ${NCELLS:-?} cells"
setdict "$B/system/controlDict" endTime "$(awk -v n="$NSTEP" -v d="$DT" 'BEGIN{printf "%.6g", n*d}')"
setdict "$B/system/controlDict" writeInterval 1

# candidates: 6 (reference), then x-only from the PHYSICAL core count. Below
# ~10,000 cells per rank communication dominates; 16 is the practical top.
CANDS="6"
for n in 8 12 16; do [ "$n" -le "$PHYS" ] && CANDS="$CANDS $n"; done
log "configurations  $(for n in $CANDS; do printf '(%s 1 1) ' "$n"; done)"

RESULTS=""
for n in $CANDS; do
    decomp "$B" "$n"
    runsolver "$B" "$n" "log.bench.$n"
    read SPS DTMIN DTMAX <<< "$(awk -v s="$SKIP" '
        /^deltaT = / { dt = $3 }
        /^ExecutionTime = / { k++; if (k == s) t0 = $3; if (k > s) { t1 = $3; n = k - s;
              if (mn == "" || dt < mn) mn = dt; if (dt > mx) mx = dt } }
        END { if (n > 0) printf "%.4f %g %g", (t1 - t0)/n, mn, mx }' "$B/log.bench.$n")"
    [ -n "${SPS:-}" ] || die "could not read ExecutionTime from $B/log.bench.$n"
    log "  ($n 1 1)  $SPS s/step   (dt $DTMIN..$DTMAX in the window)"
    RESULTS="$RESULTS $n:$SPS"
    rm -rf "$B"/processor*
done

# ---------------------------------------------------------------- 5. summary
NFULL="$(awk -v e="$FULL_7A_END" -v d="$DT" 'BEGIN{printf "%d", e/d}')"
{
echo
echo "===================================================================="
echo " SUMMARY   $HOSTN   $(date '+%Y-%m-%d %H:%M')   ($PHYS cores, OpenFOAM $WM_PROJECT_VERSION)"
echo " build verified: $(echo "$VERDICT" | head -1 | cut -c1-60)"
echo " 7a full run = ${FULL_7A_END} s / ${DT} s = $NFULL steps, ${NCELLS:-?} cells"
echo "--------------------------------------------------------------------"
printf " %-11s %10s %12s %14s %16s\n" "decomp" "s/step" "cells/rank" "7a, early-rate" "7a, x$LATE late"
for r in $RESULTS; do
    n="${r%%:*}"; s="${r#*:}"
    awk -v n="$n" -v s="$s" -v N="$NFULL" -v c="${NCELLS:-0}" -v L="$LATE" 'BEGIN{
        h = s*N/3600; printf " (%2d 1 1)   %10.4f %12d %11.1f h   %11.1f h\n", n, s, (c>0?c/n:0), h, h*L }'
done
echo "--------------------------------------------------------------------"
echo " Author's machine, same window, (6 1 1): ~0.25 s/step (12 logical cores)."
echo " 'late' multiplies by $LATE: pool + droplets make later steps dearer"
echo " (case A ratio; not yet measured for 7a). Projection = steps x s/step."
echo " Full log: $OUT"
echo "===================================================================="
} | tee -a "$OUT"
rm -rf "$B"/processor*
