"""Two independent L1 release rings and two-dimensional subgroups."""
import os
os.environ['MPG_LIB']=os.getenv('P15_LIB','tmp/p15/libmpg.so')
from pace import *
from locked import *
out=Path('results/p15');out.mkdir(exist_ok=True)
def family():
    t=variants('device',8192,8192,8192)
    return dict(nd=native_nd(8192),nz=dict(native_pack(8192),scope=1),fp=t['fp'],cast=t['cast'],rot=t['rot'])
def params(base):
    # 6 controls with the baseline grouping; 30 genuine two-dimensional plans.
    for adv in [0,1,2]:
        for cache in (0,1):
            yield dict(base,style=5 if adv else base['style'],pa=adv,pb=cache)
    for h,w,sw in [(4,5,0),(4,5,3),(5,4,1),(5,4,2),(8,5,2),(5,8,3),(8,8,0),(10,2,2),(2,10,3),(6,7,1)]:
        for adv in [0,1,2]:
            yield dict(base,style=5,pa=adv,pb=1 if (sw&1) else 0,group=128+(h-1)*12+(w-1),sw=sw)
def plan():
    p=out/'protocol.json'
    z=dict(seeds=[4148767,4148771,4148789,4148807],families=family(),
           candidates={q:list(params(g)) for q,g in family().items()},
           selection='Minimum of medians of four blocks of five full-device calls. NZ uses prepared operands. No validation seeds used.')
    if not p.exists():p.write_text(json.dumps(z,indent=1))
    assert z==json.loads(p.read_bytes())
    return z,digest(p.read_bytes())
def verify(level):
    jobs=[(512,768,1024,1),(768,1024,1024,3),(1536,1280,2048,7),(1792,2048,2048,20)]
    if level=='smoke':jobs=jobs[:1]
    if level=='large':jobs=[(8192,8192,8192,20)]
    data,sha=plan()
    logs=[]
    for m,n,k,g in jobs:
        seed=seeds[0] if m==8192 else 4410007+g
        x,y=io(m,n,k,seed=seed)
        expected={r['name']:r['sha'] for r in csv.DictReader(open('results/paper_full.csv')) if r['reference']=='full'}
        for native in (True,False):
            c=Lab(x,y,native=native)
            for key,base in data['families'].items():
                if native!=(key in ['nd','nz']):continue
                c.poison();one(c,dict(base,cores=g));h=digest(c.result())
                if m==8192:assert h==expected['half_nd' if native else key]
                choices=data['candidates'][key]
                for j,v in enumerate(choices):
                    if level=='smoke' and j not in [2,5,7,17]:continue
                    cfg=dict(v,cores=g)
                    if m<8192:print('testing',m,n,k,key,j,g,flush=True)
                    c.poison();one(c,cfg,0,1 if m>=8192 else 3)
                    z=c.result()
                    assert digest(z)==h,(key,cfg,h,digest(z))
                    logs.append(dict(m=m,n=n,k=k,config=cfg,seed=seed,sha=h,plan_hash=sha,variant=key))
                print(m,n,k,g,key,len(logs),flush=True)
            c.close()
    save_json('p15/check_'+level,logs)
def run(rep):
    z,sha=plan();seed=z['seeds'][rep]
    n=8192;x,y=io(n,n,n,seed=seed)
    if rep==0:
        best={}
        for j,key in enumerate(z['families']):
            c=Lab(x,y,native=key in ('nd','nz'))
            jobs={f'{key}_{i:02}':g for i,g in enumerate(z['candidates'][key])}
            r=paced(c,jobs,seed+17*j,blocks=[5]*4,warm=6,label='train')
            w=min(jobs,key=lambda q:np.median(r['raw_us'][q]))
            r.update(m=n,n=n,k=n,seed=seed,rep=0,batch=1,share=0,native=c.native,sources=[digest(x),digest(y)],plan_hash=sha,best=w)
            save_json('p15/grid_'+key,r)
            best[key]=jobs[w]
            print(key,w,np.median(r['raw_us'][w]),jobs[w],flush=True)
            c.close()
        save_json('p15/freeze',dict(sha=sha,configs=best))
        return
    f=json.loads((out/'freeze.json').read_bytes())
    assert f['sha']==sha
    base=z['families'];best=f['configs']
    for mode in ('native','load','pure','native_long','load_long','pure_long','native_gap','load_gap','pure_gap'):
        label=f'p15/{mode}_{rep}'
        if Path('results',label+'.json').exists():continue
        c=Lab(x,y,native=mode.startswith('native'))
        if c.native:
            jobs=dict(half_nd=base['nd'],half_pk=base['nz'],half_dev=dict(base['nz'],scope=0),
                      nd_new=best['nd'],nz_new=best['nz'],dev_new=dict(best['nz'],scope=0),pack_new=dict(best['nz'],scope=2))
        else:
            jobs=dict(fp=base['fp'],fp_new=best['fp'],fp_vendor=dict(alg=-1),fp_old=old(0),
                fp_nd=core_set(n,n,n)['fp_nd'],fp_asym=core_set(n,n,n)['fp_asym'],
                rot=base['rot'],rot_new=best['rot'],cast=base['cast'],cast_new=best['cast'])
            if mode.startswith('pure'):
                for q in ['cast','cast_new','rot','rot_new']:jobs[q]=dict(jobs[q],scope=1)
            else:jobs['three']=core_set(n,n,n)['three']
        gap=.016 if mode.endswith('gap') else 0.
        blocks=[41]*3 if 'long' in mode else [3]*13+[2]
        data=paced(c,jobs,seed+len(mode)*123,blocks=blocks,warm=10,gap=gap,label=mode)
        data.update(m=n,n=n,k=n,batch=1,share=0,native=c.native,rep=rep,seed=seed,sources=[digest(x),digest(y)],
                    plan_hash=sha,freeze_hash=digest((out/'freeze.json').read_bytes()))
        save_json(label,data);show(label,data)
        c.close()
if __name__=='__main__':
    for arg in sys.argv[1:]:
        if arg in ('smoke','verify','large'):verify(arg)
        elif arg=='freeze':print(plan()[1])
        else:run(int(arg))
