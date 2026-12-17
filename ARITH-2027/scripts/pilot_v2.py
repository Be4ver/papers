from lab import *
def first(tag,alg,native,m,n,k):
    a,b=io(m,n,k)
    c=Lab(a,b,native=native)
    seen={}
    jobs={}
    if not native:
        jobs['old']=dict(legacy=True,alg=alg,scope=1,group=512 if alg==1 else 256,order=108 if alg else 8)
    if native:jobs['vendor']=dict(alg=-2,scope=1)
    if alg==0:jobs['vendor']=dict(alg=-1,scope=1)
    for bm,bn in [(128,256),(256,128),(128,128)]:
        for lay in (0,1,2,3):
            for dep,stages in [(256,2),(128,4),(128,2)]+([(512,2)] if bm==bn else []):
                if alg==0: dep//=2
                if alg==2 and dep==128 and bm==bn: continue
                lab=f'{bm}x{bn}_{lay}_{dep}_{stages}'
                cfg=dict(alg=alg,scope=1,bm=bm,bn=bn,group=8,sw=0,depth=dep,stages=stages,layout=lay)
                jobs[lab]=cfg
    def check(c,key):
        cfg=jobs[key]
        title=key if key=='vendor' else ('Q'+str(cfg.get('depth',256)) if alg==2 else 'base')
        z=c.result()
        h=digest(z)
        if title not in seen:
            i=np.linspace(0,m-1,64,dtype=int)
            j=np.linspace(0,n-1,64,dtype=int)
            left=a[i].astype('e' if alg==1 else 'f').astype('d')
            right=b[:,j].astype('e' if alg==1 else 'f').astype('d')
            r=left@right
            sub=z[np.ix_(i,j)]
            rf=np.linalg.norm(sub-r)/np.linalg.norm(r)
            seen[title]=[h,float(rf),float(np.mean(sub==sub.astype('e').astype('f')))]
            print(title,'64x64 sample',seen[title],flush=True)
            if key!='vendor':assert rf<1.e-5
        assert h==seen[title][0],key
    result=timers(c,jobs,blocks=(7,),warm=3,on_first=check)
    result.update(sha_sample=seen,m=m,n=n,k=k,native=native)
    save_json(tag,result)
    for key,value in sorted(result['raw_us'].items(),key=lambda q:np.median(q[1])):
        print(key,np.round(np.percentile(value,[10,50,90]),1))
    c.close()
if __name__=='__main__':
    first(sys.argv[1],*map(int,sys.argv[2:]))
