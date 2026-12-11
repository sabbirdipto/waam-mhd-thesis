#!/usr/bin/env bash
# restart_aligned.sh CASE NPROC -- restart a STOPPED parallel run from its latest
# processor time to the controlDict's endTime, keeping the write grid ABSOLUTE.
#
# WHY (2026-12-11, Project erratum P2, docs/references/ou-errata.md). On ESI v2506
# both runTime AND adjustableRunTime count write times from the RESTART time.
# A run stopped off-grid (stopAt writeNow at 1.50208 s) and restarted with
# writeInterval 0.1 would write 1.60208, 1.70208, ... Tested on a scratch case:
# restart from 0.001 with writeInterval 0.0003 wrote 0.0013, 0.0016.
#
# HOW (tested on the same scratch case: 0.0018, then 0.0021, 0.0024):
#   stage A  writeInterval = T_next - T0, endTime = T_next (the next multiple of
#            writeInterval): the run writes exactly at T_next and stops
#   stage B  writeInterval and endTime restored; restart from T_next, whose
#            relative grid now coincides with the absolute one
#   stage C  (added 2026-12-11) if endTime is OFF the write grid (3.614 = 3.6 +
#            0.014 at writeInterval 0.02): stage B stops at the last grid point
#            TB <= endTime, then runs TB -> endTime with writeInterval endTime - TB,
#            so endTime is WRITTEN (ESI v2506 does not write an off-grid endTime
#            with stopAt endTime). controlDict is restored afterwards.
# Then reconstructPar -newTimes > log.reconstructPar.restart, and
# log.restart.done is written (the watcher's SENT_RECON / SENT_DONE).
#
# Never deletes anything. Solver output is APPENDED to log.laserbeamFoam, so
# every tool that parses it (energy_audit's droplet J, the corrector histogram)
# sees one continuous log. Refuses if a laserbeamFoam already runs in CASE.
# Run detached:  setsid nohup bash tools/restart_aligned.sh <case> 6 > <case>/log.restart 2>&1 &
set -uo pipefail
CASE="$(cd "$1" && pwd)"; N="$2"
set +u; . /usr/lib/openfoam/openfoam2506/etc/bashrc > /dev/null 2>&1; set -u
cd "$CASE" || exit 1
L=log.laserbeamFoam
CD=system/controlDict
say() { echo "restart_aligned $(date '+%F %T'): $*"; }
for pid in $(ps -eo pid,comm | awk '$2 == "laserbeamFoam" {print $1}'); do
    if [ "$(readlink "/proc/$pid/cwd")" = "$CASE" ]; then say "laserbeamFoam $pid already runs in $CASE: refusing"; exit 1; fi
done
[ -d processor0 ] || { say "no processor0/: nothing to restart"; exit 1; }
T0=$(ls processor0 | grep -E '^[0-9]+(\.[0-9]+)?(e-?[0-9]+)?$' | sort -g | tail -1)
WI=$(foamDictionary -entry writeInterval -value $CD)
END=$(foamDictionary -entry endTime -value $CD)
WC=$(foamDictionary -entry writeControl -value $CD)
[ "$WC" = adjustableRunTime ] || { say "writeControl is $WC, expected adjustableRunTime: refusing"; exit 1; }
TA=$(python3 -c "
import math; t0, wi = float('$T0'), float('$WI')
k = math.floor(t0/wi + 1e-6)
print('' if abs(t0 - k*wi) < 1e-9 else repr(round((k + 1)*wi, 10)))")
say "case $CASE; latest processor time $T0; writeInterval $WI; endTime $END; next grid point ${TA:-(on grid)}"
foamDictionary -entry startFrom -set latestTime $CD > /dev/null
foamDictionary -entry stopAt -set endTime $CD > /dev/null
run() { mpirun --oversubscribe -n "$N" laserbeamFoam -parallel >> "$L" 2>&1; }
if [ -n "$TA" ]; then
    WIA=$(python3 -c "print(repr(round($TA - $T0, 10)))")
    foamDictionary -entry endTime -set "$TA" $CD > /dev/null
    foamDictionary -entry writeInterval -set "$WIA" $CD > /dev/null
    say "stage A: $T0 -> $TA, writeInterval $WIA"
    run; rc=$?
    TN=$(ls processor0 | grep -E '^[0-9]+(\.[0-9]+)?$' | sort -g | tail -1)
    if [ $rc -ne 0 ] || ! awk -v a="$TN" -v b="$TA" 'BEGIN{exit !((a - b)^2 < 1e-12)}'; then
        say "stage A FAILED (exit $rc, latest time $TN, wanted $TA): stopping; controlDict left at endTime $TA"
        exit 1
    fi
    say "stage A done: wrote $TN"
fi
TB=$(python3 -c "
import math; e, wi = float('$END'), float('$WI')
k = math.floor(e/wi + 1e-6)
print('' if abs(e - k*wi) < 1e-9 else repr(round(k*wi, 10)))")
foamDictionary -entry writeInterval -set "$WI" $CD > /dev/null
foamDictionary -entry endTime -set "${TB:-$END}" $CD > /dev/null
say "stage B: -> ${TB:-$END}, writeInterval $WI${TB:+ (endTime $END is off the write grid: stage C follows)}"
run; rc=$?
TN=$(ls processor0 | grep -E '^[0-9]+(\.[0-9]+)?$' | sort -g | tail -1)
say "stage B solver exit $rc; latest time $TN"
if [ -n "$TB" ]; then
    if [ $rc -ne 0 ] || ! awk -v a="$TN" -v b="$TB" 'BEGIN{exit !((a - b)^2 < 1e-12)}'; then
        say "stage B FAILED (exit $rc, latest time $TN, wanted $TB): stopping; controlDict left at endTime $TB"
        exit 1
    fi
    WIC=$(python3 -c "print(repr(round($END - $TB, 10)))")
    foamDictionary -entry endTime -set "$END" $CD > /dev/null
    foamDictionary -entry writeInterval -set "$WIC" $CD > /dev/null
    say "stage C: $TB -> $END, writeInterval $WIC"
    run; rc=$?
    foamDictionary -entry writeInterval -set "$WI" $CD > /dev/null
    say "stage C solver exit $rc; latest time $(ls processor0 | grep -E '^[0-9]+(\.[0-9]+)?$' | sort -g | tail -1)"
fi
reconstructPar -newTimes > log.reconstructPar.restart 2>&1; say "reconstructPar -newTimes exit $?"
echo "done $(date)" > log.restart.done
say "done"
