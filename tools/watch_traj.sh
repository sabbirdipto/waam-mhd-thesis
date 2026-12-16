#!/usr/bin/env bash
# watch_traj.sh CASE OUT -- per-write bead trajectory while a run goes (sec. 23.22, user 2026-12-13).
# Never touches the solver. Whenever the set of RECONSTRUCTED writes (top-level time
# directories with T, made by watch_wfuse.sh live / Allrun) changes, reruns
#   tools/bead_trajectory.py CASE   (w, d, A fus @1585 K envelope, crownE, AabE, d/w, fill
#   factor at the moving bead midpoint, every write)
# into OUT. Ends after the final pass once Allrun's log.reconstructPar is newer than this
# watcher's start. Run detached:  setsid nohup bash tools/watch_traj.sh <case> <out> &
set -uo pipefail
CASE="$(cd "$1" && pwd)"; OUT="$(realpath -m "$2")"
TOOLS="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
START=$(date +%s); last=""
fresh() { [ -f "$1" ] && [ "$(stat -c %Y "$1")" -ge "$START" ]; }
cd "$CASE" || exit 1
while :; do
    done_=0; fresh log.reconstructPar && done_=1
    if [ -f 0/Cx ] && [ -f 0/V ]; then
        cur=$(ls -d [0-9]* 2>/dev/null | while read -r d; do [ -f "$d/T" ] && echo "$d"; done | sort -g | tr '\n' ' ')
        if [ "$cur" != "$last" ]; then
            nice python3 "$TOOLS/bead_trajectory.py" "$CASE" > "$OUT.tmp" 2>&1 && mv "$OUT.tmp" "$OUT"
            echo "# updated $(date)" >> "$OUT"; last="$cur"
        fi
    fi
    [ $done_ -eq 1 ] && { echo "# run finished; final pass done $(date)" >> "$OUT"; exit 0; }
    grep -qE 'FOAM FATAL|exited on signal' log.laserbeamFoam 2>/dev/null && { echo "# RUN DIED $(date)" >> "$OUT"; exit 1; }
    sleep 300
done
