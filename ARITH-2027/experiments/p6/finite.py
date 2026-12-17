"""Independent all-pairs search for unequal codes. Positive weights and coordinates only."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path('scripts').resolve()))
from grid_extrema import N,ratio,hull
from fractions import Fraction
from dyadic import *
def vertices(codes,nums):
    p,q=codes
    assert p.min()>0 and q.min()>0
    edge=1+np.where((p[:-1]!=p[1:])|(q[:-1]!=q[1:]))[0]
    left=np.r_[0,edge];right=np.r_[edge-1,len(p)-1]
    assert (p[left]==p[right]).all() and (q[left]==q[right]).all()
    def raw(idx,sign):
        a=p[idx].astype('d')*N
        b=q[idx].astype('d')*N
        assert (a==np.floor(a)).all() and (b==np.floor(b)).all()
        assert max(a.max(),b.max())<3*N
        return list(zip(a.astype('i8').tolist(),(sign*b).astype('i8').tolist(),nums[idx].tolist()))
    lo=hull(raw(right,1))
    hi=[(i,-j,k) for i,j,k in hull(raw(left,-1))]
    return lo,hi,raw
def exact(la,nums,check=False):
    g=skew(dict(alg=2),la)
    x=nums.astype('f')*np.float32(1./N)
    al=words(x,g,0);be=words(x,g,1)
    L,U,A=vertices(al,nums)
    M,V,B=vertices(be,nums)
    def calc(first,second,op):
        return op((Fraction(*ratio(u,v,1)),u,v) for u in first for v in second)
    mn=calc(L,M,min)
    mx=calc(U,V,max)
    if check:
        aa=A(np.arange(len(x)),1);bb=B(np.arange(len(x)),1)
        assert calc(aa,bb,min)[0]==mn[0] and calc(aa,bb,max)[0]==mx[0]
    row=dict(lam=la,side=1,count=len(x),pairs=len(x)**2,hull_a_min=len(L),hull_b_min=len(M),
             hull_a_max=len(U),hull_b_max=len(V),worst_relative=float(max(-mn[0],mx[0])))
    for k,(r,u,v) in [('low',mn),('high',mx)]:
        row[k+'_error']=str(r)
        for t,w in [('x',u),('y',v)]:
            row[k+'_'+t]=w[2]/N
    for label,v in zip('HTPV',(*al,*be)):row[label]=hashlib.sha256(v[:-1]).hexdigest()
    return row
if __name__=='__main__':
    out=Path('results/p6')
    out.mkdir(exist_ok=True,parents=True)
    small=np.r_[N,N+1,N+2,np.sort(np.random.default_rng(18720).integers(N+3,2*N,97)),2*N]
    for la in allowed:exact(la,small,True)
    print('Direct all-pairs check passed for',len(allowed),'families',flush=True)
    with (out/'finite.csv').open('w',newline='') as f:
        for la in allowed:
            row=exact(la,np.arange(N,2*N+1,dtype='i8'))
            if la==allowed[0]:
                w=csv.DictWriter(f,row);w.writeheader()
            w.writerow(row);f.flush()
            print(la,row['worst_relative'],flush=True)
