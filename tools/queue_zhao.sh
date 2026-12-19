#!/usr/bin/env bash
# queue_zhao.sh -- Zhao 2021 SPSL with the PRODUCTION model (user 2026-12-19;
# docs/analysis/zhao-production-transfer.md). Runs cases/zhao-al/zhao-spsl-prod AFTER R4:
# waits until the given queue PID (queue_2323b.sh, which runs R4) has exited AND no
# laserbeamFoam process exists (by exact process name, never pgrep -f). Sequential rule.
# Launches nothing if the case already has logs. The case's Allrun puts production's
# 4a019a1 binary first on its own PATH.
# Usage: setsid nohup bash tools/queue_zhao.sh <queue_2323b PID> > results/zhao-spsl-prod.queue.txt 2>&1 < /dev/null &
set -uo pipefail
T=/home/sabbirdipto/thesis
cd "$T" || exit 1
QPID=${1:?usage: queue_zhao.sh QUEUE_PID}
C=$T/cases/zhao-al/zhao-spsl-prod

echo "=== queue_zhao start $(date); waiting for PID $QPID (R4 queue)"
while [ -r /proc/$QPID/cmdline ] && tr '\0' ' ' < /proc/$QPID/cmdline | grep -q queue_2323b; do
    sleep 300
done
echo "=== PID $QPID gone $(date)"
while ps -C laserbeamFoam -o pid= > /dev/null 2>&1; do
    echo "    a laserbeamFoam process is still running $(date); waiting"; sleep 300
done
if ls "$C"/log.* > /dev/null 2>&1; then echo "=== $C already has logs; NOT LAUNCHED"; exit 3; fi
echo "=== zhao-spsl-prod start $(date)"
( cd "$C" && set +u && . /usr/lib/openfoam/openfoam2506/etc/bashrc > /dev/null 2>&1; set -u; ./Allrun > allrun.out 2>&1 )
echo "=== zhao-spsl-prod Allrun exit $? $(date); last time $(grep '^Time = ' "$C/log.laserbeamFoam" 2>/dev/null | tail -1)"
echo "=== queue_zhao done $(date)"
