from lab import *
def run(a,sh=-1,k=8192):
    m=n=8192 if sh<0 else 128
    batch=1 if sh<0 else 320
    native=a==1
    name=f's3_t{a}_k{k}_sh{sh}'
    sh=max(0,sh)
    c=Lab(*io(m,n,k,batch,sh),batch,sh,native)
    jobs={}
    if batch==1:
        cand=[(256,128,128,4,4,8,2),(256,128,256,2,4,13,0),
              (128,256,256,2,0,2,3),(128,256,128,4,0,20,3)]
    else:
        cand=[(128,128,d,s,l,1,0) for d,s in [(256,4),(512,2),(128,4)] for l in (0,1,4)]
    for bm,bn,d,s,l,g,w in cand:
        if a==0:d//=2
        tk=(32768//(4 if not a else 2))//max(bm,bn)
        eff=k*(1+(a>=2))
        if (d//(1+(a>=2)))%tk or eff%d:continue
        for style in [0,2,3,4,5,1]:
            if style==4 and d%(2*tk):continue
            if style==5 and eff//d<s-1:continue
            if style==3 and not sh:continue
            if style==1 and (l!=0 or bm==bn or eff%(d*2) or s!=2):continue
            for scope in ([1,0] if batch>1 and (a==2 or l>0) else [1]):
                key=f'b{bm}_d{d}_l{l}_st{style}_s{scope}'
                jobs[key]=dict(alg=a,bm=bm,bn=bn,depth=d,stages=s,layout=l,group=g,sw=w,style=style,scope=scope)
    res=timers(c,jobs,blocks=(7,6,6) if batch==1 else (12,12,12),warm=5)
    res.update(m=m,n=n,k=k,batch=batch,share=sh,native=native,seed=17)
    save_json(name,res)
    for key,t in sorted(res['raw_us'].items(),key=lambda x:np.median(x[1])):
        print(name,key,*np.round(np.percentile(t,[10,50,90]),2))
    c.close()
if __name__=='__main__':
    for a in (1,2,0):
        run(a)
        for sh in (0,1,2):run(a,sh,512)
