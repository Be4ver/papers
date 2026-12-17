"""Extrema over all [1,2] binary32 pairs, for exact weighted sums of two products.
The encoder itself uses explicitly rounded NumPy binary32/16 operations.
Hull comparisons use Python integers. No floating point comparisons of objective values.
"""
from pathlib import Path
import csv,hashlib,sys,math,time
import numpy as np
from fractions import Fraction
N=1<<23
def coeffs():
    yield 'rot128',127/128,128/math.sqrt(255)
    for lam in (4,8,16,32,64,86,128,256,512):
        yield 'L'+str(lam),math.sqrt(1-1/lam),math.sqrt(lam)
    for den in (16,32,64,256,512):
        a=1-1/den
        yield 'a'+str(den),a,1/math.sqrt(1-a*a)
    yield 'W64',1.,64.
def encode(x,spec):
    name,a,inv=spec
    a=np.float32(a)
    iv=np.float32(inv)
    p=(a*x).astype('e')
    hi=p.astype('f')
    t=(x-a*hi)*iv
    if name.startswith('W'):
        assert 4<=inv<=512 and int(inv)==inv and a==1
        t=t+hi
    q=t.astype('e')
    return p,q
def turn(a,b,c):
    x,y,z=a
    return (b[0]*z-x*b[2])*(c[1]*z-y*c[2])-(b[1]*z-y*b[2])*(c[0]*z-x*c[2])
def hull(pts):
    # Binary64 sorting is exact in order here. Ratios in (0,3), denominators
    # <=2^24. Unequal keys differ by >=2^-48. Ties broken by the second ratio.
    pts.sort(key=lambda x:(x[0]/x[2],x[1]/x[2]))
    h=[]
    for x in pts:
        if h and h[-1][0]*x[2]==x[0]*h[-1][2]:continue
        while len(h)>1 and turn(h[-2],h[-1],x)<=0:h.pop()
        h.append(x)
    return h
def ratio(a,b,w):
    n=(w*a[0]*b[0]+a[1]*b[1])
    d=a[2]*b[2]*(w+1 if w!=1 else 1)
    return n-d,d
def both(p,q,nums,w,small=False):
    # Consecutive duplicate (p,q) codes. First x suffices for positive
    # maximum, last x for minimum. All components are positive.
    assert p.min()>0 and q.min()>0
    edges=1+np.nonzero((p[:-1]!=p[1:])|(q[:-1]!=q[1:]))[0]
    lo=np.r_[0,edges]
    hi=np.r_[edges-1,len(p)-1]
    assert np.array_equal(p[lo],p[hi]) and np.array_equal(q[lo],q[hi])
    P=p[lo].astype('d')*N
    Q=q[lo].astype('d')*N
    assert (P==np.floor(P)).all() and (Q==np.floor(Q)).all()
    assert max(P.max(),Q.max())<3*N
    def points(ix):return list(zip(P.astype('int64').tolist(),Q.astype('int64').tolist(),nums[ix].tolist()))
    top=(-10,1,None,None)
    for a in points(lo):
        n,d=ratio(a,a,w)
        if n*top[1]>top[0]*d:top=n,d,a,a
    h=hull(points(hi))
    bottom=(10,1,None,None)
    for i,a in enumerate(h):
        for b in h[:i+1]:
            n,d=ratio(a,b,w)
            if n*bottom[1]<bottom[0]*d:bottom=n,d,a,b
    if small:
        raw=list(zip((p.astype('d')*N).astype('i8').tolist(),(q.astype('d')*N).astype('i8').tolist(),nums.tolist()))
        exact=[Fraction(*ratio(a,b,w)) for a in raw for b in raw]
        assert min(exact)==Fraction(*bottom[:2]) and max(exact)==Fraction(*top[:2]),(min(exact),Fraction(*bottom[:2]),max(exact),Fraction(*top[:2]),raw[exact.index(min(exact))//len(raw)],raw[exact.index(min(exact))%len(raw)],bottom,len(h))
    return top,bottom,len(lo),len(h)
def solve(spec,nums,small=False):
    name,a,inv=spec
    x=nums.astype('f')*np.float32(2**-23)
    p,q=encode(x,spec)
    w=int(inv)-1 if name.startswith('W') else 1
    pos,neg,cells,H=both(p,q,nums,w,small)
    digest=lambda z:hashlib.sha256(z[:-1].view('uint8')).hexdigest()
    row=dict(method=name,a32=float(np.float32(a)),inv32=float(np.float32(inv)),size=len(nums),pairs=len(nums)**2,
             cells=cells,hull=H,shaP=digest(p),shaQ=digest(q))
    for label,(n,d,x,y) in [('max',pos),('min',neg)]:
        row.update({label+'_relative':n/d,label+'_num':n,label+'_den':d})
        for s,z in [('x',x),('y',y)]:
            for col,num in zip(('p','q','input'),z):
                row[label+'_'+s+'_'+col]=num/N
    row['worst_relative']=max(abs(pos[0]/pos[1]),abs(neg[0]/neg[1]))
    return row
if __name__=='__main__':
    out=Path('results/theory')
    out.mkdir(parents=True,exist_ok=True)
    small=np.r_[N,N+1,N+2,np.sort(np.random.default_rng(204612).integers(N+3,2*N,97)),2*N]
    for spec in coeffs():solve(spec,small,True)
    print('Exhaustive all-pairs cross-check:',len(small),len(list(coeffs())),flush=True)
    nums=np.arange(N,2*N+1,dtype='i8')
    with (out/'scalar_extrema.csv').open('w',newline='') as f:
        for i,spec in enumerate(coeffs()):
            row=solve(spec,nums)
            if i==0:w=csv.DictWriter(f,row);w.writeheader()
            w.writerow(row);f.flush()
            print(spec[0],row['cells'],row['hull'],row['max_relative'],row['min_relative'],flush=True)
