#!/bin/bash
# verify_cloud_bundle.sh ARCHIVE WORKDIR NSTEPS [SCALE_WRITES]
# Unpack one cloud-bundle archive into WORKDIR (fresh) and run exactly what the
# cloudHPC pipeline runs -- Allwmake, decomposePar, laserbeamFoam (6 ranks),
# reconstructPar -- in a CLEAN environment: env -i, a fresh empty HOME under
# WORKDIR, only ESI OpenFOAM v2506's etc/bashrc sourced. Nothing from the
# development setup (~/OpenFOAM user libs, the repo, LD_LIBRARY_PATH) is visible,
# so a path that is set here but not there fails here first.
#   NSTEPS        run this many 1e-5 s steps (endTime = NSTEPS * 1e-5)
#   SCALE_WRITES  "yes": scale the write schedule by 1/1000 (0.0002 s, then
#                 0.0001 s from 0.00045 s) so the timeActivatedFileUpdate switch
#                 is exercised inside the short run. Expected writes 0.0002,
#                 0.0004, then every 0.0001 to the end.
# SHARED_HOME=dir reuses that clean HOME (the Allwmake skip path).
# Everything runs under nice -n 19 (a production run may be live). Read-only
# outside WORKDIR (the shared FOAM user dir is WORKDIR/home by construction).
set -uo pipefail
ARCH="$(realpath "$1")"; W="$(realpath -m "$2")"; N="$3"; SCALE="${4:-no}"
[ -e "$W" ] && { echo "$W exists: use a fresh directory"; exit 1; }
H="${SHARED_HOME:-$W/home}"   # SHARED_HOME: reuse a previous clean HOME (tests the build-skip path)
mkdir -p "$H" "$W/run"
tar -xzf "$ARCH" -C "$W/run"
C="$(ls -d "$W"/run/*/)"; C="${C%/}"
END=$(python3 -c "print(f'{$N*1e-5:.10g}')")
sed -i "s/^endTime .*/endTime         $END;/" "$C/system/controlDict"
if [ "$SCALE" = yes ] && [ ! -e "$C/system/writeSchedule" ]; then
    # plain-interval bundles (2026-12-10): 0.1 s -> 0.0001 s, i.e. every 10 steps
    sed -i 's/^writeInterval .*/writeInterval   0.0001;/' "$C/system/controlDict"
    grep -q '^writeInterval   0.0001;' "$C/system/controlDict" || { echo "write scaling failed"; exit 1; }
elif [ "$SCALE" = yes ]; then
    for f in writeSchedule writeSchedule.000; do sed -i 's/^writeInterval .*/writeInterval   0.0002;/' "$C/system/$f"; done
    sed -i 's/^writeInterval .*/writeInterval   0.0001;/' "$C/system/writeSchedule.045"
    sed -i 's/( 0.45  "<system>\/writeSchedule.045" )/( 0.00045  "<system>\/writeSchedule.045" )/' "$C/system/controlDict"
    grep -q '0.00045' "$C/system/controlDict" || { echo "write-schedule scaling failed"; exit 1; }
fi
echo "verify: $ARCH -> $C, endTime $END ($N steps), scaled writes: $SCALE"
env -i HOME="$H" DEVMARK="$(cd ~ && pwd)" USER=cloudtest LOGNAME=cloudtest PATH=/usr/local/bin:/usr/bin:/bin \
    LANG=C.UTF-8 TERM=dumb CASE="$C" bash --noprofile --norc -c '
    set +u; . /usr/lib/openfoam/openfoam2506/etc/bashrc; set -u
    cd "$CASE"
    echo "--- clean environment"
    echo "HOME=$HOME"; echo "FOAM_USER_LIBBIN=$FOAM_USER_LIBBIN"; echo "FOAM_USER_APPBIN=$FOAM_USER_APPBIN"
    echo "LD_LIBRARY_PATH=$LD_LIBRARY_PATH"
    echo "entries pointing at the developer home ($DEVMARK) or the repo: $(env | grep -v ^DEVMARK= | grep -c -e "$DEVMARK" -e /thesis/)"
    echo "--- Allwmake";      t0=$(date +%s); nice -n 19 ./Allwmake > log.Allwmake 2>&1; rc=$?; echo "exit $rc, $(( $(date +%s) - t0 )) s"; tail -8 log.Allwmake
    [ $rc -eq 0 ] || exit 1
    # cloudHPC then runs "each subfolder'"'"'s Allwmake, or wmake if none" (docs: simulation).
    # Emulated: an Allwmake -> run it; else Make/ -> wmake; else nothing to build.
    echo "--- per-subfolder compile step (platform emulation)"
    for d in */; do d=${d%/}
        if [ -x "$d/Allwmake" ]; then (cd "$d" && nice -n 19 ./Allwmake > "../log.subfolder-$d" 2>&1); echo "  $d: Allwmake exit $? ($(tail -1 log.subfolder-$d))"
        elif [ -d "$d/Make" ]; then nice -n 19 wmake "$d" > "log.subfolder-$d" 2>&1; echo "  $d: wmake exit $?"
        else echo "  $d: no Allwmake, no Make/ -- nothing"; fi
    done
    echo "--- decomposePar";  nice -n 19 decomposePar > log.decomposePar 2>&1; echo "exit $?"; grep -E "Number of processors|Processor [0-9]:" log.decomposePar | head -3
    echo "--- laserbeamFoam"; t0=$(date +%s); NP=$(sed -n "s/^numberOfSubdomains[[:space:]]*\([0-9]*\);.*/\1/p" system/decomposeParDict); echo "ranks: $NP (from decomposeParDict; processor dirs: $(ls -d processor* | wc -l))"; nice -n 19 mpirun --oversubscribe -np $NP laserbeamFoam -parallel > log.laserbeamFoam 2>&1; rc=$?; echo "exit $rc, $(( $(date +%s) - t0 )) s"
    grep "^Time = " log.laserbeamFoam | tail -1; tail -3 log.laserbeamFoam
    grep -cE "FOAM FATAL|Signal: Floating point exception|exited on signal" log.laserbeamFoam | sed "s/^/deaths: /"
    echo "--- reconstructPar"; nice -n 19 reconstructPar > log.reconstructPar 2>&1; echo "exit $?"
    echo "--- time directories written: $(ls -d [0-9]* | sort -g | tr "\n" " ")"
    echo "--- ldd $(command -v laserbeamFoam)"
    ldd "$(command -v laserbeamFoam)" | grep -vE "^\s*(linux-vdso|/lib64)" \
        | awk "{print \$1, \$3}" | sed -e "s|/usr/lib/openfoam/openfoam2506/platforms/[^/]*/lib/|ESI:|" -e "s|$HOME/OpenFOAM/[^/]*/platforms/[^/]*/lib/|BUNDLE-BUILT(clean HOME):|" \
        | sort | awk "{print \"   \" \$0}"
    echo "unresolved: $(ldd "$(command -v laserbeamFoam)" | grep -c "not found")"
    echo "resolving outside ESI, the clean HOME or system dirs: $(ldd "$(command -v laserbeamFoam)" | awk "{print \$3}" | grep -v -e "^/usr/lib/openfoam" -e "^$HOME" -e "^/lib" -e "^/usr/lib/x86_64" -e "^$" | wc -l)"
    echo "RUNPATH: $(readelf -d "$(command -v laserbeamFoam)" | grep -E "RPATH|RUNPATH" | sed "s/.*\[//; s/\]//")"
'
echo "verify done $(date)"
