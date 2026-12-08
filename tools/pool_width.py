#!/usr/bin/env python3
"""How wide is the melted substrate, against how wide the bead actually is?

THE QUESTION THIS SETTLES

    The bead is 6.5 mm wide against Zhao's 8.2, and the height error follows
    from the width error (a parabolic cap at the right area and the right
    width has the right height automatically). Three hypotheses compete for
    the width deficit, and they call for completely different work:

      FORCE    the substrate melts 8 mm wide but the liquid does not spread
               out to fill it, because 663 Pa of flattening load is missing.
               Fix: implement Eqs. 22-24.

      THERMAL  the substrate only melts 6.5 mm wide, so the bead is already
               exactly as wide as the molten region it can wet. Fix: nothing
               mechanical helps; the heat input distribution is wrong.

      MESH     the interface and the fusion depth are under-resolved at
               0.5 mm against Zhao's 0.25 mm. Fix: refine.

    One measurement separates FORCE from THERMAL, and it needs no new run:

        w_fuse   the transverse extent of MELTED SUBSTRATE at the plate
                 surface -- how wide a puddle the arc has actually made
        w_toe    the transverse extent of the deposited bead, from
                 bead_profile.py

    w_fuse near 8 mm with w_toe at 6.5 says the metal is not spreading into
    available liquid: FORCE. w_fuse near 6.5 says the bead already fills its
    puddle and no force will widen it: THERMAL. There is no third reading.

WHY THE SUBSTRATE, SPECIFICALLY, AND NOT 'THE POOL'

    pool_stats_waam.py counts every metal cell above the solidus, which
    includes the deposited bead -- metal that arrived at 1506 K and is still
    cooling. That number is dominated by the deposit and says almost nothing
    about how far the arc melted the plate sideways.

    What decides spreading is the FUSION ZONE: substrate that was solid and
    is now liquid. Liquid metal running outward over cold solid plate freezes
    at the contact line and stops; running over its own melt it keeps going.
    So the measurement is restricted to cells BELOW z = 0 in the topmost
    substrate layer, which is the plate surface the bead is spreading across.

    'w melt' is reported beside it -- the widest molten extent at any depth --
    because a pool that is wide at the surface and narrow below is a different
    object from one that is wide throughout, and the Lorentz force is supposed
    to change exactly that.

THE EDGE IS INTERPOLATED, NOT COUNTED

    Taking the outermost cell CENTRE above the solidus under-reports the
    fusion width by half a cell each side: 0.5 mm on an 8 mm width is 6%,
    against a 15% gate. The solidus crossing is therefore linearly
    interpolated in T between the last cell above it and the first below.
    Walking outward from the hottest column rather than inward from the
    domain edge, so a detached hot spot elsewhere in the plane cannot bridge
    the gap and report one pool spanning both.

BEFORE FIRST USE, in the case directory:
    postProcess -func writeCellCentres -time 0
    postProcess -func writeCellVolumes -time 0

USAGE
    cd <case>
    python3 pool_width.py            # every written time, summary per time
    python3 pool_width.py 0.44       # per-x profile at one time
    python3 pool_width.py --tsol=1585 --tliq=1725   # override the case's values

SOLIDUS / LIQUIDUS come from the CASE: constant/transportProperties, the
'metal' sub-dictionary's Tsolidus and Tliquidus. Until 2026-12-06 they were
hardcoded to Al-5Mg's 815 / 906 K, which would have produced silent nonsense
on the first H13 or AISI 1040 case. If neither the case nor a flag supplies
them, the tool refuses to run rather than guess.

THE VALIDATION TARGET comes from the CASE too: its PROVENANCE.txt (see
case_target()). Until 2026-12-07 every report compared against Zhao's 8.2 mm
Al-5Mg bead, a hardcoded constant that was wrong for every Ou steel run. A
case with no target line gets no comparison; --target=W[,LO,HI] overrides,
--target=none suppresses.
"""
import gzip, re, sys
from pathlib import Path

CASE = Path.cwd()
TSOL = TLIQ = None          # set in main() from the case or the flags
SNAP_TOL = 1e-7
# A plate-layer cell that is no longer metal (alpha.metal <= 0.5) held plate
# metal at t = 0, so it was melted and displaced: it lies INSIDE the fused
# zone. Before 2026-12-08 such cells were skipped (None) and edge() stopped
# walking at the first one, so a pool depressed below the measurement plane
# (7b run 1, t > 2.3 s: a trough under the arc) gave a one-sided, too-narrow
# width. They now count as fused (and liquid), at the face-midpoint edge.
VOID = float("inf")
TARGET = None               # (w, lo, hi, source) in mm, set in main()
ISO2 = None                 # second fusion isotherm, reported alongside (K)

# THE MEASUREMENT ISOTHERM IS A PARAMETER (2026-12-08, user). 'w fuse' is the
# width above the FUSION isotherm, which is not always the case's own solidus.
# For Ou 2018 Fig. 7 the macrograph's fusion line is where the AISI 1040 PLATE
# melted: 1745 K, even in an all-H13 case whose own solidus is 1585 K. Order
# of precedence: --iso=K, then 'isotherm <K> K' on the case's VALIDATION TARGET
# line, then the case's Tsolidus. A second isotherm (--iso2=K, or 'also <K> K')
# is reported in its own column every time, so the single-material gap
# (1745 vs 1585 K) is visible rather than silent.


def slurp(path):
    if path.exists():
        return path.read_text()
    gz = Path(str(path) + ".gz")
    if gz.exists():
        with gzip.open(gz, "rt") as f:
            return f.read()
    return None


def read_field(path):
    txt = slurp(path)
    if txt is None:
        return None
    m = re.search(r"internalField\s+nonuniform\s+List<(scalar|vector)>\s*\n?\s*(\d+)\s*\(", txt)
    if m:
        kind, n = m.group(1), int(m.group(2))
        tail = txt[m.end():]
        if kind == "scalar":
            return [float(v) for v in tail.split(None, n)[:n]]
        f = [float(t.strip("()")) for t in tail.split(None, 3*n)[:3*n]]
        return list(zip(f[0::3], f[1::3], f[2::3]))
    m = re.search(r"internalField\s+uniform\s+([^;]+);", txt)
    if m:
        tok = m.group(1).strip()
        return [tuple(float(x) for x in tok.strip("()").split())] if tok.startswith("(") \
               else [float(tok)]
    return None


def fit(f, n):
    if f is None:
        return None
    if len(f) == 1:
        return f*n
    return f if len(f) == n else None


def times():
    out = []
    for d in CASE.iterdir():
        if d.is_dir():
            try:
                out.append((float(d.name), d))
            except ValueError:
                pass
    return sorted(out)


def planes(coords, tol=SNAP_TOL):
    """Distinct cell-centre planes, merged on a tolerance.

    Exact equality is the wrong test: centres on one physical plane are
    written to six significant figures and come back differing in the ninth
    decimal, which splits a plane in two.
    """
    vals = sorted({round(c, 12) for c in coords})
    reps, look = [], {}
    for v in vals:
        if reps and v - reps[-1] <= tol:
            look[v] = len(reps) - 1
        else:
            reps.append(v)
            look[v] = len(reps) - 1
    return reps, look


def edge(ys, Ts, jpk, direction, level):
    """Interpolated y where T falls through `level`, walking out from the peak."""
    j, n = jpk, len(ys)
    while 0 <= j + direction < n and Ts[j + direction] is not None \
            and Ts[j + direction] >= level:
        j += direction
    k = j + direction
    if not (0 <= k < n) or Ts[k] is None:
        return ys[j]
    if Ts[j] == VOID:            # last inside cell is a void: the edge is
        return 0.5*(ys[j] + ys[k])   # at the face, no temperature to interpolate
    dT = Ts[j] - Ts[k]
    if dT <= 0.0:
        return ys[j]
    return ys[j] + (Ts[j] - level)/dT*(ys[k] - ys[j])


def width(ys, Ts, level):
    """Full transverse extent where T >= level, or 0 if nothing is that hot."""
    hot = [j for j, t in enumerate(Ts) if t is not None and t >= level]
    if not hot:
        return 0.0
    jpk = max(hot, key=lambda j: Ts[j])
    return (edge(ys, Ts, jpk, +1, level) - edge(ys, Ts, jpk, -1, level))*1e3


def case_melt_range(case=CASE):
    """Tsolidus/Tliquidus from the metal sub-dictionary of the case's
    constant/transportProperties, or (None, None) if absent."""
    f = case / "constant" / "transportProperties"
    if not f.exists():
        return None, None
    txt = re.sub(r"//[^\n]*", "", f.read_text())
    txt = re.sub(r"/\*.*?\*/", "", txt, flags=re.S)
    m = re.search(r"\bmetal\s*\{", txt)
    if not m:
        return None, None
    depth, i = 1, m.end()
    while depth and i < len(txt):
        depth += {"{": 1, "}": -1}.get(txt[i], 0); i += 1
    block = txt[m.end():i]
    def grab(key):
        k = re.search(r"\b" + key + r"\s+([-+0-9.eE]+)\s*;", block)
        return float(k.group(1)) if k else None
    return grab("Tsolidus"), grab("Tliquidus")


def case_target(case):
    """The case's own validation target for w fuse max, from PROVENANCE.txt.

    Preferred form, one line (the generator writes it for Ou conditions):
        VALIDATION TARGET: w_fuse_max 6.51 mm, range 6.39-6.51 mm (source...)
    Legacy form, accepted because 7b's record predates the reader:
        FIT TARGET for 7b: width at the substrate line, 7.35 mm (reading 1),
         7.34-7.37 (blind), +-0.05 mm. ...
    Returns (w, lo, hi, source) in mm, or None. Never a default: a case with
    no recorded target is compared against nothing."""
    f = case / "PROVENANCE.txt"
    if not f.exists():
        return None
    txt = f.read_text(errors="replace")
    m = re.search(r"^VALIDATION TARGET:\s*w_fuse_max\s+([\d.]+)\s*mm,\s*range\s+"
                  r"([\d.]+)\s*-\s*([\d.]+)\s*mm", txt, re.M)
    if m:
        w, lo, hi = map(float, m.groups())
        return w, lo, hi, "PROVENANCE.txt, VALIDATION TARGET line"
    m = re.search(r"^((?:FIT|PREDICTION) TARGET[^\n:]*):\s*width at the substrate "
                  r"line,\s*([\d.]+)\s*mm(.*?)(?=\n\S|\Z)", txt, re.M | re.S)
    if m:
        w = float(m.group(2))
        u = re.search(r"\+-\s*([\d.]+)\s*mm", m.group(3))
        u = float(u.group(1)) if u else 0.0
        return w, w - u, w + u, f"PROVENANCE.txt, '{m.group(1)}'"
    return None


def case_isotherms(case):
    """(primary, secondary) fusion isotherms from the VALIDATION TARGET line,
    either may be None."""
    f = case / "PROVENANCE.txt"
    if not f.exists():
        return None, None
    m = re.search(r"^VALIDATION TARGET:.*$", f.read_text(errors="replace"), re.M)
    if not m:
        return None, None
    a = re.search(r"isotherm\s+([\d.]+)\s*K", m.group(0))
    b = re.search(r"also\s+([\d.]+)\s*K", m.group(0))
    return (float(a.group(1)) if a else None), (float(b.group(1)) if b else None)


def main():
    global TSOL, TLIQ, TARGET, ISO2
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    flags = dict(a[2:].split("=", 1) for a in sys.argv[1:] if a.startswith("--") and "=" in a)
    want = float(args[0]) if args else None
    cs, cl = case_melt_range()
    TSOL = float(flags["tsol"]) if "tsol" in flags else cs
    TLIQ = float(flags["tliq"]) if "tliq" in flags else cl
    if TSOL is None or TLIQ is None:
        sys.exit("ERROR: no Tsolidus/Tliquidus in constant/transportProperties "
                 "(metal sub-dictionary) and no --tsol=/--tliq= given. Refusing "
                 "to guess: the old default was aluminium's 815/906 K.")
    if not TLIQ > TSOL:
        sys.exit(f"ERROR: liquidus {TLIQ:g} K is not above solidus {TSOL:g} K "
                 "(Ou 2018 Table 1 prints them transposed -- Erratum 1).")
    src = "flags" if ("tsol" in flags or "tliq" in flags) else "constant/transportProperties"
    print(f"  case solidus {TSOL:g} K, liquidus {TLIQ:g} K  (from {src})")
    p_iso, p_iso2 = case_isotherms(CASE)
    if "iso" in flags:
        TSOL, isrc = float(flags["iso"]), "--iso flag"
    elif p_iso is not None and "tsol" not in flags:
        TSOL, isrc = p_iso, "PROVENANCE.txt VALIDATION TARGET line"
    else:
        isrc = "the case solidus (no isotherm recorded)"
    ISO2 = float(flags["iso2"]) if "iso2" in flags else p_iso2
    print(f"  FUSION ISOTHERM for w fuse / w melt: {TSOL:g} K  (from {isrc})"
          + (f";  also reported: w@{ISO2:g} K" if ISO2 else ""))
    tf = flags.get("target")
    if tf == "none":
        TARGET = None
    elif tf:
        v = [float(x) for x in tf.split(",")]
        TARGET = (v[0], v[0], v[0], "--target flag") if len(v) == 1 else (*v[:3], "--target flag")
    else:
        TARGET = case_target(CASE)
    ts = times()
    if not ts:
        sys.exit("ERROR: no time directories here. Run this inside the case.")

    C = None
    for _, d in ts:
        cx, cy, cz = (read_field(d / n) for n in ("Cx", "Cy", "Cz"))
        if cx and cy and cz and len(cx) == len(cz) > 1:
            C, where = list(zip(cx, cy, cz)), d.name
            break
    if C is None:
        sys.exit("ERROR: no cell centres. Run\n"
                 "  postProcess -func writeCellCentres -time 0")
    n = len(C)

    xs, xl = planes(c[0] for c in C)
    ys, yl = planes(c[1] for c in C)

    # The topmost SUBSTRATE layer: the highest cell-centre plane below z = 0.
    # This is the plate surface the bead spreads across. Cells above it are
    # deposit, and their temperature says nothing about how far the arc melted
    # the plate sideways.
    zsub = max(c[2] for c in C if c[2] < 0.0)
    surf = [i for i in range(n) if abs(C[i][2] - zsub) < SNAP_TOL]
    print(f"  mesh: {n:,} cells from {where}/  "
          f"({len(xs)} x-planes, {len(ys)} y-planes)")
    print(f"  substrate surface layer at z = {zsub*1e3:.3f} mm, "
          f"{len(surf):,} cells")
    tgt = TARGET is not None
    print(f"  validation target: w fuse {TARGET[0]:.2f} mm, range {TARGET[1]:.2f}-"
          f"{TARGET[2]:.2f} mm  (from {TARGET[3]})\n" if tgt else
          "  no validation target recorded in PROVENANCE.txt: comparison omitted\n")

    def measure(d):
        T = fit(read_field(d / "T"), n)
        a = fit(read_field(d / "alpha.metal"), n)
        if T is None or a is None:
            return None
        # Substrate surface: T by (x, y), metal only.
        grid = {}
        for i in surf:
            grid[(xl[round(C[i][0], 12)], yl[round(C[i][1], 12)])] = \
                T[i] if a[i] > 0.5 else VOID
        # Any depth, metal only -- the widest molten extent anywhere.
        deep = {}
        for i in range(n):
            if a[i] > 0.5 and C[i][2] < 0.0:
                k = (xl[round(C[i][0], 12)], yl[round(C[i][1], 12)])
                deep[k] = max(deep.get(k, 0.0), T[i])
        out = []
        for ix in range(len(xs)):
            Ts = [grid.get((ix, jy)) for jy in range(len(ys))]
            Td = [deep.get((ix, jy)) for jy in range(len(ys))]
            wf = width(ys, Ts, TSOL)
            wl = width(ys, Ts, TLIQ)
            wm = width(ys, Td, TSOL)
            w2 = width(ys, Ts, ISO2) if ISO2 else 0.0
            if wf > 0 or wm > 0 or w2 > 0:
                out.append((xs[ix]*1e3, wf, wl, wm, w2))
        # trough: widest run of void (displaced plate) cells in the plate layer
        trough = 0.0
        for ix in range(len(xs)):
            v = [jy for jy in range(len(ys)) if grid.get((ix, jy)) == VOID]
            if v:
                trough = max(trough, (ys[max(v)] - ys[min(v)])*1e3 + 0.5*((ys[1]-ys[0])*1e3 if len(ys) > 1 else 0))
        measure.trough = trough
        return out

    if want is not None:
        hit = [(t, d) for t, d in ts if abs(t - want) < 1e-9]
        if not hit:
            sys.exit("ERROR: no time " + str(want) + ". Have: "
                     + ", ".join(d.name for _, d in ts))
        rows = measure(hit[0][1])
        print(f"  --- fusion width along the track at t = {hit[0][1].name} s ---\n")
        print(f"  {'x':>8}  {'w fuse':>8}  {'w liq':>8}  {'w melt':>8}")
        print(f"  {'mm':>8}  {'mm':>8}  {'mm':>8}  {'mm':>8}")
        print("  " + "-"*40)
        for x, wf, wl, wm, _ in rows:
            print(f"  {x:8.2f}  {wf:8.3f}  {wl:8.3f}  {wm:8.3f}")
        footer((hit[0][1].name, max(r[1] for r in rows)) if rows else None)
        return

    # Each max is taken over x-planes INDEPENDENTLY, with its own location.
    # Before 2026-12-06 the 'w liq max' column was the liquid width at the
    # plane where w fuse peaks -- not a maximum at all. That value is kept as
    # 'w liq @fuse' (it is what C1-goldak-depth-c1p6.md quotes as "w liq at
    # the w fuse plane"); results files written before the fix hold it under
    # the old, wrong heading.
    print(f"  {'time':>14}  {'w fuse max':>10}  {'x fuse':>7}  "
          f"{'w liq max':>9}  {'x liq':>7}  {'w liq @fuse':>11}  "
          f"{'w melt max':>10}  {'trough':>6}" + (f"  {'w@'+format(ISO2,'g'):>8}" if ISO2 else "")
          + (f"  {'vs target':>9}  {'':>6}" if tgt else ""))
    print(f"  {'s':>14}  {'mm':>10}  {'mm':>7}  {'mm':>9}  {'mm':>7}  "
          f"{'mm':>11}  {'mm':>10}  {'mm':>6}" + (f"  {'mm':>8}" if ISO2 else "")
          + (f"  {'mm':>9}  {'%':>6}" if tgt else ""))
    print("  " + "-"*(116 if tgt else 98))
    last = None
    for t, d in ts:
        rows = measure(d)
        if not rows:
            continue
        best = max(rows, key=lambda r: r[1])      # plane of widest fusion
        bliq = max(rows, key=lambda r: r[2])      # plane of widest liquid
        if best[1] <= 0 and max(r[3] for r in rows) <= 0:
            print(f"  {d.name:>14}  {'no fusion':>10}")
            continue
        xliq = f"{bliq[0]:7.2f}" if bliq[2] > 0 else f"{'-':>7}"
        print(f"  {d.name:>14}  {best[1]:10.3f}  {best[0]:7.2f}  "
              f"{bliq[2]:9.3f}  {xliq}  {best[2]:11.3f}  "
              f"{max(r[3] for r in rows):10.3f}  {measure.trough:6.2f}"
              + (f"  {max(r[4] for r in rows):8.3f}" if ISO2 else "")
              + (f"  {best[1] - TARGET[0]:+9.3f}  {100*(best[1]/TARGET[0] - 1):+6.1f}"
                 if tgt else ""))
        last = (d.name, best[1])
    footer(last)


def footer(last=None):
    print(f"""
  HOW TO READ THIS

  w fuse   Transverse extent of MELTED SUBSTRATE at the plate surface --
           substrate metal above the {TSOL:g} K FUSION ISOTHERM, in the topmost layer
           below z = 0. This is the puddle the bead can spread across, and it
           is the number compared with the measured width at the substrate
           line (the case's validation target, below).

  w@K      The same width above the SECOND isotherm (--iso2 / 'also <K> K').
           For Ou Fig. 7: 1745 K is the AISI 1040 plate's solidus (the
           macrograph's fusion line, the fit quantity); 1585 K is H13's solidus
           (Ou's computed contour; a HAZ contour in a 1040 plate). The gap is
           the single-material effect, shown, not fitted.

  w liq max    Widest liquid extent at the plate surface over ALL x-planes,
           and its x. w liq @fuse is the liquid width on the plane where w fuse
           peaks (the only value printed before 2026-12-06, mislabelled 'max').

  w liq    Above the liquidus rather than the solidus. The gap between w fuse and w liq
           is the mushy rim. If that rim is a large fraction of w fuse, the
           pool edge is slush rather than liquid, and slush does not flow --
           note that laserbeamFoam also zeroes the Marangoni force below the
           liquidus, so the rim gets no outward drive either.

  trough   Widest run of plate-layer cells that are no longer metal (melted
           and displaced: a pool depressed below z = -0.25 mm). Those cells
           count as fused, with the edge at the cell face. Non-zero trough
           means the surface under the arc has sunk below the measurement
           plane; check the deposit section A(x) (tools/deposit_area.py).

  w melt   Widest molten extent at ANY depth in the substrate. Wider than
           w fuse means the pool is undercut -- broader below the surface than
           at it. That is the shape the Lorentz force is supposed to produce,
           so it is worth having a before-and-after number for it.

  THE READING""")
    if TARGET is None:
        print("""
    No validation target is recorded in this case's PROVENANCE.txt, so there
    is nothing to compare w fuse against. Add a line of the form
      VALIDATION TARGET: w_fuse_max <w> mm, range <lo>-<hi> mm (<source>)
    or pass --target=W[,LO,HI].""")
        return
    w, lo, hi, src = TARGET
    print(f"""
    Target: w fuse {w:.2f} mm, measured range {lo:.2f}-{hi:.2f} mm
            ({src}).""")
    if last:
        print(f"""    At t = {last[0]} s: w fuse {last[1]:.3f} mm, {last[1] - w:+.3f} mm
            ({100*(last[1]/w - 1):+.1f}%) from the target.""")
    print("""
    Compare only a PLATEAUED w fuse. While heat is still diffusing through
    the plate the instantaneous value keeps climbing, and an early reading
    says where r_b is, not what it is. tools/watch_wfuse.sh final gives the
    plateau verdict; the r_b correction rule and acceptance band are
    pre-registered in docs/analysis/ou-fig7-validation-setup.md sec. 7.2.""")


if __name__ == "__main__":
    main()
