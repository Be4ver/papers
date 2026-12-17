"""One new process per repetition. Set LAB_PHYSICAL and MPG_DEVICE, then use load_guard."""
from pace import *
from metrics import refpair,score
from square_plan import *
def run(rep):
    f=root/'plan.json'
    p=json.loads(f.read_bytes())
    assert p==make_plan()
    for idx,(n,law) in enumerate(order(p,rep)):
        fname=f'run_{n}_{law}_{rep}'
        assert not (root/(fname+'.json')).exists()
        seed=p['seed_offsets'][rep-1]+n
        a,b=matrices(n,seed,law)
        jobs=p['shapes'][str(n)]['configs']
        c=Lab(a,b);half=Lab(a,b,native=True)
        cases={q:(half if q.startswith('half_') else c) for q in jobs}
        q=paced(cases,jobs,seed+2000000+idx,blocks=p['blocks'],warm=p['warm'],label='square_transfer')
        ii,jj=subset(n,seed)
        x,y=a[ii],b[:,jj]
        ref=refpair(x,y);rnd=refpair(x.astype('e'),y.astype('e'))
        assert (ref[0]*2**38==np.rint(ref[0]*2**38)).all()
        if law in ('plus','minus'):
            # Independent identity uses only the first half of the contraction.
            true=x[:,:n//2].astype('d')@(y[:n//2].astype('d')+y[n//2:].astype('d'))
            assert np.array_equal(true,ref[0])
        q.update(m=n,n=n,k=n,batch=1,share=0,seed=seed,law=law,rep=rep,ordinal=idx,plan=h(f),
            sources=[digest(a),digest(b)],magnitudes=[digest(abs(a)),digest(abs(b))],coverage='full' if len(ii)==n else 'sample',
            ii=ii.tolist(),jj=jj.tolist(),refsha=digest(ref[0]),scores={},rounded={},outputs={})
        bas=None
        for name,cfg in jobs.items():
            v=cases[name]
            v.poison()
            one(v,cfg)
            out=v.result()
            q['outputs'][name]=digest(out)
            selected=out[np.ix_(ii,jj)]
            assert np.isfinite(out).all()
            metrics=score(selected,*ref,ii,jj,bas)
            if name=='fp':bas=metrics['norm']
            q['scores'][name]=metrics
            if v.native or name=='cast':q['rounded'][name]=score(selected,*rnd,ii,jj)
            del out
        assert q['outputs']['rot']==q['outputs']['rot_s1']
        assert len({q['outputs'][k] for k in ['cast','half_pk','half_nd','half_dev']})==1
        save_json('p27/'+fname,q)
        print(rep,idx,n,law,seed,q['coverage'],np.median(q['raw_us']['rot']),q['scores']['rot']['rf'],flush=True)
        c.close();half.close()
        del a,b,cases,ref,rnd,x,y,q
if __name__=='__main__':run(int(sys.argv[1]))
