#!/usr/bin/env bash
# watch_wfuse.sh CASE MODE OUT -- run detached; never touches the solver.
#   MODE interim  wait until the run is past t = 1.5 s, reconstruct the 1.2-1.5 s
#                 writes, run pool_width.py on them.
#   MODE densify  at t >= 3.0 s set writeInterval 0.02 (output only)
#   MODE final    wait until Allrun has finished (cell volumes written), then
#                 pool_width.py on every write, a PLATEAU verdict on
#                 'w fuse max' over the last 0.5 s of simulated time, and
#                 deposit_area.py (A(x), pool length, backward drift),
#                 penetration.py and section_shape.py (crown, fused area, ratios),
#                 corrector pass histogram, energy audit with the z = 0 split.
#   MODE live     per write: reconstruct it, section_shape headline (d/w);
#                 optional tripwire (TRIP_W mm at TRIP_T s; OFF by default,
#                 Project erratum P1); CHECK_T marks a checkpoint write;
#                 dense writes from DENSE_AT.
# The fusion isotherm is NOT set here: section_shape/pool_width read it from the
# case's PROVENANCE.txt VALIDATION TARGET line (1585 K for all-H13 cases since
# 2026-12-11, setup doc sec. 23.1), so the w column follows that line.
# RESTARTS (2026-12-11): the end-of-run sentinels must be NEWER than this
# watcher's start, or a restarted case's old logs end the watch at once.
#   SENT_RECON (default log.reconstructPar)            live mode stops when it appears
#   SENT_DONE  (default log.postProcess.cellVolumes)   final mode starts when it appears
# tools/restart_aligned.sh writes log.reconstructPar.restart and log.restart.done;
# pass those names when watching a restart.
# Output goes to OUT (a file), so the result survives the session that started it.
#   setsid nohup bash tools/watch_wfuse.sh <case> interim results/x.txt &
set -uo pipefail
CASE="$(cd "$1" && pwd)"; MODE="$2"; OUT="$(realpath -m "$3")"
TOOLS="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
set +u; . /usr/lib/openfoam/openfoam2506/etc/bashrc > /dev/null 2>&1; set -u
cd "$CASE" || exit 1
L=log.laserbeamFoam
now() { grep '^Time = ' "$L" 2>/dev/null | tail -1 | awk '{print $3}'; }
# Death = FOAM FATAL OR a signal (smoke3, 2026-12-09, died on SIGFPE: no FOAM
# FATAL, Allrun went on to reconstructPar and the old check never fired).
DEATH='FOAM FATAL|Signal: Floating point exception|exited on signal|Signal: Segmentation fault'
# NOT bare 'Floating point exception': every log's startup banner reads
# 'trapFpe: Floating point exception trapping enabled'.
died() { grep -qE "$DEATH" "$L" 2>/dev/null; }
mkdir -p "$(dirname "$OUT")"
# Truncate ONCE, then append. 'tee -a /dev/stderr' below reopens the output file;
# with '> OUT' it reopened it O_TRUNC and erased every line written before
# pool_width ran (the header, 'Allrun finished', the death banner).
: > "$OUT"
START=$(date +%s)
SENT_RECON=${SENT_RECON:-log.reconstructPar}
SENT_DONE=${SENT_DONE:-log.postProcess.cellVolumes}
fresh() { [ -f "$1" ] && [ "$(stat -c %Y "$1")" -ge "$START" ]; }
{
echo "watch_wfuse $MODE  case $CASE  started $(date)"
# Launched alongside Allrun, the watcher used to grep the log while blockMesh was
# still running ('No such file or directory'). Wait for the solver's log first.
until [ -f "$L" ]; do sleep 30; done
echo "solver log present $(date)"
if [ "$MODE" = densify ]; then
    # Output-only change (runTimeModifiable): from t >= 3.0 s write every
    # 0.02 s, so the last-0.5 s plateau test has ~25 writes, not 5. Write-
    # to-write noise in w fuse is ~0.1 mm (case A); 0.1 s writes cannot
    # resolve a 0.05 mm trend. Multiples of 0.02 are already on the dt grid.
    until awk -v t="$(now)" 'BEGIN{exit !(t >= 3.0)}'; do
        died && { echo "RUN DIED at t = $(now)"; exit 1; }
        sleep 300
    done
    foamDictionary -entry writeInterval -set 0.02 system/controlDict > /dev/null \
        && echo "writeInterval 0.1 -> 0.02 at solver t = $(now) s, $(date)"
elif [ "$MODE" = live ]; then
    # (user, 2026-12-10) d/w at EVERY write while the run goes; the
    # pre-registered tripwire; dense writes for the plateau window.
    #   TRIP_T/TRIP_W: at the TRIP_T write, if w fuse @ the fit isotherm is
    #     below TRIP_W mm, set stopAt writeNow (state saved, Allrun then
    #     reconstructs and the final watcher reports).
    #   DENSE_AT: from this solver time, writeInterval 0.02 (output only;
    #     runTimeModifiable). 2.49 so the switch lands before the 2.5 write.
    # TRIPWIRE OFF BY DEFAULT (2026-12-11, Project erratum P1): the 5.5 mm @1745 K
    # test fired on the H13 production run on a 0.46 mm write-to-write dip, on an
    # isotherm 20 K above the metal's liquidus. A single-sample threshold on a
    # metric with that scatter is not a gate. Set TRIP_W (mm, on the PRIMARY
    # isotherm's w column) explicitly to arm it.
    TRIP_T=${TRIP_T:-1.5}; TRIP_W=${TRIP_W:-off}; DENSE_AT=${DENSE_AT:-2.49}; CHECK_T=${CHECK_T:-none}
    if [ "$TRIP_W" = off ]; then echo "live: tripwire OFF"; else echo "live: tripwire w < $TRIP_W mm at t = $TRIP_T s -> stopAt writeNow"; fi
    echo "live: writeInterval 0.02 from t >= $DENSE_AT s; checkpoint marker at t = $CHECK_T s; sentinel $SENT_RECON (newer than $(date -d @$START))"
    until [ -d processor0 ] && [ -n "$(now)" ]; do sleep 30; done
    [ -f 0/Cx ] || postProcess -func writeCellCentres -time 0 > log.cellCentres.live 2>&1
    [ -f 0/V ]  || postProcess -func writeCellVolumes -time 0 > log.cellVolumes.live 2>&1
    python3 "$TOOLS/section_shape.py" --table=-1 2>&1 | sed -n 1,5p
    echo "  (one headline row per write, columns as in tools/section_shape.py; d/w is THE diagnostic)"
    dense=0; seen=" "
    while :; do
        died && { echo "*** RUN DIED at t = $(now) s: $(grep -m1 -oE "$DEATH" "$L") ***"; break; }
        fresh "$SENT_RECON" && { echo "run reconstructing ($SENT_RECON): live monitor ends $(date)"; break; }
        tn=$(now)
        for t in $(ls processor0 | grep -E '^[0-9]+(\.[0-9]+)?$' | sort -g); do
            case "$seen" in *" $t "*) continue;; esac
            # already reconstructed before this watcher started (a restart): skip
            if [ -f "$t/T" ] && [ "$(stat -c %Y "$t/T")" -lt "$START" ]; then seen="$seen$t "; continue; fi
            awk -v a="$t" -v b="$tn" 'BEGIN{exit !(a > 0 && b > a + 1e-4)}' || continue
            fresh "$SENT_RECON" && break
            reconstructPar -time "$t" > log.reconstructPar.live 2>&1 || { echo "reconstructPar $t failed"; continue; }
            seen="$seen$t "
            row=$(python3 "$TOOLS/section_shape.py" --table="$t" 2>/dev/null | awk -v t="$t" '$1 ~ /^[0-9.]+$/ && ($1 - t)^2 < 1e-12')
            echo "$(date +%m-%d_%H:%M) $row"
            if awk -v a="$t" -v b="$CHECK_T" 'BEGIN{exit !(b != "none" && (a - b)^2 < 1e-12)}'; then
                echo "*** CHECKPOINT WRITE t = $t s reconstructed $(date) ***"
            fi
            if [ "$TRIP_W" != off ] && awk -v a="$t" -v b="$TRIP_T" 'BEGIN{exit !((a - b)^2 < 1e-12)}'; then
                w=$(echo "$row" | awk '{print $12}')
                if awk -v w="$w" -v m="$TRIP_W" 'BEGIN{exit !(w < m)}'; then
                    foamDictionary -entry stopAt -set writeNow system/controlDict > /dev/null
                    echo "*** TRIPWIRE FIRED: w fuse $w mm < $TRIP_W mm at t = $t s; stopAt writeNow set $(date) ***"
                else
                    echo "tripwire PASSED: w fuse $w mm >= $TRIP_W mm at t = $t s"
                fi
            fi
        done
        if [ $dense -eq 0 ] && awk -v t="$(now)" -v d="$DENSE_AT" 'BEGIN{exit !(t >= d)}'; then
            foamDictionary -entry writeInterval -set 0.02 system/controlDict > /dev/null \
                && echo "writeInterval 0.1 -> 0.02 at solver t = $(now) s, $(date)"; dense=1
        fi
        sleep 120
    done
elif [ "$MODE" = interim ]; then
    # 1.5 s written AND the solver already past it, so the write is complete
    until [ -d processor0/1.5 ] && awk -v t="$(now)" 'BEGIN{exit !(t > 1.51)}'; do
        died && { echo "RUN DIED before 1.5 s"; exit 1; }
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
    # On a death Allrun still reconstructs and writes cell volumes; give it
    # up to 30 min to do so before reading whatever is there.
    dead_for=0
    until fresh "$SENT_DONE"; do
        if died; then
            [ $dead_for -eq 0 ] && echo "RUN DIED at t = $(now); waiting for Allrun to reconstruct"
            [ $dead_for -ge 1800 ] && { echo "no reconstruction after 30 min"; break; }
            dead_for=$((dead_for + 60)); sleep 60
        else
            sleep 300
        fi
    done
    echo "Allrun finished $(date); last solver time $(now)"
    END=$(foamDictionary -entry endTime -value system/controlDict 2>/dev/null)
    if died; then
        echo "*** RUN DIED at t = $(now) s (endTime $END): $(grep -m1 -oE "$DEATH" "$L") ***"
        echo "*** everything below is from the writes BEFORE the death ***"
    elif ! awk -v t="$(now)" -v e="$END" 'BEGIN{exit !(t >= e - 1e-9)}'; then
        echo "*** run STOPPED SHORT: last t = $(now) s, endTime $END ***"
    fi
    grep -E 'ExecutionTime' "$L" | tail -1
    python3 "$TOOLS/pool_width.py" | tee -a /dev/stderr | awk '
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
    # Crown height, area above, fused area below, d/w and dilution in ONE plane
    # (user, 2026-12-10): the shape ratios are size-independent, so they tell
    # "still early" from "wrong geometry".
    echo; echo "SECTION SHAPE: CROWN, AREA ABOVE, FUSED AREA BELOW, d/w, DILUTION:"
    python3 "$TOOLS/section_shape.py" 2>&1
    echo; echo "LATENT-HEAT CORRECTOR: passes per step, and every step that hit the cap:"
    MAXC=$(foamDictionary -entry MELTING/maxTempCorrector -value system/fvSolution 2>/dev/null || echo 150)
    awk -v cap="$MAXC" '/^Time = /{if(t!="")f(); t=$3; n=0} /Correcting epsilon1/{n++; last=$NF}
        function f(){ h[n]++; N++; if(n > cap){ k++; if(k <= 40) printf "  CAP  t %s  passes %d  final max residual %s\n", t, n, last } }
        END{ if(t!="")f(); printf "  %d steps; histogram (passes:steps):", N; for(i=0;i<=cap+1;i++) if(h[i]) printf " %d:%d", i, h[i]; printf "\n  steps at the cap (> %d passes): %d\n", cap, k+0 }' "$L"
    echo; echo "ENERGY AUDIT (LATENT=alpha) AND THE SPLIT AT z = 0:"
    LATENT=alpha ZSPLIT=1 python3 "$TOOLS/energy_audit.py" 2>&1
fi
echo "done $(date)"
} >> "$OUT" 2>&1
