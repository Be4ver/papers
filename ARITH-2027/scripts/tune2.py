from lab import *
def main(a,tag):
    n=8192
    c=Lab(*io(n,n,n),native=a==1)
    jobs={}
    for bm,bn in ((128,256),(256,128)):
        for dep in (128,256):
            dep//=2 if a==0 else 1
            for sw in [0,1,2,3]:
                for g in [2,4,8,10,13,16,20,32]:
                    key=f'{bm}_{dep}_{sw}_{g}'
                    jobs[key]=dict(alg=a,bm=bm,bn=bn,layout=0,depth=dep,stages=2,group=g,sw=sw,style=1,scope=1)
    d=timers(c,jobs,blocks=(5,),warm=2)
    d.update(m=n,n=n,k=n,native=c.native)
    save_json(tag,d)
    best={}
    for name,value in sorted(d['raw_us'].items(),key=lambda x:np.median(x[1])):
        cfg=jobs[name]; version=str(cfg['bm'])+'_'+str(cfg['depth'])
        if sum(k.startswith(version+'_') for k in best)<2:
            print(name,round(np.median(value),1),flush=True)
            best[name]=cfg
    for bm,bn,dep,s,l,sw,g in [(128,256,256,2,0,3,2),(256,128,128,4,1,2,13),(256,128,256,2,1,3,16),
                 (128,256,256,2,1,3,16),(256,128,128,4,4,2,13),(256,128,128,4,5,2,13),
                 (256,128,128,4,6,2,13),(128,256,256,2,4,3,10)]:
        dep//=2 if a==0 else 1
        for sc in ([1] if l==0 else [0,1,2]):
            key=f'plain{bm}_{dep}_{l}_s{sc}'
            best[key]=dict(alg=a,bm=bm,bn=bn,depth=dep,stages=s,group=g,layout=l,sw=sw,scope=sc)
    if a==0:best['vendor']=dict(alg=-1,layout=0,scope=0)
    if a==1:best['vendor']=dict(alg=-2,layout=0,scope=0)
    prev={}
    def check(c,key):
        if best[key]['scope']==2 or key=='vendor':return
        h=digest(c.result())
        d=best[key]['depth'] if a==2 else a
        assert h==prev.setdefault(d,h),key
    results=timers(c,best,blocks=(6,5),warm=4,on_first=check)
    results.update(m=n,n=n,k=n,native=c.native,hashes=prev)
    save_json(tag+'_check',results)
    for name,value in sorted(results['raw_us'].items(),key=lambda x:np.median(x[1])):
        print(name,np.round(np.percentile(value,[10,50,90]),1))
    c.close()
if __name__=='__main__':
    main(int(sys.argv[1]),sys.argv[2])
