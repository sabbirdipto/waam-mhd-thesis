#!/usr/bin/env bash
# stop_guard.sh CASE LIVE_FILE -- pre-registered STOP rules, enforced unattended.
# (2026-12-12, setup doc sec. 23.14.) Reads only; its ONE action is
#   foamDictionary -entry stopAt -set writeNow system/controlDict
# which makes the solver write its state and stop (Allrun then reconstructs).
#   A_MAX  (default 20)   any live row (tools/watch_wfuse.sh live) with 'A above',
#                         the max over planes of the deposit section, above A_MAX mm2
#   CHECK_T (default 2.0) when that write is in the live file, run energy_audit
#                         (LATENT=alpha, MAXT=CHECK_T) and stop if res/in leaves
#                         [R_LO, R_HI] % (defaults -3.5, -2.5)
#   LAG_MAX (default off) at the same checkpoint write, stop if the deposit centroid lag
#                         (tools/deposit_area.py: uniform-bead centroid minus actual) > LAG_MAX mm
#                         (sec. 23.18: 2.5)
# Live-row columns: $1 date, $2 t, $3 crown, $4 x, $5 A above (section_shape headline).
# Run detached:  setsid nohup bash tools/stop_guard.sh <case> <live file> > <log> 2>&1 &
set -uo pipefail
CASE="$(cd "$1" && pwd)"; LIVE="$(realpath "$2")"
TOOLS="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
A_MAX=${A_MAX:-20}; CHECK_T=${CHECK_T:-2.0}; R_LO=${R_LO:--3.5}; R_HI=${R_HI:--2.5}; LAG_MAX=${LAG_MAX:-off}
set +u; . /usr/lib/openfoam/openfoam2506/etc/bashrc > /dev/null 2>&1; set -u
cd "$CASE" || exit 1
stop() { foamDictionary -entry stopAt -set writeNow system/controlDict > /dev/null \
         && echo "*** STOP $(date): $* -> stopAt writeNow ***"; exit 0; }
echo "stop_guard: $CASE; A above > $A_MAX mm2 at any write; residual outside [$R_LO, $R_HI] % and centroid lag > $LAG_MAX mm at t = $CHECK_T s"
checked=0
while :; do
    [ -f log.reconstructPar ] && [ log.reconstructPar -nt "$LIVE" ] && { echo "run finished $(date)"; exit 0; }
    grep -qE 'RUN DIED|live monitor ends' "$LIVE" 2>/dev/null && { echo "live watcher ended $(date)"; exit 0; }
    bad=$(awk -v m="$A_MAX" '$2 ~ /^[0-9.]+$/ && $5 ~ /^[0-9.]+$/ && $5 > m {print $2, $5; exit}' "$LIVE" 2>/dev/null)
    [ -n "$bad" ] && stop "A above $bad (t, mm2) > $A_MAX"
    if [ $checked -eq 0 ] && awk -v c="$CHECK_T" '$2 ~ /^[0-9.]+$/ && ($2 - c)^2 < 1e-12 {f=1} END{exit !f}' "$LIVE" 2>/dev/null; then
        checked=1
        out=$(LATENT=alpha MAXT=$CHECK_T nice python3 "$TOOLS/energy_audit.py" 2>&1 | awk -v c="$CHECK_T" '($1 - c)^2 < 1e-12 && NF >= 12 {print $NF}' | tail -1)
        echo "checkpoint t = $CHECK_T s: energy residual res/in = ${out:-?} % $(date)"
        if [ -z "$out" ] || awk -v r="$out" -v lo="$R_LO" -v hi="$R_HI" 'BEGIN{exit !(r < lo || r > hi)}'; then
            stop "residual ${out:-unreadable} % outside [$R_LO, $R_HI] at t = $CHECK_T"
        fi
        echo "checkpoint residual inside the band"
        if [ "$LAG_MAX" != off ]; then
            lag=$(nice python3 "$TOOLS/deposit_area.py" --tmin=$(awk -v c="$CHECK_T" 'BEGIN{print c - 0.001}') "$CASE" 2>&1 \
                  | awk -v c="$CHECK_T" '/^  t = /{ok = (($3 - c)^2 < 1e-12)} ok && /\(lag /{gsub(/[()+]/, "", $0); for (i = 1; i < NF; i++) if ($i == "lag") {print $(i+1); exit}}')
            echo "checkpoint t = $CHECK_T s: deposit centroid lag = ${lag:-?} mm $(date)"
            if [ -z "$lag" ] || awk -v l="$lag" -v m="$LAG_MAX" 'BEGIN{exit !(l > m)}'; then
                stop "centroid lag ${lag:-unreadable} mm > $LAG_MAX at t = $CHECK_T"
            fi
        fi
        echo "checkpoint passed: run continues"
    fi
    sleep 120
done
