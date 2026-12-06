#!/usr/bin/env python3
"""Deposit cross-sectional area from the Ou 2018 Fig. 8 (and Fig. 7a) macrographs.

Pure Python: no PIL/numpy. Extract the figure images at native resolution first:

    pdfimages -f 7 -l 7 docs/references/papers/2018IJHMT_Ou.pdf  OUT/fig8   # -> OUT/fig8-000.ppm
    pdfimages -f 6 -l 6 docs/references/papers/2018IJHMT_Ou.pdf  OUT/fig7   # -> OUT/fig7-001.ppm
    python3 tools/macrograph_area.py OUT [--overlay]

Method (docs/analysis/ou-fig8-deposit-areas.md):
  * calibration from the photo's own "3mm" scale bar (NOT the plot axes,
    which are anisotropic: 55.7 px/mm in x, 63.5 px/mm in y)
  * each photo is the RIGHT half of the bead; its left edge is taken as the
    centreline, and the half-area is doubled
  * per row from the crown down to the substrate line, the bead edge is the
    first run of 3 non-background pixels met scanning in from the right;
    then a +-3 row median filter
  * substrate line = the row where the background ends beside the toe
  * panel (b): a ruler hides the crown for |x| < 2.29 mm. The visible area
    is a LOWER BOUND; the hidden cap is extrapolated with a centreline circle
    fitted to the first 40-80 visible rows of the flank.
Panel coordinates are hand-set from inspection of overlays (--overlay).
"""
import math, statistics, struct, sys, zlib
from pathlib import Path


def load_ppm(path):
    b = Path(path).read_bytes()
    parts, i = [], 0
    while len(parts) < 4:
        while b[i:i+1].isspace():
            i += 1
        if b[i:i+1] == b'#':
            while b[i:i+1] != b'\n':
                i += 1
            continue
        j = i
        while not b[j:j+1].isspace():
            j += 1
        parts.append(b[i:j]); i = j
    assert parts[0] == b'P6', path
    W, H = int(parts[1]), int(parts[2])
    return W, H, b[i+1:i+1+W*H*3]


def px(img, x, y):
    W, _, d = img; k = 3*(y*W + x); return d[k], d[k+1], d[k+2]


# background classifiers, chosen per photo from sampled pixel values
def bg_white_blue(c):            # Fig 8a: white card (~190) or blue backing
    return min(c) > 160 or (c[2]-c[0] > 10 and c[2] >= c[1])
def bg_white_blue_dark(c):       # Fig 8b: dimmer white (~165), weak blue, dark shadow
    return min(c) > 145 or (c[2]-c[0] > 6 and c[2] >= c[1]) or max(c) < 95
def bg_black(c):                 # Fig 8c / 7a / 7c: black backing
    return max(c) < 75
def bg_dark_grey(c):             # Fig 7b: dark grey backing (~35-75) with ruler
    return sum(c)/3.0 < 90       # stripes (<75); bead face ~120-140; 90 ~ half-max

# xc: first photo column (centreline); ys: substrate-line row; ytop: first row
# scanned (below any ruler); xr: right scan limit; bar: scale-bar length, px per 3 mm
PANELS = {
    "8a 1800 W": dict(img="fig8-000.ppm", xc=464, ys=287,  ytop=78,   xr=694, bar=196, f=bg_white_blue,      ys_unc=3),
    "8b 3000 W": dict(img="fig8-000.ppm", xc=463, ys=945,  ytop=734,  xr=808, bar=193, f=bg_white_blue_dark, ys_unc=7, cap=True),
    "8c 4400 W": dict(img="fig8-000.ppm", xc=464, ys=1618, ytop=1364, xr=766, bar=192, f=bg_black,           ys_unc=2),
    "7a (= 8c photo)": dict(img="fig7-001.ppm", xc=485, ys=280, ytop=18, xr=785, bar=200, f=bg_black,         ys_unc=2),
    # Fig. 7b/7c (2026-12-07): bars by HALF-MAX ends, 612.3-819.6 and 619.0-824.1 at rows
    # 1194-1203 / 1904-1913 (half-max ends); substrate line = first light row
    # right of the toe (7b: 972-975 across x 750-810) / last black row (7c:
    # 1677-1679 across x 730-820). Travel speeds from the Fig. 7 caption.
    "7b 8.3 mm/s": dict(img="fig7-001.ppm", xc=492, ys=973,  ytop=780,  xr=815, bar=207.3, f=bg_dark_grey,  ys_unc=3, US=8.3),
    "7c 11.7 mm/s": dict(img="fig7-001.ppm", xc=503, ys=1679, ytop=1462, xr=824, bar=205.1, f=bg_black,   ys_unc=3, US=11.7),
}


def trace(img, p, run=3):
    E = {}
    for y in range(p["ytop"], p["ys"]):
        x, e = p["xr"], None
        while x > p["xc"] + run:
            if all(not p["f"](px(img, x-k, y)) for k in range(run)):
                e = x; break
            x -= 1
        E[y] = e
    F = {}
    for y in E:
        win = [E[k]-p["xc"] if E.get(k) else 0 for k in range(y-3, y+4) if p["ytop"] <= k < p["ys"]]
        m = statistics.median(win)
        F[y] = p["xc"] + m if m > 3 else None
    return F


def circle_cap(F, p, nrows):
    """Centreline circle x^2 + (y-y0)^2 = R^2 through the first nrows visible
    edge points; returns hidden half-area above ytop (px^2) and crown row."""
    pts = [(F[y]-p["xc"], y) for y in range(p["ytop"], p["ytop"]+nrows) if F[y]]
    n = len(pts); Sy = sum(y for _, y in pts); Syy = sum(y*y for _, y in pts)
    Sz = sum(x*x+y*y for x, y in pts); Szy = sum((x*x+y*y)*y for x, y in pts)
    a = (n*Szy - Sy*Sz)/(n*Syy - Sy*Sy); c = (Sz - a*Sy)/n
    y0 = a/2; R = math.sqrt(c + y0*y0); yc = y0 - R
    cap = sum(math.sqrt(max(R*R-(y-y0)**2, 0)) for y in range(int(math.ceil(yc)), p["ytop"]))
    return cap, yc


def write_overlay(img, p, F, out, scale=2, pad=20):
    W, H, _ = img
    x0, x1 = p["xc"]-5, min(W, p["xr"]+5); y0, y1 = max(0, p["ytop"]-pad), min(H, p["ys"]+pad)
    rows = []
    for y in range(y0, y1):
        row = bytearray()
        for x in range(x0, x1):
            c = px(img, x, y)
            if y == p["ys"]: c = (255, 0, 255)
            elif F.get(y) is not None and x == int(F[y]): c = (255, 0, 0)
            row += bytes(c)*scale
        rows += [bytes(row)]*scale
    raw = b"".join(b"\x00"+r for r in rows)
    ch = lambda t, d: struct.pack(">I", len(d))+t+d+struct.pack(">I", zlib.crc32(t+d) & 0xffffffff)
    Path(out).write_bytes(b"\x89PNG\r\n\x1a\n"
        + ch(b"IHDR", struct.pack(">IIBBBBB", (x1-x0)*scale, len(rows), 8, 2, 0, 0, 0))
        + ch(b"IDAT", zlib.compress(raw)) + ch(b"IEND", b""))


def main():
    d = Path(sys.argv[1]); ov = "--overlay" in sys.argv
    RW, US0 = 0.6, 5.0                                  # mm, mm/s (Table 2)
    print(f"mass conservation at 63 mm/s: A_d = pi*rw^2*wf/US = {math.pi*RW*RW*63/US0:.2f} mm2 (at 5 mm/s)\n")
    print(f"{'panel':16s} {'px/mm':>6s} {'A_d mm2':>9s} {'h mm':>6s} {'w_base':>7s} {'+-ys':>5s} {'+-bar':>6s} {'implied wf mm/s':>16s}")
    imgs = {}
    for name, p in PANELS.items():
        img = imgs.setdefault(p["img"], load_ppm(d/p["img"]))
        F = trace(img, p)
        k = p["bar"]/3.0
        A = 2*sum(F[y]-p["xc"]+1 for y in F if F[y])/k**2
        top = min(y for y in F if F[y])
        wb = 2*(F[p["ys"]-1]-p["xc"])/k
        dys = wb*p["ys_unc"]/k; dbar = A*2*2/p["bar"]
        US = p.get("US", US0)
        wf = lambda a: a*US/(math.pi*RW*RW)
        print(f"{name:16s} {k:6.1f} {A:9.2f} {(p['ys']-top)/k:6.2f} {wb:7.2f} {dys:5.2f} {dbar:6.2f} {wf(A):16.1f}")
        if p.get("cap"):
            for nr in (40, 60, 80):
                cap, yc = circle_cap(F, p, nr)
                At = A + 2*cap/k**2
                print(f"{'  + hidden cap':16s} {'':6s} {At:9.2f} {(p['ys']-yc)/k:6.2f}  (circle fit, {nr} rows)  wf {wf(At):.1f}")
        if ov:
            write_overlay(img, p, F, d/f"overlay_{name.split()[0]}.png")


if __name__ == "__main__":
    main()
