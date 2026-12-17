"""Use replay.sh apply for hardware setup and load checks. No performance measurement."""
import argparse
from pathlib import Path
import numpy as np
from locked import variants,extra,fixed,primary,sides
from metrics import refpair,score
import json,sys,os,re

modes=['fp','fp_vendor','cast','onlyA','onlyB','rot','L64','L86','L90','w64','three','scaled','adaptive','rot_guard','half_nd','half_dev']
def recipe(name,m,n,k):
    if name.startswith('half_'):return variants('half',m,n,k)[name]
    if name=='fp_vendor':return dict(alg=-1,scope=0)
    if k==256:return extra({q:fixed(i) for i,q in enumerate(primary)})[name]
    if m==n==k and Path('results',f'grid_{m}_{n}_{k}_frozen.json').is_file():target=m
    else:target=min(sides,key=lambda z:(abs(z-k),z))
    return variants('device',target,target,target)[name]
def pad(x):
    return np.ascontiguousarray(np.pad(x,[(0,-v%256) for v in x.shape]) if any(v%256 for v in x.shape) else x)
def run(method,x,y):
    from lab import Lab,one,digest
    from quiet_core import sample
    ph=os.environ['LAB_PHYSICAL']
    if not re.search(r'^\|\s*'+re.escape(ph)+r'\s+\d+\s*\|\s*'+str(os.getpid())+r'\s+',sample(),flags=re.MULTILINE):
        raise RuntimeError('Unexpected physical device')
    m,k=x.shape;n=y.shape[1]
    a,b=pad(x),pad(y)
    cfg=recipe(method,a.shape[0],b.shape[1],a.shape[1])
    native=method.startswith('half_')
    lab=Lab(a,b,native=native)
    try:
        one(lab,cfg)
        z=np.ascontiguousarray(lab.result()[:m,:n])
    finally:lab.close()
    rng=np.random.default_rng(710492)
    take=lambda size:np.arange(size) if size<=256 else np.sort(rng.choice(size,256,replace=False))
    i,j=take(m),take(n)
    ref,den=refpair(x[i],y[:,j])
    with np.errstate(invalid='ignore',over='ignore'):
        q=score(z[np.ix_(i,j)],ref,den,i,j)
    finite=int(np.isfinite(z).sum())
    print('RESULT',json.dumps(dict(method=method,shape=[m,n,k],physical_shape=[a.shape[0],b.shape[1],a.shape[1]],
        config=cfg,output_sha256=digest(z),nonfinite=m*n-finite,reference='full' if len(i)*len(j)==m*n else 'sample',
        reference_size=[len(i),len(j)],relative_frobenius=q['rf'] if np.isfinite(q['rf']) else None)))
    return z
def main():
    if not __debug__:raise RuntimeError('Python assertions required')
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('method',choices=modes)
    for role in ('left','right','output'):p.add_argument(role,type=Path)
    a=p.parse_args()
    if a.output.exists() or a.output.is_symlink():raise FileExistsError(a.output)
    x,y=(np.load(q,allow_pickle=False,mmap_mode='r') for q in (a.left,a.right))
    required=np.dtype('e' if a.method.startswith('half_') else 'f')
    if any(v.ndim!=2 or min(v.shape)<1 or max(v.shape)>16384 or v.dtype!=required for v in (x,y)) or x.shape[1]!=y.shape[0]:
        raise ValueError(f'Expected matching {required} matrices A[M,K], B[K,N], dimensions 1 to 16384')
    if not np.isfinite(x).all() or not np.isfinite(y).all():raise ValueError('Use finite inputs')
    z=run(a.method,x,y)
    with a.output.open('xb') as f:np.save(f,z,allow_pickle=False)
if __name__=='__main__':main()
