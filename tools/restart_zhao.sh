#!/usr/bin/env bash
# restart_zhao.sh CASE -- resume a Zhao run (make_waam_case.py --zhao) from its latest
# processor time, UNCHANGED, with production's 4a019a1 binary pinned first on PATH (the
# case's Allrun pin; tools/restart_aligned.sh would take whatever laserbeamFoam the
# OpenFOAM bashrc puts first). The latest time must be ON the write grid (refuses
# otherwise: use restart_aligned's two-stage logic). Solver output is APPENDED to
# log.laserbeamFoam; then reconstructPar -newTimes (0/C and 0/V already exist).
# Never deletes anything. Refuses if a laserbeamFoam already runs in CASE.
# ZHAO_BIN (default prod4a019a1) names the binary dir under $FOAM_USER_APPBIN: use the one the
# case's Allrun pinned (e.g. prod4a019a1tw for AMENDMENT 5+ cases), so a restart runs the same binary.
# Run detached: setsid nohup bash tools/restart_zhao.sh <case> > <case>/log.restart 2>&1 < /dev/null &
set -uo pipefail
CASE="$(cd "$1" && pwd)"
set +u; . /usr/lib/openfoam/openfoam2506/etc/bashrc > /dev/null 2>&1; set -u
BIN=${ZHAO_BIN:-prod4a019a1}
export PATH="$FOAM_USER_APPBIN/$BIN:$PATH"
cd "$CASE" || exit 1
say() { echo "restart_zhao $(date '+%F %T'): $*"; }
grep -q "$BIN/laserbeamFoam" Allrun || { say "Allrun does not pin $BIN: refusing (set ZHAO_BIN to the case's binary)"; exit 1; }
[ "$(command -v laserbeamFoam)" = "$FOAM_USER_APPBIN/$BIN/laserbeamFoam" ] || { say "$BIN binary not first on PATH"; exit 1; }
for pid in $(ps -eo pid,comm | awk '$2 == "laserbeamFoam" {print $1}'); do
    say "laserbeamFoam $pid is running (sequential rule): refusing"; exit 1
done
CD=system/controlDict
T0=$(ls processor0 | grep -E '^[0-9]+(\.[0-9]+)?$' | sort -g | tail -1)
WI=$(foamDictionary -entry writeInterval -value $CD)
python3 -c "
import sys; t, w = float('$T0'), float('$WI'); k = round(t/w)
sys.exit(0 if abs(t - k*w) < 1e-9 else 1)" || { say "latest time $T0 is off the $WI grid: refusing"; exit 1; }
say "case $CASE; restart from $T0 to $(foamDictionary -entry endTime -value $CD); binary $(command -v laserbeamFoam)"
foamDictionary -entry startFrom -set latestTime $CD > /dev/null
printf '\n' >> log.laserbeamFoam   # a killed run can leave a partial last line
echo "=== restart_zhao: restart from $T0 at $(date)" >> log.laserbeamFoam
mpirun --oversubscribe -n 6 laserbeamFoam -parallel >> log.laserbeamFoam 2>&1; rc=$?
say "solver exit $rc; latest time $(ls processor0 | grep -E '^[0-9]+(\.[0-9]+)?$' | sort -g | tail -1)"
reconstructPar -newTimes > log.reconstructPar.restart 2>&1; say "reconstructPar -newTimes exit $?"
echo "done rc=$rc $(date)" > log.restart.done
say "done"
