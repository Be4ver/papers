"""Exploratory search only. No matrix outcomes enter the search criterion."""
from grid_extrema import *
def scan():
    out=Path('results/theory')
    out.mkdir(exist_ok=True,parents=True)
    nums=np.arange(N,2*N+1,dtype='i8')
    low=float('inf')
    with (out/'integer_lambda.csv').open('w',newline='') as f:
        for lam in range(16,193):
            spec=(f'L{lam}',math.sqrt(1-1/lam),math.sqrt(lam))
            row=solve(spec,nums)
            if lam==16:
                w=csv.DictWriter(f,row)
                w.writeheader()
            w.writerow(row);f.flush()
            if row['worst_relative']<low:
                low=row['worst_relative']
                print(spec[0],low,flush=True)
if __name__=='__main__':scan()
