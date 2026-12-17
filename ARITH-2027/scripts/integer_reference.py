"""Exact accumulation of bounded-range binary32 dot products, rounded once to binary64.
Only the experimental cancellation families use this path. Unsupported ranges are rejected."""
from pathlib import Path
import math
import numpy as np
from fractions import Fraction
from hashlib import sha256

def integral(x):
    assert x.dtype==np.float32 and np.isfinite(x).all()
    nz=x!=0
    if not nz.any():return np.zeros_like(x,dtype='i8'),0
    ex=np.frexp(x)[1]
    shift=24-int(ex[nz].min())
    assert shift+int(ex[nz].max())<=60
    scaled=np.ldexp(x.astype('d'),shift)
    y=scaled.astype('i8')
    assert np.array_equal(scaled,y.astype('d'))
    return y,shift

def chunks(x,bits):
    pos=np.abs(x)
    neg=x<0
    width=max(1,int(pos.max()).bit_length())
    for j in range((width+bits-1)//bits):
        z=(pos>>(j*bits))&((1<<bits)-1)
        z[neg]*=-1
        yield z.astype('d')

def integer_product(x,y,bits=19):
    assert x.dtype==np.int64 and y.dtype==np.int64 and x.shape[1]==y.shape[0]
    k=x.shape[1]
    # Every integer product and every possible partial sum fits exactly in 53 bits.
    assert k*((1<<bits)-1)**2<2**53
    ac=list(chunks(x,bits));bc=list(chunks(y,bits))
    c=None
    for i,left in enumerate(ac):
        for j,right in enumerate(bc):
            z=left@right
            zz=z.astype('i8')
            assert np.array_equal(z,zz.astype('d'))
            term=zz.astype(object)<<((i+j)*bits)
            if c is None:c=term
            else:c+=term
    return c

def exact_reference(x,y,structure='generic',bits=19):
    m,k=x.shape;n=y.shape[1]
    assert y.shape[0]==k
    orig_x,orig_y=x,y
    if structure=='unbalanced':
        assert k%4==0
        # Exact zero from the first two quarters. Prove the premise on actual data.
        assert np.array_equal(x[:,:k//4],x[:,k//4:k//2])
        assert np.array_equal(y[:k//4],-y[k//4:k//2])
        x=x[:,k//2:];y=y[k//2:]
    if structure=='cancelA':
        z,meta=exact_reference(y.T.copy(),x.T.copy(),'cancel',bits)
        return z.T.copy(),dict(meta,transposed=True)
    a,p=integral(x);b,q=integral(y)
    del x,y
    if structure=='cancel':
        assert k%2==n%2==0
        assert np.array_equal(a[:,:k//2],a[:,k//2:])
        # Addition in signed int64. Each term has magnitude strictly below 2^60.
        b=b[:k//2]+b[k//2:]
        assert (b[:,n//2:]==0).all()
        b=b[:,:n//2]
        a=a[:,:k//2]
    else:assert structure in ['generic','unbalanced']
    limit=a.shape[1]*((1<<bits)-1)**2
    assert limit<2**53
    z=np.zeros((m,n),'d')
    for j in range(0,m,128):
        exact=integer_product(a[j:j+128],b,bits)
        # Conversion via Python integers rounds only once. Rescaling stays in the normal range of binary64.
        z[j:j+128,:b.shape[1]]=np.ldexp(exact.astype('d'),-(p+q))
    assert np.isfinite(z).all() and np.all((z==0)|(np.abs(z)>=np.finfo('d').tiny))
    # Independent, unstructured check including the zero half, without factoring shared data.
    rng=np.random.default_rng(300118)
    cases=[(0,0),(m-1,0),(0,n-1),(m-1,n-1),(m//2,n//2)]
    cases+=list(zip(rng.integers(0,m,23),rng.integers(0,n,23)))
    for i,j in cases:
        dot=math.fsum((orig_x[i].astype('d')*orig_y[:,j].astype('d')).tolist())
        assert dot==z[i,j],(i,j,z[i,j],dot)
    return z,dict(p=p,q=q,shift=-(p+q),bits=bits,max_partial=limit,checks=len(cases),
        active_k=a.shape[1],active_n=b.shape[1],transposed=False,nonzero=int(np.count_nonzero(z)))

def selfcheck():
    rng=np.random.default_rng(11881)
    checks=0
    for k in (4,32,128,1024):
        m,n=8,8
        x,y=rng.standard_normal((m,k),dtype='f'),rng.standard_normal((k,n),dtype='f')
        for kind in ('generic','unbalanced','cancel','cancelA'):
            a,b=x.copy(),y.copy()
            if kind=='unbalanced':
                a[:,k//4:k//2]=a[:,:k//4];b[k//4:k//2]=-b[:k//4]
                a[:,k//2:]*=2**-24;b[k//2:]*=2**-24
            if kind.startswith('cancel'):
                a[:,k//2:]=a[:,:k//2];b[k//2:]=-b[:k//2]
                b[k//2:,:n//2]+=np.float32(1e-5)*rng.standard_normal((k//2,n//2),dtype='f')
                if kind=='cancelA':a,b=b.T.copy(),a.T.copy()
            z,_=exact_reference(a,b,kind)
            u,_=exact_reference(a,b,kind,11)
            assert np.array_equal(z,u)
            for i in range(m):
                for j in range(n):
                    v=sum(Fraction.from_float(float(t)) for t in a[i].astype('d')*b[:,j].astype('d'))
                    assert float(v)==z[i,j]
                    checks+=1
    print('Exact dot products checked against fractions:',checks)
if __name__=='__main__':selfcheck()
