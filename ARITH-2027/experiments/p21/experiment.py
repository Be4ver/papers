"""P21 per-lane K-band residence. Distinct training/test seeds. Tests use no profiling."""
import os
os.environ['MPG_LIB']=os.getenv('P21_LIB','tmp/p21/libmpg.so')
from pace import *
from locked import *
from check_cpu import traffic
import gc
out=Path('results/p21');out.mkdir(exist_ok=True)
families=['nd','nz','fp','cast','rot']
def native(key):return key in ('nd','nz')
def base(key):
    if key=='nd':return native_nd(8192)
    if key=='nz':return dict(native_pack(8192),scope=1)
    return core_set(8192,8192,8192)[key]
def reference(key,d):
    if key=='rot' and d==256:return 'rot_QP128'
    if native(key):return 'half_pk' if key=='nz' else 'half_nd'
    return key
def schedule(key,alt,variant,q,pin):
    cfg=base(key)
    alg=cfg['alg'];R=4 if alg==0 else 2
    bm,bn=(256,128) if not alt else (128,256)
    byte,s=[(256,2),(256,4),(512,2)][variant]
    d=byte//R
    # sw refers to groups along the wide dimension independently of orientation
    g,sw=(8,2) if q==4 else (5,0) if q==2 else (2,3)
    return dict(cfg,bm=bm,bn=bn,depth=d,stages=s,style=5,group=g,sw=sw,pa=q,pb=pin)
def grid(key):
    return {f'{key}_{a}{s}{q}{p}':schedule(key,a,s,q,p) for a in (0,1)
        for s in range(3) for q in (2,4) for p in (0,1,2)}
def check(level):
    cases={'smoke':[(1024,1024,1024,1)],'verify':[(1024,1024,512,1),(2048,2048,1024,3),
         (2048,4096,2048,7),(4096,2048,1024,20),(2048,2048,1024,20)],
         'large':[(8192,8192,8192,20)]}
    logs=[]
    for m,n,k,g in cases[level]:
        seed=seeds[0] if level=='large' else 7315001+g+m
        x,y=io(m,n,k,seed=seed)
        for key in families:
            c=Lab(x,y,native=native(key))
            pool=grid(key)
            if level=='smoke':pool={a:v for a,v in pool.items() if a[-2:]=='41' and a[-3]=='0'}
            if level=='large':pool={a:v for a,v in pool.items() if a[-2:] in ('41','22')}
            if min(m,n)>=2048 and level=='verify':
                for alt in (0,1):
                    for pin in (1,2):pool[f'{key}_{alt}08{pin}']=schedule(key,alt,0,8,pin)
            refs={}
            for name,plan in pool.items():
                cfg=dict(plan,scope=0,cores=g)
                code=reference(key,cfg['depth'])
                if code not in refs:
                    ctrl=dict(base(key),scope=0,cores=g)
                    if code=='rot_QP128':ctrl=dict(core_set(8192,8192,8192)[code],cores=g)
                    c.poison();one(c,ctrl);value=c.result();assert np.isfinite(value).all()
                    refs[code]=digest(value)
                    if m==8192:
                        full={r['name']:r['sha'] for r in csv.DictReader(open('results/paper_full.csv')) if r['reference']=='full'}
                        assert refs[code]==full[code],(code,refs[code],full[code])
                if level=='smoke':print('smoke',name,flush=True)
                c.poison();one(c,cfg,0,1 if m>=8192 else 3)
                actual=digest(c.result())
                assert actual==refs[code],(name,g,m,n,k,code,actual,refs[code])
                logs.append(dict(m=m,n=n,k=k,cores=g,key=key,ref=code,config=cfg,seed=seed,sha=actual,
                    gm_bytes=traffic(m,n,k,**cfg)))
            c.close();gc.collect()
            print('verified',level,key,m,n,k,g,len(logs),flush=True)
    save_json('p21/check_'+level,dict(lib=digest(Path(os.getenv('MPG_LIB')).read_bytes()),rows=logs))
def protocol():
    f=out/'protocol.json'
    goals=dict(nd=[0],nz=[1,0],fp=[0],cast=[0,1],rot=[0,1])
    doc=dict(configs={key:grid(key) for key in families},goals=goals,seeds=[7315103,7315109,7315141,7315183],
      method='For each family compare 24 pinned designs and 12 pin-free controls. Select the fastest pinned design from 15 trials per configuration. Keep QP64 for rot, log QP128 separately. Compare to the same grouped schedule with no pinning, and to P2 in three fresh seeds of 10+41. Validate results with frozen references. q8 is correctness only.')
    if not f.exists():f.write_text(json.dumps(doc,indent=1))
    assert doc==json.loads(f.read_bytes())
    return doc,digest(f.read_bytes())
def timed(rep):
    doc,sha=protocol();seed=doc['seeds'][rep];n=8192
    x,y=io(n,n,n,seed=seed);inputs=[digest(x),digest(y)]
    freeze=out/'freeze.json'
    if rep==0:
        winners={}
        for i,key in enumerate(families):
            c=Lab(x,y,native=native(key))
            for scope in doc['goals'][key]:
                file=f'p21/grid_{key}_{scope}'
                if Path('results',file+'.json').exists():
                    t=json.loads(Path('results',file+'.json').read_bytes());assert t['protocol']==sha
                else:
                    jobs={name:dict(v,scope=scope) for name,v in doc['configs'][key].items()}
                    t=paced(c,jobs,seed+101*i+scope,blocks=[3]*5,warm=5,label='train')
                    def best(ok):return min([name for name,v in jobs.items() if ok(v)],key=lambda z:np.median(t['raw_us'][z]))
                    t.update(m=n,n=n,k=n,batch=1,share=0,seed=seed,rep=rep,sources=inputs,native=c.native,
                     winner=best(lambda v:v['pb'] and not (key=='rot' and v['depth']!=128)),
                     allbest=best(lambda v:True),protocol=sha)
                    save_json(file,t)
                winners[key+str(scope)]=t['winner']
                print(key,scope,t['winner'],np.median(t['raw_us'][t['winner']]),t['allbest'],flush=True)
            c.close()
        assert not freeze.exists()
        freeze.write_text(json.dumps(dict(protocol=sha,selected=winners),indent=1))
        return
    selected=json.loads(freeze.read_bytes())
    assert selected['protocol']==sha
    def pick(key,scope):
        name=selected['selected'][key+str(scope)]
        return dict(doc['configs'][key][name],scope=scope)
    for i,mode in enumerate(['native','joint','pure','native_long','joint_long','pure_long','native_gap','joint_gap','pure_gap']):
        label=f'p21/{mode}_{rep}'
        if Path('results',label+'.json').exists():continue
        h=mode.startswith('native');p=mode.startswith('pure')
        c=Lab(x,y,native=h);jobs={};groups={}
        def add(key,scope,tag):
            plan=pick(key,scope)
            jobs[tag]=dict(base(key),scope=scope)
            jobs[tag+'_pin']=plan
            jobs[tag+'_group']=dict(plan,pb=0)
            groups[tag]=[tag,tag+'_pin',tag+'_group']
        if h:
            add('nd',0,'nd');add('nz',1,'nz');add('nz',0,'packed')
            jobs['pack_only']=dict(pick('nz',0),scope=2)
        else:
            add('fp',0,'fp');add('cast',int(p),'cast');add('rot',int(p),'rot')
            jobs.update(fp_vendor=dict(alg=-1),fp_old=old(0),fp_nd=core_set(n,n,n)['fp_nd'],fp_asym=core_set(n,n,n)['fp_asym'])
            groups['fp']+=['fp_vendor','fp_old','fp_nd','fp_asym']
            if not p:jobs['three']=core_set(n,n,n)['three']
        kw=dict(blocks=[41]*3) if mode.endswith('_long') else {}
        t=paced(c,jobs,seed+137*i,gap=.016 if mode.endswith('gap') else 0,label=mode,**kw)
        t.update(m=n,n=n,k=n,batch=1,share=0,seed=seed,rep=rep,sources=inputs,native=h,
                 protocol=sha,freeze_sha=digest(freeze.read_bytes()))
        if '_' not in mode:
            hashes={}
            for key,g in jobs.items():
                if g.get('scope')==2:continue
                c.poison();one(c,g)
                hashes[key]=digest(c.result())
            for tag,keys in groups.items():assert len({hashes[k] for k in keys})==1,(tag,hashes)
            if h:assert len(set(hashes.values()))==1,hashes
            t['outputs']=hashes
        save_json(label,t);show(label,t);c.close()
if __name__=='__main__':
    cmd=sys.argv[1]
    if cmd=='freeze':print(protocol()[1])
    elif cmd.isdigit():timed(int(cmd))
    else:check(cmd)
