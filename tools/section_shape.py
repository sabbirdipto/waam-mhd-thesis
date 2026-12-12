#!/usr/bin/env python3
"""Cross-section shape: crown height, deposit area above the plate, fused area
below the plate, and the two size-independent shape ratios.

    python3 tools/section_shape.py [--levels=1745,1585] [--tmin=T] [--tmax=T] [--table=t] [CASEDIR]
    python3 tools/section_shape.py --protocol[=1585] [--table=t] [CASEDIR]

--protocol (PRE-REGISTERED measurement protocol, setup doc sec. 23.9, user 2026-12-11)
appends, after the usual output, the per-plane ENVELOPE table and the protocol verdict
at the last write processed (or at --table=t). The default output is unchanged.
  envelope   w, d, A fus: from the cell-wise max T over ALL saved writes up to t
             (the same field as the 'env' column; needs --tmin unset, i.e. 0).
             crown, A above: max over writes of the per-plane live value.
  time rule  a plane is FINAL when its depth envelope at the gate isotherm (default
             1585 K) grew < 1 % over the last 0.3 s (vs the latest write <= t - 0.3).
  plane rule candidates: final planes with centre x >= 0 and <= arc - 3 mm. The
             measurement interval is the LONGEST run of mesh-adjacent candidates,
             outermost centres >= 3 mm apart, over which the A fus envelope at the gate
             isotherm varies by <= 2 % ((max - min) / mean). Ties: smaller variation,
             then farther from the arc. Measurement plane = its centre plane (even
             count: the central plane farther from the arc). Every metric is read there;
             its min-max over the interval is its uncertainty.
  null       no interval -> say so and print the envelope-vs-x curve; choose no plane.

--midpoint[=X] (REPLACEMENT plane rule, setup doc sec. 23.16, user 2026-12-12; implies --protocol,
whose envelope-vs-x table it prints first, unchanged). Default X = +10 mm, the midpoint of the
30 mm bead (arc x0 -5 mm -> +25 mm in all three Fig. 7 conditions), fixed by geometry before
any result. Every metric is the envelope averaged over the four planes within 1 mm of X
(9.25, 9.75, 10.25, 10.75 for X = 10), with its within-window min-max.
  time rule  kept, as a null condition: every window plane must be FINAL (depth envelope
             growth < 1 % over the last 0.3 s). If one is not, the measurement is INVALID:
             no value is reported and no other plane is substituted.
  disclosure the along-bead range of every metric over all final planes x >= 0 (the
             measurement uncertainty), and crown vs crownE in the window (they differ ->
             the bead has not stabilised there and the deposit comparison is provisional).

WHY (user, 2026-12-10). Width and penetration are single extreme points, and
both grow while the pool is still heating. The shape ratios depth/width and
dilution are independent of overall pool size, so they separate "the run is
still early" from "the geometry is wrong".

Per x-plane (cell-centre plane of the mesh):

  crown h     height of metal above the original plate surface z = 0. In each
              (x, y) column, the equivalent thickness sum(alpha dz) of the
              cells above z = 0, walking up and stopping after the first cell
              with alpha < 0.5 (the interface cell). Exact for a sharp
              interface. Metal above a gas gap (droplets in flight, spatter
              frozen at the ceiling) is not counted. Crown = max over y.
              (Interpolating alpha = 0.5 between centres from z = 0 gave every
              bare-plate column 0.125 mm: rejected 2026-12-10.)
  A above     integral of h dy over the plane: area under the bead profile,
              mm2. (deposit_area.py's sum(alpha V)/dx also counts airborne
              metal; it is printed alongside as 'A alpha'.)
  A fus@K     fused area BELOW z = 0 at isotherm K: per column, the depth where
              T falls through K walking down from the top plate cell
              (penetration.py's interpolation), integrated over y, mm2. A
              column counts only if its top plate cell is metal (alpha > 0.5)
              at or above K -- the same cell the width uses.
  w@K, d@K    width at the top plate layer (pool_width.py's interpolated edges)
              and max column depth, in that plane.
  d/w         d@1745 / w@1745 in ONE plane (macrograph 2.80/7.10 = 0.394).
  dilution    A fus / (A above + A fus) in ONE plane (macrograph
              10.08/(13.43 + 10.08) = 42.9 %).

Each observable's headline value is its MAXIMUM over x-planes, with its x --
the fused-width convention. The shape ratios are taken in a single plane,
never by mixing maxima from different planes: --table prints every plane
behind the arc so the plane can be chosen in view of all of them.

INSTANTANEOUS T. The macrograph's fusion line is where T EVER exceeded the
level. The solver writes no peak-temperature field, so 'A fus' and 'd' here
are the CURRENT isotherm, like w fuse and penetration.py. 'env' columns give
the envelope max over the saved writes (a lower bound on the peak at 0.1 s
write spacing). Read-only.
"""
import re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
_argv = sys.argv[1:]; sys.argv = sys.argv[:1]
import pool_width as pw

flags = dict(a[2:].split("=", 1) for a in _argv if a.startswith("--") and "=" in a)
args = [a for a in _argv if not a.startswith("--")]
case = Path(args[0]).resolve() if args else Path.cwd()
tmin = float(flags.get("tmin", "0"))
tmax = float(flags.get("tmax", "inf"))   # last write read (inclusive); compare runs at a common time
if "levels" in flags:
    LV = [float(v) for v in flags["levels"].split(",")]
else:
    i1, i2 = pw.case_isotherms(case)
    LV = [i1 or 1745.0] + ([i2] if i2 else [1585.0])
L1 = LV[0]
MIDPT = any(a == "--midpoint" or a.startswith("--midpoint=") for a in _argv)
PROTO = MIDPT or any(a == "--protocol" or a.startswith("--protocol=") for a in _argv)
MID_X = float(flags.get("midpoint", "10"))
GATE = float(flags.get("protocol", "1585"))
if PROTO:
    if GATE not in LV:
        sys.exit(f"--protocol gate isotherm {GATE:g} K is not among the levels {LV}")
    if tmin > 0:
        sys.exit("--protocol needs every write from t = 0 for the envelope: drop --tmin")
TGT = dict(crown=(2.76, 0.05), above=(13.43, None), below=(10.08, 0.35),
           width=(7.10, 0.12), depth=(2.80, 0.20))
TGT["dw"] = TGT["depth"][0] / TGT["width"][0]
TGT["dil"] = TGT["below"][0] / (TGT["above"][0] + TGT["below"][0])


def cp_value(key):
    f = case / "constant" / "caseParameters"
    m = re.search(r"^\s*" + key + r"\s+([-+0-9.eE]+)\s*;", f.read_text(), re.M) if f.exists() else None
    return float(m.group(1)) if m else None


x0, us = cp_value("arc_x0_m"), cp_value("travel_speed_m_s")
cx, cy, cz, V = (pw.read_field(case / "0" / n) for n in ("Cx", "Cy", "Cz", "V"))
if not (cx and V):
    sys.exit("need 0/Cx,Cy,Cz (writeCellCentres) and 0/V (writeCellVolumes)")
n = len(cx)


def spacing(vals):
    """sorted unique plane coordinates (um keys) and each plane's width (m)."""
    ks = sorted(set(vals)); w = {}
    for j, k in enumerate(ks):
        lo = ks[j - 1] if j else k - (ks[1] - ks[0])
        hi = ks[j + 1] if j + 1 < len(ks) else k + (ks[-1] - ks[-2])
        w[k] = (hi - lo) / 2 * 1e-6
    return ks, w


xk = [round(v * 1e6) for v in cx]; yk = [round(v * 1e6) for v in cy]
xs, dx = spacing(xk); ys, dy = spacing(yk)
up, down = {}, {}                       # (x, y) -> cell ids, ascending / descending z
for i in range(n):
    (up if cz[i] > 0 else down).setdefault((xk[i], yk[i]), []).append(i)
for c in up.values(): c.sort(key=lambda i: cz[i])
for c in down.values(): c.sort(key=lambda i: -cz[i])


def crown(col, A):
    """equivalent metal thickness (m) of the plate-connected column above z = 0:
    sum(alpha dz) up to and including the first cell with alpha < 0.5 (the
    interface cell). Exact for a sharp interface; metal above a gas gap
    (droplets in flight, ceiling spatter) is not counted."""
    h = 0.0
    for j, i in enumerate(col):
        lo = 0.0 if j == 0 else (cz[col[j - 1]] + cz[i]) / 2
        hi = 2 * cz[i] - lo
        h += A[i] * (hi - lo)
        if A[i] < 0.5:
            break
    return h


def depth(col, T, A, lev):
    """depth (m, positive) where metal T falls through lev, 0 if the top plate cell is not fused."""
    if A[col[0]] <= 0.5 or T[col[0]] < lev:
        return 0.0
    for a, b in zip(col, col[1:]):
        if T[b] < lev or A[b] <= 0.5:
            if A[b] <= 0.5:
                return -(cz[a] + cz[b]) / 2
            f = (T[a] - lev) / (T[a] - T[b])
            return -(cz[a] + f * (cz[b] - cz[a]))
    return -cz[col[-1]]


def plane_rows(T, A):
    rows = {}
    for x in xs:
        h = [crown(up.get((x, y), []), A) for y in ys]
        aal = sum(A[i] * V[i] for y in ys for i in up.get((x, y), [])) / dx[x]
        r = dict(x=x * 1e-3, crown=max(h) * 1e3, above=sum(hj * dy[y] for hj, y in zip(h, ys)) * 1e6,
                 aalpha=aal * 1e6)
        top = [T[down[(x, y)][0]] if A[down[(x, y)][0]] > 0.5 else pw.VOID for y in ys]
        for lev in LV:
            dd = [depth(down[(x, y)], T, A, lev) for y in ys]
            r[f"A{lev:g}"] = sum(d * dy[y] for d, y in zip(dd, ys)) * 1e6
            r[f"d{lev:g}"] = max(dd) * 1e3
            r[f"w{lev:g}"] = pw.width([y * 1e-6 for y in ys], top, lev)
        rows[x] = r
    return rows


times = sorted((float(d.name), d) for d in case.iterdir()
               if d.is_dir() and re.fullmatch(r"\d+(\.\d+)?", d.name)
               and tmin < float(d.name) <= tmax + 1e-9 and ((d / "T").exists() or (d / "T.gz").exists()))
want = flags.get("table")
print(f"  case {case.name}; isotherms {', '.join(f'{l:g}' for l in LV)} K; "
      f"arc x0 {x0*1e3:g} mm, U_S {us*1e3:g} mm/s")
print(f"  macrograph targets (setup doc sec. 17): crown {TGT['crown'][0]} +- {TGT['crown'][1]} mm, "
      f"A above {TGT['above'][0]} mm2, A fus {TGT['below'][0]} +- {TGT['below'][1]} mm2, "
      f"d/w {TGT['dw']:.3f}, dilution {100*TGT['dil']:.1f} %")
hdr = (f"  {'t':>5}  {'crown':>6} {'x':>6}  {'A above':>7} {'x':>6}  "
       + "  ".join(f"{'A fus@'+format(l,'g'):>11} {'x':>6} {'env':>6}" for l in LV)
       + "  " + "  ".join(f"{'w@'+format(l,'g'):>7} {'d':>6} {'d/w':>6} {'x':>6} {'d/w med':>7}" for l in LV))
print("\n" + hdr + "\n  " + "-" * (len(hdr) - 2))
Tenv = None
last = None
hist = []
for t, d in times:
    T = pw.read_field(d / "T"); A = pw.read_field(d / "alpha.metal")
    if len(A) == 1: A = A * n
    Tm = [T[i] if A[i] > 0.5 else 0.0 for i in range(n)]
    Tenv = Tm if Tenv is None else [max(a, b) for a, b in zip(Tenv, Tm)]
    rows = plane_rows(T, A)
    env = plane_rows(Tenv, [1.0 if Tenv[i] > 0 else 0.0 for i in range(n)])
    pick = lambda key: max(rows.values(), key=lambda r: r[key])
    rc, ra = pick("crown"), pick("above")
    line = f"  {t:5.2f}  {rc['crown']:6.3f} {rc['x']:6.2f}  {ra['above']:7.2f} {ra['x']:6.2f}"
    for l in LV:
        rb = pick(f"A{l:g}"); eb = max(env.values(), key=lambda r: r[f"A{l:g}"])
        xs_ = f"{rb['x']:6.2f}" if rb[f'A{l:g}'] > 0 else f"{'-':>6}"
        line += f"  {rb[f'A{l:g}']:11.2f} {xs_} {eb[f'A{l:g}']:6.2f}"
    # d/w (user, 2026-12-10: THE primary diagnostic). In the plane of the
    # widest fusion at that isotherm, and the median over every plane at least
    # 80 % as wide (robust to which plane happens to be widest).
    for l in LV:
        rw = pick(f"w{l:g}"); wm = rw[f"w{l:g}"]
        if wm <= 0:
            line += f"  {0:7.3f} {'-':>6} {'-':>6} {'-':>6} {'-':>7}"; continue
        dev = sorted(r[f"d{l:g}"] / r[f"w{l:g}"] for r in rows.values() if r[f"w{l:g}"] >= 0.8 * wm)
        med = dev[len(dev) // 2] if len(dev) % 2 else 0.5 * (dev[len(dev) // 2 - 1] + dev[len(dev) // 2])
        line += f"  {wm:7.3f} {rw[f'd{l:g}']:6.3f} {rw[f'd{l:g}'] / wm:6.3f} {rw['x']:6.2f} {med:7.3f}"
    print(line)
    last = (t, d, rows, env)
    if PROTO:
        hist.append((t, rows, env))
    if want and abs(float(want) - t) < 1e-9:
        break

if last is None:
    sys.exit(0)                         # header only (no write yet, or --table before the first)
t, d, rows, env = last
ax = (x0 + us * t) * 1e3
print(f"\n  PER PLANE at t = {d.name} s (arc at x = {ax:.2f} mm; planes from the arc start"
      f" {x0*1e3:g} mm to 1 mm ahead of the arc). One plane per row: the ratios are"
      f" never mixed across planes.")
h = (f"  {'x':>6} {'crown':>6} {'A above':>7} {'A alpha':>7} "
     + " ".join(f"{'w@'+format(l,'g'):>7} {'d@'+format(l,'g'):>7} {'Afus@'+format(l,'g'):>9}" for l in LV)
     + f" {'d/w':>6} " + " ".join(f"{'dil@'+format(l,'g'):>8}" for l in LV) + f" {'Afus env':>8}")
print(h + "\n  " + "-" * (len(h) - 2))
for x in xs:
    r = rows[x]
    if not (x0 * 1e3 - 0.5 <= r["x"] <= ax + 1.0):
        continue
    w, dd = r[f"w{L1:g}"], r[f"d{L1:g}"]
    s = f"  {r['x']:6.2f} {r['crown']:6.3f} {r['above']:7.2f} {r['aalpha']:7.2f} "
    s += " ".join(f"{r[f'w{l:g}']:7.3f} {r[f'd{l:g}']:7.3f} {r[f'A{l:g}']:9.2f}" for l in LV)
    s += f" {dd / w if w > 0 else float('nan'):6.3f} "
    s += " ".join(f"{100*r[f'A{l:g}']/(r['above']+r[f'A{l:g}']) if r['above']+r[f'A{l:g}'] > 0 else float('nan'):7.1f}%"
                  for l in LV)
    s += f" {env[x][f'A{L1:g}']:8.2f}"
    print(s)
print(f"""
  crown    max over y of the plate-connected equivalent metal thickness above z = 0 (mm)
  A above  area under that profile (mm2); A alpha = sum(alpha V)/dx above z = 0,
           which also counts airborne droplets (deposit_area.py's A)
  w, d     width at the top plate layer and max depth at the isotherm, this plane
  Afus     fused metal area below z = 0 at the isotherm, CURRENT T (mm2)
  d/w      d@{L1:g} / w@{L1:g}, this plane; macrograph {TGT['dw']:.3f}
  dil      Afus / (A above + Afus), this plane; macrograph {100*TGT['dil']:.1f} %
  env      Afus from the max T over all saved writes up to t (lower bound on the
           peak: the solver writes no peak-temperature field)
  headline w@K d d/w x: width, depth and d/w in the plane of the widest fusion at K;
           d/w med: median d/w over every plane >= 80 % of that width""")


# ------------------------------------------------------------------ --protocol
def protocol():
    t, rows, env = hist[-1]; tname = last[1].name
    ax = (x0 + us * t) * 1e3
    G = GATE
    others = [l for l in LV if l != G]
    xsel = [x for x in xs]
    # deposit envelopes: max over writes of the live per-plane value
    cenv = {x: max(h[1][x]["crown"] for h in hist) for x in xs}
    aenv = {x: max(h[1][x]["above"] for h in hist) for x in xs}
    # time rule: compare with the latest write <= t - 0.3
    prev = [h for h in hist if h[0] <= t - 0.3 + 1e-9]
    p_env = prev[-1][2] if prev else None
    tp = prev[-1][0] if prev else None
    grow, final = {}, {}
    for x in xs:
        dn = env[x][f"d{G:g}"]
        if p_env is None or dn <= 0:
            grow[x], final[x] = None, False
            continue
        g = (dn - p_env[x][f"d{G:g}"]) / dn
        grow[x], final[x] = g, g < 0.01

    print(f"\n  ===== MEASUREMENT PROTOCOL (setup doc sec. 23.9) at t = {tname} s, arc x = {ax:.2f} mm; "
          f"gate isotherm {G:g} K =====")
    print(f"  time rule: depth envelope growth since t = {tp if tp is not None else '-'} s (< 1 % -> FINAL)")
    h = (f"  {'x':>6} {'behind':>6}  "
         + "  ".join(f"{'wE@'+format(l,'g'):>7} {'dE@'+format(l,'g'):>7} {'AE@'+format(l,'g'):>7} {'d/w':>6}" for l in [G] + others)
         + f"  {'crown':>6} {'crownE':>6} {'Aab':>6} {'AabE':>6} {'dilE':>6} {'dE grow':>8} {'final':>5}")
    print(h + "\n  " + "-" * (len(h) - 2))
    for x in xs:
        r, e = rows[x], env[x]
        if not (x0 * 1e3 - 0.5 <= r["x"] <= ax + 1.0):
            continue
        s = f"  {r['x']:6.2f} {ax - r['x']:6.2f}  "
        for l in [G] + others:
            w, dd, a = e[f"w{l:g}"], e[f"d{l:g}"], e[f"A{l:g}"]
            s += f"{w:7.3f} {dd:7.3f} {a:7.2f} {dd / w if w > 0 else float('nan'):6.3f}  "
        dil = e[f"A{G:g}"] / (aenv[x] + e[f"A{G:g}"]) if aenv[x] + e[f"A{G:g}"] > 0 else float("nan")
        gs = f"{100*grow[x]:7.2f}%" if grow[x] is not None else f"{'-':>8}"
        s += (f"{r['crown']:6.3f} {cenv[x]:6.3f} {r['above']:6.2f} {aenv[x]:6.2f} {100*dil:5.1f}% {gs} "
              f"{'yes' if final[x] else 'no':>5}")
        print(s)

    # peak passage (live contour): write at which each plane's live w and d at G peaked
    print(f"\n  PEAK PASSAGE at {G:g} K (live contour; resolution one write = {us*0.1*1e3:.2f} mm of travel):"
          f" distance behind the arc when the plane's live width / depth was largest; 'rising' = largest at t")
    print(f"  {'x':>6}  {'w peak t':>8} {'behind':>6}  {'d peak t':>8} {'behind':>6}")
    for x in xs:
        if not (0.0 <= rows[x]["x"] <= ax):
            continue
        tw, rw = max(((hh[0], hh[1][x][f"w{G:g}"]) for hh in hist), key=lambda q: q[1])
        td, rd = max(((hh[0], hh[1][x][f"d{G:g}"]) for hh in hist), key=lambda q: q[1])
        if rw <= 0:
            continue
        fw = "rising" if abs(tw - t) < 1e-9 else f"{(x0 + us*tw)*1e3 - rows[x]['x']:6.2f}"
        fd = "rising" if abs(td - t) < 1e-9 else f"{(x0 + us*td)*1e3 - rows[x]['x']:6.2f}"
        print(f"  {rows[x]['x']:6.2f}  {tw:8.5g} {fw:>6}  {td:8.5g} {fd:>6}")

    # deposit: bead length and volume at t
    vol_pc = sum(rows[x]["above"] * dx[x] * 1e3 for x in xs)
    vol_al = sum(rows[x]["aalpha"] * dx[x] * 1e3 for x in xs)
    print(f"\n  DEPOSIT at t = {tname} s: volume above z = 0 {vol_al:.2f} mm3 (sum alpha V), "
          f"{vol_pc:.2f} mm3 plate-connected")
    for thr in (0.1, 0.2, 0.5):
        on = [rows[x]["x"] for x in xs if rows[x]["crown"] > thr]
        if on:
            print(f"    bead at crown h > {thr} mm: x {min(on):.2f} .. {max(on):.2f} (plane centres), "
                  f"length {max(on) - min(on) + 0.5:.2f} mm cell-inclusive; mean section over it "
                  f"{vol_pc / (max(on) - min(on) + 0.5):.2f} mm2")

    # crown / A above fix (sec. 23.9): the headline max is pinned to the drainage pile at
    # x = -1.25; report the deposit at a STATED distance behind the arc instead.
    for D in (10.0,):
        xp = min(xs, key=lambda x: abs((ax - D) - rows[x]["x"]))
        print(f"    crown / A above at {D:g} mm behind the arc (plane x = {rows[xp]['x']:.2f}, "
              f"{ax - rows[xp]['x']:.2f} mm behind): crown {rows[xp]['crown']:.3f} mm, "
              f"A above {rows[xp]['above']:.2f} mm2 (headline max over x, pile-pinned: "
              f"{max(r['crown'] for r in rows.values()):.3f} / {max(r['above'] for r in rows.values()):.2f})")

    # plane rule
    cand = [x for x in xs if final[x] and rows[x]["x"] >= 0.0 and rows[x]["x"] <= ax - 3.0]
    idx = {x: j for j, x in enumerate(xs)}
    runs, cur = [], []
    for x in cand:
        if cur and idx[x] != idx[cur[-1]] + 1:
            runs.append(cur); cur = []
        cur.append(x)
    if cur:
        runs.append(cur)
    best = None
    for run in runs:
        for i in range(len(run)):
            for j in range(i + 1, len(run) + 1):
                seg = run[i:j]
                span = rows[seg[-1]]["x"] - rows[seg[0]]["x"]
                if span < 3.0 - 1e-9:
                    continue
                v = [env[x][f"A{G:g}"] for x in seg]
                var = (max(v) - min(v)) / (sum(v) / len(v))
                if var > 0.02:
                    continue
                # ties: smaller variation, then farther from the arc (smaller x)
                key = (len(seg), -var, -sum(rows[x]["x"] for x in seg) / len(seg))
                if best is None or key > best[0]:
                    best = (key, seg, var)
    print(f"\n  PLANE RULE: candidates (final, x >= 0, x <= arc - 3 = {ax - 3:.2f}): "
          + (", ".join(f"{rows[x]['x']:.2f}" for x in cand) if cand else "NONE"))
    if best is None:
        print("  NO INTERVAL satisfies the plane rule (>= 3 mm of final planes with A fus envelope within 2 %).")
        print("  NULL RESULT (sec. 23.9): choose no plane; the envelope-vs-x curve above is the result.")
        return
    _, seg, var = best
    c = seg[(len(seg) - 1) // 2]          # odd: centre; even: the central plane farther from the arc
    print(f"  INTERVAL x {rows[seg[0]]['x']:.2f} .. {rows[seg[-1]]['x']:.2f} ({len(seg)} planes), "
          f"A fus envelope variation {100*var:.2f} %; MEASUREMENT PLANE x = {rows[c]['x']:.2f} mm "
          f"({ax - rows[c]['x']:.2f} mm behind the arc)")
    tg = dict(w=TGT["width"][0], d=TGT["depth"][0], A=TGT["below"][0], crown=TGT["crown"][0],
              above=TGT["above"][0], dw=TGT["dw"], dil=TGT["dil"])

    def metrics(x, l):
        e = env[x]
        w, dd, a = e[f"w{l:g}"], e[f"d{l:g}"], e[f"A{l:g}"]
        return dict(w=w, d=dd, A=a, crown=cenv[x], above=aenv[x], dw=dd / w if w > 0 else float("nan"),
                    dil=a / (aenv[x] + a) if aenv[x] + a > 0 else float("nan"))
    for l in [G] + others:
        m = metrics(c, l)
        ms = [metrics(x, l) for x in seg]
        print(f"  at {l:g} K{' (GATE isotherm)' if l == G else ' (alongside)'}{' = FIT ISOTHERM (sec. 23.1)' if l == 1585 else ', never fitted'}:")
        for k, lab in (("w", "width mm"), ("d", "penetration mm"), ("A", "fused area mm2"),
                       ("crown", "crown mm"), ("above", "deposit area mm2"), ("dw", "d/w"), ("dil", "dilution")):
            lo, hi = min(q[k] for q in ms), max(q[k] for q in ms)
            print(f"    {lab:17s} {m[k]:8.3f}   interval {lo:.3f} .. {hi:.3f}   macrograph {tg[k]:.3f}"
                  f"   error {100*(m[k]/tg[k]-1):+6.1f} %")


# ------------------------------------------------------------------ --midpoint
# Ou's own computed-section errors (setup doc sec. 23.6): the acceptance bars, in %.
BARS = dict(w=4.2, d=20.4, crown=25.7, above=14.7, A=25.0, dw=15.5)


def midpoint():
    t, rows, env = hist[-1]; tname = last[1].name
    ax = (x0 + us * t) * 1e3
    G = GATE
    others = [l for l in LV if l != G]
    cenv = {x: max(h[1][x]["crown"] for h in hist) for x in xs}
    aenv = {x: max(h[1][x]["above"] for h in hist) for x in xs}
    prev = [h for h in hist if h[0] <= t - 0.3 + 1e-9]
    p_env = prev[-1][2] if prev else None
    final = {}
    for x in xs:
        dn = env[x][f"d{G:g}"]
        final[x] = bool(p_env is not None and dn > 0 and (dn - p_env[x][f"d{G:g}"]) / dn < 0.01)
    win = [x for x in xs if abs(rows[x]["x"] - MID_X) < 1.0 - 1e-6]
    print(f"\n  ===== MIDPOINT RULE (setup doc sec. 23.16) at t = {tname} s, arc x = {ax:.2f} mm: "
          f"x = {MID_X:g} mm, {ax - MID_X:.2f} mm behind the arc =====")
    print("  window planes: " + ", ".join(f"{rows[x]['x']:.2f}" for x in win)
          + f"  (mean centre {sum(rows[x]['x'] for x in win)/max(len(win), 1):.3f})")
    if len(win) != 4:
        print(f"  WINDOW ERROR: {len(win)} planes within 1 mm of x = {MID_X:g} (expected 4); no value reported.")
        return
    bad = [rows[x]["x"] for x in win if not final[x]]
    if bad:
        print("  MEASUREMENT INVALID (time rule): plane(s) " + ", ".join(f"{b:.2f}" for b in bad)
              + " not final. No value is reported and no other plane is substituted.")
        return
    print("  time rule: all four window planes FINAL")

    def m(x, l):
        e = env[x]
        w, dd, a = e[f"w{l:g}"], e[f"d{l:g}"], e[f"A{l:g}"]
        return dict(w=w, d=dd, A=a, crown=cenv[x], above=aenv[x], crownL=rows[x]["crown"],
                    aboveL=rows[x]["above"], dw=dd / w if w > 0 else float("nan"),
                    dil=a / (aenv[x] + a) if aenv[x] + a > 0 else float("nan"))
    tg = dict(w=TGT["width"][0], d=TGT["depth"][0], A=TGT["below"][0], crown=TGT["crown"][0],
              above=TGT["above"][0], dw=TGT["dw"], dil=TGT["dil"])
    fin = [x for x in xs if final[x] and rows[x]["x"] >= 0.0]
    for l in [G] + others:
        ms = [m(x, l) for x in win]
        mf = [(rows[x]["x"], m(x, l)) for x in fin]
        print(f"  at {l:g} K{' (GATE = FIT ISOTHERM, sec. 23.1)' if l == G else ' (alongside, never fitted)'}:"
              f"  window mean, within-window range; along-bead range over the {len(fin)} final planes "
              f"x >= 0 ({fin and rows[fin[0]]['x']:.2f} .. {fin and rows[fin[-1]]['x']:.2f})")
        for k, lab in (("w", "width mm"), ("d", "penetration mm"), ("A", "fused area mm2"),
                       ("crown", "crown mm (E)"), ("above", "deposit area mm2 (E)"), ("dw", "d/w"),
                       ("dil", "dilution")):
            v = [q[k] for q in ms]; mean = sum(v) / 4
            lo = min(mf, key=lambda p: p[1][k]); hi = max(mf, key=lambda p: p[1][k])
            err = 100 * (mean / tg[k] - 1)
            bar = BARS.get(k)
            verdict = (f"  bar {bar:4.1f} % {'PASS' if abs(err) < bar else 'FAIL'}" if bar is not None and l == G else "")
            print(f"    {lab:21s} {mean:8.3f}  [{min(v):.3f} .. {max(v):.3f}, {100*(max(v)-min(v))/mean:4.1f} %]"
                  f"  along bead {lo[1][k]:.3f} (x {lo[0]:.2f}) .. {hi[1][k]:.3f} (x {hi[0]:.2f})"
                  f"   macrograph {tg[k]:.3f}  error {err:+6.1f} %{verdict}")
    ms = [m(x, G) for x in win]
    cL, cE = sum(q["crownL"] for q in ms) / 4, sum(q["crown"] for q in ms) / 4
    aL, aE = sum(q["aboveL"] for q in ms) / 4, sum(q["above"] for q in ms) / 4
    print(f"  crown vs crownE in the window: live {cL:.3f} vs envelope {cE:.3f} mm ({100*(cE/cL-1):+.2f} %); "
          f"per plane " + ", ".join(f"{q['crownL']:.3f}/{q['crown']:.3f}" for q in ms))
    print(f"  A above vs AabE in the window: live {aL:.2f} vs envelope {aE:.2f} mm2 ({100*(aE/aL-1):+.2f} %)")
    print("  (bars: Ou's own computed-section errors, sec. 23.6; PASS = |error| < bar. Dilution has no bar.)")


if PROTO and hist:
    protocol()
if MIDPT and hist:
    midpoint()
