#!/usr/bin/env bash
# queue_2323.sh -- sec. 23.23 R4 stage 1 (user, PRE-REGISTERED 2026-12-18): the replication
# fit of Ou's own 7b model, r_b 1.5 / 2.5 / 3.5 mm, ONE AT A TIME, 6 ranks each, QUEUED BEHIND
# R2. Launches NOTHING until the sec. 23.22 queue (queue_2322.sh R1 R2, PID given as $1) has
# exited AND R2 (ou7b-H13enh-ta-tracking) has reached t = 2.0 without a FATAL. If R2 did not
# finish, R4 is NOT launched and the reason is logged: the user decides.
# Per case, the same three detached watchers as queue_2322.sh:
#   watch_wfuse.sh live  -> results/<tag>.watch-live.txt
#   stop_guard.sh        -> results/<tag>.stop-guard.txt  (P4 one-sided, CHECK_T 1.0)
#   watch_traj.sh        -> results/<tag>.traj.txt        (bead_trajectory.py; the surface-width
#                           columns switch on automatically for droplet_mass none)
# Each R4 Allrun puts the SEPARATE 5f9bbf3 binary ($FOAM_USER_APPBIN/r4) first on its own PATH.
# Usage: setsid nohup bash tools/queue_2323.sh <queue_2322 PID> > results/ou7b-2323.queue-R4.txt 2>&1 &
set -uo pipefail
T=/home/sabbirdipto/thesis
cd "$T" || exit 1
QPID=${1:?usage: queue_2323.sh QUEUE_2322_PID}
R2=$T/cases/ou-steel/ou7b-H13enh-ta-tracking

echo "=== queue_2323 start $(date); waiting for queue_2322 PID $QPID"
while [ -r /proc/$QPID/cmdline ] && tr '\0' ' ' < /proc/$QPID/cmdline | grep -q queue_2322; do
    sleep 300
done
echo "=== queue_2322 (PID $QPID) gone $(date)"
# Any solver still running (by exact process name, never pgrep -f) -> wait for it too.
while ps -C laserbeamFoam -o pid= > /dev/null 2>&1; do
    echo "    a laserbeamFoam process is still running $(date); waiting"; sleep 300
done
last=$(grep '^Time = ' "$R2/log.laserbeamFoam" 2>/dev/null | tail -1 | awk '{print $3}')
if [ -z "$last" ] || ! awk -v t="$last" 'BEGIN{exit !(t >= 1.9999)}' \
   || grep -qE 'FOAM FATAL|exited on signal' "$R2/log.laserbeamFoam"; then
    echo "=== R2 did NOT finish (last Time = '${last:-none}'); R4 NOT LAUNCHED. User decides. $(date)"
    exit 2
fi
echo "=== R2 finished at t = $last; launching R4 $(date)"

run_case() {   # case-dir tag
    local C=$T/cases/ou-steel/$1 tag=$2
    if ls "$C"/log.* > /dev/null 2>&1; then echo "=== $1 already has logs; SKIPPED"; return; fi
    echo "=== $1 start $(date)"
    setsid nohup bash tools/watch_wfuse.sh "$C" live "results/$tag.watch-live.txt" > /dev/null 2>&1 < /dev/null &
    CHECK_T=1.0 setsid nohup bash tools/stop_guard.sh "$C" "results/$tag.watch-live.txt" > "results/$tag.stop-guard.txt" 2>&1 < /dev/null &
    setsid nohup bash tools/watch_traj.sh "$C" "results/$tag.traj.txt" > /dev/null 2>&1 < /dev/null &
    sleep 5
    ( cd "$C" && set +u && . /usr/lib/openfoam/openfoam2506/etc/bashrc > /dev/null 2>&1; set -u; ./Allrun > allrun.out 2>&1 )
    echo "=== $1 Allrun exit $? $(date); last time $(grep '^Time = ' "$C/log.laserbeamFoam" 2>/dev/null | tail -1)"
}
run_case ou7b-R4-rb1p5 ou7b-2323-R4-rb1p5
run_case ou7b-R4-rb2p5 ou7b-2323-R4-rb2p5
run_case ou7b-R4-rb3p5 ou7b-2323-R4-rb3p5
echo "=== queue_2323 done $(date). STAGE 1 ENDS HERE; stage 2 is the user's decision."
