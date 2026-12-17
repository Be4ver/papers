from api import *
from shapes import *
import sys,csv,time,pathlib,subprocess
def stats(t):
    return dict(samples=len(t),min_us=min(t),median_us=np.median(t),mean_us=t.mean(),p10_us=np.percentile(t,10),p90_us=np.percentile(t,90),sd_us=t.std(),raw_us=' '.join('%.4f'%v for v in t))
def row(c,alg,scope,cfg,t):
    ops=2*c.M*c.N*c.K*c.batch
    actual=2*c.m*c.n*c.k*c.batch*[1,1,2,3,2,1,2,2,3][alg]
    if alg==5:actual=ops
    return dict(m=c.M,n=c.N,k=c.K,batch=c.batch,share=c.share,algorithm=names[alg],scope=scopes[scope],
                seed=17,device=os.getenv('MPG_DEVICE'),**cfg,**stats(t),effective_tf=ops/np.median(t)/1e6 if scope!=2 else 0,
                matrix_flops=actual if scope!=2 else 0,executed_tf=actual/np.median(t)/1e6 if scope!=2 else 0)
def writer(path):
    f=open('results/'+path+'.csv','w',newline='')
    w=None
    def save(d):
        nonlocal w
        if not w:
            w=csv.DictWriter(f,list(d))
            w.writeheader()
        w.writerow(d)
        f.flush()
    return save
def rounds(c,jobs,seed=17,blocks=(9,8,8,8,8)):
    rng=np.random.default_rng(seed)
    runs=[[] for _ in jobs]
    for idx,num in enumerate(blocks):
        for j in rng.permutation(len(jobs)):
            alg,scope,cfg=jobs[j]
            t=c.run(alg,scope,nw=10 if idx==0 else 1,count=num,**cfg)
            runs[j].extend(t)
    return [row(c,*job,np.asarray(t)) for job,t in zip(jobs,runs)]
def test(tag):
    save=writer(tag)
    for m,n,k in (allshapes if tag in ('device','host') else reps):
        a,b=random(m,n,k)
        c=Case(a,b)
        jobs=[]
        for alg in [0,5,1,2,3,4,6]:
            cfg=policy(m,n,k,alg)
            ss={0:[0,1],5:[0],6:[0]}.get(alg,[0,1,2])
            if tag=='fixed':
                if alg in (5,6):continue
                cfg=dict(tm=128,tn=128,group=128,order=0,chunk=4096,stripe=512)
                ss=[0,1]
            if tag=='host':
                if alg==4:continue
                ss=[3]
            if tag.startswith('rerun'): ss=[0]
            for scope in ss:
                jobs.append((alg,scope,cfg))
        results=rounds(c,jobs,seed=sum(map(ord,tag))+m,blocks=(21,20) if tag=='host' else (9,8,8,8,8))
        for d in results: save(d)
        print(time.strftime('%T'),tag,m,n,k,' '.join('%s=%.2f'%(d['algorithm'],d['median_us']) for d in results if d['scope'] in ('device','host')),flush=True)
        c.close()
def reuse():
    save=writer('reuse')
    for n in (512,1024,2048):
        for scope in (4,5,6):
            rng=np.random.default_rng(17)
            a=rng.standard_normal(((128,) if scope==5 else ())+(n,n),dtype='f')
            b=rng.standard_normal(((128,) if scope==4 else ())+(n,n),dtype='f')
            c=Case(a,b,bank=scope)
            for cnt in (1,2,4,8,16,32,64,128):
                jobs=[(alg,scope,dict(**policy(n,n,n,alg),repeat=cnt)) for alg in [0,2,1,3]]
                for d in rounds(c,jobs,blocks=(14,14,13)):save(d)
                # Last repetition must use the changed operand, not the first.
                aa=a[cnt-1] if scope==5 else a
                bb=b[cnt-1] if scope==4 else b
                ref=aa[:32].astype('d')@bb[:,:32].astype('d')
                r=c.result()[:32,:32]
                assert np.linalg.norm(r-ref)<.001*np.linalg.norm(ref)
            print(n,scope,flush=True)
            c.close()
def batches():
    save=writer('batches')
    for m,n,k in updates[:5]+[(256,256,128)]:
        for share in range(3):
            rng=np.random.default_rng(17)
            batch=320
            a=rng.standard_normal(((batch,) if share!=1 else ())+(m,k),dtype='f')
            b=rng.standard_normal(((batch,) if share!=2 else ())+(k,n),dtype='f')
            c=Case(a,b,batch,share)
            jobs=[]
            for alg in (0,1,2,3):
                for scope in (0,1):
                    jobs.append((alg,scope,dict(tm=128,tn=128,group=256,order=0,chunk=4096,stripe=512)))
                c.run(alg)
                r=c.result()
                for j in (0,151,319):
                    aa=a if share==1 else a[j]
                    bb=b if share==2 else b[j]
                    ref=aa.astype('d')@bb.astype('d')
                    assert np.linalg.norm(r[j]-ref)<[2e-6,.001,1e-5,2e-6][alg]*np.linalg.norm(ref)
            for d in rounds(c,jobs):save(d)
            c.close()
            print(m,k,share,flush=True)
if __name__=='__main__':
    job=sys.argv[1]
    if job=='reuse': reuse()
    elif job=='batches':batches()
    else:test(job)
