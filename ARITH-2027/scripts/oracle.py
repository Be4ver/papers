"""Independent pointwise encoder and inversion of the GM storage format."""
import numpy as np
import math
def encode_ref(x,which,right=False,a=127/128,inv=None,scale=1.):
    z=np.ascontiguousarray(x,dtype='f')
    if scale!=1:z=z*np.float32(scale)
    if not which:return (z,)
    if inv is None:inv=4096. if which==7 else 1/math.sqrt(1-a*a)
    r=np.float32(a if which==2 else 1.)
    h=(r*z).astype('e')
    if which==1 or (which==4 and right) or (which==5 and not right):return (h,)
    v=h.astype('f')
    diff=z-r*v
    if which in (2,7):diff*=np.float32(inv)
    if which==6:diff=v+diff*np.float32(64)
    low=diff.astype('e')
    return h,low
def mat_ref(ap,bp,alg,scale=4096):
    hA=ap[0].astype('d');hB=bp[0].astype('d')
    m=hA@hB
    if alg in (0,1):return m,m,None
    if len(ap)>1:la=ap[1].astype('d')
    if len(bp)>1:lb=bp[1].astype('d')
    if alg==2:t=la@lb
    elif alg in (3,7):t=la@hB+hA@lb
    elif alg==4:t=la@hB
    elif alg==5:t=hA@lb
    elif alg==6:t=la@lb
    if alg==6:return (63*m+t)/64,m,t
    if alg==7:return m+t/scale,m,t
    return m+t,m,t
def unpack(c,cfg,right):
    alg=cfg['alg']
    m,n,k=c.m,c.n,c.k
    d=cfg['depth']//(2 if alg>=2 else 1)
    bm,bn=cfg['bm'],cfg['bn']
    layout=cfg['layout']
    assert layout in (1,4,5,6)
    nz=layout==4 or layout==(6 if right else 5)
    parts=1 if alg<2 or (right and alg==4) or (not right and alg==5) else 2
    inter=alg==2
    planes=parts if not inter else 1
    r=d*parts if inter else d
    nr=n//bn if right else m//bm
    nb=1 if c.share==(2 if right else 1) else c.batch
    height,width=(r,bn) if right else (bm,r)
    dtype='f' if alg==0 else 'e'
    t=c.get(3+int(right),(planes,nb,nr,k//d,height,width),dtype=dtype)
    if nz:
        line=8 if not alg else 16
        t=t.reshape(planes,nb,nr,k//d,width//line,height,line).swapaxes(4,5).reshape(planes,nb,nr,k//d,height,width)
    out=[]
    for i in range(parts):
        # P/H always returned first, followed by Q/L/T if present.
        j=parts-1-i
        if inter:
            v=t[0,...,j*d:(j+1)*d,:] if right else t[0,...,j*d:(j+1)*d]
        else:v=t[j]
        if right:v=v.transpose(0,2,3,1,4).reshape(nb,k,n)
        else:v=v.transpose(0,1,3,2,4).reshape(nb,m,k)
        out.append(v[0] if nb==1 else v)
    return tuple(out)
def rf(z,b):
    a=np.linalg.norm((z.astype('d')-b).ravel())
    norm=np.linalg.norm(b.ravel())
    return a/norm if norm else a
def restore(z,c,alg,scale=4096):
    return ((z* np.float32(63)+c)*np.float32(1/64) if alg==6 else z+c*np.float32(1/scale))
