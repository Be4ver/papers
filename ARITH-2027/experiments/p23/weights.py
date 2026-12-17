"""Exact count over finite half pairs by exponent equivalence. CPU only."""
import numpy as np
from pathlib import Path
import csv,hashlib
def alphabet():
    v=np.arange(65536).astype('uint16').view('e')
    return v[np.isfinite(v)].astype('f')
def signatures():
    t=np.arange(1024,2048,dtype='f')/np.float32(1024)
    a=alphabet()
    nz=np.abs(a[a!=0])
    f,s=np.frexp(nz)
    ix=(f*2048).astype('i4')-1024
    assert (ix>=0).all() and (ix<1024).all() and np.array_equal(nz,np.ldexp(t[ix],s-1))
    mult=np.bincount(ix,minlength=1024).astype('i8')
    return t,mult[:,None]*mult[None,:]
def merge(v,q):
    m=(np.float32(q-1)*v+v)*np.float32(1/q)
    b=v+np.float32(1/q)*(v-v)
    assert np.array_equal(v,b)
    return m
def compute():
    t,mult=signatures()
    v=t[:,None]*t[None,:]
    assert np.array_equal(t.astype('d')[:,None]*t.astype('d')[None,:],v)
    assert mult.sum()==63486**2
    rows=[]
    for q in range(16,193):
        val=merge(v,q)
        delta=val!=v
        i,j=np.unravel_index(delta.argmax(),delta.shape)
        bad=bool(delta.any())
        rows.append(dict(q=q,significand_pairs=len(t)**2,mismatches=int(delta.sum()),
             inferred_total=63488**2,inferred_mismatch=int(mult[delta].sum()),diff_form_mismatch=0,
             sha_M=hashlib.sha256(v).hexdigest(),sha_direct=hashlib.sha256(val).hexdigest(),
             i=int(i) if bad else '',j=int(j) if bad else '',a=float(t[i]) if bad else '',b=float(t[j]) if bad else '',
             exact=float(v[i,j]) if bad else '',direct=float(val[i,j]) if bad else ''))
    return rows
if __name__=='__main__':
    p=Path('results/theory');p.mkdir(exist_ok=True,parents=True)
    rows=compute()
    with (p/'weighted_merges.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,list(rows[0]))
        w.writeheader();w.writerows(rows)
    print('Exact in this test:',[t['q'] for t in rows if not t['mismatches']])
