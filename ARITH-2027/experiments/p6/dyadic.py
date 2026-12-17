"""No device dependency. Arithmetic on the left/high and right/scaled operands is explicit."""
import numpy as np,math,csv,hashlib
from pathlib import Path
allowed=[4.,8.,16.,32.,64.,256./3.,128.,256.,512.]
def skew(cfg,lam=64.,s=1.,flip=False):
    assert cfg['alg']==2 and lam in allowed and s in [1.,2.,4.,8.,16.,32.,64.]
    return dict(cfg,a=-(1-1/lam),inv=(-s if flip else s),route=3)
def words(x,z,right):
    assert z['a']<0
    a=np.float32(-z['a'])
    s=np.float32(abs(z['inv']))
    lam=np.float32(1)/(np.float32(1)-a)
    left=(bool(right)==(z['inv']<0))
    p=(x if left else x*a).astype('e')
    r=p.astype('f')
    q=((x-a*r)*(lam/s) if left else (x-r)*s).astype('e')
    return p,q
def alphabet():
    u=np.arange(65536).astype('uint16').view('e')
    return u[np.isfinite(u)].astype('f')
def full_alphabet():
    x=alphabet()
    assert x.size==63488
    out=Path('results/p6')
    out.mkdir(exist_ok=True,parents=True)
    rows=[]
    for lam in allowed:
        for s in [1.,2.,4.,8.,16.,32.,64.]:
            g=skew(dict(alg=2),lam,s)
            h,t=words(x,g,False)
            p,q=words(x,g,True)
            assert np.array_equal(x,h.astype('f'))
            d=x!=s*t.astype('d')
            e=x!=p.astype('d')+q.astype('d')/s
            if s==1:assert not (d.any() or e.any())
            row=dict(lam=lam,s=s,n=x.size,bad_l=d.sum(),bad_r=e.sum(),
                     nonfinite_l=np.sum(~np.isfinite(t)),nonfinite_r=np.sum(~np.isfinite(q)))
            for label,v in zip('HTPV',[h,t,p,q]):row[label]=hashlib.sha256(v).hexdigest()
            rows.append(row)
    with (out/'alphabet_cpu.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,rows[0]);w.writeheader();w.writerows(rows)
    print('all finite words',x.size,'pairs',x.size**2)
if __name__=='__main__':
    np.seterr(all='ignore')
    full_alphabet()
