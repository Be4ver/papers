"""Scan the 13-bit dyadic coefficients whose scaled product with a binary16
word fits in binary32. No device timing is used to choose the scalar winner.
All 2^23+1 points per axis. Run python experiments/p6/refine.py [workers]."""
from finite import *
import multiprocessing as mp
poolJ=list(range(16,513))
def compute(j):
    lam=8192/j
    if lam not in allowed:allowed.append(lam)
    x=alphabet()
    g=skew(dict(alg=2),lam)
    h,t=words(x,g,False)
    p,v=words(x,g,True)
    assert np.array_equal(h.astype('f'),x) and np.array_equal(t.astype('f'),x)
    assert np.array_equal(p.astype('f')+v.astype('f'),x)
    small=np.r_[N,N+1,N+2,np.sort(np.random.default_rng(78910+j).integers(N+3,2*N,60)),2*N]
    exact(lam,small,True)
    z=exact(lam,np.arange(N,2*N+1,dtype='i8'))
    return dict(j=j,alpha=1.-j/8192,**z)
def main():
    out=Path('results/theory');out.mkdir(exist_ok=True,parents=True)
    f=out/'dyadic_grid.csv'
    old=[]
    if f.exists():
        old=list(csv.DictReader(f.open()))
        assert set(int(d['j']) for d in old)<=set(poolJ)
    skip=set(int(d['j']) for d in old)
    best=min([float(d['worst_relative']) for d in old]+[1.])
    with f.open('a',newline='') as w, mp.Pool(processes=int(sys.argv[1]) if len(sys.argv)>1 else 1) as pool:
        wr=None
        for row in pool.imap(compute,[j for j in poolJ if j not in skip]):
            if wr is None:
                wr=csv.DictWriter(w,row)
                if not old:wr.writeheader()
            wr.writerow(row);w.flush()
            if row['worst_relative']<best or row['j']%32==0:print(row['j'],row['lam'],row['worst_relative'],flush=True)
            best=min(best,row['worst_relative'])
    rows=list(csv.DictReader(f.open()))
    assert [int(d['j']) for d in rows]==poolJ
    def norm(d):return max(abs(Fraction(d[x+'_error'])) for x in ('low','high'))
    win=min(rows,key=norm)
    print('WIN',win['j'],win['lam'],norm(win),win['worst_relative'])
if __name__=='__main__':main()
