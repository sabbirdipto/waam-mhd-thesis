#!/usr/bin/env bash
# queue_2323b.sh -- sec. 23.23.8 (user, 2026-12-19): R4 REINSTATED as ONE run, r_b = 2.0 mm
# (cases/ou-steel/ou7b-R4-rb2p0), queued BEHIND R2's 2.0 -> 3.614 s extension (restart_aligned.sh,
# PID given as $1). Launches NOTHING until that PID has exited, no laserbeamFoam runs, and R2's
# latest processor time is 3.614. If R2's extension did not reach 3.614, R4 is NOT launched and the
# reason is logged: the user decides (R2 is the priority run).
# The same three detached watchers as queue_2323.sh (which is kept unchanged, as the record of the
# dropped three-run stage 1):
#   watch_wfuse.sh live  -> results/ou7b-2323-R4-rb2p0.watch-live.txt
#   stop_guard.sh        -> results/ou7b-2323-R4-rb2p0.stop-guard.txt  (P4 one-sided, CHECK_T 1.0)
#   watch_traj.sh        -> results/ou7b-2323-R4-rb2p0.traj.txt        (surface columns automatic)
# The case's Allrun puts the SEPARATE 5f9bbf3 binary ($FOAM_USER_APPBIN/r4) first on its own PATH.
# Usage: setsid nohup bash tools/queue_2323b.sh <restart_aligned PID> > results/ou7b-2323b.queue-R4-rb2p0.txt 2>&1 &
set -uo pipefail
T=/home/sabbirdipto/thesis
cd "$T" || exit 1
RPID=${1:?usage: queue_2323b.sh RESTART_ALIGNED_PID}
R2=$T/cases/ou-steel/ou7b-H13enh-ta-tracking
C=$T/cases/ou-steel/ou7b-R4-rb2p0
tag=ou7b-2323-R4-rb2p0

echo "=== queue_2323b start $(date); waiting for restart_aligned PID $RPID (R2 extension)"
while [ -r /proc/$RPID/cmdline ] && tr '\0' ' ' < /proc/$RPID/cmdline | grep -q restart_aligned; do
    sleep 300
done
echo "=== restart_aligned (PID $RPID) gone $(date)"
# Any solver still running (by exact process name, never pgrep -f) -> wait for it too.
while ps -C laserbeamFoam -o pid= > /dev/null 2>&1; do
    echo "    a laserbeamFoam process is still running $(date); waiting"; sleep 300
done
last=$(ls "$R2/processor0" | grep -E '^[0-9]+(\.[0-9]+)?$' | sort -g | tail -1)
if [ -z "$last" ] || ! awk -v t="$last" 'BEGIN{exit !(t >= 3.6139)}'; then
    echo "=== R2 extension did NOT reach 3.614 (latest processor time '${last:-none}'); R4 NOT LAUNCHED. User decides. $(date)"
    exit 2
fi
echo "=== R2 extension reached $last; launching R4 r_b 2.0 $(date)"
if ls "$C"/log.* > /dev/null 2>&1; then echo "=== $C already has logs; NOT LAUNCHED"; exit 3; fi
echo "=== ou7b-R4-rb2p0 start $(date)"
setsid nohup bash tools/watch_wfuse.sh "$C" live "results/$tag.watch-live.txt" > /dev/null 2>&1 < /dev/null &
CHECK_T=1.0 setsid nohup bash tools/stop_guard.sh "$C" "results/$tag.watch-live.txt" > "results/$tag.stop-guard.txt" 2>&1 < /dev/null &
setsid nohup bash tools/watch_traj.sh "$C" "results/$tag.traj.txt" > /dev/null 2>&1 < /dev/null &
sleep 5
( cd "$C" && set +u && . /usr/lib/openfoam/openfoam2506/etc/bashrc > /dev/null 2>&1; set -u; ./Allrun > allrun.out 2>&1 )
echo "=== ou7b-R4-rb2p0 Allrun exit $? $(date); last time $(grep '^Time = ' "$C/log.laserbeamFoam" 2>/dev/null | tail -1)"
echo "=== queue_2323b done $(date)"
