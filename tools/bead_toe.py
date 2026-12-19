# tools/bead_toe.py CASE TIME X1,X2,...  (2026-12-19, user: "measure bead width at the surface"). Live alpha at TIME, no envelope.
# bead (deposit) width at the plate surface: (1) alpha=0.5 crossing in the first cell row above z=0 (centres z=+0.25),
# (2) extent where deposit height h(y) = sum(alpha dz, z>0) exceeds 0.1 / 0.2 mm; per x-plane, live field at time t
import sys, re, numpy as np
case, t, xs = sys.argv[1], sys.argv[2], [float(v) for v in sys.argv[3].split(',')]
def rd(path):
    s = open(path).read()
    m = re.search(r'internalField\s+nonuniform\s+List<(\w+)>\s*\n?(\d+)\s*\n?\(', s)
    n = int(m.group(2)); body = s[m.end():]
    if m.group(1) == 'vector':
        arr = re.findall(r'\(([^()]*)\)', body[:n*80+100])[:n]
        return np.array([[float(v) for v in a.split()] for a in arr])
    return np.array(body.split(')')[0].split(), float)[:n]
C = rd(f'{case}/0/C')*1e3; A = rd(f'{case}/{t}/alpha.metal')
x, y, z = C[:,0], C[:,1], C[:,2]
zs = np.unique(np.round(z,4)); zc = zs[zs>0]; dzc = np.diff(np.r_[0, (zc[:-1]+zc[1:])/2, zc[-1]+(zc[-1]-zc[-2])/2])
def cross(ys, f, lev):
    j = int(np.argmax(f))
    if f[j] < lev: return 0.0
    def edge(d):
        k = j
        while 0 <= k+d < len(ys) and f[k+d] >= lev: k += d
        if not (0 <= k+d < len(ys)): return ys[k]
        return ys[k] + (f[k]-lev)/(f[k]-f[k+d])*(ys[k+d]-ys[k])
    return edge(1) - edge(-1)
rows = []
for X in xs:
    sel = np.abs(x-X) < 0.01
    ys = np.unique(np.round(y[sel],4))
    a1 = np.array([A[sel & (np.abs(y-yy)<1e-3) & (np.abs(z-zc[0])<1e-3)][0] for yy in ys])
    h = np.zeros(len(ys))
    for zi, dz in zip(zc, dzc):
        h += np.array([A[sel & (np.abs(y-yy)<1e-3) & (np.abs(z-zi)<1e-3)][0] for yy in ys])*dz
    rows.append((X, cross(ys,a1,0.5), cross(ys,h,0.1), cross(ys,h,0.2), h.max()))
for r in rows: print(f"  x {r[0]:6.2f}  toe(alpha 0.5, z+0.25) {r[1]:6.3f}  h>0.1 {r[2]:6.3f}  h>0.2 {r[3]:6.3f}  crown {r[4]:5.3f}")
m = np.mean([r[1:] for r in rows], axis=0)
print(f"  MEAN       toe(alpha 0.5, z+0.25) {m[0]:6.3f}  h>0.1 {m[1]:6.3f}  h>0.2 {m[2]:6.3f}  crown {m[3]:5.3f}")
