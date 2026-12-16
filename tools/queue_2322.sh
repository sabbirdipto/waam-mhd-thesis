#!/usr/bin/env bash
# queue_2322.sh -- run the sec. 23.22 cases ONE AT A TIME (R1, R2, R3), 6 ranks each.
# (user 2026-12-13; sequential because the machine has 6 physical cores: two 6-rank
# cases at once measured 0.79 combined throughput, memory note / setup doc sec. 19.)
# Per case: Allrun, plus three detached watchers started with it:
#   watch_wfuse.sh live  -> results/<tag>.watch-live.txt  (reconstructs each write; CHECK_T 1.0 marker)
#   stop_guard.sh        -> results/<tag>.stop-guard.txt  (P4 one-sided: A above > 20 mm2;
#                           at t = 1.0 s residual worse than -3.5 % or a jump > 0.3 points)
#   watch_traj.sh        -> results/<tag>.traj.txt        (bead_trajectory.py at every write)
# A case that dies or is stopped does not block the next one.
set -uo pipefail
T=/home/sabbirdipto/thesis
cd "$T" || exit 1
run_case() {   # case-dir tag
    local C=$T/cases/ou-steel/$1 tag=$2
    echo "=== $1 start $(date)"
    setsid nohup bash tools/watch_wfuse.sh "$C" live "results/$tag.watch-live.txt" > /dev/null 2>&1 < /dev/null &
    CHECK_T=1.0 setsid nohup bash tools/stop_guard.sh "$C" "results/$tag.watch-live.txt" > "results/$tag.stop-guard.txt" 2>&1 < /dev/null &
    setsid nohup bash tools/watch_traj.sh "$C" "results/$tag.traj.txt" > /dev/null 2>&1 < /dev/null &
    sleep 5
    ( cd "$C" && set +u && . /usr/lib/openfoam/openfoam2506/etc/bashrc > /dev/null 2>&1; set -u; ./Allrun > allrun.out 2>&1 )
    echo "=== $1 Allrun exit $? $(date); last time $(grep '^Time = ' "$C/log.laserbeamFoam" 2>/dev/null | tail -1)"
}
# Usage: queue_2322.sh [R1|R2|R3 ...]   (default: R1 R2 R3). Order as given.
# 2026-12-17 (user): R3 first and alone (unaffected by the crust fix), then R1, R2.
[ $# -eq 0 ] && set -- R1 R2 R3
for r in "$@"; do
    case $r in
        R1) run_case ou7b-H13enh-ta-pinned   ou7b-2322-R1-ta-pinned ;;
        R2) run_case ou7b-H13enh-ta-tracking ou7b-2322-R2-ta-tracking ;;
        R3) run_case ou7b-H13enh-k170        ou7b-2322-R3-k170 ;;
        *)  echo "unknown run $r" ;;
    esac
done
echo "=== queue done $(date)"
