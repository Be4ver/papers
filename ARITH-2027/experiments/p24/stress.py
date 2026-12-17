"""Match 43 P2 stress distributions and extend compensated controls across K."""
from experiment import *
from accuracy_campaign import laws,checks,cfig
from integer_reference import exact_reference
from oracle import unpack,encode_ref
def write(name,rows):
    with (out/(name+'.csv')).open('w',newline='') as f:
        w=csv.DictWriter(f,list(dict.fromkeys(k for r in rows for k in r)))
        w.writeheader();w.writerows(rows)
def stress(rep):
    seed=checks[rep-1];n=256
    _,h=plan()
    trials=[(256,kind) for kind in laws]
    trials.extend((k,kind) for k in [128,512,2048,8192] for kind in ['normal','pos','chol','signed','mag-4','mag-6','narrow','cancel','cancelA','half','ties','imbalanced'])
    checksums=[];rows=[]
    for k,kind in trials:
        x,y=generate(kind,n,seed,k)
        c=TermLab(x,y)
        ref,den=refpair(x,y)
        if kind.startswith('cancel'):ref,_=exact_reference(x,y,kind)
        common=dict(m=n,n=n,k=k,kind=kind,rep=rep,seed=seed,src_a=digest(x),src_b=digest(y),ref=digest(ref),protocol=h,lib=binary,coverage='full')
        core=cfig(n,n,k,'fixed')
        # Preserve P2's arithmetic order for all non-P24 baselines.
        ctrls={q:core[q] for q in ('fp','fp_vendor','cast','onlyA','onlyB','w64','rot','L86','rot_guard','three','scaled','scale11','adaptive')}
        new=dict(recipe(7,256,128,128,2,4,8+64,2,5),pa=24,pb=0,protect=0,inv=4096.)
        anchor=None
        for key,cfg in {**ctrls,**family(new)}.items():
            if cfg.get('pa')==24:
                host,pp=expected(c,cfg)
                words=0
                sa,sb=(c.get(8,648)[640:642] if cfg['protect'] else (1.,1.))
                for side,v in enumerate((x,y)):
                    exp=encode_ref(v,7,side,127/128,cfg['inv'],sb if side else sa)
                    vals=unpack(c,cfg,side)
                    for got,e in zip(vals,exp):
                        assert np.array_equal(got,e,equal_nan=True),(k,kind,key,side,np.sum(got!=e))
                        words+=e.size
                c.poison();one(c,dict(cfg,group=8))
                arr=c.result()
                assert np.array_equal(arr,host,equal_nan=True),(kind,k,key,'array')
            c.poison();one(c,cfg)
            z=c.result()
            if cfg.get('pa')==24:
                assert np.array_equal(z,host,equal_nan=True),(kind,k,key,'ring')
                if np.isfinite(z).all():same(z,arr,key)
                checksums.append(dict(**common,name=key,hh=pp[0],lh=pp[1],hl=pp[2],words=words,sa=sa,sb=sb,
                    array=digest(arr),ring=digest(z),host=digest(host),bits=int(np.sum(z.view('u4')!=host.view('u4'))),
                    mismatch=int(np.sum((z!=host)&~(np.isnan(z)&np.isnan(host))))))
            stats=add_counts(score(z,ref,den,base=anchor),z)
            if anchor is None:anchor=stats['norm']
            rows.append(dict(**common,name=key,sha=digest(z),cfg=json.dumps(cfg,sort_keys=True,separators=(',',':')),**stats))
        c.close()
        print(rep,kind,k,len(rows),flush=True)
    write('stress_'+str(rep),rows);write('merge_'+str(rep),checksums)
if __name__=='__main__':
    np.seterr(all='ignore')
    stress(int(sys.argv[1]))
