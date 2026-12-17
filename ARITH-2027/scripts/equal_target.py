"""Prospective same-tolerance comparisons. No fitting to these draws.
Replay the stored configuration then score every output for each timing seed.
"""
from pace import *
from locked import *
from metrics import score,refpair,make
from accuracy_campaign import add_counts,put,AC
from predeclare import sample
import gc
out=Path('results/target')
out.mkdir(parents=True,exist_ok=True)
def protocol():
    shapes=[(1024,1024,k) for k in (128,512,2048,8192)]
    controls=['fp','fp_old','fp_nd','fp_vendor','cast','onlyA','onlyB','rot','L86','L90','rot_guard','w64','three','scaled','adaptive']
    return dict(seeds=[1876403,1876427,1876433],dims=shapes,
        configs={caseid(d):{q:comparison(*d,extent='short')[q] for q in controls} for d in shapes},
        kinds=['normal','chol','signed','narrow','half','cancel2','cancel','mag-6','mag5'],
        criteria={'abs_rf':[1e-3,1e-4,1e-5,1e-6,1e-7],'fp_factor':[2.,10.],'frac_at_1e_4':[0.01,0.0]},
        rule='Full output in every seed must be finite and pass. FP32 is eligible only if it passes too. Minimize pooled median latency.',
        perturbations={'cancel2':.01,'cancel':.00001})
def generate(m,n,k,kind,seed):
    rng=np.random.default_rng(seed)
    if kind=='narrow':return sample(kind,(m,k),rng),sample(kind,(k,n),rng)
    if kind in ('cancel','cancel2'):
        a,b=make('normal',m,n,k,seed)
        a[:,k//2:]=a[:,:k//2]
        b[k//2:]=-b[:k//2]
        b[k//2:,:n//2]+=np.float32(.01 if kind=='cancel2' else .00001)*np.random.default_rng(seed+1133).standard_normal((k//2,n//2),dtype='f')
        return a,b
    return make(kind,m,n,k,seed)
def run(rep):
    f=out/'plan.json'
    plan=json.dumps(protocol(),indent=1,sort_keys=True)
    if not rep:
        if not f.exists():f.write_text(plan)
        assert f.read_text()==plan
        print(hashlib.sha256(f.read_bytes()).hexdigest())
        return
    assert f.read_text()==plan
    z=protocol()
    seed=z['seeds'][rep-1]
    combos=list(itertools.product(z['dims'],z['kinds']))
    np.seterr(all='ignore')
    for ii in np.random.default_rng(seed).permutation(len(combos)):
        shape,kind=combos[ii]
        m,n,k=shape
        label=caseid(shape)+'_'+kind+f'_p{rep}'
        if (out/(label+'.json')).exists() and (AC/('target_'+label+'_scores.csv')).exists():continue
        x,y=generate(*shape,kind,seed)
        cfg=z['configs'][caseid(shape)]
        c=Lab(x,y)
        if not (out/(label+'.json')).exists():
            data=paced(c,cfg,seed+ii*17,label='conditional')
            data.update(m=m,n=n,k=k,batch=1,share=0,seed=seed,native=False,kind=kind,rep=rep,
                        sources=[digest(x),digest(y)],frozen_sha256=hashlib.sha256(f.read_bytes()).hexdigest())
            save_json('target/'+label,data)
        ref,den=refpair(x,y)
        base=None
        rows=[];cache={}
        for name,g in cfg.items():
            c.poison();one(c,g)
            t=c.result()
            sig=digest(t)
            if sig not in cache:
                cache[sig]=add_counts(score(t,ref,den,base=base),t)
            a=cache[sig]
            if name=='fp':base=a['norm']
            if name.startswith('fp'):assert a['nonfinite']==0
            rows.append(dict(kind=kind,name=name,m=m,n=n,k=k,seed=seed,rep=rep,sha_gemm=sig,
                             coverage='full',source_sha_a=digest(x) if name=='fp' else rows[0]['source_sha_a'],
                             source_sha_b=digest(y) if name=='fp' else rows[0]['source_sha_b'],**a))
        put(rows,'target_'+label+'_scores')
        print(label,len(rows),len(cache),[(r['name'],round(r['rf'],9)) for r in rows if r['name'] in ('fp','rot','adaptive')],flush=True)
        c.close();del ref,den,x,y,t,cache
        gc.collect()
if __name__=='__main__':run(int(sys.argv[1]))
