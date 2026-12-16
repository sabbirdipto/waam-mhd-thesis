#!/usr/bin/env python3
"""Write a MANUAL decomposition that keeps every (x, y) column whole on one rank.

Why (2026-12-13, sec. 23.22): the cavity source and the time-averaged droplet
mass scan each column bottom-to-top on ONE processor (createFields.H refuses
split columns). method simple, n (N 1 1), sorts cells by x and cuts them into
N equal COUNTS. On the 112 x 50 x 32 MESH_V2 at N = 6 each cut is 29,866.7
cells, i.e. 18.67 x-slabs of 1,600, so the cuts fall mid-slab and split
columns. (At N = 8, 14 whole slabs each, which is why the cloud cavity runs
worked.) This file assigns whole x-slabs, as evenly as the slab count allows
(112 over 6 = 19,19,19,19,18,18).

Usage: slab_decomposition.py CASE NPROC
  reads   CASE/0/Cx (postProcess -func writeCellCentres)
  writes  CASE/constant/cellDecomposition (labelList, one rank per cell)
  prints  the decomposeParDict lines to use (method manual).
"""
import re
import sys
from pathlib import Path

import numpy as np

case, nproc = Path(sys.argv[1]), int(sys.argv[2])
txt = (case/"0"/"Cx").read_text()
m = re.search(r"internalField\s+nonuniform\s+List<scalar>\s*(\d+)\s*\(", txt)
n = int(m.group(1))
x = np.array(txt[m.end():].split(")")[0].split(), float)
assert len(x) == n, (len(x), n)
xr = np.round(x, 9)
ux = np.unique(xr)
ns = len(ux)
base, extra = divmod(ns, nproc)
counts = [base + (1 if r < extra else 0) for r in range(nproc)]
slab_rank = np.repeat(np.arange(nproc), counts)
rank = slab_rank[np.searchsorted(ux, xr)]
per = np.bincount(rank, minlength=nproc)
# every column whole: all cells sharing (x, y) on one rank, by construction
out = case/"constant"/"cellDecomposition"
with open(out, "w") as f:
    f.write("FoamFile\n{\n    version 2.0;\n    format ascii;\n    class labelList;\n"
            "    location \"constant\";\n    object cellDecomposition;\n}\n\n")
    f.write(f"{n}\n(\n")
    f.write("\n".join(str(int(r)) for r in rank))
    f.write("\n)\n")
print(f"{n} cells, {ns} x-slabs -> slabs per rank {counts}, cells per rank {per.tolist()}, "
      f"imbalance {per.max()/per.mean() - 1:+.2%}")
print(f"wrote {out}")
print("decomposeParDict:  numberOfSubdomains %d;  method manual;  coeffs { dataFile \"cellDecomposition\"; }" % nproc)
