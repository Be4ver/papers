"""Batched MIX. Tests include idle consumers, tail waves and GM slot reuse."""
import os
os.environ['MPG_LIB']=os.getenv('P5_LIB','tmp/p5/libmpg.so')
from pace import *
from locked import *
from metrics import score,refpair
from accuracy_campaign import add_counts
from pathlib import Path
out=Path('results/p5')
out.mkdir(exist_ok=True)
def make(alg,k,w=2,ring=True,layout=1,d=128,chunk=8192):
    assert 1<=w<=32 and k%d==0 and k in [128,256,384,512]
    t=4 if d*128*(4 if alg==2 else 2)*4<=262144 else 2
    return recipe(alg,128,128,d,t,layout,(128 if ring else 64)+w,0,2,chunk,7 if alg==2 else 3)
def basic(g):
    return dict(g,group=1)
def validate(smoke):
    rows=[]
    sweep=[(1,5,512,0),(3,11,128,2),(7,31,256,1),(20,17,384,0),(20,320,512,0),
           (20,320,512,1),(20,320,512,2),(20,277,384,2),(20,81,256,0),(20,121,128,1)]
    for cores,b,k,sh in (sweep[:1] if smoke else sweep):
        seed=5321903+b+sh
        x,y=io(128,128,k,b,sh,seed)
        c=Lab(x,y,b,sh)
        for alg in ([2] if smoke else [1,2]):
            for d in ([128,256] if k%256==0 and not smoke else [128]):
                one(c,basic(make(alg,k,d=d)))
                exp=c.result()
                assert np.isfinite(exp).all()
                h=digest(exp)
                for ring,w,layout in ([(True,1,1)] if smoke else [(True,1,0),(False,1,1),(True,2,1),(False,3,4),(True,4,4),(True,8,0)]):
                    g=make(alg,k,w,ring,layout,d)
                    g['cores']=cores
                    print('start',cores,b,k,sh,alg,d,ring,w,layout,flush=True)
                    c.poison()
                    one(c,g,0,1)
                    actual=digest(c.result())
                    assert actual==h,(g,h,actual)
                    one(c,g,1,3)
                    assert digest(c.result())==h
                    rows.append(dict(cores=cores,batch=b,k=k,share=sh,alg=alg,d=d,ring=ring,w=w,layout=layout,seed=seed,sha=h))
        c.close()
    save_json('p5/'+('smoke' if smoke else 'checks'),rows)
    print('validated',len(rows),flush=True)
def gen(k):
    for alg in [1,2]:
        for d in ([128,256] if k%256==0 else [128]):
            for layout in [0,1,4]:
                for ring in [True,False]:
                    for s in [1,2,4,8]:
                        label='cast' if alg==1 else 'rot'
                        yield f'{label}_{d}_{layout}_{int(ring)}_{s}',make(alg,k,s,ring,layout,d)
def phase(rep):
    train=rep==0
    for shape in batches:
        m,n,k,b,sh=shape
        seed=[712632,738041,738043,738047][rep]
        name=f'p5/{"grid" if train else "formal"}_{caseid(shape)}_{rep}'
        if Path('results',name+'.json').exists():continue
        x,y=io(*shape,seed)
        c=Lab(x,y,b,sh)
        if train:
            jobs=dict(gen(k))
            buf={}
            for q,g in jobs.items():
                if (g['alg'],g['depth']) not in buf:
                    one(c,basic(g))
                    buf[g['alg'],g['depth']]=digest(c.result())
                c.poison()
                one(c,g)
                assert digest(c.result())==buf[g['alg'],g['depth']],(q,g)
            s=paced(c,jobs,seed+sh+k,blocks=(3,3,3,3),warm=5,label='p5train')
            s['best']={q:min((z for z in jobs if z.startswith(q)),key=lambda z:np.median(s['raw_us'][z])) for q in ['cast','rot']}
            print('picked',shape,s['best'],flush=True)
        else:
            data=json.loads((out/f'grid_{caseid(shape)}_0.json').read_text())
            comp=comparison(m,n,k,b,sh,'batch')
            st=json.loads((Path('results/batch_tuned')/('train_'+caseid(shape)+'.json')).read_text())
            jobs={key:comp[key] for key in ['fp','fp_old','cast_old','rot_old','three','three_old','cast','rot']}
            for q,u in st['best'].items():
                jobs[q+'_tuned']=st['configs'][u]
            for q,u in data['best'].items():
                g=data['configs'][u]
                jobs[q+'_fused']=g
                jobs[q+'_split']=basic(g)
                jobs[q+'_pure']=dict(basic(g),scope=1)
                jobs[q+'_encode']=dict(basic(g),scope=2)
            s=paced(c,jobs,seed+sh+k,label='p5')
            signs={}
            for q,g in jobs.items():
                if g.get('scope')==2:continue
                c.poison()
                one(c,g)
                v=c.result()
                assert np.isfinite(v).all()
                signs[q]=digest(v)
            assert signs['fp']==signs['fp_tuned']==signs['fp_old']
            for q in ['cast','rot']:assert signs[q+'_fused']==signs[q+'_split']==signs[q+'_pure']
            s['sha']=signs
            print('measured',shape,rep,{q:round(np.median(ts),2) for q,ts in s['raw_us'].items() if q in
                ['fp','fp_old','rot_tuned','rot_fused','rot_split','cast_fused','rot_pure']},flush=True)
        s.update(m=m,n=n,k=k,batch=b,share=sh,seed=seed,rep=rep,native=False,sources=[digest(x),digest(y)])
        save_json(name,s)
        c.close()
if __name__=='__main__':
    if sys.argv[1] in ('smoke','verify'):validate(sys.argv[1]=='smoke')
    else:phase(int(sys.argv[1]))
