"""P8 K-panel producer/consumer tests. Devices execute one campaign at a time."""
import os
os.environ['MPG_LIB']=os.getenv('P8_LIB','tmp/p8/libmpg.so')
from pace import *
from locked import *
from metrics import refpair,score
from accuracy_campaign import add_counts,put
out=Path('results/p8')
out.mkdir(exist_ok=True)
def panel(alg,k,b,slots=2,layout=1,d=128,split=1,look=1,cache=0,cores=20,chunk=8192):
    assert alg in (1,2) and k%d==0 and d in (128,256) and slots in range(2,5)
    assert b*(k//d)>=cores*slots and layout in (1,4) and 0<=cache<=7
    s=4 if 128*2*alg*d*4<=262144 else 2
    return dict(recipe(alg,128,128,d,s,layout,1+split+2*look,0,2,chunk,3 if alg==1 else 7),pb=slots,pa=cache,cores=cores)
def base(g):
    return dict(g,group=1,sw=0,style=2,pb=0,pa=0)
def validate(smoke):
    rows=[]
    cases=[(1,5,512),(3,13,128),(7,29,256),(20,71,384),(20,320,512)]
    for cores,b,k in (cases[:1] if smoke else cases):
        seed=8324100+b+cores
        x,y=io(128,128,k,b,0,seed)
        c=Lab(x,y,b)
        for alg in ([2] if smoke else [1,2]):
            for d in ([128,256] if k%256==0 and not smoke else [128]):
                cfg=panel(alg,k,b,cores=cores,d=d)
                one(c,base(cfg));exp=c.result()
                assert np.isfinite(exp).all()
                h=digest(exp)
                for j in range(1 if smoke else 24):
                    g=panel(alg,k,b,slots=2+j%3,layout=1 if j%2 else 4,d=d,split=int((j//2)%2==0),
                        look=int((j//4)%2==0),cache=j%8,cores=cores,chunk=4096 if j>=12 else 8192)
                    print('checking',cores,b,k,alg,d,j,flush=True)
                    c.poison();one(c,g);got=c.result()
                    assert digest(got)==h,(g,h,digest(got),np.argwhere(got!=exp)[:3])
                    one(c,g,1,3);assert digest(c.result())==h
                    rows.append(dict(cores=cores,batch=b,k=k,alg=alg,seed=seed,sha=h,config=g))
        c.close()
    if not smoke:
        for sh in (0,1,2):
            shape=(128,128,512,320,sh)
            x,y=io(*shape,723118)
            c=Lab(x,y,320,sh)
            cfgs=json.loads(Path('results/p7',f'formal_{caseid(shape)}_1.json').read_text())['configs']
            for q in ['fp','fp_tuned','rot_local','cast_local']:
                g=cfgs[q]
                one(c,g);h=digest(c.result())
                for j in range(8):
                    v=dict(g,pa=j);c.poison();one(c,v,0,2);assert digest(c.result())==h
                    rows.append(dict(cores=20,batch=320,k=512,share=sh,alg=g['alg'],seed=723118,sha=h,config=v))
            c.close()
    save_json('p8/'+('smoke' if smoke else 'checks'),rows)
    print('validated',len(rows),flush=True)
def traincfg(s,st):
    m,n,k,b,sh=s
    for kind,src in [('fp','fp_tuned'),('cast','cast_local'),('rot','rot_local')]:
        for mask in range(8):
            yield kind+'_cache_'+str(mask),dict(st[src],pa=mask)
    if not sh:
        for alg in [1,2]:
            for d in ([128,256] if k%256==0 else [128]):
                for lay in [1,4]:
                    for s1 in [2,3,4]:
                        for separate,look in [(1,0),(0,0),(1,1),(0,1)]:
                            for hint in [0,1]:
                                q='rot' if alg==2 else 'cast'
                                yield f'{q}_panel_{d}_{lay}_{s1}_{separate}_{look}_{hint}',panel(alg,k,b,s1,lay,d,separate,look,hint)
def run(rep):
    seed=[7213804,7213847,7213851,7213861][rep]
    for shape in [a for a in batches if a[2] in (256,384,512) and (a[4]==0 or a[2]==512)]:
        m,n,k,b,sh=shape
        label=f'p8/{"grid" if not rep else "formal"}_{caseid(shape)}_{rep}'
        if Path('results',label+'.json').exists():continue
        st=json.loads(Path('results/p7',f'formal_{caseid(shape)}_1.json').read_text())['configs']
        x,y=io(*shape,seed)
        c=Lab(x,y,b,sh)
        if not rep:
            cfgs=dict(traincfg(shape,st))
            sig={}
            for q,g in cfgs.items():
                tag=g['alg'],g['depth']
                if tag not in sig:
                    one(c,base(g))
                    sig[tag]=digest(c.result())
                c.poison();one(c,g)
                assert sig[tag]==digest(c.result()),(q,g)
            data=paced(c,cfgs,seed+sh+k,blocks=(4,4,4,4),warm=5,label='p8_grid')
            data['best']={q:min((i for i in cfgs if i.startswith(q+'_')),key=lambda key:np.median(data['raw_us'][key]))
                          for q in (['fp_cache','rot_cache','cast_cache']+([] if sh else ['rot_panel','cast_panel']))}
            print('grid',shape,data['best'],flush=True)
        else:
            z=json.loads((out/f'grid_{caseid(shape)}_0.json').read_text())
            cfgs={q:st[q] for q in ['fp','fp_old','fp_tuned','rot_tuned','rot_fused','rot_local','cast_local','three']}
            for q,u in z['best'].items():cfgs[q]=z['configs'][u]
            data=paced(c,cfgs,seed+sh+k,label='p8')
            signs={}
            for key,g in cfgs.items():
                c.poison();one(c,g)
                z=c.result();assert np.isfinite(z).all()
                signs[key]=digest(z)
            for key,g in cfgs.items():
                if key.endswith('_panel'):
                    one(c,base(g))
                    assert digest(c.result())==signs[key]
                if key.endswith('_cache'):assert signs[key]==signs['fp' if key=='fp_cache' else key.split('_')[0]+'_local']
            data['sha']=signs
            print('trial',shape,rep,{k:round(np.median(v),2) for k,v in data['raw_us'].items()},flush=True)
        data.update(m=m,n=n,k=k,batch=b,share=sh,native=False,rep=rep,seed=seed,sources=[digest(x),digest(y)])
        save_json(label,data)
        c.close()
if __name__=='__main__':
    if sys.argv[1] in ('smoke','verify'):validate(sys.argv[1]=='smoke')
    else:run(int(sys.argv[1]))
