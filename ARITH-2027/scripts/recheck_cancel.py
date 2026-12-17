"""Replay the actual NPU predictions and compare them to integer references."""
from pathlib import Path
import os,sys
mode=sys.argv[1]
if mode=='guard':
    sys.path.insert(0,str(Path('experiments/p9').resolve()))
    import experiment as guard
from lab import *
import equal_target as target
import accuracy_campaign as stress
from metrics import score,refpair
from accuracy_campaign import add_counts
from integer_reference import exact_reference
import gc
out=Path('results/cancellation')
out.mkdir(exist_ok=True,parents=True)
np.seterr(all='ignore')
def candidates(rep):
    if mode=='guard':
        f=Path(f'results/p9/accuracy{rep}.csv')
        name='unbalanced'
        rec=[v for v in csv.DictReader(f.open()) if v['kind']==name]
        x,y=guard.generate(name,512,512,1024,int(rec[0]['seed']))
        yield name,f,rec,x,y,guard.plans(1024)
    elif mode=='stress':
        seed=stress.checks[rep-1]
        f=Path(f'results/accuracy/stress{seed}_scores.csv')
        for name in ['cancel','cancelA']:
            rec=[v for v in csv.DictReader(f.open()) if v['kind']==name and v['name']!='half_input_ref']
            x,y=stress.generate(name,256,seed)
            yield name,f,rec,x,y,{v['name']:json.loads(v['plan']) for v in rec}
    elif mode=='target':
        for m,n,k in target.protocol()['dims']:
            for name in ['cancel','cancel2']:
                stem=caseid((m,n,k))+'_'+name+f'_p{rep}'
                f=Path(f'results/accuracy/target_{stem}_scores.csv')
                v=json.loads(Path('results/target',stem+'.json').read_bytes())
                assert digest(Path(os.environ['MPG_LIB']).read_bytes())==v['libsha']
                rec=list(csv.DictReader(f.open()))
                x,y=target.generate(m,n,k,name,v['seed'])
                yield name,f,rec,x,y,v['configs']
    else:raise ValueError(mode)
def caseid(z):return '_'.join(map(str,z))
def save(p,rows):
    with p.open('w',newline='') as f:
        w=csv.DictWriter(f,rows[0]);w.writeheader();w.writerows(rows)
def run(rep):
    for label,f,obs,x,y,cfg in candidates(rep):
        m,k=x.shape;n=y.shape[1]
        path=out/(mode+'_'+label+'_'+str(k)+'_'+str(rep)+'.csv')
        if path.exists():continue
        print(label,rep,k,flush=True)
        ha,hb=digest(x),digest(y)
        assert all(d['source_sha_a']==ha and d['source_sha_b']==hb for d in obs)
        norm=lambda z:np.linalg.norm(z)
        ref,den=refpair(x,y)
        exact,extra=exact_reference(x,y,'cancel' if label=='cancel2' else label)
        reference_gap=norm(exact-ref)/norm(exact)
        evidence=dict(kind=label,rep=rep,m=m,n=n,k=k,source=mode,seed=int(obs[0]['seed']),
           inputs=[ha,hb],original=digest(ref),reference=digest(exact),gap=reference_gap,
           maximum=float(np.max(abs(exact-ref))),exact_norm=norm(exact),blas_norm=norm(ref),
           exact_zero=int((exact==0).sum()),blas_zero=int((ref==0).sum()),
           archive=f.as_posix(),record=digest(f.read_bytes()),lib=digest(Path(os.environ['MPG_LIB']).read_bytes()),**extra)
        c=Lab(x,y)
        assert obs[0]['name']=='fp'
        sums={};base=None;rows=[]
        for old in obs:
            name=old['name']
            g=cfg[name]
            if old.get('plan'):assert json.loads(old['plan'])==g
            c.poison();one(c,g);z=c.result();h=digest(z)
            assert h==old['sha_gemm'],(label,name,h,old['sha_gemm'])
            if h not in sums:
                row=add_counts(score(z,exact,den,base=base),z)
                if not base:base=row['norm']
                sums[h]=row
            rows.append(dict(source=mode,kind=label,rep=rep,m=m,n=n,k=k,seed=evidence['seed'],
               name=name,sha=h,reference_gap=reference_gap,original_rf=old['rf'],original_fail4=old['fail4'],
               original_amp=old['amplification'],**sums[h]))
        c.close()
        path.with_suffix('.json').write_text(json.dumps(evidence,indent=1,default=lambda s:s.item()))
        save(path,rows)
        print(label,k,len(rows),reference_gap,evidence['exact_zero'],evidence['blas_zero'],flush=True)
        del c,exact,ref,den,z
        gc.collect()
if __name__=='__main__':
    for rep in map(int,sys.argv[2:]):run(rep)
