"""Out-of-shape generalization. Only the frozen 8192 policy is loaded. No pilot or tuning on this set."""
from pace import *
from locked import *
from accuracy_campaign import evaluate,put
import gc,math
def cases():
    for n in (768,1280,2304,3328,4608,5632,7168):yield n,n,n
    yield from [(8192,128,8192),(128,8192,8192),(4096,1024,4096),(1024,4096,4096)]
def transfer(m,n,k):
    p=core_set(8192,8192,8192)
    keep=primary+['L86','L90','adaptive','rot_guard','fp_vendor','fp_nd','fp_asym','rot_QP128']
    z={}
    for q in keep:
        v=p[q].copy()
        if v['alg']>=0:
            if m==128 and v['bm']==256 or n==128 and v['bn']==256:v['bm'],v['bn']=v['bn'],v['bm']
            assert m%v['bm']==n%v['bn']==0
        z[q]=v
    for i in range(4):z[primary[i]+'_old']=old(i)
    return z
def manifest():
    return dict(seeds=[7231123,7231147,7231169],cases={caseid(j):transfer(*j) for j in cases()},
                source=hashlib.sha256(Path('results/grid_8192_8192_8192_frozen.json').read_bytes()).hexdigest())
def run(rep):
    out=Path('results/transfer')
    out.mkdir(exist_ok=True)
    f=out/'plan.json'
    if rep==0:
        if not f.exists():f.write_text(json.dumps(manifest(),indent=1))
        print(hashlib.sha256(f.read_bytes()).hexdigest())
        return
    protocol=json.loads(f.read_text())
    assert protocol==manifest()
    seed=protocol['seeds'][rep-1]
    for m,n,k in cases():
        inputs=io(m,n,k,seed=seed)
        tag='transfer/'+caseid([m,n,k])+f'_p{rep}'
        gt=out/(caseid([m,n,k])+f'_p{rep}.json')
        cfg=protocol['cases'][caseid([m,n,k])]
        if not gt.exists():
            c=Lab(*inputs)
            stats=paced(c,cfg,seed+k+m,label='transfer')
            stats.update(m=m,n=n,k=k,batch=1,share=0,native=False,seed=seed,rep=rep,
                         sources=[digest(x) for x in inputs],frozen_sha256=hashlib.sha256(f.read_bytes()).hexdigest())
            save_json(tag,stats)
            c.close()
        acc='transfer_'+caseid([m,n,k])+f'_p{rep}'
        if not Path('results/accuracy/'+acc+'_scores.csv').exists():
            rows,_,_=evaluate(inputs,'normal',seed,'matched',cfg=cfg,components=False,decompose=False,csv_key=acc)
            put(rows,acc+'_scores')
            print(acc,len(rows),flush=True)
        del inputs
        gc.collect()
if __name__=='__main__':run(int(sys.argv[1]))
