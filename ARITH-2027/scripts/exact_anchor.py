"""Tests of the dyadic unit-vector obstruction and the two-sided scale argument."""
from pathlib import Path
from fractions import Fraction as F
import numpy as np
import json,math
import sympy as sp
def counts():
    words=np.arange(65536,dtype='uint16').view('float16')
    words=words[np.isfinite(words)].astype('d')
    assert len(words)==63488
    scaled=words*(2**24)
    assert np.all(scaled==np.floor(scaled))
    ticks=[int(y) for y in scaled]
    radius=1<<48
    table={}
    for i,z in enumerate(ticks):table.setdefault(z*z,[]).append(i)
    exact=[(i,j) for i,v in enumerate(ticks) for j in table.get(radius-v*v,[])]
    assert len(exact)==8 # zero has two bit patterns
    axes=sorted(set((ticks[i],ticks[j]) for i,j in exact))
    assert len(axes)==4 and all(min(abs(v),abs(w))==0 for v,w in axes)
    # Exact norm squared correctly rounded once to binary32. Both halfway points round to one.
    import bisect
    q=sorted(v*v for v in ticks)
    n=sum(bisect.bisect_right(q,radius+(1<<24)-a)-bisect.bisect_left(q,radius-(1<<23)-a) for a in q)
    assert np.float32(1.+2.**-28)==1. and n>8
    return dict(total=len(words)**2,n_exact=len(exact),vectors=[[x/2**24,y/2**24] for x,y in axes],unit_after_round=n)
def finite_separation():
    import bisect
    # Scale the binary16 lattice by 2^24, all subsequent arithmetic is integral.
    R=1<<24; unit=R*R; u=F(1,2048)
    # Integer construction directly from signless binary16 fields, excludes Inf/NaN.
    def tick(n):
        exp,frac=divmod(n,1024)
        return frac if not exp else (1024+frac)<<(exp-1)
    t=[tick(n) for n in range(0x7c00)]
    sq=[x*x for x in t]
    signed=[-x for x in t[:0:-1]]+t
    anchors=[]
    for i,a in enumerate(t):
        start=bisect.bisect_left(sq,unit-R//2-a*a)
        stop=min(i+1,bisect.bisect_right(sq,unit+R-a*a))
        for b in t[start:stop]:anchors.append((a,b))
    assert max(b for a,b in anchors if a==R)==1<<12
    oblique=[(a,b) for a,b in anchors if a!=R]
    assert oblique==[(127*R//128,511*R//4096),(511*R//512,2047*R//32768)]
    # Intersect the projection slab |ap+bq-y|<=2^-24 and the norm shell.
    Y=9*R//8; gap=17*R//(8*(1<<12))
    rows=[]
    for a,b in oblique:
        candidates=[p for p in signed if abs(p*R-Y*a)<=gap*R]
        witness=[]
        for p in candidates:
            # Exact interval for the other coordinate via signed integer division.
            lo=-((a*p-Y*R+R)//b);hi=(Y*R+R-a*p)//b
            for q in signed[bisect.bisect_left(signed,lo):bisect.bisect_right(signed,hi)]:
                if abs(p*p+q*q-Y*Y)<=R:
                    witness.append((p,q))
        assert not witness
        rows.append(dict(p=str(F(a,R)),q=str(F(b,R)),residual=str(F(a*a+b*b-unit,unit)),
                         p_candidates=[str(F(i,R)) for i in candidates],feasible=len(witness)))
    # Suppose the maximum error is < u. Bound |F_2(z)| at the channel midpoint.
    z=1+u;h=F(1,R)
    assert z*z+u<2 and z-u>=1
    assert (1+2*z)*(u+h)+z*z*h<F(1,25)**2
    assert F(1,25)+z*u/2<F(41,1000)
    assert u-u*F(41,2000)-h>F(97,100)*u
    return dict(ordered_nonnegative_anchors=len(anchors),first_below_one=rows,
        imposed_values=['1','9/8','81/64'],absolute_lower=str(F(97,100)*u))
def constants():
    # Let z=sqrt(u), eps <= C*z**3, rho <= z**3/128.
    # If C*z <= 1/64 and z<=1/4, use the following uniform relaxations.
    z=F(1,4);u=z*z; eou=F(1,64);rou=z/128;e=u*eou
    assert (1-e)*(F(1,2)-rou)-3*eou>=F(1,3)
    assert 8*(eou+rou)<1
    # If z is smaller still, C*z <= 1/256, all the coordinates lie in [1/2,5/2].
    eou=F(1,256);e=u*eou
    shift=(3*e+30*eou)/(1-e)
    gap=60*eou/(1-e)
    assert shift+gap<F(1,2)
    x,y,dx,dy,lam,s=sp.symbols('x y dx dy lam s')
    a=1-1/lam
    H=x+dx;P=a*y+dy
    T=lam*(x-a*H)/s;V=s*(y-P)
    assert sp.simplify(H*P+T*V-x*y-lam*dx*dy)==0
    assert sp.simplify(T*s-x+(lam-1)*dx)==0
    assert sp.simplify(V/s-y/lam+dy)==0
    assert sp.expand(63*(x+dx)*(y+dy)+(x-63*dx)*(y-63*dy)-64*(x*y+63*dx*dy))==0
    return dict(minor_threshold='C*sqrt(u)<=1/256',max_distance=str(shift+gap),verified_identities=4)
if __name__=='__main__':
    p=Path('results/theory')
    p.mkdir(parents=True,exist_ok=True)
    data=dict(**counts(),**constants(),rounded=finite_separation())
    (p/'exact_anchor.json').write_text(json.dumps(data,indent=1))
    print(data)
