#!/usr/bin/env python3
"""Chart data for the Dec 2026 progress deck -> docs/report/progress-2026-12/chart-data.json

    python3 tools/report_chart_data.py

The deck (tools/make_progress_deck.py) draws every chart as a NATIVE, editable PowerPoint chart from this
file, so the deck can be rebuilt from the repo alone (the case data under cases/ is not committed).

  section      production at 3.614 s, bead midpoint planes x = 9.25-10.75 averaged: contour polylines of the
               peak-temperature envelope at 1585 K (fused boundary) and 1725 K (liquidus), and of the live
               metal fraction 0.5 (deposit outline). Contours via matplotlib (data only, nothing drawn).
  widths       setup doc sec. 25.2 table: z, macrograph, Ou computed, ours (mm)
  penetration  1585 K depth envelope per x-plane at 2.0 s and 3.614 s (results/*protocol.t2p0.txt, .t3p614.txt)
"""
import json, os, re, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from report_figs_progress import section, W, PEN, protocol_curve   # same readers as the PNG figures

OUT = os.path.join(ROOT, "docs/report/progress-2026-12/chart-data.json")


def segs(Y, Z, F, level):
    cs = plt.contour(Y, Z, F, levels=[level])
    out = [[[round(float(x), 4), round(float(y), 4)] for x, y in seg] for seg in cs.allsegs[0] if len(seg) > 1]
    plt.close("all")
    return out


def main():
    ys, zs, Tg, Ag, t = section(3.614, (9.25, 9.75, 10.25, 10.75))
    Y, Z = np.meshgrid(ys, zs)
    Tm = np.where(Ag > 0.5, Tg, np.nan)
    data = {
        "section": {"t": t, "planes": [9.25, 9.75, 10.25, 10.75],
                    "fused_1585": segs(Y, Z, Tm, 1585.0), "liquidus_1725": segs(Y, Z, Tm, 1725.0),
                    "deposit_alpha05": segs(Y, Z, Ag, 0.5)},
        "widths": [{"z": z, "photo": ph, "ou": ou, "ours": ours} for z, ph, ou, ours in W],
        "penetration_depths": PEN,
        "penetration": {},
    }
    for key, fname in (("t2p0", "ou7b-H13enh-prod.protocol.t2p0.txt"), ("t3p614", "ou7b-H13enh-prod.protocol.t3p614.txt")):
        d, fin = protocol_curve(fname)
        data["penetration"][key] = [[float(x), float(v)] for x, v in d]
    with open(OUT, "w") as fh:
        json.dump(data, fh, indent=1)
    s = data["section"]
    print(f"wrote {OUT}: contours fused {len(s['fused_1585'])} seg, liquidus {len(s['liquidus_1725'])}, "
          f"deposit {len(s['deposit_alpha05'])}; penetration {len(data['penetration']['t2p0'])}/{len(data['penetration']['t3p614'])} planes")


if __name__ == "__main__":
    main()
