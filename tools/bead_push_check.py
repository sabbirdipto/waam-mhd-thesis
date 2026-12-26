import re,numpy as np
from concurrent.futures import ProcessPoolExecutor as P
B='/home/sabbirdipto/thesis/cases/ou-steel/yu26-IN625-eta0p77-rb2-p3-'
def r(p):
    b=open(p).read(); m=re.search(r'internalField\s+nonuniform List<(\w+)>\s*\d+\s*\(',b); e=b.index('\n)',m.end())
    a=np.array(b[m.end():e].replace('(',' ').replace(')',' ').split(),float); return a.reshape(-1,3) if m[1]=='vector' else a
def job(a):
    c,t=a; al=r(f'{B}{c}/{t}/alpha.metal'); C=r(B+'exaca/0/C')*1e3; k=(C[:,2]>0)&(C[:,2]<5)
    x,y,z=[np.round(C[k,i],4) for i in range(3)]; X,ix=np.unique(x,return_inverse=True);Y,iy=np.unique(y,return_inverse=True)
    h=np.zeros((len(X),len(Y))); np.add.at(h,(ix,iy),al[k]*.5)
    dy=np.gradient(Y); return X,h.max(1),h@dy,((h>.2)*dy).sum(1)
with P(4) as e: R=list(e.map(job,[(c,t) for t in('1.8','1.9','2') for c in('exaca','By8mT-exaca')]))
for n,t in enumerate(('1.8','1.9','2')):
    (X,ho,Ao,wo),(_,hn,An,wn)=R[2*n],R[2*n+1]
    for lab,a,b in(('tail  x -5..-2',-5,-2),('mid   x -2..+2',-2,2),('front x +2..+8',2,8)):
        m=(X>a)&(X<b); f=lambda q:q[m].mean()
        print(t,lab,f'height {f(ho):.2f}->{f(hn):.2f} ({100*(f(hn)/f(ho)-1):+.1f}%) lower in {(hn<ho)[m].sum()}/{m.sum()} | width {f(wo):.2f}->{f(wn):.2f} | area {f(Ao):.2f}->{f(An):.2f} ({100*(f(An)/f(Ao)-1):+.1f}%)')
