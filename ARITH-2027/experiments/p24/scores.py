"""P24 follow-up, full references for all three timed, matched seeds.

Recreate the device arrays, requiring SHA-256 identity with every timed
manifest. Quantification uses the host only, after device release. Run
from the project root in a new, private working directory.
"""
import sys,os
from pathlib import Path
import shutil,csv,json,math,time
import numpy as np
from full_reference import normal,sha
from metrics import score
out=Path('results/p24')
def trial(rep):
    assert 1<=rep<=3
    manifest=out/f'device_8192_{rep}.json'
    x=json.loads(manifest.read_bytes())
    assert x['m']==x['k']==x['n']==8192 and x['condition']=='device'
    assert set(x['configs'])==set(x['outputs'])
    host=json.loads((out/f'host_8192_{rep}.json').read_bytes())
    assert all(x['outputs'][key]==h for key,h in host['outputs'].items())
    assert host['sources']==x['sources']
    for scope in ('pure','gap'):
        u=json.loads((out/(scope+'_8192_'+str(rep)+'.json')).read_bytes())
        assert x['sources']==u['sources'] and x['outputs']==u['outputs'] and x['libsha']==u['libsha']
    scratch=Path('tmp',f'p24_score_{rep}')
    scratch.mkdir(exist_ok=True)
    return x,scratch,sha(np.frombuffer(manifest.read_bytes(),np.uint8))
def capture(rep):
    x,scratch,signature=trial(rep)
    assert shutil.disk_usage(scratch).free>10*2**30
    from experiment import io,digest,binary,TermLab,one
    assert x['libsha']==binary
    a,b=io(8192,8192,8192,seed=x['seed'])
    assert x['sources']==[digest(a),digest(b)]
    c=TermLab(a,b)
    c.create(20*4*3*32768*4)
    for tag,g in x['configs'].items():
        c.poison();one(c,g)
        val=c.result()
        h=sha(val)
        assert h==x['outputs'][tag] and np.isfinite(val).all()
        path=scratch/(h+'.npy')
        if not path.exists():np.save(path,val)
        print(rep,tag,h,flush=True)
        del val
    c.release_ring();c.close()
    (out/f'capture_{rep}.json').write_text(json.dumps(dict(manifest=signature,lib=binary,
       hashes=x['outputs'],seed=x['seed'],pid=os.getpid(),sources=x['sources']),indent=1))
def evaluate(rep):
    x,scratch,signature=trial(rep)
    v=json.loads((out/f'capture_{rep}.json').read_bytes())
    assert v['manifest']==signature and v['hashes']==x['outputs']
    a,b=normal(8192,x['seed'])
    assert x['sources']==[sha(a),sha(b)]
    n=8192
    ref=np.empty((n,n),'d');den=np.empty_like(ref)
    a=a.astype('d');b=b.astype('d')
    t=time.monotonic()
    for i in range(0,n,1024):np.matmul(a[i:i+1024],b,out=ref[i:i+1024])
    tests=[]
    for i,j in [(0,0),(n-1,n-1),(0,n-1),(n-1,0),(n//3,n//2),(n//4,n//5)]:
        exact=math.fsum((a[i]*b[:,j]).tolist())
        delta=abs(ref[i,j]-exact)
        assert delta<=1e-11*np.sum(abs(a[i]*b[:,j]))+1e-30
        tests.append(dict(i=i,j=j,fsum=exact,blas=ref[i,j],delta=delta))
    np.abs(a,out=a);np.abs(b,out=b)
    for i in range(0,n,1024):np.matmul(a[i:i+1024],b,out=den[i:i+1024])
    del a,b
    reference=sha(ref)
    prev=Path(f'results/p23/reference_{rep}.json')
    if prev.exists():
        old=json.loads(prev.read_bytes())
        assert old['sha']==reference and old['den']==sha(den) and old['input']==x['sources']
    meta=dict(seed=x['seed'],input=x['sources'],sha=reference,den=sha(den),checks=tests,seconds=time.monotonic()-t,
         shape=[n,n,n],lib=x['libsha'],manifest=signature,numpy=np.__version__,coverage='full')
    (out/f'reference_{rep}.json').write_text(json.dumps(meta,indent=1))
    print('ref',rep,reference,flush=True)
    cache={};rows=[];base=None
    for name in ['fp']+sorted(set(x['outputs'])-{'fp'}):
        h=x['outputs'][name]
        if h not in cache:
            z=np.load(scratch/(h+'.npy'),mmap_mode='r')
            assert z.dtype==np.float32 and z.shape==ref.shape and sha(z)==h
            obs=score(z,ref,den,base=base)
            if base is None:base=obs['norm']
            obs.update(nan=int(np.isnan(z).sum()),inf=int(np.isinf(z).sum()))
            obs.update({f'fail{g}_count':int(round(obs[f'fail{g}']*n**2)) for g in (3,4,5)})
            cache[h]=obs
            del z
        rows.append(dict(name=name,rep=rep,seed=x['seed'],coverage='full',reference=reference,sha=h,lib=x['libsha'],
                     sample_rf=x['scores']['values'][name]['rf'],**cache[h]))
        print(rep,name,cache[h]['rf'],flush=True)
    target=out/f'matched_full_{rep}.csv'
    with target.open('w',newline='') as f:
        writer=csv.DictWriter(f,list(rows[0]))
        writer.writeheader();writer.writerows(rows)
    assert len(rows)==27 and all(r['num']==n*n and r['nonfinite']==0 for r in rows)
if __name__=='__main__':
    for s in sys.argv[2:]:{'capture':capture,'evaluate':evaluate}[sys.argv[1]](int(s))
