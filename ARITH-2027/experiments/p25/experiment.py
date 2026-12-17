"""ND prefix and asynchronous selective relayout fused in the initial MIX task."""
import os
os.environ['MPG_LIB']=os.getenv('P25_LIB','tmp/p25/libmpg.so')
from pace import *
from locked import *
from check_cpu import split,traffic
import gc
out=Path('results/p25');out.mkdir(exist_ok=True)
binary=digest(Path(os.getenv('MPG_LIB')).read_bytes())
def policy(native,i,mask,axis,cut,cores=20):
    assert mask in (1,2,3) and cut%256==0 and cut>0
    bm,bn=(256,128) if i%2==0 else (128,256)
    d=(128 if i<2 else 256)//(1 if native else 2)
    s=4 if i<2 else 2
    g,w=(8,2) if bm==256 else (2,3)
    return dict(recipe(int(native),bm,bn,d,s,4,g,w,5,8192 if native else 4096,3),
            pa=25,pb=8*(cut//256)+4*axis+mask,cores=cores)
def configs(native):
    return {f'p{i}{mask}{axis}{cut//256}':policy(native,i,mask,axis,cut)
        for i in range(4) for mask in (1,2,3) for axis in (0,1) for cut in (512,1024,1536)}
def plan():
    obj=dict(candidates={q:configs(q=='nd') for q in ('nd','fp')},
      seeds=[12625001,12625013,12625021,12625037],
      selection='Full 8192^3. 72 plans each, 5 warmups then 5 randomized blocks of 3 calls. Minimize median for each mask and for the combined bank. Freeze on first seed only. Three validation seeds. Measure raw ND, partial relayout, the AIC-only schedule and a serialized schedule in addition to the concurrent schedule. Include existing F32 controls, vendor and rot128.')
    f=out/'protocol.json'
    if not f.exists():f.write_text(json.dumps(obj,indent=1))
    assert json.loads(f.read_bytes())==obj
    return obj,digest(f.read_bytes())
def baseline(native):
    return native_nd(8192) if native else core_set(8192,8192,8192)['fp']
def packed(c,g,ref):
    r,s,mask=split(g)
    params=[]
    for side in (0,1):
        buf=c.get(3+side,c.nb if side else c.na,'u2' if c.native else 'u4')
        start=(s if side else r)*c.k if mask&(1<<side) else len(buf)
        if start:assert (buf[:start]==np.iinfo(buf.dtype).max).all()
        if start<len(buf):assert digest(buf[start:])==digest(ref[side][start:])
        params.append(dict(unused=start,live=len(buf)-start,sha=digest(buf)))
    return params
def verify(level):
    jobs={'smoke':[(512,512,512,1)],'check':[(768,1024,1024,3),(1536,1280,2048,7),(1792,2048,2048,20)],
       'large':[(8192,8192,8192,20)]}[level]
    rows=[]
    for m,n,k,cores in jobs:
        seed=3102401 if m==8192 else 12625200+cores
        x,y=io(m,n,k,seed=seed)
        for native in (True,False):
            c=Lab(x,y,native=native)
            c.poison();one(c,dict(baseline(native),cores=cores));ref=digest(c.result())
            if m==8192:
                gold=next(r for r in csv.DictReader(open('results/paper_full.csv')) if r['reference']=='full' and r['name']==('half_nd' if native else 'fp'))
                assert gold['sha']==ref
            for i in range(4):
                init=policy(native,i,3,0,256,cores)
                c.poison();one(c,dict(init,pa=0,pb=0,scope=2))
                copy=[c.get(3+side,c.nb if side else c.na,'u2' if native else 'u4') for side in (0,1)]
                for mask in [1,2,3]:
                    for axis in [0,1]:
                        if level=='smoke' and not ((i in (0,3)) and (mask==3 or axis==i%2)):continue
                        cut=1024 if level=='large' else (256 if (mask+i)%2==0 else (n if axis else m)-256)
                        cfg=policy(native,i,mask,axis,cut,cores)
                        if level=='smoke':print(m,n,k,native,i,mask,axis,flush=True)
                        plans=[cfg,dict(cfg,pa=26),dict(cfg,scope=1),dict(cfg,scope=2)] if level=='check' else [cfg]
                        for z in plans:
                            c.poison();one(c,z,0,2 if level=='check' else 1)
                            obs=c.result()
                            if z['scope']!=2:
                                assert digest(obs)==ref,(z,ref,digest(obs),np.isnan(obs).sum())
                            else:assert (obs.view('u4')==0xffffffff).all()
                            evidence=packed(c,z,copy) if z['scope']!=1 else []
                            rows.append(dict(m=m,n=n,k=k,native=native,cores=cores,seed=seed,plan=z,pack=evidence,
                                 ref=ref,output=digest(obs),**traffic(m,n,k,z)))
                del copy
                print(level,m,n,k,native,i,len(rows),flush=True)
            c.close();gc.collect()
    save_json('p25/check_'+level,dict(libsha=binary,rows=rows))
def train():
    doc,h=plan();seed=doc['seeds'][0]
    x,y=io(8192,8192,8192,seed=seed)
    picked={};checks={}
    for q,bank in doc['candidates'].items():
        native=q=='nd'
        c=Lab(x,y,native=native)
        t=paced(c,bank,seed+int(native),blocks=[3]*5,warm=5,label='train')
        c.poison();one(c,baseline(native));ref=digest(c.result())
        record={}
        for name,g in bank.items():
            c.poison();one(c,g);z=c.result()
            assert digest(z)==ref,(q,name,digest(z),ref)
            record[name]=ref
        c.close()
        t.update(protocol=h,native=native,m=8192,n=8192,k=8192,rep=0,seed=seed,sources=[digest(x),digest(y)],outputs=record)
        path=out/('grid_'+q+'.json')
        save_json('p25/grid_'+q,t)
        checks[q]=digest(path.read_bytes())
        rank=sorted(bank,key=lambda name:np.median(t['raw_us'][name]))
        picked[q]={str(mask):next(name for name in rank if not mask or bank[name]['pb']%4==mask) for mask in range(4)}
        print(q,[(key,name,np.median(t['raw_us'][name])) for key,name in picked[q].items()],flush=True)
    f=out/'freeze.json';assert not f.exists()
    f.write_text(json.dumps(dict(protocol=h,sha=binary,picked=picked,grids=checks),indent=1))
if __name__=='__main__':
    cmd=sys.argv[1]
    if cmd=='freeze':print(plan()[1])
    elif cmd=='train':train()
    else:verify(cmd)
