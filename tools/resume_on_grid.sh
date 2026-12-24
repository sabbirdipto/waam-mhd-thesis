#!/usr/bin/env bash
# resume_on_grid.sh CASE NPROC BINDIR -- resume a crashed run whose latest processor time is ON the write
# grid (so writes stay aligned), with the case's own solver build $FOAM_USER_APPBIN/BINDIR. Expects
# startFrom latestTime. Does not rewrite controlDict (it may hold inline coded function objects).
# restart_aligned.sh handles off-grid times, but uses whatever laserbeamFoam bashrc puts first.
set -uo pipefail
CASE="$(cd "$1" && pwd)"; N="$2"
set +u; . /usr/lib/openfoam/openfoam2506/etc/bashrc > /dev/null 2>&1; set -u
export PATH="$FOAM_USER_APPBIN/$3:$PATH"
[ "$(command -v laserbeamFoam)" = "$FOAM_USER_APPBIN/$3/laserbeamFoam" ] || { echo "wrong binary"; exit 1; }
ps -eo comm | grep -q '^laserbeamFoam' && { echo "a solver already runs: refusing"; exit 1; }
cd "$CASE" || exit 1
grep -q '^startFrom *latestTime;' system/controlDict || { echo "startFrom is not latestTime"; exit 1; }
echo "$(date '+%F %T') resume with $(command -v laserbeamFoam)"
mpirun --oversubscribe -n "$N" laserbeamFoam -parallel >> log.laserbeamFoam 2>&1; rc=$?
echo "$(date '+%F %T') solver exit $rc"
reconstructPar -newTimes > log.reconstructPar.restart 2>&1; echo "reconstructPar exit $?"
[ $rc = 0 ] && echo "done $(date)" > log.restart.done
exit $rc
