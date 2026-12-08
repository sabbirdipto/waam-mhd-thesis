#!/usr/bin/env bash
# watch_wfuse.sh CASE MODE OUT -- run detached; never touches the solver.
#   MODE interim  wait until the run is past t = 1.5 s, reconstruct the 1.2-1.5 s
#                 writes, run pool_width.py on them.
#   MODE densify  at t >= 3.0 s set writeInterval 0.02 (output only)
#   MODE final    wait until Allrun has finished (cell volumes written), then
#                 pool_width.py on every write, a PLATEAU verdict on
#                 'w fuse max' over the last 0.5 s of simulated time, and
#                 deposit_area.py (A(x), pool length, backward drift).
# Output goes to OUT (a file), so the result survives the session that started it.
#   setsid nohup bash tools/watch_wfuse.sh <case> interim results/x.txt &
set -uo pipefail
CASE="$(cd "$1" && pwd)"; MODE="$2"; OUT="$(realpath -m "$3")"
TOOLS="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
set +u; . /usr/lib/openfoam/openfoam2506/etc/bashrc > /dev/null 2>&1; set -u
cd "$CASE" || exit 1
L=log.laserbeamFoam
now() { grep '^Time = ' "$L" | tail -1 | awk '{print $3}'; }
mkdir -p "$(dirname "$OUT")"
{
echo "watch_wfuse $MODE  case $CASE  started $(date)"
if [ "$MODE" = densify ]; then
    # Output-only change (runTimeModifiable): from t >= 3.0 s write every
    # 0.02 s, so the last-0.5 s plateau test has ~25 writes, not 5. Write-
    # to-write noise in w fuse is ~0.1 mm (case A); 0.1 s writes cannot
    # resolve a 0.05 mm trend. Multiples of 0.02 are already on the dt grid.
    until awk -v t="$(now)" 'BEGIN{exit !(t >= 3.0)}'; do
        grep -q 'FOAM FATAL' "$L" && { echo "RUN DIED at t = $(now)"; exit 1; }
        sleep 300
    done
    foamDictionary -entry writeInterval -set 0.02 system/controlDict > /dev/null \
        && echo "writeInterval 0.1 -> 0.02 at solver t = $(now) s, $(date)"
elif [ "$MODE" = interim ]; then
    # 1.5 s written AND the solver already past it, so the write is complete
    until [ -d processor0/1.5 ] && awk -v t="$(now)" 'BEGIN{exit !(t > 1.51)}'; do
        grep -q 'FOAM FATAL' "$L" && { echo "RUN DIED before 1.5 s"; exit 1; }
        sleep 120
    done
    echo "solver at t = $(now) s, $(date)"
    reconstructPar -time '1.2:1.5' > log.reconstructPar.interim 2>&1 \
        || { echo "reconstructPar failed"; exit 1; }
    [ -f 0/Cx ] || postProcess -func writeCellCentres -time 0 > log.cellCentres.interim 2>&1
    [ -f 0/V ]  || postProcess -func writeCellVolumes -time 0 > log.cellVolumes.interim 2>&1
    python3 "$TOOLS/pool_width.py"
    # Width alone hid 7b run 1's backward drainage for two days (2026-12-08):
    # deposit section along the track, pool length and drift, every report.
    python3 "$TOOLS/deposit_area.py" --tmin=1.19
else
    until [ -f log.postProcess.cellVolumes ]; do
        grep -q 'FOAM FATAL' "$L" && { echo "RUN DIED at t = $(now)"; break; }
        sleep 300
    done
    echo "Allrun finished $(date); last solver time $(now)"
    grep -E 'ExecutionTime' "$L" | tail -1
    python3 "$TOOLS/pool_width.py" | tee /dev/stderr | awk '
        $1 ~ /^[0-9.]+$/ && NF >= 3 { t[n] = $1; w[n] = $2; n++ }
        END {
          if (n < 2) { print "PLATEAU: too few writes"; exit }
          te = t[n-1]; printf "\nPLATEAU CHECK, w fuse max over the last 0.5 s (t >= %.3f):\n", te - 0.5
          k = 0
          for (i = 0; i < n; i++) if (t[i] >= te - 0.5 - 1e-9) { printf "  t %7.3f  w fuse %7.3f mm\n", t[i], w[i];
              sx += t[i]; sy += w[i]; sxx += t[i]*t[i]; sxy += t[i]*w[i]; k++; lo = (k == 1 ? w[i] : lo); hi = w[i] }
          b = (k*sxy - sx*sy)/(k*sxx - sx*sx); a = (sy - b*sx)/k
          # slope standard error: write-to-write noise in w fuse is ~0.1 mm
          # (case A), the same size as the 0.05 mm tolerance, so a bare slope
          # can fake a trend or hide one.
          for (i = 0; i < n; i++) if (t[i] >= te - 0.5 - 1e-9) { r = w[i] - a - b*t[i]; ss += r*r; dt2 += (t[i] - sx/k)^2 }
          se = (k > 2 && dt2 > 0) ? sqrt(ss/(k - 2)/dt2) : 1e9
          printf "  first %.3f -> last %.3f mm (%+.3f mm); slope %+.3f +- %.3f mm/s (1 s.e., %d writes)\n", lo, hi, hi - lo, b, se, k
          printf "  change over 0.5 s: %+.3f +- %.3f mm (tolerance 0.05 mm = the target uncertainty)\n", 0.5*b, 0.5*se
          v = (0.5*(b - 2*se) > 0.05) ? "STILL CLIMBING: rise > 0.05 mm per 0.5 s even at -2 s.e." : \
              (0.5*(b + 2*se) <= 0.05 && 0.5*(b - 2*se) >= -0.05) ? "PLATEAUED: within +-0.05 mm per 0.5 s at 2 s.e." : \
              (b > 0 ? "INDETERMINATE, leaning upward: noise too large to tell" : "INDETERMINATE: noise too large to tell")
          printf "  VERDICT: %s\n", v }' 2>&1
    echo; echo "DEPOSIT SECTION ALONG THE TRACK, POOL LENGTH, BACKWARD DRIFT:"
    python3 "$TOOLS/deposit_area.py" 2>&1
    echo; echo "PENETRATION BELOW z = 0 AT BOTH FUSION ISOTHERMS:"
    python3 "$TOOLS/penetration.py" 2>&1
fi
echo "done $(date)"
} > "$OUT" 2>&1
