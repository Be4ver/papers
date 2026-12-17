"""Freeze scalar moment predictions before measuring new seed/distribution combinations."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
os.environ['OMP_NUM_THREADS']='1'
from pathlib import Path
import math,csv,json,hashlib
import numpy as np
from oracle import encode_ref
def sample(kind,shape,rng):
    if kind=='normal':return rng.standard_normal(shape,dtype='f')
    if kind=='pos':return rng.random(shape,dtype='f')
    if kind=='chol':return rng.random(shape,dtype='f')+np.float32(.1)
    if kind=='signed':return rng.random(shape,dtype='f')*2-1
    if kind=='laplace':return rng.laplace(size=shape).astype('f')
    if kind=='log6':return (rng.choice([-1.,1.],shape)*10.**rng.uniform(-6,0,shape)).astype('f')
    if kind=='narrow':return np.float32(1)+np.float32(.001)*rng.standard_normal(shape,dtype='f')
    if kind=='tiny':return np.float32(1e-4)*rng.standard_normal(shape,dtype='f')
    raise KeyError(kind)
kinds=['normal','pos','signed','chol','laplace','log6','narrow','tiny']
ks=[128,512,2048,4096]
seeds=[4201109,4201131,4201193]
grid=[float(j) for j in range(60,109,2)]+[16384/255]
def predict():
    m=2**20
    raw=[]
    D=np.array([[0.,1.,0.],[1.,1.,0.],[0.,0.,1.]])
    for i,kind in enumerate(kinds):
        x=sample(kind,(m,),np.random.default_rng(280733+i))
        for lam in grid:
            a=math.sqrt(1-1/lam);b=math.sqrt(1/lam)
            p,q=encode_ref(x,2,a=a,inv=math.sqrt(lam))
            p=p.astype('d');q=q.astype('d')
            z=np.stack([x.astype('d'),a*p+b*q-x,b*p-a*q])
            mean=z.mean(1)
            if kind in ('signed','normal','laplace','log6','tiny'):mean[:]=0
            S=z@z.T/m
            u=mean@D@mean
            second=np.trace(D@S@D@S)
            for k in ks:
                pred=math.sqrt((second+(k-1)*u**2)/(S[0,0]**2+(k-1)*mean[0]**4))
                raw.append(dict(distribution=kind,k=k,lam=lam,predicted=pred,mu=u,second=second,samples=m,seed=280733+i))
    out=Path('results/holdout')
    out.mkdir(parents=True,exist_ok=True)
    f=out/'predicted.csv'
    with f.open('w',newline='') as o:
        w=csv.DictWriter(o,raw[0]);w.writeheader();w.writerows(raw)
    meta=dict(grid=grid,kinds=kinds,ks=ks,seeds=seeds,m=128,n=128,source_seed=280733,
              conditions=['single scalar model','smallest predicted RMS ratio','median NPU relative Frobenius over three seeds'],
              sha256=hashlib.sha256(f.read_bytes()).hexdigest(),new_laws=kinds[4:])
    (out/'protocol.json').write_text(json.dumps(meta,indent=1))
    for q in kinds:
        print(q,[min((r for r in raw if r['distribution']==q and r['k']==k),key=lambda r:r['predicted'])['lam'] for k in ks])
if __name__=='__main__':predict()
