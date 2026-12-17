"""P7 local batches. P5 global-ring and P2 conventional kernels are inside this build."""
import os
os.environ['MPG_LIB']=os.getenv('P7_LIB','tmp/p7/libmpg.so')
from pace import *
from locked import *
from metrics import refpair,score
from accuracy_campaign import add_counts,put
out=Path('results/p7')
out.mkdir(exist_ok=True)
def opt(alg,k,sh,w=1,s=2,mapping=0,early=0,stay=0,d=128,layout=1,chunk=8192,cores=20):
    assert 1<=w<=8 and 2<=s<=4 and early in (0,1) and mapping in (0,1)
    assert not stay or sh and k<=512
    assert alg in [1,2] and k%d==0 and d in [128,256]
    group=161+w-1+8*(s-2)+32*mapping
    stages=4 if 128*d*2*alg*4<=262144 else 2
    return dict(recipe(alg,128,128,d,stages,layout,group,early,2+stay,chunk,3 if alg==1 else 7),cores=cores)
def split(g):
    return dict(g,group=1,sw=0)
def validate(smoke):
    # Includes uneven work among cores, fewer matrices than cores, early release and multiple ring wraps.
    rows=[]
    cases=[(1,7,512,0),(3,17,128,0),(7,32,384,1),(20,320,512,0),(20,320,512,1),(20,320,512,2),
           (20,7,128,1),(20,13,256,2),(20,85,256,0),(20,257,384,2),(20,94,128,1)]
    for cores,b,k,sh in (cases[:1] if smoke else cases):
        seed=7322200+cores+sh+k
        x,y=io(128,128,k,b,sh,seed)
        c=Lab(x,y,b,sh)
        for alg in ([2] if smoke else [1,2]):
            for d in ([128,256] if k%256==0 and not smoke else [128]):
                g=opt(alg,k,sh,d=d,cores=cores)
                one(c,split(g))
                exp=c.result()
                assert np.isfinite(exp).all()
                h=digest(exp)
                for j in (range(1) if smoke else range(12)):
                    cfg=opt(alg,k,sh,w=[1,2,4,8,3,2][j%6],s=2+j%3,mapping=0 if sh else (j//2)%2,early=j%2,
                            stay=(j//2)%2 if sh else 0,d=d,layout=[1,0,4,1][j%4],chunk=4096 if j>=6 else 8192,cores=cores)
                    print('checking',cores,b,k,sh,alg,d,j,flush=True)
                    c.poison();one(c,cfg)
                    actual=c.result()
                    assert digest(actual)==h,(cfg,h,digest(actual),np.argwhere(actual!=exp)[:4])
                    one(c,cfg,1,3)
                    assert digest(c.result())==h
                    rows.append(dict(cores=cores,batch=b,k=k,share=sh,seed=seed,sha=h,config=cfg))
        c.close()
    save_json('p7/'+('smoke' if smoke else 'checks'),rows)
    print('validated',len(rows),flush=True)
def gen(k,sh):
    for a,prefix in [(1,'cast'),(2,'rot')]:
        for d in ([128,256] if k%256==0 else [128]):
            for layout in [0,1,4]:
                for w,s in [(1,2),(2,2),(1,3),(2,3),(1,4),(2,4),(4,2),(4,4)]:
                    for early,mapping in [(0,0),(1,0),(1,1)]:
                        yield f'{prefix}_{d}_{layout}_{w}_{s}_{early}_{mapping}',opt(a,k,sh,w,s,0 if sh else mapping,early,mapping if sh else 0,d,layout)
def run(rep,only=None):
    seeds7=[8064101,8064103,8064119,8064137]
    seed=seeds7[rep]
    for shape in batches:
        m,n,k,b,sh=shape
        if only and k!=only:continue
        name=f'p7/{"grid" if not rep else "formal"}_{caseid(shape)}_{rep}'
        if Path('results',name+'.json').exists():continue
        x,y=io(*shape,seed)
        c=Lab(x,y,b,sh)
        if not rep:
            jobs=dict(gen(k,sh));checked={}
            for key,g in jobs.items():
                tag=g['alg'],g['depth']
                if tag not in checked:
                    one(c,split(g));checked[tag]=digest(c.result())
                c.poison();one(c,g);assert digest(c.result())==checked[tag],(key,g,shape)
            data=paced(c,jobs,seed+sh+k,blocks=(4,4,4,4),warm=4,label='p7_grid')
            data['best']={label:min((q for q in jobs if q.startswith(label)),key=lambda q:np.median(data['raw_us'][q])) for label in ['cast','rot']}
            print('grid',shape,[(q,round(np.median(data['raw_us'][q]),2)) for q in data['best'].values()],flush=True)
        else:
            local=json.loads((out/f'grid_{caseid(shape)}_0.json').read_text())
            p5=json.loads(Path('results/p5',f'formal_{caseid(shape)}_1.json').read_text())
            jobs={key:p5['configs'][key] for key in ['fp','fp_old','fp_tuned','cast','cast_tuned','cast_fused','rot','rot_old','rot_tuned','rot_fused','three']}
            for q,u in local['best'].items():
                g=local['configs'][u]
                jobs[q+'_local']=g
                jobs[q+'_split']=split(g)
                jobs[q+'_prepared']=dict(split(g),scope=1)
                jobs[q+'_encode']=dict(split(g),scope=2)
            data=paced(c,jobs,seed+sh+k,label='p7')
            sig={}
            for q,g in jobs.items():
                if g.get('scope')==2:continue
                c.poison();one(c,g);z=c.result()
                assert np.isfinite(z).all()
                sig[q]=digest(z)
            assert sig['fp']==sig['fp_tuned']==sig['fp_old']
            for q in ['cast','rot']:assert sig[q+'_local']==sig[q+'_split']==sig[q+'_prepared']
            data['sha']=sig
            print('formal',shape,rep,{q:round(np.median(t),2) for q,t in data['raw_us'].items() if q in
                ('fp','fp_tuned','cast_local','rot_tuned','rot_fused','rot_local','rot_prepared')},flush=True)
        data.update(m=m,n=n,k=k,batch=b,share=sh,native=False,rep=rep,seed=seed,sources=[digest(x),digest(y)])
        save_json(name,data)
        c.close()
if __name__=='__main__':
    if sys.argv[1] in ('smoke','verify'):validate(sys.argv[1]=='smoke')
    else:run(int(sys.argv[1]),int(sys.argv[2]) if len(sys.argv)>2 else None)
