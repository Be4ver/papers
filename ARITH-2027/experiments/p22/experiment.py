"""P22 tight last tiles, tested against P2 and independent NumPy packetization."""
import os
os.environ['MPG_LIB']=os.getenv('P22_LIB','tmp/p22/libmpg.so')
from pace import *
from locked import *
from check_cpu import shapes,traffic,points,borders
from flex_lab import FlexLab as Lab,TILES
from oracle import encode_ref
import gc
assert shapes==TILES
out=Path('results/p22');out.mkdir(exist_ok=True)
families=['nd','nz','fp','cast','rot']
def native(key):return key in ('nd','nz')
def base(key):
    if key=='nd':return native_nd(8192)
    if key=='nz':return dict(native_pack(8192),scope=1)
    return core_set(8192,8192,8192)[key]
def reference(key):
    if native(key):return 'half_pk' if key=='nz' else 'half_nd'
    return key
def schedule(key,t,r):
    cfg=base(key)
    alg=cfg['alg'];R=4 if alg==0 else 2
    bm,bn=shapes[t]
    byte,s,g,sw=[(256,4,8,2),(512,2,2,3),(256,2,5,0),(512,2,10,2)][r]
    if key=='rot':
        byte=256
        if r==1:s=4
    return dict(cfg,bm=bm,bn=bn,depth=byte//R,stages=s,style=5,group=g,sw=sw,pa=22)
def grid(key):
    return {f'{key}_{t}{r}':schedule(key,t,r) for t in range(len(shapes)) for r in range(4)}
def cpu_hash(x,right,cfg):
    alg=cfg['alg']
    parts=encode_ref(x,alg,right)
    wide=cfg['bn'] if right else cfg['bm']
    k=x.shape[0 if right else 1];limit=x.shape[1 if right else 0]
    d=cfg['depth']//len(parts)
    line=8 if alg==0 else 16
    hasher=hashlib.sha256()
    bd=borders(limit,wide)
    for i,end in zip(bd,bd[1:]):
        for j in range(0,k,d):
            sub=[part[j:j+d,i:end] if right else part[i:end,j:j+d] for part in parts[::-1]]
            tile=np.concatenate(sub,axis=0 if right else 1)
            h,w=tile.shape
            hasher.update(np.ascontiguousarray(tile.reshape(h,w//line,line).transpose(1,0,2)))
    return hasher.hexdigest()
def check(level):
    cases={'smoke':[(512,768,512,1)],'verify':[(512,768,512,1),(640,896,512,3),
         (1536,1280,1024,7),(1024,2048,1024,20),(2048,2048,2048,20)],
         'large':[(8192,8192,8192,20)]}
    logs=[]
    for m,n,k,g in cases[level]:
        seed=seeds[0] if level=='large' else 7415301+g+m
        x,y=io(m,n,k,seed=seed)
        for key in families:
            c=Lab(x,y,native=native(key))
            pool=grid(key)
            if level=='smoke':pool={a:v for a,v in pool.items() if a[-2:] in ['60','20','31','00']}
            if level=='verify' and g==3:
                for t in range(7):
                    pool[f'{key}_pad{t}']=dict(schedule(key,t,0),layout=4,route=0,chunk=2048)
            code=reference(key)
            ctrl=dict(base(key),scope=0,cores=g)
            # Pad only the independent P2 reference to a whole output tile.
            # The inputs under test remain tightly stored. Keep Q/P panels of 64.
            refpad=((-m)%ctrl['bm'],(-n)%ctrl['bn'])
            if any(refpad):
                refc=Lab(np.pad(x,((0,refpad[0]),(0,0))),np.pad(y,((0,0),(0,refpad[1]))),native=native(key))
                refc.poison();one(refc,ctrl)
                value=np.ascontiguousarray(refc.result()[:m,:n])
                refc.close()
            else:
                c.poison();one(c,ctrl);value=c.result()
            assert np.isfinite(value).all()
            ref=digest(value)
            if m==8192:
                full={r['name']:r['sha'] for r in csv.DictReader(open('results/paper_full.csv')) if r['reference']=='full'}
                assert ref==full[code],(key,ref,full[code])
            for name,plan in pool.items():
                cfg=dict(plan,scope=0,cores=g)
                if level=='smoke':print('smoke',name,flush=True)
                c.poison();one(c,cfg,0,1 if m>=8192 else 3)
                value=c.result();actual=digest(value)
                assert actual==ref,(name,g,m,n,k,code,actual,ref,np.sum(~np.isfinite(value)))
                words=[]
                if cfg['layout']==4 and (g in [1,3,7] or level=='large' and name[-2:]=='60'):
                    for j,data in enumerate([x,y]):
                        # buffers have FP32 capacity even if only one FP16 plane is used
                        words_used=data.size*(1 if cfg['alg']==1 else 2)
                        assert 2*words_used<=c.sizes[3+j]
                        saved=digest(c.get(3+j,words_used,'u2'))
                        expected=cpu_hash(data,bool(j),cfg)
                        assert saved==expected,(name,j,saved,expected)
                        words.append(saved)
                _,ratio=points(m,n,cfg['bm'],cfg['bn'],cfg['group'],cfg['sw'],g)
                logs.append(dict(m=m,n=n,k=k,cores=g,key=key,ref=code,refpad=refpad,config=cfg,seed=seed,sha=actual,packed_sha=words,
                    gm_bytes=traffic(m,n,k,**cfg),imbalance=ratio))
            c.close();gc.collect()
            print('verified',level,key,m,n,k,g,len(logs),flush=True)
    save_json('p22/check_'+level,dict(lib=digest(Path(os.getenv('MPG_LIB')).read_bytes()),rows=logs))
def protocol():
    f=out/'protocol.json'
    goals=dict(nd=[0],nz=[1,0],fp=[0],cast=[0,1],rot=[0,1])
    doc=dict(configs={key:grid(key) for key in families},goals=goals,seeds=[7415503,7415509,7415541,7415583],
      method='Each family compares 5 new shapes and 2 original shapes at 4 settings per shape. Select fastest among the five new shapes only using 15 trials per configuration. Compare with the same dynamic kernel using 256 x 128 and the P2 baseline. Confirm full hash and use three held-out seeds with 10+41. All rot tests use QP64.')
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
                file=f'p22/grid_{key}_{scope}'
                if Path('results',file+'.json').exists():
                    t=json.loads(Path('results',file+'.json').read_bytes());assert t['protocol']==sha
                else:
                    jobs={name:dict(v,scope=scope) for name,v in doc['configs'][key].items()}
                    t=paced(c,jobs,seed+101*i+scope,blocks=[3]*5,warm=5,label='train')
                    def best(ok):return min([name for name,v in jobs.items() if ok(v)],key=lambda z:np.median(t['raw_us'][z]))
                    t.update(m=n,n=n,k=n,batch=1,share=0,seed=seed,rep=rep,sources=inputs,native=c.native,
                     winner=best(lambda v:max(v['bm'],v['bn'])<256),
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
        label=f'p22/{mode}_{rep}'
        if Path('results',label+'.json').exists():continue
        h=mode.startswith('native');p=mode.startswith('pure')
        c=Lab(x,y,native=h);jobs={};groups={}
        def add(key,scope,tag):
            plan=pick(key,scope)
            jobs[tag]=dict(base(key),scope=scope)
            jobs[tag+'_rect']=plan
            jobs[tag+'_usual']=dict(plan,bm=256,bn=128)
            groups[tag]=[tag,tag+'_rect',tag+'_usual']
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
