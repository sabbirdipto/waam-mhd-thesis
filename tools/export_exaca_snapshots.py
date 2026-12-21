#!/usr/bin/env python3
"""export_exaca_snapshots.py -- ExaCA thermal-history input from a case's SAVED FIELDS
(user 2026-12-21, option A: H13 production for the thesis partner).

    cd cases/ou-steel/ou7b-H13enh-rb2-prod && python3 ~/thesis/tools/export_exaca_snapshots.py [--out DIR]

WHY. tools/export_exaca.py needs postProcessing/exacaRecorder events (a per-time-step
recorder). No steel run carried that recorder, so this tool rebuilds the same quantities
from the written time directories instead. It is an APPROXIMATION whose accuracy is set
by the write interval, and every event carries its bracketing interval so the user can
filter on it.

Definitions (same as the exacaRecorder, case/00-tutorials/waam-arc-01-E1-exaca, but with
the CASE's own liquidus read from constant/transportProperties, metal block):
  liquid metal   alpha.metal > 0.5 and T >= TL
  tm  melt time   upward TL crossing, linear in time between the two bracketing writes;
                  if the metal ARRIVED molten (alpha <= 0.5 at the earlier write), the
                  midpoint of the bracket
  tl  liquidus    downward TL crossing, linear between the bracketing writes. Confirmed
                  only once T has fallen below TL - 10 K before rising above TL again
                  (the recorder's rule: a shallow dip that re-melts is not solidification)
  cr  cooling     10 K / (t10 - tl), t10 = the TL - 10 K crossing, linear between its own
                  bracketing writes: the recorder's definition. (A one-bracket slope was tried
                  first and rejected: flow-driven wobble of a few K around TL made it 845 K/s on
                  a cell whose 10 K window gives ~1e2; 2026-12-21.)
  G   gradient    |grad T| (central differences on the uniform lattice, one-sided at its
                  edge), linear in time to tl [K/m];  R = cr / G [m/s]
  metal leaving a cell (alpha <= 0.5) drops its open event; a cell still liquid at the
  last write has no tl and is NOT exported (counted).
Only the uniform 0.5 mm core (V = 0.125 mm3, centres on the (k + 1/2) 0.5 mm lattice) is
exported: ExaCA reads a regular grid.

Writes <out>/exaca_<case>.csv          x,y,z,tm,tl,cr   (m, s, K/s), every event
       <out>/exaca_<case>_fine.csv     same, only events whose tl AND TL-10 brackets <= --fine (0.02 s)
       <out>/gr_<case>.csv             x,y,z,tm,tl,cr,G,R,dt_tm,dt_tl,dt_cr (bracket widths, s)
       <out>/summary.txt               counts and the per-x coverage table
"""
import argparse, os, re, sys
import numpy as np

H = 0.5e-3


def rd(path, ncell=None):
    import gzip
    s = open(path).read() if os.path.exists(path) else gzip.open(path + ".gz", "rt").read()
    m = re.search(r"internalField\s+nonuniform\s+List<(\w+)>\s*\n?(\d+)\s*\n?\(", s)
    if not m:
        m2 = re.search(r"internalField\s+uniform\s+([0-9.eE+-]+);", s)
        if m2 and ncell:
            return np.full(ncell, float(m2.group(1)))
        sys.exit(f"{path}: internalField not readable")
    n = int(m.group(2)); body = s[m.end():]
    if m.group(1) == "vector":
        arr = re.findall(r"\(([^()]*)\)", body[:n * 80 + 100])[:n]
        return np.array([[float(v) for v in a.split()] for a in arr])
    return np.array(body.split(")")[0].split(), float)[:n]


def metal_temps():
    s = open("constant/transportProperties").read()
    m = re.search(r"\bmetal\s*\{(.*?)\n\s*\}", s, re.S)
    blk = m.group(1) if m else s
    ts = float(re.search(r"Tsolidus\s+([0-9.eE+-]+)", blk).group(1))
    tl = float(re.search(r"Tliquidus\s+([0-9.eE+-]+)", blk).group(1))
    return ts, tl


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out")
    ap.add_argument("--fine", type=float, default=0.0201, help="max tl and TL-10 brackets for the _fine file [s]")
    a = ap.parse_args()
    case = os.path.basename(os.getcwd())
    out = a.out or os.path.expanduser(f"~/thesis/results/exaca_{case}")
    TS, TL = metal_temps()

    times = sorted((d for d in os.listdir(".") if re.fullmatch(r"\d+(\.\d+)?(e-?\d+)?", d) and d != "0"
                    and (os.path.exists(f"{d}/T") or os.path.exists(f"{d}/T.gz"))), key=float)
    tv = np.array([0.0] + [float(t) for t in times])
    C = rd("0/C"); V = rd("0/V")
    core = (np.abs(V - H**3) < 1e-3 * H**3) & np.all(
        np.abs((C / H - 0.5) - np.round(C / H - 0.5)) < 1e-4, axis=1)
    ci = np.where(core)[0]
    I = np.round(C[ci] / H - 0.5).astype(int); I -= I.min(axis=0)
    shape = I.max(axis=0) + 1
    if np.prod(shape) != len(ci):
        sys.exit(f"core is not a full box: {len(ci)} cells vs {shape}")
    lin = np.ravel_multi_index(I.T, shape)
    order = np.argsort(lin)            # core cells in box order
    ci = ci[order]; Xc = C[ci]
    n = len(ci)
    print(f"  {case}: TS {TS:g} TL {TL:g} K; {len(times)} writes {times[0]}..{times[-1]}; core {n} cells {tuple(shape)}")

    def grad_mag(T):
        g = np.gradient(T.reshape(shape), H, edge_order=1)
        return np.sqrt(sum(gi**2 for gi in g)).ravel()

    # time 0: the initial state (all solid, 300 K); read from 0/ if present
    T_prev = rd("0/T", len(V))[ci]; A_prev = rd("0/alpha.metal", len(V))[ci]; G_prev = grad_mag(T_prev)
    liq = (A_prev > 0.5) & (T_prev >= TL)
    if liq.any():
        sys.exit("cells are liquid metal at t = 0")
    open_tm = np.full(n, np.nan); open_dtm = np.full(n, np.nan)
    pend = np.zeros(n, bool)        # crossed below TL, not yet confirmed below TL - 10
    pend_tl = np.full(n, np.nan); pend_G = np.full(n, np.nan); pend_dt = np.full(n, np.nan)
    ev = []                          # (cell, tm, tl, cr, G, dt_tm, dt_tl, dt_cr)
    dropped_leave = 0; dropped_z = []; dropped_c = set()
    for k, t in enumerate(times, start=1):
        t0, t1 = tv[k - 1], tv[k]; dt = t1 - t0
        T = rd(f"{t}/T")[ci]; A = rd(f"{t}/alpha.metal")[ci]; G = grad_mag(T)
        metal = A > 0.5
        L = metal & (T >= TL)
        # metal left: drop open/pending events
        gone = ~metal & (~np.isnan(open_tm))
        dropped_leave += int(gone.sum()); dropped_z.extend((Xc[gone, 2] * 1e3).tolist()); dropped_c.update(np.where(gone)[0].tolist())
        open_tm[gone] = np.nan; pend[gone] = False
        # pending confirmations: below TL - 10 -> commit; back above TL -> cancel (re-melt)
        conf = pend & metal & (T < TL - 10.0)
        canc = pend & L
        for c in np.where(conf)[0]:
            t10 = t0 + (T_prev[c] - (TL - 10.0)) / (T_prev[c] - T[c]) * dt
            ev.append((c, open_tm[c], pend_tl[c], 10.0 / (t10 - pend_tl[c]), pend_G[c], open_dtm[c], pend_dt[c], dt))
        open_tm[conf] = np.nan; pend[conf] = False; pend[canc] = False
        # new melts
        was_liq = (~np.isnan(open_tm)) & ~pend
        new = L & np.isnan(open_tm)
        inplace = new & (A_prev > 0.5)
        f = np.clip((TL - T_prev) / np.where(T - T_prev == 0, 1, T - T_prev), 0, 1)
        open_tm[inplace] = t0 + f[inplace] * dt
        arr = new & ~inplace
        open_tm[arr] = t0 + 0.5 * dt
        open_dtm[new] = dt
        # downward crossings of open, liquid-at-t0 cells
        down = was_liq & metal & (T < TL)
        if down.any():
            f = (T_prev[down] - TL) / (T_prev[down] - T[down])
            tl = t0 + f * dt
            t10 = t0 + (T_prev[down] - (TL - 10.0)) / (T_prev[down] - T[down]) * dt
            cr = 10.0 / (t10 - tl)
            Gt = G_prev[down] + f * (G[down] - G_prev[down])
            idx = np.where(down)[0]
            imm = T[down] < TL - 10.0          # confirmed at once
            for j, c in enumerate(idx):
                if imm[j]:
                    ev.append((c, open_tm[c], tl[j], cr[j], Gt[j], open_dtm[c], dt, dt))
                    open_tm[c] = np.nan
                else:
                    pend[c] = True; pend_tl[c] = tl[j]; pend_G[c] = Gt[j]; pend_dt[c] = dt
        T_prev, A_prev, G_prev = T, A, G
    still = int(((~np.isnan(open_tm)) & ~pend).sum()); pend_end = int(pend.sum())
    # a pending event at the end (below TL but not yet TL - 10) is still committed? No:
    # unconfirmed = not exported, counted.
    ev = np.array(ev, float)
    cell = ev[:, 0].astype(int)
    X = Xc[cell]
    tm, tl, cr, G, dtm, dtl, dcr = ev[:, 1], ev[:, 2], ev[:, 3], ev[:, 4], ev[:, 5], ev[:, 6], ev[:, 7]
    R = cr / np.where(G > 0, G, np.nan)
    srt = np.lexsort((tm, X[:, 0], X[:, 1], X[:, 2]))
    X, tm, tl, cr, G, R, dtm, dtl, dcr = X[srt], tm[srt], tl[srt], cr[srt], G[srt], R[srt], dtm[srt], dtl[srt], dcr[srt]
    bad = ~(tm < tl)
    if bad.any():
        sys.exit(f"{bad.sum()} events with tm >= tl")
    os.makedirs(out, exist_ok=True)
    fine = (dtl <= a.fine) & (dcr <= a.fine)
    hdr6 = "x,y,z,tm,tl,cr"
    np.savetxt(f"{out}/exaca_{case}.csv", np.c_[X, tm, tl, cr], delimiter=",", header=hdr6, comments="",
               fmt=["%.6e"] * 3 + ["%.6f", "%.6f", "%.4e"])
    np.savetxt(f"{out}/exaca_{case}_fine.csv", np.c_[X, tm, tl, cr][fine], delimiter=",", header=hdr6,
               comments="", fmt=["%.6e"] * 3 + ["%.6f", "%.6f", "%.4e"])
    np.savetxt(f"{out}/gr_{case}.csv", np.c_[X, tm, tl, cr, G, R, dtm, dtl, dcr], delimiter=",",
               header="x,y,z,tm,tl,cr,G,R,dt_tm,dt_tl,dt_cr", comments="",
               fmt=["%.6e"] * 3 + ["%.6f", "%.6f", "%.4e", "%.4e", "%.4e", "%.4f", "%.4f", "%.4f"])
    lines = [f"case {case}; TS {TS:g} K, TL {TL:g} K; writes {len(times)} ({times[0]}..{times[-1]} s)",
             f"uniform core {n} cells, box {tuple(int(s) for s in shape)} at 0.5 mm, "
             f"x {Xc[:,0].min()*1e3:.2f}..{Xc[:,0].max()*1e3:.2f}, y {Xc[:,1].min()*1e3:.2f}..{Xc[:,1].max()*1e3:.2f}, "
             f"z {Xc[:,2].min()*1e3:.2f}..{Xc[:,2].max()*1e3:.2f} mm (cell centres)",
             f"events exported {len(tm)} in {len(np.unique(X, axis=0))} cells; fine (tl AND TL-10 brackets <= {a.fine:g} s) {int(fine.sum())}",
             f"not exported: still liquid at the last write {still}; below TL but not yet TL-10 at the last write {pend_end}; "
             f"dropped because the metal left the cell {dropped_leave}",
             f"cr K/s: median {np.median(cr):.4g} (fine {np.median(cr[fine]) if fine.any() else float('nan'):.4g}); "
             f"G K/m median {np.nanmedian(G):.4g}; R m/s median {np.nanmedian(R):.4g}",
             f"cells with a dropped event and NO exported event (ExaCA sees them as never melted): "
             f"{len(dropped_c - set(cell.tolist()))} of {len(dropped_c)}; of those, metal (alpha > 0.5) at the last write: "
             f"{int(np.sum(A_prev[list(dropped_c - set(cell.tolist()))] > 0.5))}",
             "dropped (metal left) by cell-centre z mm: " + ", ".join(
                 f"{zv:g}: {int(np.sum(np.isclose(dropped_z, zv)))}" for zv in sorted(set(np.round(dropped_z, 2)))),
             "", "per-x coverage (plane centre mm: events, fine events, median tl s, median cr K/s)"]
    for xv in np.unique(np.round(X[:, 0] * 1e3, 2)):
        s = np.abs(X[:, 0] * 1e3 - xv) < 1e-3
        lines.append(f"  {xv:7.2f}  {int(s.sum()):5d} {int((s & fine).sum()):5d}  {np.median(tl[s]):.3f}  {np.median(cr[s]):.4g}")
    open(f"{out}/summary.txt", "w").write("\n".join(lines) + "\n")
    print("\n".join(lines[:6]))
    print(f"  -> {out}")


if __name__ == "__main__":
    main()
