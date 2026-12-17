"""Recompute every distinct output of the batched MIX trial using its own manifest.
The live outputs are checked against the measurement hashes before reusing a metric.
"""
import os
import sys
version=sys.argv[2] if len(sys.argv)>2 else 'p5'
assert version in ['p5','p7','p8','p13']
os.environ['MPG_LIB']=os.getenv(version.upper()+'_LIB',f'tmp/{version}/libmpg.so')
from lab import *
from locked import *
from metrics import score,refpair
from accuracy_campaign import add_counts,put,AC
import gc
def verify(rep):
    for shape in batches:
        m,n,k,b,sh=shape
        if version=='p13' and not sh:continue
        if version=='p8' and not (k in (256,384,512) and (sh==0 or k==512)):continue
        file='formal_'+caseid(shape)+f'_{rep}'
        tag=({'p5':'batch_ext_', 'p7':'local_ext_', 'p8':'panel_ext_', 'p13':'pair_ext_'}[version])+file+'_scores'
        if (AC/(tag+'.csv')).exists():continue
        z=json.loads((Path('results')/version/(file+'.json')).read_text())
        assert z['libsha']==hashlib.sha256(Path(os.environ['MPG_LIB']).read_bytes()).hexdigest()
        seed=z['seed']
        x,y=io(m,n,k,b,sh,seed)
        assert z['sources']==[digest(x),digest(y)]
        c=Lab(x,y,b,sh)
        rows=[];metrics={};base=None
        reference,den=refpair(x,y)
        for name,h in z['sha'].items():
            plan=z['configs'][name]
            if h not in metrics:
                c.poison()
                one(c,plan)
                out=c.result()
                assert digest(out)==h and np.isfinite(out).all(),(file,name,h,digest(out))
                score0=score(out.reshape(-1,n),reference.reshape(-1,n),den.reshape(-1,n),base=base)
                row=add_counts(score0,out)
                if name=='fp':base=row['norm']
                assert base is not None
                row['worst_batch'],row['worst_i']=divmod(int(row['worst_i']),m)
                metrics[h]=row
            rows.append(dict(m=m,n=n,k=k,batch=b,share=sh,seed=seed,rep=rep,coverage='full',kind='normal',
                             source_sha_a=z['sources'][0],source_sha_b=z['sources'][1],sha_gemm=h,
                             name=name,reference='full',plan=json.dumps(plan,sort_keys=True),**metrics[h]))
        assert all(r['rf']<1e-5 for r in rows if not r['name'].startswith('cast'))
        put(rows,tag)
        print(tag,len(rows),len(metrics),flush=True)
        c.close()
        del x,y,reference,den,out
        gc.collect()
if __name__=='__main__':verify(int(sys.argv[1]))
