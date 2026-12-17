from predeclare import *
from lab import *
from metrics import refpair,score
def run():
    out=Path('results/holdout')
    meta=json.load(open(out/'protocol.json'))
    assert hashlib.sha256((out/'predicted.csv').read_bytes()).hexdigest()==meta['sha256']
    assert (kinds,ks,seeds,grid)==(meta['kinds'],meta['ks'],meta['seeds'],meta['grid'])
    # Input seeds and block order are independent of all training and prediction data.
    rows=[]
    for kind in kinds:
        for k in ks:
            for seed in seeds:
                rng=np.random.default_rng(seed+k)
                x=sample(kind,(128,k),rng);y=sample(kind,(k,128),rng)
                ref,d=refpair(x,y)
                c=Lab(x,y)
                c.go(alg=0,bm=128,bn=128,layout=0,depth=64)
                base=np.linalg.norm(c.result()-ref)
                for lam in np.random.default_rng(seed+2*k).permutation(grid):
                    cfg=dict(alg=2,bm=128,bn=128,depth=256,layout=4,stages=2,route=3,a=math.sqrt(1-1/lam),inv=math.sqrt(lam))
                    c.go(**cfg)
                    z=c.result()
                    rows.append(dict(distribution=kind,k=k,seed=seed+k,lam=lam,**score(z,ref,d,base=base)))
                c.close()
            print(kind,k,len(rows),flush=True)
    with (out/'accuracy.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,rows[0]);w.writeheader();w.writerows(rows)
if __name__=='__main__':run()
