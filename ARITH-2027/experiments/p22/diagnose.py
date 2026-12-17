"""P22 edge-specific checks, one real call at a time. No timing."""
from experiment import *
def run(m,n,k,g,keys,repeat):
    seed=7415301+g+m
    x,y=io(m,n,k,seed=seed)
    for key in keys:
        c=Lab(x,y,native=native(key))
        ctrl=dict(base(key),scope=0,cores=g)
        c.poison();one(c,ctrl);expected=c.result()
        valid=bad=0
        for name,plan in grid(key).items():
            if plan['bm'] not in [144,176,224,192,160]:continue
            for i in range(repeat):
                cfg=dict(plan,scope=0,cores=g)
                c.poison();one(c,cfg)
                got=c.result()
                if np.array_equal(expected,got):
                    valid+=1;continue
                bad+=1
                a,b=np.where(got!=expected)
                bm,bn=cfg['bm'],cfg['bn']
                row=np.searchsorted(borders(m,bm)[1:],a,side='right')
                col=np.searchsorted(borders(n,bn)[1:],b,side='right')
                pairs=sorted(set(zip(row.tolist(),col.tolist())))
                z=got!=expected
                e=np.abs(got[z]-expected[z])
                rep=dict(m=m,n=n,k=k,g=g,name=name,step=i,bm=bm,bn=bn,edges=[m%bm,n%bn],
                   affected=len(a),tiles=len(pairs),sample=pairs[:3],
                   bounds=[int(a.min()),int(a.max()),int(b.min()),int(b.max())],
                   changed=int((e>1.e-4).sum()),max_diff=float(e.max()),firsta=int(a[0]),firstb=int(b[0]),
                   actual=float(got[a[0],b[0]]),expected=float(expected[a[0],b[0]]),h=digest(got),ref=digest(expected))
                print(json.dumps(rep),flush=True)
        print('verified',key,m,n,k,g,valid,bad,flush=True)
        c.close()
        assert bad==0
if __name__=='__main__':
    for g in (20,1,7):
        run(1024,2048,1024,g,['nd','nz','fp','rot'],3)
    for m,n in [(2048,1024),(2048,2048),(4096,4096)]:
        run(m,n,1024,20,['nd','fp','rot'],2)
