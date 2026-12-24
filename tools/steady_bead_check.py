"""steady_bead_check.py LABEL=CASE:TIME ... -- is the bead steady, and where does the metal go? Read-only. (2026-12-24)
Per case/time: pool (T>=TL) and mushy (T>=TS) rear distance behind the arc, liquid volume, centroid LAG of the net added metal behind
the centroid of an evenly laid bead (x0..arc; 0 = none drained), gouge (gas volume below z=0) and lowest metal surface, end-heavy
ratio A(near start)/A(1/3 of the way behind the arc), and the net backward metal flux (mm3/s, alpha*Ux in the arc-fixed plate frame) at the
plane 4 mm behind the arc split into liquid and mushy metal, with the wire feed rate for scale. TL/TS read from the metal block."""
import sys,re,gzip,os,numpy as np
def rd(p):
    s=open(p).read() if os.path.exists(p) else gzip.open(p+'.gz','rt').read()
    m=re.search(r'nonuniform\s+List<(\w+)>\s*\n?(\d+)\s*\n?\(',s); n=int(m[2]); b=s[m.end():]
    if m[1]=='vector': return np.array(b[:b.index('\n)')].replace('(',' ').replace(')',' ').split(),float).reshape(n,3)
    return np.array(b.split(')')[0].split(),float)
print(f"{'case':22s} {'t':>4s} | {'pool':>5s} {'mush':>5s} mm behind arc | {'Vliq':>5s} mm3 {'Tliq':>5s} K | {'lag':>5s} mm | {'gouge':>5s} mm3 {'zmin':>5s} | {'Umax':>5s} {'<Ux>':>7s} m/s | flux4 liq/mush mm3/s | crown A(-3) A(arc-6)")
for a in sys.argv[1:]:
    lab,r=a.split('='); c,t=r.rsplit(':',1); tp=open(f'{c}/constant/transportProperties').read()
    TS=float(re.search(r'\n\s*Tsolidus\s+([\d.]+)',tp)[1]); TL=float(re.search(r'\n\s*Tliquidus\s+([\d.]+)',tp)[1])
    C=rd(f'{c}/0/C')*1e3; V=rd(f'{c}/0/V')*1e9; al=rd(f'{c}/{t}/alpha.metal'); T=rd(f'{c}/{t}/T'); U=rd(f'{c}/{t}/U'); x,y,z=C.T
    arc=-5+8.3*float(t); m=al>.5; L=m&(T>=TL); M=m&(T>=TS)&(T<TL)
    n=np.where(z>0,al*V,-(1-al)*V); lag=(-5+arc)/2-(n*x).sum()/n.sum()
    # remove droplet in flight influence: negligible (<3 mm3)
    void=((1-al)*V)[z<0]; vz=(z<0)&(al<.5); zmin=z[vz].min()-.25 if vz.any() else 0.
    f=lambda s:-(al*U[:,0]*1e3*V)[s&(np.abs(x-(arc-4))<1)].sum()/2.0
    A=lambda X:(al*V)[(z>0)&(np.abs(x-X)<1)].sum()/2
    Um=np.linalg.norm(U[L],axis=1).max()
    k=(z>0)&m&(np.abs(y)<.3)
    print(f"{lab:22s} {t:>4s} | {arc-x[L].min():5.1f} {arc-x[L|M].min():5.1f}               | {(al*V)[L].sum():5.0f}     {np.average(T[L],weights=V[L]):5.0f}   | {lag:5.2f}    | {void.sum():5.1f}     {zmin:5.2f} | {Um:5.2f} {np.average(U[L,0],weights=V[L]):+7.4f}     | {f(L):6.0f} {f(M):6.0f}        | {z[k&(x<arc-3)].max()+.25 if (k&(x<arc-3)).any() else 0:4.2f} {A(-3):5.1f} {A(arc-6):5.1f}")
