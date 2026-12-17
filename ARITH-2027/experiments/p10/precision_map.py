"""Classify native-input vendor kernels by shape. Timing eligibility is never
deduced from the requested tensor dtype. The probe uses only normal numbers."""
from pace import *
from locked import *
from accuracy_campaign import indices,add_counts
from metrics import refpair,score
import gc
out=Path('results/p10');out.mkdir(exist_ok=True,parents=True)
def record(name,rows):
    with (out/name).open('w',newline='') as f:
        w=csv.DictWriter(f,list(dict.fromkeys(k for r in rows for k in r)))
        w.writeheader();w.writerows(rows)
def run(rep):
    np.seterr(all='ignore')
    rows=[];probes=[]
    for s in shape_set('main')+shape_set('rect')+shape_set('new')+shape_set('12288,16384'):
        m,n,k,b,sh=s
        manifest=Path('results')/(label('half',s,rep)+'.json')
        meta=json.loads(manifest.read_bytes())
        seed=meta['seed']
        x,y=io(m,n,k,seed=seed)
        assert [digest(x),digest(y)]==meta['sources']
        i,j=indices(m,seed+555),indices(n,seed+881)
        u,v=x[i].astype('e'),y[:,j].astype('e')
        ref,den=refpair(u,v)
        c=Lab(x,y,native=True)
        cfg={name:g for name,g in meta['configs'].items() if name!='half_prepare'}
        info=dict(m=m,n=n,k=k,rep=rep,seed=seed,manifest=manifest.as_posix(),source_sha_a=meta['sources'][0],
                  source_sha_b=meta['sources'][1],manifest_sha=digest(manifest.read_bytes()),libsha=digest(Path(os.environ['MPG_LIB']).read_bytes()))
        assert info['libsha']==meta['libsha']
        basis=None;custom=None
        for q,g in cfg.items():
            c.poison();one(c,g)
            z=c.result()
            fin=exact16=0
            for b0 in range(0,m,512):
                t=z[b0:b0+512]
                fin+=int(np.isfinite(t).sum())
                exact16+=int((t==t.astype('e').astype('f')).sum())
            h=digest(z)
            if q=='half_nd':custom=h
            t=z[np.ix_(i,j)]
            z0=add_counts(score(t,ref,den,i,j,base=basis),t)
            if q=='half_nd':basis=z0['norm']
            rows.append(dict(**info,name=q,plan=json.dumps(g),sha=h,matching_nd=int(h==custom),
                             coverage='full' if len(i)==m and len(j)==n else 'sample256x256',all_num=m*n,
                             all_finite=fin,all_as_half=exact16,as_half_fraction=exact16/(m*n),**z0))
            del z,t
        print(caseid(s),rep,[(a['name'],round(a['as_half_fraction'],6),round(a['rf'],10)) for a in rows[-len(cfg):] if a['name'] in ('half_nd','half_vendor')],flush=True)
        record(f'precmap{rep}.csv',rows)
        c.close()
        if rep==1:
            for native in (True,False):
                c=Lab(x,y,native=native)
                if native:
                    pc=cfg
                    x.fill(0);y.fill(0)
                    x[:,0]=1;y[0]=1;x[:,1]=2.**-8;y[1]=2.**-9
                    expect=np.float32(1.+2.**-17)
                else:
                    pc={q:g for q,g in variants('device',*s).items() if g['alg'] in (0,-1)}
                    x.fill(0);y.fill(0)
                    x[:,0]=np.float32(1.+2.**-20);y[0]=1
                    expect=np.float32(1.+2.**-20)
                c.change(x,y)
                for q,g in pc.items():
                    c.poison();one(c,g)
                    z=c.result()
                    kept=np.count_nonzero(z==expect);single=np.count_nonzero(z==1.)
                    probes.append(dict(m=m,n=n,k=k,native=native,name=q,expected=float(expect),observed=float(z[0,0]),
                           num=m*n,correct=int(kept),to_one=int(single),plan=json.dumps(g),sha=digest(z)))
                    if not q.endswith('_vendor'):assert kept==m*n,(q,m,n,k,np.min(z),np.max(z),expect)
                    del z
                c.close()
            record('probe.csv',probes)
        del x,y,ref,den,u,v
        gc.collect()
if __name__=='__main__':run(int(sys.argv[1]))
