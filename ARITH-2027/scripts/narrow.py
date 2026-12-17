"""Post hoc diagnostic. These cases are no longer a fresh parameter test."""
from predeclare import *
from lab import *
from oracle import unpack
import collections
def experiment():
    out=Path('results/holdout')
    frozen={(r['distribution'],int(r['seed']),int(r['k']),float(r['lam'])):float(r['rf']) for r in csv.DictReader((out/'accuracy.csv').open())}
    rows=[]
    for k in ks:
        for seed in seeds:
            rng=np.random.default_rng(seed+k)
            x=sample('narrow',(128,k),rng);y=sample('narrow',(k,128),rng)
            ref=x.astype('d')@y.astype('d')
            scale=np.linalg.norm(ref)
            c=Lab(x,y)
            for lam in grid:
                cfg=dict(alg=2,bm=128,bn=128,depth=256,layout=4,stages=2,route=3,a=math.sqrt(1-1/lam),inv=math.sqrt(lam))
                c.go(**cfg)
                z=c.result()
                p,q=[v.astype('d') for v in unpack(c,cfg,False)]
                r,t=[v.astype('d') for v in unpack(c,cfg,True)]
                exact=p@r+q@t
                enc=exact-ref
                acc=z-exact
                tot=z-ref
                model=np.zeros_like(z)
                for j in range(0,k,128):
                    for a,b in [(q,t),(p,r)]:
                        for u in range(j,j+128,16):
                            model=(model+a[:,u:u+16]@b[u:u+16]).astype('f')
                rel=lambda e:np.linalg.norm(e)/scale
                assert abs(rel(tot)-frozen['narrow',seed+k,k,lam])<1e-17
                rows.append(dict(seed=seed+k,k=k,lam=lam,rf=rel(tot),rf_encoding=rel(enc),rf_reduction=rel(acc),
                                 rf_model=rel(model-ref),mean_encoding=enc.mean(),mean_reduction=acc.mean(),
                                 mean_total=tot.mean(),same=int((z==model).sum()),all_elements=z.size,
                                 z_sha=digest(z),model_sha=digest(model)))
            print(k,seed,len(rows),flush=True)
            c.close()
    with (out/'narrow.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,rows[0]);w.writeheader();w.writerows(rows)
    print('joint16 matches',sum(r['same'] for r in rows),'/',sum(r['all_elements'] for r in rows))
if __name__=='__main__':experiment()
