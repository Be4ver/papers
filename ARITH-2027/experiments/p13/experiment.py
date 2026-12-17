"""P13. Compose two neighboring output blocks *only* for a shared operand."""
import os
os.environ['MPG_LIB']=os.getenv('P13_LIB','tmp/p13/libmpg.so')
from pace import *
from locked import *
out=Path('results/p13');out.mkdir(exist_ok=True)
def config(a,style=3,layout=0,w=0,slots=2,sw=0,cores=20,scope=0,chunk=8192):
    tag=217+(slots-2)*8+w-1 if w else 241
    assert a in [0,1,2] and layout in [0,1,4] and style in (2,3)
    assert not w or (1<=w<=8 and 2<=slots<=4 and a and not scope)
    assert a or not layout
    return dict(recipe(a,128,128,128,4 if a==1 else 2,layout,tag,sw,style,chunk,7 if a==2 else 3),
                cores=cores,scope=scope)
def choices(a):
    if not a:
        for st in (2,3):yield f'fp_{st}',config(a,st)
        return
    for st,layout in itertools.product([2,3],[0,1,4]):
        for w,s in [(1,2),(1,3),(1,4),(2,2),(2,3),(3,2)]:
            for sw in [0,1,2,3]:
                yield f'{primary[a]}_{st}_{layout}_{w}_{s}_{sw}',config(a,st,layout,w,s,sw)
        yield f'{primary[a]}prep_{st}_{layout}',config(a,st,layout,scope=1)
    for lay,chn in itertools.product([0,1],[4096,8192]):
        yield f'{primary[a]}split_{lay}_{chn}',config(a,3,lay,chunk=chn)
def standard(a,cores):
    return dict(config(a,cores=cores),group=1)
def verify(smoke):
    cases=[(1,6,128),(3,34,256),(7,14,384),(20,4,128),(20,326,384),(20,320,512)]
    rows=[]
    for cores,b,k in cases[:1] if smoke else cases:
        for sh in [1,2]:
            seed=2981801+sh+cores+b
            x,y=io(128,128,k,b,sh,seed)
            for native in [False,True]:
                c=Lab(x,y,b,sh,native)
                for a in ([1] if native else [0,1,2]):
                    c.poison();one(c,standard(a,cores));z=c.result();h=digest(z)
                    assert np.isfinite(z).all()
                    for st in ([3] if smoke else [2,3]):
                        for lay in ([0] if not a or smoke else [0,1,4]):
                            for j in (range(1 if not a or native else 2 if smoke else 7)):
                                w=[0,1,1,1,2,3,2][j]
                                g=config(a,st,lay,w,2+j%3,j%4,cores,0)
                                print('check',cores,b,k,sh,native,a,st,lay,j,flush=True)
                                c.poison();one(c,g);v=c.result()
                                assert digest(v)==h,(g,sh,k,b,np.argwhere(v!=z)[:3],v.flat[0],z.flat[0])
                                one(c,g,1,3);assert digest(c.result())==h
                                rows.append(dict(k=k,share=sh,cores=cores,batch=b,ref=h,native=native,plan=g,seed=seed))
                c.close()
    save_json('p13/check_'+('small' if smoke else 'all')+'_acl'+os.getenv('MPG_DEVICE','1'),rows)
    print('OK',len(rows))
def plan():
    p=out/'plan.json'
    d=dict(seeds=[2511081,2511083,2511097,2511131],shapes=[list(s) for s in batches if s[-1]],
           map=dict([c for a in [0,1,2] for c in choices(a)]),
           policy='minimum training median per family. New seeds use P7 and optimized FP32 alongside the winners.')
    if not p.exists():p.write_text(json.dumps(d,indent=1))
    assert json.loads(p.read_bytes())==d
    return d,digest(p.read_bytes())
def trial(rep):
    protocol,sha=plan()
    for shape in protocol['shapes']:
        m,n,k,b,sh=shape
        path=f'p13/{"grid" if rep==0 else "formal"}_{caseid(shape)}_{rep}'
        if Path('results',path+'.json').exists():continue
        seed=protocol['seeds'][rep]
        x,y=io(*shape,seed)
        c=Lab(x,y,b,sh)
        refs={}
        for i in [0,1,2]:
            one(c,standard(i,20));refs[i]=digest(c.result())
        if not rep:
            jobs=protocol['map']
            for name,g in jobs.items():
                c.poison();one(c,g)
                assert digest(c.result())==refs[g['alg']],(shape,g)
            data=paced(c,jobs,seed+sh+k,blocks=(4,)*4,warm=5,label='p13grid')
            data['best']={q:min((key for key in jobs if key.split('_')[0]==q),key=lambda name:np.median(data['raw_us'][name]))
                         for q in ['fp','cast','rot','castprep','rotprep','castsplit','rotsplit']}
            print('grid',k,sh,[(key,round(np.median(data['raw_us'][key]),2)) for key in data['best'].values()],flush=True)
        else:
            src=json.loads((out/f'grid_{caseid(shape)}_0.json').read_bytes())
            assert src['design']==sha
            p7=json.loads(Path(f'results/p7/formal_{caseid(shape)}_1.json').read_bytes())
            jobs={q:p7['configs'][q] for q in ['fp','fp_tuned','fp_old','rot','rot_tuned','rot_prepared','rot_local',
                                                'cast_local','cast_tuned','cast_prepared','rot_fused','three']}
            for q,key in src['best'].items():jobs[q+'_pair']=src['configs'][key]
            data=paced(c,jobs,seed+sh+k,label='p13')
            sig={}
            for q,g in jobs.items():
                c.poison();one(c,g);z=c.result()
                assert np.isfinite(z).all()
                sig[q]=digest(z)
                if q.endswith('_pair'):assert sig[q]==refs[g['alg']]
            assert sig['fp']==sig['fp_tuned']==sig['fp_old']==sig['fp_pair']
            data['sha']=sig
            print('formal',k,sh,rep,{q:round(np.median(t),2) for q,t in data['raw_us'].items()
                if q in ['fp_tuned','fp_pair','rot_pair','rot_local','rotprep_pair','cast_pair']},flush=True)
        data.update(m=m,n=n,k=k,batch=b,share=sh,native=False,rep=rep,seed=seed,sources=[digest(x),digest(y)],design=sha)
        save_json(path,data);c.close()
if __name__=='__main__':
    for s in sys.argv[1:]:
        if s=='smoke':verify(True)
        elif s=='verify':verify(False)
        elif s=='freeze':print(plan()[1])
        else:trial(int(s))
