"""Matched, one-pass frontiers, including transfer of the same idea to binary32."""
import os
os.environ['MPG_LIB']=os.getenv('P11_LIB','tmp/p11/libmpg.so')
from pace import *
from locked import *
out=Path('results/p11');out.mkdir(exist_ok=True,parents=True)
def fam():
    return dict(fp=recipe(0,256,128,64,4,4,8,2,5,4096,3),
        half=native_pack(8192),cast=recipe(1,256,128,128,4,4,8,2,5,4096,3),
        rot=recipe(2,256,128,64,4,4,8,2,5,4096,7))
def config(g,r,c,u):
    assert g['bm']==256 and g['bn']==128 and g['layout']==4
    return dict(g,pa=u,stripe=r*256,cols=c*128)
def validate(large):
    log=[]
    tests=[(8192,8192,8192,20)] if large else [(768,512,512,1),(1536,896,512,3),(1024,1536,1024,7),(1792,1664,2048,20)]
    for m,n,k,cores in tests:
        seed=seeds[0] if large else 1249033+cores
        x,y=io(m,n,k,seed=seed)
        for name,g in fam().items():
            c=Lab(x,y,native=name=='half')
            g=dict(g,cores=cores)
            one(c,g);h=digest(c.result())
            if large:
                base={r['name']:r['sha'] for r in csv.DictReader(open('results/paper_full.csv')) if r['reference']=='full'}
                assert h==base['half_nd' if name=='half' else name]
            choices=policies() if large else [(2,2,u) for u in range(1,5)]
            for r,s,u in choices:
                v=config(g,r,s,u)
                c.poison();one(c,v,1,2)
                assert digest(c.result())==h,(m,n,k,v)
                c.poison();one(c,dict(v,trace=True))
                assert digest(c.result())==h
                trace=c.get(5,(60,32),'I')[:3*cores,:4].tolist()
                assert all(t[3]==3+int(u>2) for t in trace)
                log.append(dict(m=m,n=n,k=k,cores=cores,seed=seed,sha=h,name=name,plan=v,trace=trace))
            print(name,m,n,k,cores,len(log),flush=True)
            c.close()
    save_json('p11/check_'+('large' if large else 'small'),log)
def policies():
    return [(r,s,u) for r,s in [(5,8),(5,16),(5,20),(5,24),(4,20),(8,10),(10,8),(10,12),(10,16)] for u in [1,2,3,4]]
def protocol():
    return dict(families=fam(),training=2411303,rep=[2411307,2411321,2411353],policies=policies(),
        choose='lowest median full-device time among one-pass candidates. Baselines kept explicitly.')
def plan():
    data=json.dumps(protocol(),indent=1)
    f=out/'protocol.json'
    if not f.exists():f.write_text(data)
    assert f.read_text()==data
    return digest(f.read_bytes())
def train():
    h=plan()
    seed=protocol()['training'];n=8192
    x,y=io(n,n,n,seed=seed)
    best={}
    for j,(q,g) in enumerate(fam().items()):
        c=Lab(x,y,native=q=='half')
        cfg={f'run{i:02}':config(g,*s) for i,s in enumerate(policies())}
        cfg['split']=g
        t=paced(c,cfg,seed+201*j,blocks=(3,3,3,3,3),warm=6,label='train')
        w=min([s for s in cfg if s!='split'],key=lambda key:np.median(t['raw_us'][key]))
        t.update(m=n,n=n,k=n,batch=1,share=0,native=c.native,rep=0,seed=seed,plan_hash=h,best=w,sources=[digest(x),digest(y)])
        save_json('p11/grid_'+q,t);best[q]=cfg[w];c.close()
        print(q,w,best[q],np.median(t['raw_us'][w]),np.median(t['raw_us']['split']),flush=True)
    save_json('p11/freeze',dict(plan_hash=h,winners=best))
def bench(rep):
    f=out/'freeze.json'
    sets=json.loads(f.read_bytes())
    assert sets['plan_hash']==plan()
    seed=protocol()['rep'][rep-1];n=8192
    x,y=io(n,n,n,seed=seed)
    full=comparison(n,n,n)
    common=fam()
    for group in ['native','device']:
        c=Lab(x,y,native=group=='native')
        if c.native:
            cfg={k:v for k,v in native_jobs(n,n,n).items() if k!='half_vendor'}
            keys=['half']
        else:
            cfg={k:full[k] for k in ['fp','fp_old','fp_nd','fp_asym','fp_vendor','rot','cast','rot_mix','rot_wave','three']}
            keys=['fp','cast','rot']
        for key in keys:
            cfg[key+'_split']=common[key]
            cfg[key+'_front']=sets['winners'][key]
        for level in (['standard','steady','gap'] if rep<4 else ['standard']):
            label=f'p11/{group}_{level}_{rep}'
            if Path('results',label+'.json').exists():continue
            t=paced(c,cfg,seed+293*len(level),blocks=[41]*3 if level=='steady' else [3]*13+[2],
                    gap=.016 if level=='gap' else 0.,label=group+'_'+level)
            t.update(m=n,n=n,k=n,batch=1,share=0,native=c.native,rep=rep,seed=seed,freeze_sha=digest(f.read_bytes()),sources=[digest(x),digest(y)])
            save_json(label,t);show(label,t)
        c.close()
if __name__=='__main__':
    for arg in sys.argv[1:]:
        if arg=='smoke':validate(False)
        elif arg=='verify':validate(True)
        elif arg=='train':train()
        elif arg=='freeze':print(plan())
        else:bench(int(arg))
