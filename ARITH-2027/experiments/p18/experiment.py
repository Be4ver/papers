"""One process per trial. Experimental C220 paths, not the frozen P2 library."""
import os
os.environ['MPG_LIB']=os.getenv('P18_LIB','tmp/p18/libmpg.so')
from pace import *
from locked import *
from oracle import encode_ref
from check_cpu import image
import gc
out=Path('results/p18')
out.mkdir(exist_ok=True)
families=['half','cast','rot','fp']
def base(key):
    if key=='half':return dict(native_pack(8192),scope=1)
    return core_set(8192,8192,8192)[key]
def build(key,pa,pb,alt=0,chunk=4096):
    cfg=base(key)
    a=cfg['alg']
    bm,bn=(256,128) if not alt else (128,256)
    return dict(cfg,pa=pa,pb=pb,depth=[32,64,128][a],bm=bm,bn=bn,layout=4,
                stages=4,style=5,route=7 if a==2 else 3,chunk=chunk,
                group=8 if not alt else 2,sw=2 if not alt else 3)
def mask():
    return [(1,0),(2,0),(3,0),(1,1),(2,2),(3,1),(3,2),(3,3)]
def verify(level,keys=families):
    cases={'pack':[(512,768,512,1)],'smoke':[(512,768,512,1)],
      'verify':[(512,768,512,1),(768,1024,1024,3),(1536,1280,2048,7),(1792,2048,2048,20)],
      'large':[(8192,8192,8192,20)]}
    logs=[]
    for m,n,k,g in cases[level]:
        seed=seeds[0] if level=='large' else 5213051+g
        x,y=io(m,n,k,seed=seed)
        for key in keys:
            c=Lab(x,y,native=key=='half')
            ctrl=dict(base(key),cores=g)
            if level!='pack':
                c.poison();one(c,ctrl)
                ref=c.result()
                expected=digest(ref)
                if m==8192:
                    data={r['name']:r['sha'] for r in csv.DictReader(open('results/paper_full.csv')) if r['reference']=='full'}
                    assert expected==data['half_pk' if key=='half' else key]
            for alt in [0,1]:
                for chunk in ([4096] if level in ['large','smoke'] or key=='rot' else [4096,8192]):
                    checks={}
                    if level!='large':
                        for a in [1,2,3]:
                            cfg=dict(build(key,a,0,alt,chunk),scope=2,cores=g)
                            c.poison();one(c,cfg)
                            detail={}
                            for side,inp in enumerate((x,y)):
                                values=encode_ref(inp,cfg['alg'])
                                expect=image(values,cfg,side)
                                obs=c.get(3+side,expect.shape,expect.dtype)
                                if digest(expect)!=digest(obs):
                                    z=np.flatnonzero(expect!=obs)
                                    print('mismatch',key,alt,chunk,a,side,len(z),np.array(z[:12]),flush=True)
                                    print('expect',expect[:40],'obs',obs[:40],flush=True)
                                    raise AssertionError(cfg)
                                detail[str(side)]=digest(obs)
                            checks[a]=detail
                            logs.append(dict(kind='pack',m=m,n=n,k=k,cores=g,key=key,config=cfg,sha=detail))
                    if level=='pack':continue
                    for pa,pb in mask():
                        cfg=dict(build(key,pa,pb,alt,chunk),scope=0,cores=g)
                        if level=='smoke':print('test',key,alt,pa,pb,flush=True)
                        c.poison();one(c,cfg,0,1 if m>=8192 else 3)
                        result=c.result()
                        if digest(result)!=expected:
                            print('mismatch C',key,alt,pa,pb,np.sum(result!=ref),'ref',ref[0,:6],'out',result[0,:6],flush=True)
                            raise AssertionError(cfg)
                        logs.append(dict(kind='gemm',m=m,n=n,k=k,cores=g,key=key,config=cfg,seed=seed,sha=expected))
            c.close()
            print(level,key,m,g,len(logs),'OK',flush=True)
            gc.collect()
    name=level if keys==families else level+'_'+'_'.join(keys)
    save_json('p18/check_'+name,dict(lib=digest(Path(os.getenv('MPG_LIB')).read_bytes()),rows=logs))
def design():
    cfg={}
    for key in families:
        cfg[key]={}
        for alt in range(2):
            for pa,pb in mask():
                tag=f'{key}_{alt}{pa}{pb}'
                cfg[key][tag]=build(key,pa,pb,alt)
    return dict(configs=cfg,seeds=[5213089,5213101,5213129,5213137],selection='rank median of 15 ACL calls per plan on the training seed by scope and family. Same 16 plans for every family, test the prepared and joint winners on three disjoint seeds with 41 observations in random blocks. Include the forced two-sided direct route to expose losses.')
def protocol():
    doc=design()
    p=out/'protocol.json'
    if not p.exists():p.write_text(json.dumps(doc,indent=1))
    assert json.loads(p.read_bytes())==doc
    return doc,digest(p.read_bytes())
def timed(rep):
    doc,sha=protocol()
    seed=doc['seeds'][rep];n=8192
    x,y=io(n,n,n,seed=seed)
    freeze=out/'freeze.json'
    if rep==0:
        winners={}
        for step,key in enumerate(families):
            c=Lab(x,y,native=key=='half')
            for scope in [0,1]:
                file=f'p18/grid_{key}_{scope}'
                if Path('results',file+'.json').exists():
                    t=json.loads(Path('results',file+'.json').read_bytes())
                    assert t['protocol']==sha
                else:
                    jobs={name:dict(v,scope=scope) for name,v in doc['configs'][key].items()}
                    t=paced(c,jobs,seed+step*311+scope,blocks=[3]*5,warm=5,label='train')
                    win=min(jobs,key=lambda name:np.median(t['raw_us'][name]))
                    t.update(m=n,n=n,k=n,batch=1,share=0,seed=seed,rep=rep,sources=[digest(x),digest(y)],native=c.native,
                        winner=win,protocol=sha)
                    save_json(file,t)
                winners[key+str(scope)]=t['winner']
                print(key,scope,t['winner'],np.median(t['raw_us'][t['winner']]),flush=True)
            c.close()
        assert not freeze.exists()
        freeze.write_text(json.dumps(dict(protocol=sha,selected=winners),indent=1))
        return
    selected=json.loads(freeze.read_bytes())
    assert selected['protocol']==sha
    def pick(key,scope,direct=False):
        name=key+'_033' if direct else selected['selected'][key+str(0 if scope==2 else scope)]
        return dict(doc['configs'][key][name],scope=scope)
    def group(keys,scope):
        jobs={}
        for k0 in keys:
            jobs[k0+'_new']=pick(k0,scope)
            jobs[k0+'_direct']=pick(k0,scope,True)
            if scope!=2:jobs[k0]=dict(base(k0),scope=scope)
            if scope==2 and k0!='fp':jobs[k0]=dict(base(k0),scope=scope)
        if 'fp' in keys and scope<2:
            jobs.update(fp_vendor=dict(alg=-1),fp_old=old(0),fp_nd=core_set(n,n,n)['fp_nd'],fp_asym=core_set(n,n,n)['fp_asym'])
            if not scope:jobs['three']=core_set(n,n,n)['three']
        return jobs
    for mode in ['native','joint','pure','prepare','native_gap','joint_gap','pure_gap']:
        label=f'p18/{mode}_{rep}'
        if Path('results',label+'.json').exists():continue
        native=mode.startswith('native')
        c=Lab(x,y,native=native)
        if native:
            jobs=dict(half_nd=native_nd(n),half_pk=base('half'),half_dev=native_pack(n),
                       half_prepare=dict(base('half'),scope=2),pk_new=pick('half',1),dev_new=pick('half',0),
                       pk_direct=pick('half',1,True),dev_direct=pick('half',0,True),
                       encode_new=dict(pick('half',0),scope=2),encode_direct=dict(pick('half',0,True),scope=2))
        else:
            scope=2 if mode=='prepare' else int(mode.startswith('pure'))
            jobs=group(['fp','cast','rot'],scope)
        t=paced(c,jobs,seed+31*len(mode),gap=.016 if mode.endswith('gap') else 0,label=mode)
        t.update(m=n,n=n,k=n,batch=1,share=0,seed=seed,rep=rep,sources=[digest(x),digest(y)],native=native,
                 protocol=sha,freeze_sha=digest(freeze.read_bytes()))
        if 'gap' not in mode and mode!='prepare':
            hashes={}
            for key,g in jobs.items():
                if g.get('scope')==2:continue
                c.poison();one(c,g)
                hashes[key]=digest(c.result())
            if native:assert len(set(hashes.values()))==1,hashes
            else:
                for k0 in ['fp','cast','rot']:
                    assert len({v for k,v in hashes.items() if k.startswith(k0)})==1,(k0,hashes)
            t['outputs']=hashes
        save_json(label,t)
        show(label,t)
        c.close()
if __name__=='__main__':
    cmd=sys.argv[1]
    if cmd=='freeze':print(protocol()[1])
    elif cmd.isdigit():timed(int(cmd))
    else:verify(cmd,sys.argv[2:] or families)
