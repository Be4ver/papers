import os
os.environ['MPG_LIB']=os.getenv('P3_LIB','tmp/p3/libmpg.so')
from pace import *
from locked import *
from oracle import unpack,mat_ref
from metrics import score,refpair
from accuracy_campaign import generate,laws,checks,add_counts
from predeclare import sample
from pathlib import Path
out=Path('results/p3')
out.mkdir(exist_ok=True)
def skew(cfg,m,orient=1):
    assert m in (2,3,4,8) and orient in [1,-1] and cfg['alg']==2
    return dict(cfg,a=-(1-m/256),inv=orient*(32/m),route=3)
def code(z,g,right):
    unit=right==(g['inv']<0)
    coef=np.float32(-g['a'])
    p=(z if unit else coef*z).astype('e')
    v=p.astype('f')
    r=z-(coef*v if unit else v)
    q=(r*np.float32(abs(g['inv']) if unit else 8.)).astype('e')
    return p,q
def new(g):
    assert g['group']<128 and g['alg'] in (0,1,2) and g['scope'] in (0,1) and not g.get('stripe')
    key=(g['bm'],g['bn'],g['depth'],g['stages'],g['layout'])
    if g['alg']==0:assert key==(256,128,128,2,0)
    elif g['layout']==0:assert key==(128,256,256,2,0)
    else:assert key==(256,128,128,4,4)
    return dict(g,group=128+g['group'],style=5)
def config(n,native):
    p=native_pack(n)
    if native:
        d=native_nd(n)
        return dict(nd=d,nd_new=new(d),pre=dict(p,scope=1),pre_new=new(dict(p,scope=1)),device=p,device_new=new(p))
    g=recipe(0,256,128,128,2,0,10,2,5)
    q=recipe(2,256,128,64,4,4,8,2,5,4096,7)
    return dict(fp=g,fp_new=new(g),vendor=dict(alg=-1),rot=q,rot_new=new(q),pure=dict(q,scope=1),
                pure_new=new(dict(q,scope=1)),enc=dict(q,scope=2),a64=skew(q,4),a64_new=new(skew(q,4)),
                a64_enc=dict(skew(q,4),scope=2),a853=skew(q,3),a853_enc=dict(skew(q,3),scope=2))
def verify():
    result=[]
    for n in [512,1024,2048,3584,8192]:
        x,y=io(n,n,n,seed=3102401)
        if n==8192:
            anchor={r['name']:r['sha'] for r in csv.DictReader(open('results/paper_full.csv'))}
        for native in (False,True):
            c=Lab(x,y,native=native)
            jobs=config(n,native)
            for nc in ([20,1,7] if n<=2048 else [20]):
                h={}
                for q,g in jobs.items():
                    if g.get('scope')==2 or q=='vendor' and nc!=20:continue
                    c.poison()
                    one(c,dict(g,cores=nc))
                    z=c.result()
                    assert np.isfinite(z).all()
                    h[q]=digest(z)
                    if n<=2048 and q.startswith('a'):
                        for side,w in enumerate((x,y)):
                            for v,r in zip(unpack(c,g,side),code(w,g,bool(side))):assert np.array_equal(v,r)
                    result.append(dict(n=n,native=native,cores=nc,key=q,sha=h[q],plan=g))
                for q in h:
                    if q.endswith('_new'):assert h[q]==h[q[:-4]],(n,q,nc)
                if n==8192:
                    if native:assert h['nd']==h['pre']==anchor['half_nd']
                    else:
                        assert h['fp']==h['vendor']==anchor['fp']
                        assert h['rot']==h['pure']==anchor['rot']
                print('verified',n,native,nc,len(h),flush=True)
            c.close()
    save_json('p3/verified',result)
def bench(rep,gap):
    n=8192;seed=seeds[rep-1]+907
    x,y=io(n,n,n,seed=seed)
    for native in [rep%2==1,rep%2==0]:
        name='p3/'+('native' if native else 'mixed')+('_gap_' if gap else '_load_')+str(rep)
        if Path('results',name+'.json').exists():continue
        c=Lab(x,y,native=native)
        jobs=config(n,native)
        r=paced(c,jobs,seed+548,blocks=(3,)*13+(2,),warm=10,gap=gap,label=name)
        r.update(m=n,n=n,k=n,native=native,batch=1,share=0,seed=seed,rep=rep,sources=[digest(x),digest(y)])
        save_json(name,r);show(name,r)
        c.close()
def numerical():
    rows=[]
    for kind in laws:
        for seed in checks:
            x,y=generate(kind,256,seed)
            ref,den=refpair(x,y)
            c=Lab(x,y)
            g=recipe(2,256,128,128,2,4,8,2)
            for m in (2,3,4,8):
                for orient in [1,-1]:
                    z=skew(g,m,orient)
                    one(c,z)
                    value=c.result()
                    fields=add_counts(score(value,ref,den),value)
                    for side,w in enumerate((x,y)):
                        for u,v in zip(unpack(c,z,side),code(w,z,bool(side))):
                            assert np.all((u==v)|(np.isnan(u)&np.isnan(v))),(kind,m,orient,side)
                    fields['amplification']=''
                    rows.append(dict(kind=kind,seed=seed,lam=256/m,orientation=orient,m=256,n=256,k=256,
                                     sha=digest(value),**fields))
            c.close()
        print('accuracy',kind,len(rows),flush=True)
    with (out/'numerical.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,rows[0]);w.writeheader();w.writerows(rows)
if __name__=='__main__':
    np.seterr(all='ignore')
    if sys.argv[1]=='verify':verify()
    elif sys.argv[1]=='accuracy':numerical()
    else:
        for gap in (0.,.016):bench(int(sys.argv[1]),gap)
