"""Device tests for the asymmetric power-of-two family. All finite binary16 bit patterns include both signed zeros."""
import os
os.environ['MPG_LIB']=os.getenv('P6_LIB','tmp/p6/libmpg.so')
from dyadic import *
from pace import *
from locked import *
from metrics import refpair,score
from accuracy_campaign import generate,laws,checks,add_counts
from full_reference import root
from oracle import unpack
from pathlib import Path
out=Path('results/p6')
out.mkdir(exist_ok=True,parents=True)
def tab(name,rows):
    with (out/name).open('w',newline='') as f:
        w=csv.DictWriter(f,rows[0]);w.writeheader();w.writerows(rows)
def check():
    x=alphabet()
    # 63488 words per side, 496 complete rows of length 128, then aligned zero fill.
    xx=np.pad(x,(0,65536-len(x))).reshape(256,256)
    c=Lab(xx,xx)
    cfg=recipe(2,128,128,128,2,4,1,0)
    rows=[]
    for lam in allowed:
        for s in (1,2,4,8,16,32,64):
            g=skew(cfg,lam,s)
            one(c,dict(g,scope=2))
            h,t=unpack(c,g,0);p,v=unpack(c,g,1)
            row=dict(lam=lam,s=s,n=x.size)
            for label,q in zip('HTPV',[h,t,p,v]):row[label]=digest(q.ravel()[:x.size])
            for z,actual in zip((*words(xx,g,False),*words(xx,g,True)),[h,t,p,v]):
                assert np.array_equal(z,actual),(g,row,np.sum(z!=actual))
            d=xx!=s*t.astype('d')
            e=xx!=p.astype('d')+v.astype('d')/s
            if s==1:
                assert np.array_equal(h.astype('f'),xx)
                assert not d.any() and not e.any()
            rows.append(dict(**row,bad_l=d.sum(),bad_r=e.sum()))
    c.close()
    tab('alphabet_npu.csv',rows)
    # Half-open [1,2) verification, as for the original coefficients.
    nums=np.arange(1<<23,2<<23,dtype='i8')
    x=(nums.astype('f')*np.float32(2**-23)).reshape(2048,4096)
    c=Lab(x,x.reshape(4096,2048))
    rs=[]
    target={float(z['lam']):z for z in csv.DictReader((out/'finite.csv').open())}
    for lam in allowed:
        g=skew(cfg,lam)
        one(c,dict(g,scope=2))
        row=dict(lam=lam)
        for key,w in zip('HTPV',(*unpack(c,g,0),*unpack(c,g,1))):
            row[key]=digest(np.ascontiguousarray(w))
            assert row[key]==target[lam][key],(lam,key)
        rs.append(row)
    c.close()
    tab('finite_npu.csv',rs)
    print('matched',len(rows),len(rs),flush=True)
def pairs(names,smoke=False):
    # Real hardware calculation with K=128. Exactly one nonzero position per operand.
    vec=alphabet()
    m,n,k=3968,15872,128
    a=np.zeros((m,k),'f');b=np.zeros((k,n),'f')
    assert len(vec)%m==len(vec)%n==m%128==n%128==0
    c=Lab(a,b)
    cfg=recipe(2,128,128,128,2,4,1,0,2,4096,3)
    algs=dict(D64=skew(cfg),D853=skew(cfg,256/3,1),rot=dict(cfg,route=7),D64s8=skew(cfg,64,8),
              w64=recipe(6,128,128,128,2,4,1,0,2,4096,3),cast=recipe(1,128,128,128,2,4,1,0,2,4096,3))
    records=[]
    for i in range(0,len(vec),m):
        a[:,0]=vec[i:i+m]
        for j in range(0,len(vec),n):
            b[0,:]=vec[j:j+n]
            c.change(a,b)
            # Binary16 products have <=22 significand bits and fit the binary32 exponent range.
            ref=a[:,0,None]*b[0,None,:]
            refkey=digest(ref)
            for name in names:
                g=algs[name]
                c.poison();one(c,g)
                z=c.result()
                fail=bits=nonfinite=0
                mx=0.;bad=None
                for h in range(0,m,256):
                    t=z[h:h+256]
                    v=ref[h:h+256]
                    diff=t!=v
                    fail+=int(diff.sum())
                    bits+=int(np.sum(t.view('uint32')!=v.view('uint32')))
                    nonfinite+=int((~np.isfinite(t)).sum())
                    er=abs(t-v)
                    mx=max(mx,float(np.max(er)))
                    if bad is None and diff.any():
                        r,w=np.unravel_index(diff.argmax(),diff.shape)
                        bad=[float(a[h+r,0]),float(b[0,w]),float(v[r,w]),float(t[r,w])]
                records.append(dict(name=name,row=i,col=j,m=m,n=n,num=m*n,mismatches=fail,bitdiff=bits,
                                    nonfinite=nonfinite,max_error=mx,example=json.dumps(bad),sha=digest(z),ref=refkey))
                print(i,j,name,fail,bits,mx,flush=True)
            if smoke:break
        tab(('smoke' if smoke else 'allpairs')+'_'+'_'.join(names)+'.csv',records)
        if smoke:break
    c.close()
    if not smoke:
        for name in names:
            r=[row for row in records if row['name']==name]
            assert sum(row['num'] for row in r)==len(vec)**2
            print(name,'mismatches',sum(row['mismatches'] for row in r),'of',len(vec)**2,flush=True)
def controls(g):
    return dict(rot=g,D64=skew(g),D64T=skew(g,64,1,True),D64s8=skew(g,64,8),D853=skew(g,256/3,1),
                D128=skew(g,128,1),D128s8=skew(g,128,8),L86=dict(g,a=math.sqrt(1-1/86),inv=math.sqrt(86),route=3))
def numerics():
    rows=[]
    g=recipe(2,256,128,128,2,4,8,2)
    for kind in laws:
        for seed in checks:
            x,y=generate(kind,256,seed)
            ref,den=refpair(x,y);c=Lab(x,y)
            baseline=None
            candidates=dict(fp=recipe(0,256,128,128,2,4,8,2),**controls(g))
            for name,cfg in candidates.items():
                one(c,cfg)
                z=c.result()
                if name.startswith('D'):
                    for i,w in enumerate((x,y)):
                        for u,v in zip(unpack(c,cfg,i),words(w,cfg,i)):
                            assert np.all((u==v)|(np.isnan(u)&np.isnan(v))),(kind,name,i)
                data=add_counts(score(z,ref,den,base=baseline),z)
                if name=='fp':baseline=data['norm']
                rows.append(dict(name=name,m=256,n=256,k=256,kind=kind,seed=seed,sha=digest(z),**data))
            c.close()
        print('stress',kind,len(rows),flush=True)
    tab('numerical.csv',rows)
def full():
    seed=seeds[0];n=8192
    p=root(seed)
    x,y=io(n,n,n,seed=seed)
    ref,den=[np.load(p/f,mmap_mode='r') for f in ['full.npy','full_abs.npy']]
    base={r['name']:r for r in csv.DictReader(open('results/paper_full.csv')) if r['reference']=='full'}
    c=Lab(x,y)
    rows=[]
    for name,cfg in controls(schedule(n,n,n)['rot']).items():
        c.poison();one(c,cfg)
        z=c.result()
        if name in base:assert digest(z)==base[name]['sha']
        data=add_counts(score(z,ref,den,base=float(base['fp']['norm'])),z)
        rows.append(dict(name=name,m=n,n=n,k=n,kind='normal',seed=seed,sha=digest(z),**data))
        tab('full.csv',rows)
        print(name,data['rf'],data['fail4'],flush=True)
    c.close()
def perf(rep):
    n=8192;seed=seeds[rep-1]+1709
    x,y=io(n,n,n,seed=seed)
    c=Lab(x,y)
    old=core_set(n,n,n)
    jobs={q:old[q] for q in ('fp','fp_nd','fp_vendor','cast','three','onlyA','onlyB','w64','scaled','adaptive')}
    jobs.update(controls(old['rot']))
    for name in ('rot','D64','D64s8','D853','L86'):
        jobs[name+'_encoder']=dict(jobs[name],scope=2)
    for gap in [0.,.016]:
        label='p6/'+('gap' if gap else 'load')+'_'+str(rep)
        if Path('results',label+'.json').exists():continue
        r=paced(c,jobs,seed+423,label=label,gap=gap)
        r.update(m=n,n=n,k=n,native=False,batch=1,share=0,seed=seed,rep=rep,sources=[digest(x),digest(y)])
        save_json(label,r);show(label,r)
    c.close()
if __name__=='__main__':
    np.seterr(all='ignore')
    for mode in sys.argv[1:]:
        if mode=='check':check()
        elif mode=='smoke':pairs(['D64','rot','D64s8'],True)
        elif mode.startswith('pairs:'):pairs(mode[6:].split(','))
        elif mode=='accuracy':numerics()
        elif mode=='full':full()
        else:perf(int(mode))
