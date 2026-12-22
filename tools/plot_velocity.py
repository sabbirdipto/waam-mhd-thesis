#!/usr/bin/env python3
"""Velocity-field figures for an Ou 7b Phase 3 case (user request 2026-12-22: "visualize the velocity
fields of H13 field on run").

    python3 tools/plot_velocity.py CASEDIR [--t=2] [--ref=OTHER_CASEDIR] [--out=DIR] [--tag=NAME]

Figures (PNG, 200 dpi), all at one write time t, arc axis at x_a = arc_x0 + U_S t, y = 0:
  1 top      surface flow seen from above: for each (x, y) column the TOPMOST metal cell (alpha > 0.5);
             colour = horizontal speed |(u_x, u_y)|, arrows = (u_x, u_y); liquidus and solidus contours of
             that cell's T; arc axis marked. With --ref, the reference case is drawn beside it.
  2 swirl    azimuthal velocity about the arc axis on the same surface cells,
             u_theta = (-y u_x + (x - x_a) u_y) / r ; positive = counter-clockwise seen from above (+z).
             Diverging colour, zero = white. With --ref, beside it.
  3 cross    y-z sections at x = x_a (under the arc) and x_a - 3 mm: colour = |U|, arrows = (u_y, u_z),
             metal surface (alpha 0.5) and liquidus/solidus contours. Metal cells only.
  4 long     x-z section at y = 0: colour = |U|, arrows = (u_x, u_z), same contours.
Gas cells (alpha < 0.5) are blank everywhere. Velocities in m/s. Read-only on the cases.
"""
import sys, re
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import TwoSlopeNorm

sys.path.insert(0, str(Path(__file__).resolve().parent))
_argv = sys.argv[1:]; sys.argv = sys.argv[:1]
import pool_width as pw

flags = dict(a[2:].split("=", 1) for a in _argv if a.startswith("--") and "=" in a)
case = Path([a for a in _argv if not a.startswith("--")][0]).resolve()
ref = Path(flags["ref"]).resolve() if "ref" in flags else None
tw = flags.get("t", "2")
out = Path(flags.get("out", "results/figures/velocity")); out.mkdir(parents=True, exist_ok=True)
tag = flags.get("tag", case.name)

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.linewidth": 0.6,
                     "xtick.major.width": 0.6, "ytick.major.width": 0.6})


def param(key, f):
    m = re.search(r"^\s*" + key + r"\s+([-+0-9.eE]+)\s*;", f.read_text(), re.M)
    return float(m.group(1))


def tdir(c):
    for d in c.iterdir():
        if re.fullmatch(r"[0-9.eE+-]+", d.name) and abs(float(d.name) - float(tw)) < 1e-9:
            return d
    sys.exit(f"{c}: no write at t = {tw}")


def load(c):
    cp = c / "constant/caseParameters"
    tp = re.sub(r"/\*.*?\*/", "", re.sub(r"//[^\n]*", "", (c / "constant/transportProperties").read_text()), flags=re.S)
    TL = float(re.search(r"Tliquidus\s+([-+0-9.eE]+)\s*;", tp).group(1))
    TS = float(re.search(r"Tsolidus\s+([-+0-9.eE]+)\s*;", tp).group(1))
    Bm = re.search(r"^\s*B_applied_T\s+\(([^)]*)\)", cp.read_text(), re.M)
    B = Bm.group(1).split() if Bm else ["0", "0", "0"]
    d = tdir(c)
    C = np.asarray(pw.read_field(c / "0/C"))
    U = np.asarray(pw.read_field(d / "U")); T = np.asarray(pw.read_field(d / "T"))
    A = np.asarray(pw.read_field(d / "alpha.metal"))
    # structured indexing from the cell centres (the mesh is a graded single hex block)
    xs, ix = np.unique(np.round(C[:, 0], 7), return_inverse=True)
    ys, iy = np.unique(np.round(C[:, 1], 7), return_inverse=True)
    zs, iz = np.unique(np.round(C[:, 2], 7), return_inverse=True)
    assert len(xs) * len(ys) * len(zs) == len(C), "mesh is not a single structured block"

    def grid(v):
        g = np.full((len(xs), len(ys), len(zs)) + v.shape[1:], np.nan)
        g[ix, iy, iz] = v
        return g
    xa = param("arc_x0_m", cp) + param("travel_speed_m_s", cp) * float(d.name)
    bz = float(B[2]) * 1e3
    label = f"field ON, axial B$_z$ = {bz:+.0f} mT" if any(float(b) != 0 for b in B) else "field OFF"
    return dict(x=xs * 1e3, y=ys * 1e3, z=zs * 1e3, U=grid(U), T=grid(T), A=grid(A), xa=xa * 1e3,
                TL=TL, TS=TS, label=label, t=float(d.name))


def surface(D):
    """Topmost metal cell per column -> 2-D arrays (nx, ny)."""
    met = D["A"] > 0.5
    nz = met.shape[2]
    top = np.where(met.any(axis=2), nz - 1 - np.argmax(met[:, :, ::-1], axis=2), -1)
    I, J = np.indices(top.shape)
    k = np.clip(top, 0, None)
    U = D["U"][I, J, k]; T = D["T"][I, J, k]
    U[top < 0] = np.nan; T[top < 0] = np.nan
    return U, T


def window(D, half_y=6.5, back=20.0, ahead=6.0):
    return (D["x"] >= D["xa"] - back) & (D["x"] <= D["xa"] + ahead), np.abs(D["y"]) <= half_y


def arc_mark(ax, D):
    ax.plot(D["xa"], 0, marker="+", ms=10, mew=1.4, color="k", zorder=6)
    ax.annotate("arc axis", (D["xa"], 0), xytext=(D["xa"] + 2.2, -5.4), fontsize=7.5,
                arrowprops=dict(arrowstyle="-", lw=0.6, color="k"))


def contours(ax, X, Y, T, D):
    ax.contour(X, Y, T, levels=[D["TL"]], colors="k", linewidths=1.0, zorder=4)
    ax.contour(X, Y, T, levels=[D["TS"]], colors="k", linewidths=0.8, linestyles="--", zorder=4)


cases = [load(case)] + ([load(ref)] if ref else [])
if ref:   # field ON first, then OFF, whichever was passed as CASEDIR
    cases.sort(key=lambda D: D["label"].startswith("field OFF"))
D0 = cases[0]
foot = (f"t = {D0['t']:g} s, arc at x = {D0['xa']:.1f} mm, travel +x.  Solid line: liquidus {D0['TL']:g} K;"
        f" dashed: solidus {D0['TS']:g} K.  Grey: solid; dark: mushy (Darcy-held).")

# ---------------------------------------------------------------- 1 top view, |u_h| + arrows
fig, axs = plt.subplots(len(cases), 1, figsize=(7.2, 2.75 * len(cases) + 0.5), squeeze=False)
vmax = max(np.nanmax(np.hypot(*surface(D)[0][..., :2].transpose(2, 0, 1))[np.ix_(*window(D))]) for D in cases)
for ax, D in zip(axs[:, 0], cases):
    Us, Ts = surface(D); wx, wy = window(D)
    x, y = D["x"][wx], D["y"][wy]
    u, v = Us[np.ix_(wx, wy)][..., 0], Us[np.ix_(wx, wy)][..., 1]
    X, Y = np.meshgrid(x, y, indexing="ij"); Tw = Ts[np.ix_(wx, wy)]
    sp = np.hypot(u, v); sp[~(Tw >= D["TS"])] = np.nan
    ax.pcolormesh(X, Y, np.where(np.isfinite(Tw), 1.0, np.nan), cmap="Greys", vmin=0, vmax=5, shading="nearest")
    pc = ax.pcolormesh(X, Y, sp, cmap="viridis", vmin=0, vmax=vmax, shading="nearest")
    m = sp > 0.002
    q = ax.quiver(X[m], Y[m], u[m], v[m], color="w", scale=vmax * 14, width=0.0026, headwidth=3.5, zorder=5)
    contours(ax, X, Y, Ts[np.ix_(wx, wy)], D); arc_mark(ax, D)
    ax.set_aspect("equal"); ax.set_ylabel("y (mm)")
    ax.set_title(f"{D['label']}: surface flow", fontsize=9.5, loc="left")
    fig.colorbar(pc, ax=ax, label="horizontal speed (m/s)", shrink=0.9, pad=0.015)
    ax.quiverkey(q, 0.86, 1.05, 0.1, "0.1 m/s", labelpos="E", color="k", fontproperties={"size": 8})
axs[-1, 0].set_xlabel("x (mm)")
fig.text(0.01, 0.005, foot, fontsize=7, color="0.3")
fig.tight_layout(rect=(0, 0.02, 1, 1)); f1 = out / f"{tag}-1-top-t{tw}.png"; fig.savefig(f1, dpi=200); plt.close(fig)

# ---------------------------------------------------------------- 2 swirl u_theta
fig, axs = plt.subplots(len(cases), 1, figsize=(7.2, 2.75 * len(cases) + 0.5), squeeze=False)
ths = []
for D in cases:
    Us, Ts = surface(D); wx, wy = window(D)
    X, Y = np.meshgrid(D["x"][wx], D["y"][wy], indexing="ij")
    dx = X - D["xa"]; r = np.hypot(dx, Y) + 1e-9
    u, v = Us[np.ix_(wx, wy)][..., 0], Us[np.ix_(wx, wy)][..., 1]
    ths.append((X, Y, (-Y * u + dx * v) / r, Ts[np.ix_(wx, wy)]))
lim = max(np.nanmax(np.abs(t[2])) for t in ths)
for ax, D, (X, Y, uth, Ts) in zip(axs[:, 0], cases, ths):
    uth = np.where(Ts >= D["TS"], uth, np.nan)
    ax.pcolormesh(X, Y, np.where(np.isfinite(Ts), 1.0, np.nan), cmap="Greys", vmin=0, vmax=5, shading="nearest")
    pc = ax.pcolormesh(X, Y, uth, cmap="RdBu_r", norm=TwoSlopeNorm(0, -lim, lim), shading="nearest")
    contours(ax, X, Y, Ts, D); arc_mark(ax, D)
    liq = Ts >= D["TL"]
    mean = np.nanmean(uth[liq]) if liq.any() else np.nan
    ax.set_aspect("equal"); ax.set_ylabel("y (mm)")
    ax.set_title(f"{D['label']}: rotation about the arc axis\nmean over the liquid surface u$_\\theta$ = {mean:+.3f} m/s",
                 fontsize=9.5, loc="left")
    fig.colorbar(pc, ax=ax, label="u$_\\theta$ (m/s)   + = counter-clockwise", shrink=0.9, pad=0.015)
axs[-1, 0].set_xlabel("x (mm)")
fig.text(0.01, 0.005, foot + "  Blue = clockwise.", fontsize=7, color="0.3")
fig.tight_layout(rect=(0, 0.02, 1, 1)); f2 = out / f"{tag}-2-swirl-t{tw}.png"; fig.savefig(f2, dpi=200); plt.close(fig)


# ---------------------------------------------------------------- 3 cross sections y-z
def section(ax, D, P, Q, comp, Uc, Tc, Ac, vmax, xl, yl):
    sp = np.linalg.norm(Uc, axis=-1); sp[(Ac < 0.5) | (Tc < D["TS"])] = np.nan
    ax.pcolormesh(P, Q, np.where(Ac >= 0.5, 1.0, np.nan), cmap="Greys", vmin=0, vmax=5, shading="nearest")
    pc = ax.pcolormesh(P, Q, sp, cmap="viridis", vmin=0, vmax=vmax, shading="nearest")
    a, b = Uc[..., comp[0]], Uc[..., comp[1]]
    m = np.isfinite(sp) & (sp > 0.002)
    q = ax.quiver(P[m], Q[m], a[m], b[m], color="w", scale=vmax * 11, width=0.0032, headwidth=3.5, zorder=5)
    ax.contour(P, Q, Ac, levels=[0.5], colors="0.55", linewidths=1.0)
    ax.contour(P, Q, np.where(Ac >= 0.5, Tc, np.nan), levels=[D["TL"]], colors="k", linewidths=1.0)
    ax.contour(P, Q, np.where(Ac >= 0.5, Tc, np.nan), levels=[D["TS"]], colors="k", linewidths=0.8, linestyles="--")
    ax.axhline(0, color="0.55", lw=0.6, ls=":")
    ax.set_aspect("equal"); ax.set_xlabel(xl); ax.set_ylabel(yl)
    return pc, q


D = D0
zw = (D["z"] >= -4.0) & (D["z"] <= 4.5); yw = np.abs(D["y"]) <= 6.5
planes = [D["xa"], D["xa"] - 3.0]
fig, axs = plt.subplots(1, 2, figsize=(9.4, 3.4))
vmax3 = 0
secs = []
for xp in planes:
    i = int(np.argmin(np.abs(D["x"] - xp)))
    Uc = D["U"][i][np.ix_(yw, zw)]; Ac = D["A"][i][np.ix_(yw, zw)]; Tc = D["T"][i][np.ix_(yw, zw)]
    sp = np.linalg.norm(Uc, axis=-1); vmax3 = max(vmax3, np.nanmax(np.where(Ac >= 0.5, sp, 0)))
    secs.append((i, Uc, Tc, Ac))
P, Q = np.meshgrid(D["y"][yw], D["z"][zw], indexing="ij")
for ax, (i, Uc, Tc, Ac) in zip(axs, secs):
    pc, q = section(ax, D, P, Q, (1, 2), Uc, Tc, Ac, vmax3, "y (mm)", "z (mm)")
    dxa = D["x"][i] - D["xa"]
    ax.set_title(f"x = {D['x'][i]:.2f} mm ({'under the arc' if abs(dxa) < 0.5 else f'{dxa:+.1f} mm from the arc'})",
                 fontsize=9, loc="left")
axs[1].set_ylabel("")
fig.subplots_adjust(left=0.06, right=0.88, bottom=0.17, top=0.84, wspace=0.10)
cax = fig.add_axes([0.90, 0.22, 0.015, 0.56]); fig.colorbar(pc, cax=cax, label="|U| (m/s)")
axs[1].quiverkey(q, 0.80, 1.06, 0.1, "0.1 m/s (in-plane)", labelpos="E", color="k", fontproperties={"size": 7.5})
fig.suptitle(f"{D['label']}: cross-sections, looking in +x (travel direction)", x=0.01, ha="left", fontsize=9.5)
fig.text(0.01, 0.01, f"t = {D['t']:g} s. Grey: metal surface (alpha 0.5); dotted: original plate top; black solid/dashed:"
         f" liquidus/solidus; grey fill: solid; dark: mushy (Darcy-held). Arrows: (u_y, u_z).", fontsize=7, color="0.3")
f3 = out / f"{tag}-3-cross-t{tw}.png"; fig.savefig(f3, dpi=200); plt.close(fig)

# ---------------------------------------------------------------- 4 longitudinal x-z at y = 0
j = int(np.argmin(np.abs(D["y"])))
wx, _ = window(D)
Uc = D["U"][:, j][np.ix_(wx, zw)]; Ac = D["A"][:, j][np.ix_(wx, zw)]; Tc = D["T"][:, j][np.ix_(wx, zw)]
P, Q = np.meshgrid(D["x"][wx], D["z"][zw], indexing="ij")
vmax4 = np.nanmax(np.where(Ac >= 0.5, np.linalg.norm(Uc, axis=-1), 0))
fig, ax = plt.subplots(figsize=(8.6, 3.0))
pc, q = section(ax, D, P, Q, (0, 2), Uc, Tc, Ac, vmax4, "x (mm)", "z (mm)")
ax.plot(D["xa"], D["z"][zw].max(), marker="v", ms=7, color="k", clip_on=False)
ax.annotate("arc", (D["xa"], D["z"][zw].max()), xytext=(6, -2), textcoords="offset points", fontsize=7.5)
fig.colorbar(pc, ax=ax, label="|U| (m/s)", shrink=0.9, pad=0.015)
ax.quiverkey(q, 0.80, 1.06, 0.1, "0.1 m/s (in-plane)", labelpos="E", color="k", fontproperties={"size": 7.5})
ax.set_title(f"{D['label']}: section along the track at y = {D['y'][j]:+.2f} mm", fontsize=9.5, loc="left")
fig.text(0.01, 0.01, f"t = {D['t']:g} s. Grey line: metal surface; grey fill: solid metal; dark: mushy (Darcy-held); black solid/dashed: liquidus/solidus. Arrows: (u_x, u_z).",
         fontsize=7, color="0.3")
fig.tight_layout(rect=(0, 0.04, 1, 1)); f4 = out / f"{tag}-4-long-t{tw}.png"; fig.savefig(f4, dpi=200); plt.close(fig)

for f in (f1, f2, f3, f4):
    print(f)
