#!/usr/bin/env python3
"""Ou 2018 Figs. 7-8: the COMPUTED half against the EXPERIMENTAL half, measured separately.

Each panel of Figs. 7 and 8 is a computed transverse section (left, on mm axes)
butted against a macrograph of the right half of the bead (right, with its own
"3mm" scale bar). The plot axes are ANISOTROPIC (Width ~55-60 px/mm, Depth
~63-66 px/mm) and the photos sit at ~64-69 px/mm, so the figure cannot show
whether the halves agree. This script measures the two halves independently:

  computed half  - calibrated from the plot's OWN tick marks, per panel: the
                   frame is found, every major and minor tick on the Width and
                   Depth axes is detected, and pixel = a + b*value is fitted
                   by least squares (residuals printed). The original substrate
                   surface is Depth = 17 mm (checked against the shelf where
                   the green 1300-1585 K band starts). Red = T > 1585 K
                   (solidus); green = 1300-1585 K. Only the red region
                   CONNECTED to the centreline is traced (the legend swatch is
                   excluded).
  photo half     - calibrated from the photo's scale bar. Outline tracing reuses
                   tools/macrograph_area.py (first run of 3 non-background px
                   from the right, +-3 row median). The fusion line at the
                   centreline is the half-level crossing of the steepest
                   light->dark drop in a column-averaged intensity profile
                   (columns xc+4..xc+15) below the substrate line, inside a
                   hand-set window; confidence is hand-assigned from overlays.

Extract at native resolution first (same names as macrograph_area.py):

    pdfimages -f 6 -l 6 docs/references/papers/2018IJHMT_Ou.pdf OUT/fig7   # OUT/fig7-001.ppm
    pdfimages -f 7 -l 7 docs/references/papers/2018IJHMT_Ou.pdf OUT/fig8   # OUT/fig8-000.ppm
    python3 tools/ou_plot_vs_photo.py OUT [--overlay]

--overlay writes, per panel, OUT/ovl_<panel>.png (both traces on the figure)
and OUT/true_<panel>.png (the computed contour redrawn at the PHOTO's scale,
anchored at the centreline and substrate line, over the photo).

Results and discussion: docs/analysis/ou-erratum7-computed-vs-experimental.md
"""
import math, statistics, struct, sys, zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from macrograph_area import (load_ppm, px, trace, circle_cap, PANELS as MA,
                             bg_white_blue, bg_white_blue_dark, bg_black)


def bg_7b(c):   # Fig 7b: blurred dark ruler / backing (mean <= ~75); bead ~100-150
    return sum(c) / 3 < 88
def bg_7c(c):   # Fig 7c: black backing below the ruler
    return max(c) < 85


# Plot panels: image and the y-range of the panel within it.
# Photo parameters (see macrograph_area.py): xc first photo column (= centreline),
# ys substrate-line row (first plate row beside the toe), ytop first row scanned,
# xr right scan limit, bar scale-bar length in px for 3 mm (half-max ends),
# fw fusion-line search window (rows), fconf confidence of that reading.
P = {
 "7a": dict(fig="fig7-001.ppm", y0=0,    y1=690,  cond="200 A, 22 V, 5 mm/s",
            photo=dict(MA["7a (= 8c photo)"]), fw=(300, 520),   fconf="high (clear)"),
 "7b": dict(fig="fig7-001.ppm", y0=690,  y1=1380, cond="200 A, 22 V, 8.3 mm/s",
            photo=dict(img="fig7-001.ppm", xc=492, ys=971, ytop=760, xr=815, bar=207,
                       f=bg_7b, ys_unc=3), fw=(1000, 1205), fconf="medium (finger; dark band below may be mount)"),
 "7c": dict(fig="fig7-001.ppm", y0=1380, y1=2058, cond="200 A, 22 V, 11.7 mm/s",
            photo=dict(img="fig7-001.ppm", xc=503, ys=1678, ytop=1458, xr=820, bar=205,
                       f=bg_7c, ys_unc=2), fw=(1700, 1900), fconf="low (faint; still sloping at edge)"),
 "8a": dict(fig="fig8-000.ppm", y0=0,    y1=660,  cond="100 A, 18 V, 5 mm/s (1800 W)",
            photo=dict(MA["8a 1800 W"]), fw=(310, 505),       fconf="low (faint; still sloping at edge)"),
 "8b": dict(fig="fig8-000.ppm", y0=660,  y1=1320, cond="150 A, 20 V, 5 mm/s (3000 W)",
            photo=dict(MA["8b 3000 W"]), fw=(970, 1170),      fconf="medium"),
 "8c": dict(fig="fig8-000.ppm", y0=1320, y1=1979, cond="200 A, 22 V, 5 mm/s (4400 W)",
            photo=dict(MA["8c 4400 W"]), fw=(1640, 1845),     fconf="high (clear)"),
}


# ---------------------------------------------------------------- plot axes
def runs(v):
    out, s = [], None
    for i, t in enumerate(v):
        if t and s is None: s = i
        if not t and s is not None: out.append((s, i - 1)); s = None
    if s is not None: out.append((s, len(v) - 1))
    return out


def lsq(pos, val):
    n = len(pos); mv = sum(val) / n; mp = sum(pos) / n
    b = sum((v - mv) * (p - mp) for p, v in zip(pos, val)) / sum((v - mv) ** 2 for v in val)
    a = mp - b * mv
    return a, b, max(abs(p - a - b * v) for p, v in zip(pos, val))


def axes(img, y0, y1):
    """Frame + tick detection; returns pixel = a + b*mm for both axes."""
    dark = lambda c: max(c) < 110
    cols = {x: sum(dark(px(img, x, y)) for y in range(y0, y1)) for x in range(60, 300)}
    m = max(cols.values()); xl = max(x for x in cols if cols[x] > 0.9 * m)
    rows = {y: sum(dark(px(img, x, y)) for x in range(xl + 1, xl + 300)) for y in range(y0, y1)}
    mr = max(rows.values()); fr = [y for y in rows if rows[y] > 0.9 * mr]
    top = [y for y in fr if y < y0 + 100]; yb = min(y for y in fr if y > y0 + 300)
    ytop = max(top) + 1 if top else y0
    xr = xl + 370
    ink = lambda c: max(c) < 200           # minor ticks are grey, majors black
    blk = lambda c: max(c) < 120
    col = [sum(ink(px(img, x, y)) for y in range(yb - 10, yb - 4)) for x in range(xl + 4, xr)]
    bt = [xl + 4 + (s + e) / 2 for s, e in runs([c >= 5 for c in col])]
    row = [sum(ink(px(img, x, y)) for x in range(xl + 4, xl + 10)) for y in range(ytop, yb - 4)]
    lt = [ytop + (s + e) / 2 for s, e in runs([r >= 5 for r in row])]
    colM = [sum(blk(px(img, x, y)) for y in range(yb - 12, yb - 3)) for x in range(xl + 4, xr)]
    bM = [xl + 4 + (s + e) / 2 for s, e in runs([c >= 6 for c in colM])]
    rowM = [sum(blk(px(img, x, y)) for x in range(xl + 3, xl + 12)) for y in range(ytop, yb - 4)]
    lM = [ytop + (s + e) / 2 for s, e in runs([r >= 6 for r in rowM])]
    bM = [b for b in bM if b > xl + 20][:2]          # majors -4, -2 mm
    lM = [l for l in lM if l > ytop + 5][:4]         # majors 20, 18, 16, 14 mm
    s0 = (bM[1] - bM[0]) / 2
    nsx = round(2 * s0 / statistics.median([b - a for a, b in zip(bt, bt[1:])]))
    X, V = [], []
    for p in bt:
        v = round(nsx / 2 * (p - bM[0]) / s0) * 2 / nsx - 4
        if v < 0 and abs(p - (bM[0] + (v + 4) * s0)) < 0.3 * s0 / nsx:
            X.append(p); V.append(v)
    t0 = (lM[-1] - lM[0]) / 6
    nsz = round(2 * t0 / statistics.median([b - a for a, b in zip(lt, lt[1:])]))
    Y, Z = [], []
    for p in lt:
        v = 20 - round(nsz / 2 * (p - lM[0]) / t0) * 2 / nsz
        if abs(p - (lM[0] + (20 - v) * t0)) < 0.3 * t0 / nsz:
            Y.append(p); Z.append(v)
    ax, bx, rx = lsq(X, V); az, bz, rz = lsq(Y, Z)
    return dict(xl=xl, yb=yb, ytop=ytop, ax=ax, bx=bx, rx=rx, nx=len(X), sub_x=nsx,
                az=az, bz=bz, rz=rz, nz=len(Y), sub_z=nsz, xrange=(min(V), max(V)), zrange=(min(Z), max(Z)))


red = lambda c: c[0] - c[1] > 83      # red vs white: half-level of R-G (166 pure red)
redg = lambda c: c[0] - c[1] > 0      # red vs green: half-level
green = lambda c: c[1] - c[0] > 40 and c[1] - c[2] > 40


def computed(img, p):
    A = axes(img, p["y0"], p["y1"])
    x0 = A["ax"]; y17 = A["az"] + 17 * A["bz"]; sx, sz = A["bx"], -A["bz"]
    Zmm = lambda y: (y - A["az"]) / A["bz"]

    def left_edge(y):        # contiguous red run ending at the centreline
        x = int(x0) - 3
        if not red(px(img, x, y)): return None
        while x > A["xl"] + 2 and red(px(img, x - 1, y)): x -= 1
        return x
    E = {y: left_edge(y) for y in range(A["ytop"] + 2, A["yb"] - 2)}

    def left_sol(y):         # solidus (red/green) boundary below the substrate
        x = int(x0) - 3
        if not redg(px(img, x, y)): return None
        while x > A["xl"] + 2 and redg(px(img, x - 1, y)): x -= 1
        return x
    S = {y: left_sol(y) for y in range(int(y17) + 1, A["yb"] - 2)}
    above = [y for y in E if E[y] is not None and y < y17 - 0.5]
    hw = {y: (x0 - E[y] + 0.5) / sx for y in above}           # boundary at E-0.5
    ytoe = max(above)
    # shelf check: top green row on the 20 px left of the toe
    shelf = statistics.median(min(y for y in range(int(y17) - 20, int(y17) + 20) if green(px(img, x, y)))
                              for x in range(E[ytoe] - 25, E[ytoe] - 5, 4)) - 0.5
    c = int(x0) - 6                                            # centreline probe column
    top = min(y for y in range(A["ytop"] + 2, A["yb"]) if red(px(img, c, y)))
    bot = top
    while redg(px(img, c, bot + 1)): bot += 1
    g = bot
    while not green(px(img, c, g + 1)) and g < bot + 3: g += 1
    while green(px(img, c, g + 1)): g += 1
    ymax = max(hw, key=hw.get)
    return dict(A=A, E=E, S=S, y17=y17, shelf=shelf, x0=x0,
                w_toe=2 * hw[ytoe], w_max=2 * hw[ymax], z_wmax=Zmm(ymax) - 17,
                h=Zmm(top - 0.5) - 17, p_sol=17 - Zmm(bot + 0.5), p_1300=17 - Zmm(g + 0.5),
                area=2 * sum((x0 - E[y] + 0.5) for y in above) / (sx * sz))


# ---------------------------------------------------------------- photo half
def photo(img, P_):
    p = P_["photo"]; k = p["bar"] / 3.0; xc, ys = p["xc"], p["ys"]
    F = trace(img, p)
    hw = {y: (F[y] - xc) / k for y in F if F[y]}
    top = min(hw)
    A = 2 * sum(F[y] - xc + 1 for y in F if F[y]) / k ** 2
    cap = None
    if p.get("cap"):
        caps = [circle_cap(F, p, nr) for nr in (40, 60, 80)]
        cap = (min(c for c, _ in caps), max(c for c, _ in caps), min(yc for _, yc in caps))
    # W_max from a despiked outline (+-15 row running median) so that short
    # excursions onto backing edges (8b rows 867-878: blue band) do not count;
    # the toe value is kept when it is the widest point.
    yy = sorted(hw)
    hd = {y: statistics.median(hw[v] for v in yy if abs(v - y) <= 15) for y in yy}
    ymax = max(hd, key=hd.get)
    if hw[ys - 1] > hd[ymax]: ymax = ys - 1; hd[ymax] = hw[ys - 1]
    w_toe = 2 * hw[ys - 1]
    # toe-width sensitivity to the substrate-line uncertainty
    near = [2 * hw[y] for y in range(ys - 1 - p["ys_unc"], ys) if y in hw]
    # fusion line: steepest light->dark drop in the column-averaged profile
    lo, hi = P_["fw"]
    pr = [sum(sum(px(img, x, y)) / 3 for x in range(xc + 4, xc + 16)) / 12 for y in range(lo - 20, hi + 20)]
    sm = [sum(pr[max(0, i - 2):i + 3]) / len(pr[max(0, i - 2):i + 3]) for i in range(len(pr))]
    d = {i: sm[i + 3] - sm[i - 3] for i in range(20, len(sm) - 20)}
    i = min(d, key=d.get)
    up = statistics.mean(sm[i - 15:i - 5]); dn = statistics.mean(sm[i + 5:i + 15]); half = (up + dn) / 2
    j = i
    while j > i - 10 and sm[j] < half: j -= 1
    while j < i + 10 and sm[j + 1] > half: j += 1
    yf = lo - 20 + j + (sm[j] - half) / (sm[j] - sm[j + 1])       # sub-pixel crossing
    return dict(k=k, F=F, w_toe=w_toe, w_toe_rng=(min(near), max(near)),
                w_max=2 * hd[ymax], z_wmax=(ys - ymax) / k, h=(ys - top) / k,
                area=A, cap=(None if cap is None else (A + 2 * cap[0] / k ** 2, A + 2 * cap[1] / k ** 2,
                                                         (ys - cap[2]) / k)),
                yf=yf, pen=(yf - ys) / k, contrast=(up - dn))


# ---------------------------------------------------------------- overlays
def write_png(path, rows):
    raw = b"".join(b"\x00" + bytes(r) for r in rows)
    ch = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    Path(path).write_bytes(b"\x89PNG\r\n\x1a\n"
        + ch(b"IHDR", struct.pack(">IIBBBBB", len(rows[0]) // 3, len(rows), 8, 2, 0, 0, 0))
        + ch(b"IDAT", zlib.compress(raw)) + ch(b"IEND", b""))


def render(img, x0, y0, x1, y1, marks):
    rows = []
    for y in range(y0, y1):
        r = bytearray()
        for x in range(x0, x1):
            r += bytes(marks.get((x, y), px(img, x, y)))
        rows.append(r)
    return rows


def overlays(img, P_, C, Ph, out, name):
    A = C["A"]; p = P_["photo"]; M = {}
    for y, e in C["E"].items():
        if e is not None and y < C["y17"]: M[(e, y)] = (0, 0, 255)
    for x in range(A["xl"], int(C["x0"])): M[(x, round(C["y17"]))] = (255, 0, 255)
    for zz, col in ((17 + C["h"], (0, 0, 0)), (17 - C["p_sol"], (0, 0, 0)), (17 - C["p_1300"], (0, 0, 255))):
        yy = round(A["az"] + zz * A["bz"])
        for x in range(int(C["x0"]) - 25, int(C["x0"])): M[(x, yy)] = col
    for y, e in Ph["F"].items():
        if e: M[(int(e), y)] = (255, 0, 0)
    for x in range(p["xc"], p["xr"]): M[(x, p["ys"])] = (255, 0, 255)
    for x in range(p["xc"], p["xc"] + 30): M[(x, round(Ph["yf"]))] = (255, 255, 0)
    W = img[0]
    write_png(out / f"ovl_{name}.png", render(img, max(0, A["xl"] - 60), P_["y0"], W, P_["y1"], M))
    # true-scale: computed contour (mm) redrawn at the photo's px/mm about (xc, ys)
    M2 = {}
    k = Ph["k"]
    for y, e in C["E"].items():
        if e is None: continue
        zmm = (y - A["az"]) / A["bz"] - 17; wmm = (C["x0"] - e + 0.5) / A["bx"]
        if zmm < 0: continue
        X = round(p["xc"] + wmm * k); Y = round(p["ys"] - zmm * k)
        for dx in (0, 1):
            M2[(X + dx, Y)] = (0, 120, 255); M2[(X + dx, Y + 1)] = (0, 120, 255)
    for y, e in C["S"].items():
        if e is None: continue
        zmm = 17 - (y - A["az"]) / A["bz"]; wmm = (C["x0"] - e + 0.5) / A["bx"]
        X = round(p["xc"] + wmm * k); Y = round(p["ys"] + zmm * k)
        for dx in (0, 1):
            M2[(X + dx, Y)] = (0, 200, 255); M2[(X + dx, Y + 1)] = (0, 200, 255)
    for y, e in Ph["F"].items():
        if e: M2[(int(e), y)] = (255, 0, 0)
    for x in range(p["xc"], p["xr"]): M2[(x, p["ys"])] = (255, 0, 255)
    for x in range(p["xc"], p["xc"] + 40):
        M2[(x, round(Ph["yf"]))] = (255, 255, 0); M2[(x, round(Ph["yf"]) + 1)] = (255, 255, 0)
    ytop = max(P_["y0"], p["ys"] - round(5 * k)); x1 = min(W, p["xc"] + round(5.2 * k))
    write_png(out / f"true_{name}.png", render(img, p["xc"] - 5, ytop, x1, min(P_["y1"], p["ys"] + round(3.5 * k)), M2))


# ---------------------------------------------------------------- main
def main():
    d = Path(sys.argv[1]); ov = "--overlay" in sys.argv
    imgs = {}
    print("CALIBRATION")
    print(f"{'panel':5s} {'Width px/mm':>11s} {'n':>3s} {'res':>5s} {'Depth px/mm':>11s} {'n':>3s} {'res':>5s} "
          f"{'z/x':>5s} {'Width0 col':>10s} {'photo xc':>8s} {'y(17)':>7s} {'shelf':>7s} {'bar px/mm':>9s}")
    R = {}
    for name, P_ in P.items():
        img = imgs.setdefault(P_["fig"], load_ppm(d / P_["fig"]))
        C = computed(img, P_); Ph = photo(img, P_); R[name] = (C, Ph)
        A = C["A"]
        print(f"{name:5s} {A['bx']:11.2f} {A['nx']:3d} {A['rx']:5.2f} {-A['bz']:11.2f} {A['nz']:3d} {A['rz']:5.2f} "
              f"{-A['bz']/A['bx']:5.3f} {C['x0']:10.1f} {P_['photo']['xc']:8d} {C['y17']:7.1f} {C['shelf']:7.1f} {Ph['k']:9.2f}")
        if ov: overlays(img, P_, C, Ph, d, name)
    print("\nCOMPUTED (plot axes) vs EXPERIMENTAL (scale bar).  widths/heights mm, areas mm2")
    print(f"{'panel':5s} | {'W_toe c':>7s} {'e':>5s} {'e rng':>11s} {'c/e':>5s} | {'W_max c':>7s} {'e':>5s} {'@z_e':>5s} {'c/e':>5s} | "
          f"{'h c':>5s} {'e':>5s} | {'p_sol c':>7s} {'p1300':>5s} {'e':>5s} | {'A c':>6s} {'e':>6s} {'c/e':>5s}")
    for name, (C, Ph) in R.items():
        r = Ph["w_toe_rng"]
        print(f"{name:5s} | {C['w_toe']:7.2f} {Ph['w_toe']:5.2f} {r[0]:5.2f}-{r[1]:5.2f} {C['w_toe']/Ph['w_toe']:5.2f} | "
              f"{C['w_max']:7.2f} {Ph['w_max']:5.2f} {Ph['z_wmax']:5.2f} {C['w_max']/Ph['w_max']:5.2f} | "
              f"{C['h']:5.2f} {Ph['h']:5.2f} | {C['p_sol']:7.2f} {C['p_1300']:5.2f} {Ph['pen']:5.2f} | "
              f"{C['area']:6.2f} {Ph['area']:6.2f} {C['area']/Ph['area']:5.2f}")
        if Ph["cap"]:
            print(f"{'':5s}   photo with extrapolated crown (circle fit 40-80 rows): A {Ph['cap'][0]:.2f}-{Ph['cap'][1]:.2f}, h {Ph['cap'][2]:.2f}")
    print("\nFUSION LINE (photo): row, contrast of the drop (grey levels), hand-assigned confidence")
    for name, (C, Ph) in R.items():
        print(f"{name:5s} ys={P[name]['photo']['ys']} fusion row {Ph['yf']:.1f}  drop {Ph['contrast']:.0f}  pen {Ph['pen']:.2f} mm  {P[name]['fconf']}")
    print("\nIMPLIED WIRE FEED of the COMPUTED deposit, wf = A*U/(pi*0.6^2):")
    U = {"7a": 5, "7b": 8.3, "7c": 11.7, "8a": 5, "8b": 5, "8c": 5}
    for name, (C, Ph) in R.items():
        print(f"{name:5s} U={U[name]:4.1f} mm/s  computed {C['area']*U[name]/(math.pi*0.36):6.1f} mm/s   photo {Ph['area']*U[name]/(math.pi*0.36):6.1f} mm/s")


if __name__ == "__main__":
    main()
