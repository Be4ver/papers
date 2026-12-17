"""Candidate models of an exponent-aligned dot group. A finite agreement is not a hardware contract."""
from pathlib import Path
import numpy as np
import csv,itertools
def orders(u):
    return np.where(u!=0,np.frexp(abs(u))[1].astype('i4')-1,-1024)
def sim(x,y,group=4,bits=50,scale='factor',rnd='zero',ftz=True):
    # Product of two binary32 inputs is an exact binary64 in all exponent ranges.
    x=x.astype('d')
    y=y.astype('d')
    prod=(x*y).reshape(len(x),-1,group)
    if scale=='factor':pe=(orders(x)+orders(y)).reshape(prod.shape)
    elif scale=='product':pe=orders(prod)
    else:raise ValueError(scale)
    acc=np.zeros(len(x),'f')
    for j in range(prod.shape[1]):
        me=np.maximum(pe[:,j].max(1),orders(acc))
        me=np.where(me<-400,0,me)
        vals=np.column_stack((prod[:,j],acc))
        w=np.ldexp(vals,(bits-me)[:,None])
        if rnd=='floor':w=np.floor(w)
        elif rnd=='nearest':w=np.rint(w)
        elif rnd=='up':w=np.ceil(w)
        elif rnd=='sticky':
            wi=np.trunc(w).astype('i8')
            w=np.where(w==wi,wi,wi|1)
        elif rnd=='odd':
            wi=np.trunc(abs(w)).astype('i8')
            w=np.sign(w)*np.where(abs(w)==wi,wi,wi|1)
        elif rnd!='zero':raise ValueError(rnd)
        v=w.astype('i8').sum(1)
        acc=np.ldexp(v.astype('f'),me-bits)
        if ftz:acc=np.where(abs(acc)<np.float32(2**-126),np.float32(0),acc)
    return acc
def train():
    obs=list(csv.DictReader(open('results/probes/lost_exact.csv')))
    sets=[]
    for s in [20031,93299,115539]:
        n,k=256,512
        r=np.random.default_rng(s)
        x=r.standard_normal((n,k),dtype='f')*np.float32(2**-12)
        y=r.standard_normal((k,n),dtype='f')*np.float32(2**-12)
        x[:,0]=1.;x[:,-1]=1.;y[0]=1.;y[-1]=-1.
        exp=[v for v in obs if int(v['seed'])==s]
        sets.append((x,y.T,np.array([float(v['npu']) for v in exp],'f')))
    x,y,z=[np.concatenate(v,axis=0) for v in zip(*sets)]
    out=[]
    for bits,scale,rnd in itertools.product(range(47,53),['factor','product'],['zero','floor','nearest','odd','up','sticky']):
        got=sim(x,y,4,bits,scale,rnd)
        out.append(dict(bits=bits,scale=scale,rnd=rnd,mismatches=int(np.sum(got!=z)),n=len(x)))
    out.sort(key=lambda x:x['mismatches'])
    with open('results/probes/align_training.csv','w',newline='') as f:
        w=csv.DictWriter(f,out[0]);w.writeheader();w.writerows(out)
    print(out[:5])
if __name__=='__main__':train()
