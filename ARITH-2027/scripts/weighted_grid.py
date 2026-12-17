"""Positive, exact-decoder Wq sweep with integer comparisons. Same encoder as the P23 host model."""
from grid_extrema import *
if __name__=='__main__':
    root=Path('results/theory')
    root.mkdir(exist_ok=True,parents=True)
    small=np.r_[N,N+1,N+2,np.sort(np.random.default_rng(42372).integers(N+3,2*N,97)),2*N]
    nums=np.arange(N,2*N+1,dtype='i8')
    hold=next(z for z in csv.DictReader(open(root/'scalar_extrema.csv')) if z['method']=='W64')
    best=None
    with (root/'weighted_integer.csv').open('w',newline='') as f:
        for i,q in enumerate(range(16,193)):
            spec=('W'+str(q),1.,float(q))
            solve(spec,small,True)
            row=solve(spec,nums)
            if not i:w=csv.DictWriter(f,list(row));w.writeheader()
            if q==64:
                for k in ['shaP','shaQ','max_num','min_num','max_den','min_den','cells','hull']:
                    assert str(row[k])==hold[k],(k,row[k],hold[k])
            w.writerow(row);f.flush()
            peak=max(abs(Fraction(row[s+'_num'],row[s+'_den'])) for s in ('min','max'))
            if best is None or peak<best[0]:best=peak,q
            if q%16==0:print(q,float(peak),best[1],float(best[0]),flush=True)
    print('Wq minimum',best[1],float(best[0]),best[0])
