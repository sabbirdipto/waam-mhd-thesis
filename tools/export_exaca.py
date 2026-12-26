#!/usr/bin/env python3
"""export_exaca.py -- turn exacaRecorder output into an ExaCA input package.

Run from inside a case directory (it works on partial data while the run is
still going, so the pipeline can be checked early):

    python3 ~/thesis/tools/export_exaca.py
    python3 ~/thesis/tools/export_exaca.py --xmin 0 --xmax 10     # cut a slab, mm
    python3 ~/thesis/tools/export_exaca.py --out /some/dir --notes notes.txt

Reads   postProcessing/exacaRecorder/events_p*_from*.csv   (every rank, every
        run segment -- a restart writes a new segment file)
        constant/transportProperties  (metal Tsolidus / Tliquidus)
        constant/caseParameters       (process values for the README)
        system/controlDict            (the recorder's TL, checked against the metal's)
        constant/polyMesh/owner       (nCells -> which mesh, hence the uniform core)

Writes  <out>/exaca_<case>.csv   x,y,z,tm,tl,cr        ExaCA temperature file
        <out>/gr_<case>.csv      x,y,z,tl,cr,G,R       solidification map
        <out>/README.txt         definitions, grid, units, caveats (+ --notes text)
        default <out> = ~/thesis/results/exaca_<case>

What it does, in order
  1. merge all ranks and segments
  2. drop events whose melt time is unknown (tm = -1: the cell was already
     molten when a restarted segment began)
  3. keep only cells in the UNIFORM 0.5 mm core of the mesh (preset per mesh,
     or --core) and verify every kept centre sits within 0.5 um of the regular
     lattice (k + 1/2) * 0.5 mm; WRITE the snapped lattice coordinates (the
     solver's centres carry ~1e-8 m round-off from the graded blocks, and
     ExaCA reads a regular grid)
  4. optional x-range cut, for a smaller ExaCA domain
  5. sort by position then time, so each cell's melt events are consecutive
     and chronological
  6. write the files and print a summary, including a per-x table that shows
     where the bead reaches steady state

2026-12-21: generalised from the Al-5Mg/Zhao version (hard-coded 906/815 K,
Zhao core, Zhao process text) for the Ou 7b H13 Phase 3 pair.
"""
import argparse, csv, glob, math, os, re, statistics as st, sys

H = 0.5e-3                          # thermal grid spacing [m]
SNAP_TOL = 1e-3                     # lattice tolerance, in cells (0.5 um)
DTCR = 10.0                         # cr window [K], fixed in the recorder
# uniform 0.5 mm core (cell FACES, m), keyed by the mesh's nCells
CORES = {
    179200: ("Ou MESH_V2 (x -20..40, y -15..15, z -4..12 mm)",
             dict(x=(-12e-3, 33e-3), y=(-6e-3, 6e-3), z=(-4e-3, 12e-3))),
    224000: ("Yu 2026 mesh, 10 mm plate (x -20..40, y -15..15, z -10..12 mm; graded below z -5)",
             dict(x=(-12e-3, 33e-3), y=(-6e-3, 6e-3), z=(-5e-3, 12e-3))),
    88200:  ("frozen Zhao mesh (98 x 50 x 18)",
             dict(x=(-12e-3, 32e-3), y=(-6e-3, 6e-3), z=(-4e-3, 5e-3))),
}


def strip_comments(txt):
    txt = re.sub(r"//[^\n]*", "", txt)
    return re.sub(r"/\*.*?\*/", "", txt, flags=re.S)


def metal_range(case_dir):
    txt = strip_comments(open(os.path.join(case_dir, "constant/transportProperties")).read())
    m = re.search(r"\bmetal\s*\{", txt)
    if not m:
        sys.exit("no metal { } block in constant/transportProperties")
    depth, i = 1, m.end()
    while depth and i < len(txt):
        depth += {"{": 1, "}": -1}.get(txt[i], 0); i += 1
    block = txt[m.end():i]
    g = lambda k: float(re.search(r"\b" + k + r"\s+([-+0-9.eE]+)\s*;", block).group(1))
    return g("Tsolidus"), g("Tliquidus")


def case_params(case_dir):
    f = os.path.join(case_dir, "constant/caseParameters")
    if not os.path.exists(f):
        return {}
    txt = strip_comments(open(f).read())
    return {m.group(1): m.group(2).strip() for m in re.finditer(r"^\s*(\w+)\s+([^;]+);", txt, re.M)}


def recorder_TL(case_dir):
    f = os.path.join(case_dir, "system/controlDict")
    m = re.search(r"const\s+scalar\s+TL\s*=\s*([-+0-9.eE]+)\s*;", open(f).read())
    return float(m.group(1)) if m else None


def n_cells(case_dir):
    f = os.path.join(case_dir, "constant/polyMesh/owner")
    if not os.path.exists(f):
        return None
    with open(f, errors="replace") as fh:
        head = fh.read(4000)
    m = re.search(r"nCells:\s*(\d+)", head)
    return int(m.group(1)) if m else None


def lattice_k(v, h=H):
    """integer lattice index k of a cell centre at (k + 1/2) * h, and its distance
    from the lattice in cells. Not round(v/h): Python rounds halves to even."""
    k = v / h - 0.5
    return round(k), abs(k - round(k))


def med(v):
    return st.median(v) if v else float("nan")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--xmin", type=float, help="mm")
    ap.add_argument("--xmax", type=float, help="mm")
    ap.add_argument("--core", help="x0,x1,y0,y1,z0,z1 in mm (cell faces), overrides the mesh preset")
    ap.add_argument("--out")
    ap.add_argument("--notes", help="text file appended to the README (case-specific caveats)")
    a = ap.parse_args()

    cdir = os.getcwd()
    case = os.path.basename(cdir)
    files = sorted(glob.glob("postProcessing/exacaRecorder/events_p*_from*.csv"))
    if not files:
        sys.exit("no postProcessing/exacaRecorder/events_p*.csv here -- run from the case directory")

    TS, TL = metal_range(cdir)
    rTL = recorder_TL(cdir)
    if rTL is not None and abs(rTL - TL) > 1e-6:
        sys.exit(f"recorder TL {rTL} K != metal Tliquidus {TL} K -- the events were recorded at the wrong isotherm")
    P = case_params(cdir)

    if a.core:
        v = [float(s) * 1e-3 for s in a.core.split(",")]
        core_name, CORE = "user --core", dict(x=v[0:2], y=v[2:4], z=v[4:6])
    else:
        nc = n_cells(cdir)
        if nc not in CORES:
            sys.exit(f"mesh with nCells {nc} has no core preset: give --core x0,x1,y0,y1,z0,z1 (mm)")
        core_name, CORE = CORES[nc]

    rows, bad = [], 0
    for f in files:
        with open(f) as fh:
            rd = csv.reader(fh)
            next(rd, None)
            for r in rd:
                if len(r) != 7:
                    bad += 1
                    continue
                try:
                    rows.append([float(v) for v in r])
                except ValueError:
                    bad += 1
    n_raw = len(rows)

    unknown = [r for r in rows if r[3] < 0]
    rows = [r for r in rows if r[3] >= 0]

    def in_core(r):
        return all(CORE[k][0] < r[i] < CORE[k][1] for i, k in enumerate("xyz"))
    outside = [r for r in rows if not in_core(r)]
    rows = [r for r in rows if in_core(r)]

    worst = 0.0
    for r in rows:
        for i in range(3):
            k, d = lattice_k(r[i])
            worst = max(worst, d)
            if d > SNAP_TOL:
                sys.exit(f"event at {r[:3]} is {d:.2e} cells off the 0.5 mm lattice (tolerance {SNAP_TOL}). "
                         "The mesh is not what this script assumes -- stop.")
            r[i] = (k + 0.5) * H                      # snapped lattice coordinate

    if a.xmin is not None:
        rows = [r for r in rows if r[0] >= a.xmin * 1e-3]
    if a.xmax is not None:
        rows = [r for r in rows if r[0] <= a.xmax * 1e-3]
    bad_order = sum(1 for r in rows if r[4] <= r[3])
    key = lambda r: tuple(lattice_k(r[i])[0] for i in range(3))
    rows.sort(key=lambda r: key(r) + (r[3],))
    if not rows:
        sys.exit("no events left after filtering")

    out = a.out or os.path.expanduser(f"~/thesis/results/exaca_{case}")
    os.makedirs(out, exist_ok=True)
    f_exa = os.path.join(out, f"exaca_{case}.csv")
    f_gr = os.path.join(out, f"gr_{case}.csv")

    with open(f_exa, "w") as fh:
        fh.write("x,y,z,tm,tl,cr\n")
        for x, y, z, tm, tl, cr, G in rows:
            fh.write(f"{x:.6e},{y:.6e},{z:.6e},{tm:.9e},{tl:.9e},{cr:.6e}\n")
    with open(f_gr, "w") as fh:
        fh.write("x,y,z,tl,cr,G,R\n")
        for x, y, z, tm, tl, cr, G in rows:
            R = cr / G if G > 1.0 else float("nan")
            fh.write(f"{x:.6e},{y:.6e},{z:.6e},{tl:.9e},{cr:.6e},{G:.6e},{R:.6e}\n")

    cells = {}
    for r in rows:
        cells.setdefault(key(r), []).append(r)
    remelted = sum(1 for v in cells.values() if len(v) > 1)
    x, y, z, tm, tl, cr, G = list(zip(*rows))
    R = [c / g for c, g in zip(cr, G) if g > 1.0]
    lo = [min(v) for v in (x, y, z)]
    hi = [max(v) for v in (x, y, z)]
    ext = [(h - l) + H for l, h in zip(lo, hi)]      # cell-centre span + one cell

    summ = []
    p = summ.append
    p(f"case {case}")
    p(f"  metal TS {TS:g} K, TL {TL:g} K (recorder TL {rTL:g} K); core: {core_name}")
    p(f"  {len(files)} file(s), {n_raw} raw events, {bad} malformed lines")
    p(f"  dropped: {len(unknown)} with unknown tm (restart), {len(outside)} outside the uniform core")
    p(f"  kept   : {len(rows)} events in {len(cells)} cells ({remelted} cells melted more than once)")
    p(f"  lattice: worst raw offset {worst:.2e} cells (snapped; tolerance {SNAP_TOL})")
    p(f"  tl <= tm: {bad_order}   (must be 0)")
    p(f"  domain (cell centres) mm: x {lo[0]*1e3:.2f}..{hi[0]*1e3:.2f}  "
      f"y {lo[1]*1e3:.2f}..{hi[1]*1e3:.2f}  z {lo[2]*1e3:.2f}..{hi[2]*1e3:.2f}")
    for name, v, u in (("tm", tm, "s"), ("tl", tl, "s"), ("cr", cr, "K/s"),
                       ("G", G, "K/m"), ("R", R, "m/s")):
        if v:
            p(f"  {name:2s} {u:4s} min {min(v):10.4g}  median {med(v):10.4g}  max {max(v):10.4g}")
    for um in (5, 10):
        n = 1
        for e in ext:
            n *= math.ceil(e / (um * 1e-6))
        p(f"  ExaCA cells for this box at {um:2d} um: {n/1e6:8.1f} M")
    p("  per-x steady-state check (1 mm bins):")
    p("      x mm    events  cells   median cr K/s   median G K/m   median tl s")
    b = math.floor(lo[0] * 1e3)
    while b <= hi[0] * 1e3:
        sel = [r for r in rows if b <= r[0] * 1e3 < b + 1]
        if sel:
            nc_ = len({key(r) for r in sel})
            p(f"   {b:5.0f}..{b+1:<4.0f}{len(sel):7d} {nc_:6d}   {med([r[5] for r in sel]):12.4g}"
              f"   {med([r[6] for r in sel]):12.4g}   {med([r[4] for r in sel]):10.4f}")
        b += 1
    print("\n".join(summ))

    g = lambda k, d="(not in caseParameters)": P.get(k, d)
    notes = open(a.notes).read() if a.notes else ""
    with open(os.path.join(out, "README.txt"), "w") as fh:
        fh.write(f"""ExaCA input from OpenFOAM case {case}
{'=' * (26 + len(case))}

FILES
  exaca_{case}.csv   ExaCA temperature file: x,y,z,tm,tl,cr
  gr_{case}.csv      solidification map:    x,y,z,tl,cr,G,R

UNITS            x,y,z m | tm,tl s | cr K/s | G K/m | R = cr/G m/s

GRID             regular, spacing 500 um. Points are cell centres at
                 (k + 1/2) * 0.5 mm, snapped to that lattice (raw solver centres
                 differ by at most {worst*H*1e9:.1f} nm). Only the uniform core of the mesh
                 is exported ({core_name}).
                 Rows sorted by position, then time: a cell that melted more
                 than once has consecutive rows in chronological order.
                 ExaCA needs temperature data AT THE CA CELL SIZE: this 0.5 mm
                 data must be resampled first (no resampler in this project).

COORDINATES      z = 0 is the top of the plate (a cell FACE: plate cells have
                 centres z <= -0.25 mm, deposit cells z >= +0.25 mm; set
                 BaseplateTopZ explicitly). +z is the build direction, y = 0 the
                 bead centreline. The torch starts at x = {float(g('arc_x0_m', 'nan'))*1e3:g} mm at t = 0
                 and travels +x at {float(g('travel_speed_m_s', 'nan'))*1e3:g} mm/s.

DEFINITIONS      liquid metal : metal fraction > 0.5 and T >= {TL:g} K (liquidus)
                 tm : time the cell became liquid metal. Interpolated liquidus
                      crossing if it melted in place; arrival time if metal
                      arrived already molten (droplet)
                 tl : time it cooled back through the liquidus, interpolated
                 cr : {DTCR:.0f} K / (time taken to cool from {TL:g} K to {TL-DTCR:g} K),
                      the mean cooling rate over the first {DTCR:.0f} K of undercooling.
                      A dip below the liquidus that re-melts before {TL-DTCR:g} K
                      does not count as solidification.
                 G  : |grad T| at tl (unreliable at the free surface, where the
                      neighbouring cell is gas)
                 Recorded every solver time step (~1e-5 s), not from snapshots.
                 A cell that reached the mushy range ({TS:g}-{TL:g} K) but never the
                 liquidus has NO event (ExaCA will treat it as never melted).

MATERIAL         Solidus {TS:g} K, liquidus {TL:g} K, freezing range {TL-TS:g} K
                 (ExaCA's freezing_range only sets the run length).

PROCESS          arc current {g('arc_current_A')} A, voltage {g('arc_voltage_V')} V, efficiency {g('arc_eta')},
                 travel {g('travel_speed_m_s')} m/s, torch start x = {g('arc_x0_m')} m,
                 current solved: {g('arc_current_solve', 'false')}, applied field B = {g('B_applied_T', '(0 0 0)')} T.

SUMMARY
""" + "\n".join(summ) + "\n" + (f"\nCASE NOTES\n{notes}" if notes else ""))
    print(f"  wrote {f_exa}")
    print(f"        {f_gr}")
    print(f"        {os.path.join(out, 'README.txt')}")


if __name__ == "__main__":
    main()
