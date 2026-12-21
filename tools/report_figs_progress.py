#!/usr/bin/env python3
"""Figures for the Dec 2026 progress report (docs/report/progress-2026-12/fig/).

    python3 tools/report_figs_progress.py

fig1_heat_source.png   Goldak double ellipsoid vs Ou surface Gaussian, same arc power (illustrative)
fig2_section_midpoint.png  production section at the x = 10 mm midpoint, 3.614 s (envelopes), with the
                        photo and Ou-computed widths of setup doc sec. 25.2 as markers
fig3_width_vs_height.png   width at every height: photo, Ou computed, ours (sec. 25.2 table)
fig4_penetration_along_bead.png  1585 K depth envelope vs x at 2.0 s and 3.614 s (protocol result files)

Static PNGs for slides: one light mode, direct labels + legend, no hover layer.
Colours: dataviz default slots 1 (blue, ours) and 2 (orange, Ou computed); the experiment is the neutral ink.
"""
import gzip, os, re
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CASE = os.path.join(ROOT, "cases/ou-steel/ou7b-H13enh-rb2-prod")
OUT = os.path.join(ROOT, "docs/report/progress-2026-12/fig")
OURS, OU, EXP, GREY, INK2 = "#257de0", "#f47230", "#191919", "#bbbbbb", "#666666"
TS, TL = 1585.0, 1725.0

plt.rcParams.update({"font.size": 11, "axes.edgecolor": INK2, "axes.labelcolor": EXP, "xtick.color": INK2,
                     "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.color": "#e6e6e6", "grid.linewidth": 0.8, "lines.linewidth": 2,
                     "legend.frameon": False, "savefig.dpi": 200, "savefig.bbox": "tight"})


def rd(path):
    s = open(path).read() if os.path.exists(path) else gzip.open(path + ".gz", "rt").read()
    m = re.search(r"internalField\s+nonuniform\s+List<(\w+)>\s*\n?(\d+)\s*\n?\(", s)
    n = int(m.group(2)); body = s[m.end():]
    if m.group(1) == "vector":
        arr = re.findall(r"\(([^()]*)\)", body[:n * 80 + 100])[:n]
        return np.array([[float(v) for v in a.split()] for a in arr])
    return np.array(body.split(")")[0].split(), float)[:n]


# ------------------------------------------------------------------ fig 1
def fig1():
    P = 1739.791                 # 7b arc surface power, W (caseParameters arc_power_W)
    af, ar, b, c = 3.0, 6.0, 4.0, 4.0    # Goldak semi-axes used in the earlier Al cases (mm)
    ff = 2 * af / (af + ar)
    y = np.linspace(-8, 8, 401)
    # Goldak column-integrated (z <= 0 half-ellipsoid) flux at x = 0: 3 f P/(pi a b) exp(-3 y^2/b^2)
    q_g = 3 * ff * P / (np.pi * af * b) * np.exp(-3 * y**2 / b**2)
    fig, ax = plt.subplots(1, 2, figsize=(11, 4.2))
    for rb, ls in ((1.633, "--"), (2.0, "-")):
        j = P / (2 * np.pi * rb**2) * np.exp(-y**2 / (2 * rb**2))
        ax[0].plot(y, j, color=OURS, ls=ls, label=f"Ou Gaussian, r_b = {rb:g} mm")
    ax[0].plot(y, q_g, color=OU, label="Goldak (b = 4 mm), summed over depth")
    ax[0].set_xlabel("y across the track (mm)"); ax[0].set_ylabel("heat flux into the column (W/mm²)")
    ax[0].set_title("Across the track, same arc power 1739.8 W", fontsize=11, loc="left")
    ax[0].set_ylim(0, 150)
    ax[0].legend(fontsize=9, loc="upper right")
    ax[0].text(-8.3, 62, "r_b = b/√6 = 1.633 mm\nmatches Goldak's\nlateral spread", fontsize=8.5, color=INK2)
    z = np.linspace(0, 6, 301)
    from math import erfc, sqrt
    for cc, ls in ((4.0, "-"), (1.6, "--")):
        ax[1].plot(z, [100 * erfc(sqrt(3) * zz / cc) for zz in z], color=OU, ls=ls, label=f"Goldak, c = {cc:g} mm")
    ax[1].plot([0, 0, 6], [100, 0, 0], color=OURS, label="Ou Gaussian (surface flux)")
    ax[1].set_xlabel("depth below the surface (mm)"); ax[1].set_ylabel("arc power deposited deeper (%)")
    ax[1].set_title("Into the plate: Goldak's depth c is a free choice", fontsize=11, loc="left")
    ax[1].set_ylim(0, 125)
    ax[1].legend(fontsize=9, loc="upper right")
    fig.savefig(os.path.join(OUT, "fig1_heat_source.png")); plt.close(fig)


# ------------------------------------------------------------------ section helpers
def section(tmax, planes):
    C = rd(f"{CASE}/0/C") * 1e3
    times = sorted((d for d in os.listdir(CASE) if re.fullmatch(r"\d+(\.\d+)?", d) and 0 < float(d) <= tmax + 1e-9),
                   key=float)
    sel = np.zeros(len(C), bool)
    for X in planes:
        sel |= np.abs(C[:, 0] - X) < 0.01
    Tenv = None
    for t in times:
        T = rd(f"{CASE}/{t}/T")[sel]
        Tenv = T if Tenv is None else np.maximum(Tenv, T)
    A = rd(f"{CASE}/{times[-1]}/alpha.metal")[sel]
    c = C[sel]
    ys, zs = np.unique(np.round(c[:, 1], 4)), np.unique(np.round(c[:, 2], 4))
    Tg, Ag = np.zeros((len(zs), len(ys))), np.zeros((len(zs), len(ys)))
    n = np.zeros((len(zs), len(ys)))
    iy, iz = np.searchsorted(ys, np.round(c[:, 1], 4)), np.searchsorted(zs, np.round(c[:, 2], 4))
    np.add.at(Tg, (iz, iy), Tenv); np.add.at(Ag, (iz, iy), A); np.add.at(n, (iz, iy), 1)
    print(f"  section t <= {tmax}: {len(times)} writes, planes {planes}")
    return ys, zs, Tg / n, Ag / n, times[-1]


def draw_section(ax, ys, zs, Tg, Ag, title):
    Y, Z = np.meshgrid(ys, zs)
    metal = np.where(Ag > 0.5, 1.0, 0.0)
    ax.contourf(Y, Z, metal, levels=[0.5, 1.5], colors=["#eeeeee"])
    Tm = np.where(Ag > 0.5, Tg, np.nan)
    ax.contourf(Y, Z, np.where(Tm >= TS, 1.0, 0.0), levels=[0.5, 1.5], colors=["#cfe3f9"])
    ax.contour(Y, Z, Tm, levels=[TS], colors=[OURS], linewidths=2)
    ax.contour(Y, Z, Tm, levels=[TL], colors=[OURS], linewidths=1.2, linestyles="--")
    ax.contour(Y, Z, Ag, levels=[0.5], colors=[EXP], linewidths=1.2)
    ax.axhline(0, color=INK2, lw=0.8, ls=":")
    ax.set_aspect("equal"); ax.grid(False)
    ax.set_xlabel("y (mm)"); ax.set_ylabel("z (mm), 0 = plate surface")
    ax.set_title(title, fontsize=11, loc="left")


# sec. 25.2 table (setup doc): z, photo, Ou computed, ours (widths, mm)
W = [(2.25, 3.20, 3.83, 2.801), (1.75, 4.44, 5.43, 4.059), (1.25, 5.14, 6.43, 5.133), (0.75, 6.17, 7.09, 6.209),
     (0.25, 7.03, 7.46, 7.573), (0.0, 7.42, 7.66, 8.255), (-0.25, 7.10, 7.33, 7.801), (-0.75, 4.6, 6.24, 7.112),
     (-1.25, 3.4, 4.88, 6.141), (-1.75, 3.2, 3.11, 4.872), (-2.25, None, 2.06, 3.570), (-2.75, None, 1.53, 2.103)]
PEN = dict(photo=2.80, ou=3.12, ours=3.237)


def fig2():
    ys, zs, Tg, Ag, t = section(3.614, (9.25, 9.75, 10.25, 10.75))
    fig, ax = plt.subplots(figsize=(8.5, 5.2))
    draw_section(ax, ys, zs, Tg, Ag, "Production, bead midpoint x = 10 mm (planes 9.25-10.75), t = 3.614 s")
    for z, ph, ou, _ in W:
        if ph is not None:
            ax.plot([-ph / 2, ph / 2], [z, z], "o", color=EXP, ms=6, mfc="white", mew=1.5)
        ax.plot([-ou / 2, ou / 2], [z, z], "s", color=OU, ms=5)
    ax.plot([0], [-PEN["photo"]], "v", color=EXP, ms=8, mfc="white", mew=1.5)
    ax.plot([0], [-PEN["ou"]], "s", color=OU, ms=6)
    ax.set_xlim(-6, 6); ax.set_ylim(-4, 3.6)
    from matplotlib.lines import Line2D
    h = [Line2D([], [], color=OURS, lw=2, label="ours: fused boundary, peak T = 1585 K (solidus)"),
         Line2D([], [], color=OURS, lw=1.2, ls="--", label="ours: peak T = 1725 K (liquidus)"),
         Line2D([], [], color=EXP, lw=1.2, label="ours: deposit outline (metal fraction 0.5)"),
         Line2D([], [], marker="o", ls="", color=EXP, mfc="white", mew=1.5, label="macrograph edge (Ou 2018 Fig. 7b)"),
         Line2D([], [], marker="v", ls="", color=EXP, mfc="white", mew=1.5, label="macrograph depth 2.80 (lower bound)"),
         Line2D([], [], marker="s", ls="", color=OU, label="Ou's computed section")]
    ax.legend(handles=h, fontsize=8.5, loc="lower left", bbox_to_anchor=(1.01, 0.0))
    fig.savefig(os.path.join(OUT, "fig2_section_midpoint.png")); plt.close(fig)


def fig3():
    fig, ax = plt.subplots(figsize=(7, 5.4))
    zp = [r[0] for r in W if r[1] is not None]; wp = [r[1] for r in W if r[1] is not None]
    ax.plot(wp, zp, "-o", color=EXP, mfc="white", mew=1.5, ms=7, label="macrograph")
    ax.plot([r[2] for r in W], [r[0] for r in W], "-s", color=OU, ms=6, label="Ou computed")
    ax.plot([r[3] for r in W], [r[0] for r in W], "-o", color=OURS, ms=7, label="ours (production)")
    for key, col, mk in (("photo", EXP, "v"), ("ou", OU, "s"), ("ours", OURS, "o")):
        ax.plot([0], [-PEN[key]], mk, color=col, ms=7, mfc="white" if key == "photo" else col, mew=1.5)
    ax.axhline(0, color=INK2, lw=0.8, ls=":")
    ax.text(0.15, 0.08, "plate surface", fontsize=9, color=INK2)
    ax.text(0.25, -3.42, "depth (at width 0): photo ≥ 2.80 (field of view ends), Ou 3.12, ours 3.24",
            fontsize=8.5, color=INK2, va="center")
    ax.text(0.15, -1.55, "photo hidden below\nz = −2 by the\nscale-bar inset", fontsize=8.5, color=INK2)
    ax.annotate("bowl vs\ndish + finger", xy=(6.14, -1.25), xytext=(7.0, -1.85), fontsize=9, color=INK2,
                arrowprops=dict(arrowstyle="-", color=INK2, lw=0.8))
    ax.set_xlabel("width (mm)"); ax.set_ylabel("height z (mm): + bead, − fused zone")
    ax.set_xlim(-0.25, 9); ax.set_ylim(-3.6, 2.7)
    ax.legend(loc="upper left", fontsize=9.5)
    ax.set_title("Width at every height, x = 10 mm midpoint, 3.614 s", fontsize=11, loc="left")
    fig.savefig(os.path.join(OUT, "fig3_width_vs_height.png")); plt.close(fig)


def protocol_curve(fname):
    rows, f = [], False
    for line in open(os.path.join(ROOT, "results", fname)):
        if "x behind" in line:
            f = not rows; continue          # the first table only
        p = line.split()
        if f and len(p) == 17 and p[-1] in ("yes", "no") and re.fullmatch(r"-?\d+\.\d+", p[0]):
            rows.append((float(p[0]), float(p[3]), p[-1] == "yes"))
    return np.array([r[:2] for r in rows]), np.array([r[2] for r in rows])


def fig4():
    fig, ax = plt.subplots(figsize=(8.5, 4.4))
    for fname, t, ls in (("ou7b-H13enh-prod.protocol.t2p0.txt", "2.0 s (arc at x = 11.6)", "--"),
                         ("ou7b-H13enh-prod.protocol.t3p614.txt", "3.614 s (arc at x = 25)", "-")):
        d, fin = protocol_curve(fname)
        ax.plot(d[:, 0], d[:, 1], color=OURS, ls=ls, label=f"ours at {t}")
    ax.axhline(PEN["photo"], color=EXP, lw=1.2); ax.text(-5, PEN["photo"] + 0.05, "macrograph 2.80 (lower bound)", fontsize=9)
    ax.axhline(PEN["ou"], color=OU, lw=1.2); ax.text(-5, PEN["ou"] + 0.05, "Ou computed 3.12", fontsize=9, color=EXP)
    ax.axvspan(9.0, 11.0, color="#f2f2f2", zorder=0); ax.text(10, 0.35, "midpoint\nwindow", ha="center", fontsize=9, color=INK2)
    ax.axvspan(2.5, 4.0, color="#f2f2f2", zorder=0); ax.text(3.25, 0.35, "2.0 s\nwindow", ha="center", fontsize=9, color=INK2)
    ax.set_xlim(-5.5, 25); ax.set_ylim(0, 4.0)
    ax.set_xlabel("x along the track (mm); torch starts at x = −5"); ax.set_ylabel("penetration, peak T ≥ 1585 K (mm)")
    ax.legend(loc="lower right", fontsize=9.5)
    ax.set_title("Penetration keeps growing along the track (4 mm plate, almost no heat loss)", fontsize=11, loc="left")
    fig.savefig(os.path.join(OUT, "fig4_penetration_along_bead.png")); plt.close(fig)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    fig1(); fig3(); fig4(); fig2()
    print("wrote", sorted(os.listdir(OUT)))
