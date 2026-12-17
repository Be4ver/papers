"""Post-hoc isolation of K order. The CPU lays out device-read binary16 codes.
Only ar_cube executes GEMM. Do not use this script for end-to-end timings."""
from predeclare import *
from lab import *
from oracle import unpack,encode_ref
def ext(l,h,d,axis,reverse):
    if reverse:l,h=h,l
    if axis==0:return np.stack((l.reshape(-1,d,128),h.reshape(-1,d,128)),axis=1).reshape(-1,128)
    return np.stack((l.reshape(128,-1,d),h.reshape(128,-1,d)),axis=2).reshape(128,-1)
def test():
    rows=[]
    for law in ['narrow','normal','chol']:
        for k in [512,4096]:
            for seed in seeds+[9201201,9201203,9201209]:
                rng=np.random.default_rng(seed+k)
                x=sample(law,(128,k),rng);y=sample(law,(k,128),rng)
                c=Lab(x,y)
                ref=x.astype('d')@y.astype('d')
                rn=np.linalg.norm(ref)
                for lam in [16384/255,86.,90.,102.]:
                    a=math.sqrt(1-1/lam);v=math.sqrt(lam)
                    cfg=dict(alg=2,bm=128,bn=128,layout=4,depth=256,stages=2,route=3,a=a,inv=v)
                    one(c,cfg)
                    old=digest(c.result())
                    p,q=unpack(c,cfg,0)
                    r,t=unpack(c,cfg,1)
                    for actual,exp in zip([p,q,r,t],(*encode_ref(x,2,a=a,inv=v),*encode_ref(y,2,a=a,inv=v))):
                        assert np.array_equal(actual,exp)
                    enc=p.astype('d')@r.astype('d')+q.astype('d')@t.astype('d')
                    h=None
                    for d in sorted({16,64,128,256,512,k}):
                        for rev in [False,True]:
                            xx=ext(q,p,d,1,rev)
                            yy=ext(t,r,d,0,rev)
                            if h is None:h=Lab(xx,yy,native=True)
                            else:h.change(xx,yy)
                            h.go(alg=1,bm=128,bn=128,layout=0,depth=128,scope=1)
                            z=h.result()
                            if d==128 and not rev:assert digest(z)==old
                            rows.append(dict(distribution=law,k=k,seed=seed+k,new=int(seed>9000000),lam=lam,d=d,
                               order='PQ' if rev else 'QP',rf_encoder=np.linalg.norm(enc-ref)/rn,
                               rf_reduction=np.linalg.norm(z-enc)/rn,rf=np.linalg.norm(z-ref)/rn,
                               avg_reduction=(z-enc).mean(),max_abs=abs(z-ref).max(),sha=digest(z),anchor=old))
                    h.close()
                c.close()
                print(law,k,seed,len(rows),flush=True)
    with Path('results/holdout/reorder.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,rows[0]);w.writeheader();w.writerows(rows)
if __name__=='__main__':test()
