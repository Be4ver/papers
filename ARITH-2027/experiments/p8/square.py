"""One 8192 sustained-throughput retune. Equal schedule sets for each kernel family.
A nondefault cache hint is an optimization trial, not a clock control.
"""
from experiment import *
def family():
    s=(8192,8192,8192,1,0)
    t=variants('device',*s)
    h=variants('half',*s)
    return dict(nd=h['half_nd'],nz=h['half_pk'],fp=t['fp'],rot=t['rot'],cast=t['cast'])
def policies():
    return [(w,g,mask) for w,g in [(2,8),(0,13),(2,16),(3,2),(2,20),(1,10),(2,5),(0,32),(1,4),(2,10)] for mask in (0,1)]+[(2,8,mask) for mask in (2,3,4,5,6,7)]
def validate():
    rows=[]
    for n in [1024,8192]:
        seed=seeds[0] if n==8192 else 3923701
        x,y=io(n,n,n,seed=seed)
        hashes={r['name']:r['sha'] for r in csv.DictReader(open('results/paper_full.csv')) if r['reference']=='full'}
        for raw in [False,True]:
            c=Lab(x,y,native=raw)
            for q,g in family().items():
                if raw!=(q in ('nd','nz')):continue
                one(c,g);h=digest(c.result())
                if n==8192:assert h==hashes['half_nd' if raw else q]
                for sw,group,mask in policies():
                    v=dict(g,pa=mask,sw=sw,group=group)
                    c.poison();one(c,v)
                    z=c.result()
                    assert digest(z)==h,(q,v,n,h,digest(z))
                    rows.append(dict(n=n,name=q,plan=v,sha=h,seed=seed))
                print('verified',q,n,len(rows),flush=True)
            c.close()
    save_json('p8/square_checks',rows)
def policy():
    return dict(schedules=policies(),train_seed=6619301,rep_seeds=[6619319,6619331,6619373],
                score='min of pooled medians on uninterrupted five-call blocks',families=family(),
                train_blocks=[5]*4,steady_blocks=[41]*3)
def run(rep):
    plan=out/'policy.json'
    if rep<0:
        if not plan.exists():plan.write_text(json.dumps(policy(),indent=1))
        print(hashlib.sha256(plan.read_bytes()).hexdigest())
        return
    proto=json.loads(plan.read_text())
    assert proto==json.loads(json.dumps(policy()))
    n=8192;seed=proto['rep_seeds'][rep-1] if rep else proto['train_seed']
    x,y=io(n,n,n,seed=seed)
    if rep==0:
        for j,(q,base1) in enumerate(family().items()):
            label=f'p8/grid_{q}'
            if Path('results',label+'.json').exists():continue
            raw=q in ('nd','nz')
            c=Lab(x,y,native=raw)
            jobs={f'{q}_{i:02}':dict(base1,sw=sw,group=group,pa=mask) for i,(sw,group,mask) in enumerate(policies())}
            data=paced(c,jobs,seed+17*j,blocks=proto['train_blocks'],warm=6,label='training')
            win=min(jobs,key=lambda key:np.median(data['raw_us'][key]))
            data.update(m=n,n=n,k=n,batch=1,share=0,best=win,seed=seed,native=raw,rep=0,sources=[digest(x),digest(y)])
            print(q,win,jobs[win],np.median(data['raw_us'][win]),flush=True)
            save_json(label,data)
            c.close()
        return
    base1=family()
    src={q:json.loads((out/f'grid_{q}.json').read_text()) for q in base1}
    best={q:t['configs'][t['best']] for q,t in src.items()}
    for mode in ('native','load','pure','native_long','load_long','pure_long','native_gap','load_gap','pure_gap'):
        label=f'p8/square_{mode}_{rep}'
        if Path('results',label+'.json').exists():continue
        raw=mode.startswith('native')
        c=Lab(x,y,native=raw)
        if raw:
            jobs=dict(half_nd=base1['nd'],half_pk=base1['nz'],half_dev=dict(base1['nz'],scope=0),
                      nd_new=best['nd'],nz_new=best['nz'],dev_new=dict(best['nz'],scope=0),
                      pack_new=dict(best['nz'],scope=2))
        else:
            jobs=dict(fp=base1['fp'],fp_new=best['fp'],fp_vendor=dict(alg=-1),fp_old=old(0),
                fp_nd=core_set(n,n,n)['fp_nd'],rot=base1['rot'],rot_new=best['rot'],cast=base1['cast'],cast_new=best['cast'])
            if mode.startswith('pure'):
                for q in ['cast','cast_new','rot','rot_new']:jobs[q]=dict(jobs[q],scope=1)
            else:jobs['three']=core_set(n,n,n)['three']
        gap=.016 if mode.endswith('gap') else 0.
        blocks=proto['steady_blocks'] if 'long' in mode else [3]*13+[2]
        data=paced(c,jobs,seed+len(mode)*123,blocks=blocks,warm=10,gap=gap,label='square_'+mode)
        data.update(m=n,n=n,k=n,batch=1,share=0,native=raw,rep=rep,seed=seed,sources=[digest(x),digest(y)],
                    policy_sha=hashlib.sha256(plan.read_bytes()).hexdigest())
        save_json(label,data)
        show(label,data)
        c.close()
if __name__=='__main__':
    if sys.argv[1]=='check':validate()
    else:run(int(sys.argv[1]))
