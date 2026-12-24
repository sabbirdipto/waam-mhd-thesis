"""deposit_ax.py CASE:TIME[:TL] ... -- live deposit section A(x), crown, outer deposit width (z=+0.25, alpha>0.5 extent) and liquid
state per x-plane, plus deposit volume vs wire volume fed. Read-only. (2026-12-24)"""
import sys,re,gzip,os,numpy as np
def rd(p,vec=False):
    s=open(p).read() if os.path.exists(p) else gzip.open(p+'.gz','rt').read()
    m=re.search(r'nonuniform\s+List<(\w+)>\s*\n?(\d+)\s*\n?\(',s); n=int(m[2]); b=s[m.end():]
    if m[1]=='vector': return np.array(b[:b.index('\n)')].replace('(',' ').replace(')',' ').split(),float).reshape(n,3)
    return np.array(b.split(')')[0].split(),float)
for a in sys.argv[1:]:
    c,t,*r=a.split(':'); TL=float(r[0]) if r else 1623.15
    C=rd(f'{c}/0/C')*1e3; V=rd(f'{c}/0/V')*1e9; al=rd(f'{c}/{t}/alpha.metal'); T=rd(f'{c}/{t}/T'); U=rd(f'{c}/{t}/U')
    x,y,z=C.T; xs=np.unique(np.round(x,3)); dep=z>0
    arc=-5+8.3*float(t); fed=109.394*float(t)
    print(f'== {c} t={t} arc x={arc:.2f}  metal above plate {(al*V)[dep].sum():.1f} mm3, wire fed {fed:.1f} mm3; top z of metal {z[al>.5].max():.2f}')
    liq=(al>.5)&(T>=TL); print(f'   liquid x {x[liq].min():.2f}..{x[liq].max():.2f} mm, y {y[liq].min():.2f}..{y[liq].max():.2f}, mean Ux {U[liq,0].mean():+.3f} m/s')
    for lo in range(-12,18,2):
        s=dep&(x>lo)&(x<lo+2); k=al>.5; g=s&k
        if not g.any(): continue
        col={}
        w=y[g&(np.abs(z-.25)<.01)]
        h=z[g].max()+.25
        print(f'   x {lo:+3d}..{lo+2:+3d}  A {(al*V)[s].sum()/2:6.2f} mm2  top {h:4.2f}  y {w.min() if len(w) else 0:+.2f}..{w.max() if len(w) else 0:+.2f}  liquid cells {int((liq&(x>lo)&(x<lo+2)).sum()):4d}')
