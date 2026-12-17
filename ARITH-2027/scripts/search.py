"""Pilot data only. Recheck selected schedules in a separate campaign."""
from lab import *
def cfgs(a,focus='A'):
    shape=[(256,128,128,4,1),(256,128,256,2,1),(128,256,256,2,1),
           (256,128,256,2,0),(128,256,256,2,0),(256,128,256,2,2)]
    if focus=='pack':shape=shape[:2]+[(256,128,128,2,1)]
    if focus=='nd':shape=shape[3:5]
    if focus=='nz':shape=[(256,128,d,s,l) for d,s in [(128,4),(256,2)] for l in [4,5,6]]
    if focus=='sq':shape=[(128,128,256,4,1),(128,128,512,2,1),(128,128,512,2,0)]
    for bm,bn,dep,s,lay in shape:
        if a==0: dep//=2
        for sw,g in itertools.product((0,1,2,3),(1,2,4,5,8,10,13,16,20,24,32)):
            if sw>=2 and g==1: continue
            if sw%2==0 and g>=32 and sw==2:continue
            if a==2 and dep==128 and bm==bn:continue
            name=f'b{bm}n{bn}d{dep}s{s}l{lay}w{sw}g{g}'
            yield name,dict(alg=a,scope=1,bm=bm,bn=bn,depth=dep,stages=s,group=g,sw=sw,layout=lay)
def sweep(tag,alg,native,focus,m=8192,n=8192,k=8192):
    a,b=io(m,n,k)
    c=Lab(a,b,native=native)
    jobs=dict(cfgs(alg,focus))
    print(tag,len(jobs),flush=True)
    ref={}
    res=timers(c,jobs,blocks=(5,),warm=2)
    res.update(m=m,n=n,k=k,native=native)
    save_json(tag,res)
    versions={}
    for key,value in sorted(res['raw_us'].items(),key=lambda q:np.median(q[1])):
        lab=key.split('w')[0]
        versions.setdefault(lab,[]).append((key,np.median(value)))
    out={}
    for lab,candidates in versions.items():
        print(lab,' '.join('%s=%.2f'%(name.split("l")[-1],med) for name,med in candidates[:4]),flush=True)
        for name,_ in candidates[:2]:
            out[name]=jobs[name]
    def check(c,name):
        t=c.result()
        key=jobs[name]['depth'] if alg>=2 else alg
        h=digest(t)
        assert h==ref.setdefault(key,h),name
    res=timers(c,out,blocks=(6,5),warm=3,on_first=check)
    res.update(m=m,n=n,k=k,native=native,hashes=ref)
    save_json(tag+'_check',res)
    for key,value in sorted(res['raw_us'].items(),key=lambda q:np.median(q[1])):
        print(key,np.round(np.percentile(value,[10,50,90]),1),flush=True)
    c.close()
if __name__=='__main__':
    sweep(sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),sys.argv[4],*map(int,sys.argv[5:]))
