import numpy as np
def refpair(a,b):
    x=a.astype('d'); y=b.astype('d')
    return x@y,abs(x)@abs(y)
def frac(num,den):
    return num/den if den else (0. if num==0 else np.inf)
def score(z,ref,den,ii=None,jj=None,base=None):
    e=np.abs(z.astype('d')-ref)
    g=abs(ref)
    e[~np.isfinite(e)]=np.inf
    norm=np.linalg.norm(e)
    mag=np.linalg.norm(g)
    eps=max(1e-30,1e-12*g.max())
    mask=g>eps
    rel=e[mask]/g[mask]
    p=np.quantile(rel,[.5,.9,.99,.999],method='nearest') if rel.size else [np.nan]*4
    i,j=np.unravel_index(e.argmax(),e.shape)
    near=g<=max(eps,1e-4*g.max())
    cond=np.divide(den,g,where=mask,out=np.zeros_like(g))
    return dict(num=e.size,max_abs=e.max(),mean_abs=e.mean(),rms=np.sqrt(np.mean(e**2)),norm=norm,
        rf=frac(norm,mag),max_rel=rel.max(initial=0),rel_floor=eps,rel_count=len(rel),
        p50=p[0],p90=p[1],p99=p[2],p999=p[3],
        fail3=np.mean(e>1e-5+1e-3*g),fail4=np.mean(e>1e-6+1e-4*g),fail5=np.mean(e>1e-7+1e-5*g),
        component=np.divide(e,den,out=np.zeros_like(e),where=den>0).max(),
        zero_den=np.sum(den==0),bad_zero=np.sum((den==0)&(e>0)),nonfinite=np.sum(~np.isfinite(z)),
        amplification=frac(norm,base if base is not None else norm),worst_i=ii[i] if ii is not None else i,
        worst_j=jj[j] if jj is not None else j,worst_ref=ref[i,j],worst_out=z[i,j],
        cancel_f=frac(np.linalg.norm(den),mag),cancel_max=cond.max(),
        near_count=near.sum(),near_max_abs=e[near].max(initial=0),near_max_rel=np.divide(e,g,where=mask&near,out=np.zeros_like(e)).max(),
        zero_ref=(g==0).sum(),zero_max=e[g==0].max(initial=0))
def quant_info(pre,h):
    ab=np.abs(h)
    nz=(pre!=0)&np.isfinite(pre)
    valid=ab[np.isfinite(ab)]
    q=np.quantile(valid,[0,.5,.99,1]) if len(valid) else [np.nan]*4
    with np.errstate(over='ignore',invalid='ignore'):
        rn=pre.astype('e').astype('f')
    return dict(total=h.size,over_range=np.sum(abs(pre)>65504),overflow_inf=np.sum(np.isinf(h)&nz),
        under_zero=np.sum((ab==0)&nz),subnormal=np.sum((ab>0)&(ab<2**-14)),
        flushed=np.sum((ab==0)&(rn!=0)&nz),rn_diff=np.sum((rn!=h)&~(np.isnan(rn)&np.isnan(h))),
        nonfinite=np.sum(~np.isfinite(h)),abs_min=q[0],abs_p50=q[1],abs_p99=q[2],abs_max=q[3])
def indices(m,n,seed):
    if m*n<=1024**2:return np.arange(m),np.arange(n),'full'
    rng=np.random.default_rng(seed+1234)
    def ix(d):
        if d<=192:return np.arange(d)
        return np.sort(np.r_[0,rng.choice(d-2,190,replace=False)+1,d-1])
    return ix(m),ix(n),'sample'
def make(kind,m,n,k,seed):
    rng=np.random.default_rng(seed)
    def x(r,c):
        if kind=='pos':return rng.random((r,c),dtype='f')
        if kind=='chol':return rng.random((r,c),dtype='f')+np.float32(.1)
        if kind=='signed':return rng.random((r,c),dtype='f')*2-1
        if kind.startswith('log'):
            p=int(kind[3:])
            return (rng.choice([-1.,1.],(r,c))*10.**rng.uniform(-p,0,(r,c))).astype('f')
        if kind.startswith('svd'):
            p=int(kind[3:])
            u=np.linalg.qr(rng.normal(size=(r,r)))[0]
            v=np.linalg.qr(rng.normal(size=(r,r)))[0]
            return ((u*np.geomspace(1,10.**(-p),r))@v.T).astype('f')
        if kind=='identity':return np.eye(r,dtype='f')
        if kind=='diagonal':return np.diag(rng.standard_normal(r,dtype='f'))
        if kind in ['rank8','almost8']:
            a=rng.standard_normal((r,8),dtype='f')@rng.standard_normal((8,c),dtype='f')
            if kind=='almost8':a+=np.eye(r,dtype='f')*1e-5
            return a
        z=rng.standard_normal((r,c),dtype='f')
        if kind=='sparse':z*=rng.random((r,c))<.04
        if kind=='repeat':z=np.tile(z[:8,:8],(r//8,c//8))
        if kind=='sym':z=(z+z.T)/2
        if kind=='spd':z=z@z.T/r+np.eye(r,dtype='f')*.05
        if kind=='half':z=z.astype('e').astype('f')
        if kind.startswith('mag'):z*=np.float32(10.**int(kind[3:]))
        return z
    a=x(m,k); b=x(k,n)
    if kind=='cancel':
        # Near cancellation in the first half, an exact antisymmetric pair in the second.
        a[:,k//2:]=a[:,:k//2]
        b[k//2:]=-b[:k//2]
        b[k//2:,:n//2]+=np.float32(1e-5)*rng.standard_normal((k//2,n//2),dtype='f')
    if kind=='identity':b=rng.standard_normal((k,n),dtype='f')
    return a,b
