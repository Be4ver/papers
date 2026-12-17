from pace import *
def configs(a,k,native,check=False):
    for bm,bn in ((128,256),(256,128),(128,128)):
        for d in ([128] if a==0 else [128,256]):
            mult=2 if a>=2 else 1
            tk=32768//(4 if a==0 else 2)//max(bm,bn)
            if d//mult%tk or k*mult%d:continue
            s=2
            for l in ([0,4,1,5,6] if check else ([0,4] if a!=2 else [1,4])):
                for sty in ([2,6,7,8,9] if check else [0,2,6,7]):
                    if sty==6 and bm*k*mult*(4 if a==0 else 2)>262144:continue
                    if sty==7 and bn*k*mult*(4 if a==0 else 2)>262144:continue
                    for g in ([2,4] if sty in [6,7] else [4]):
                        for sw in ([0,1] if not check and sty in [6,7] else [l%4]):
                            key=f'b{bm}n{bn}d{d}l{l}s{sty}g{g}w{sw}'
                            yield key,dict(alg=a,bm=bm,bn=bn,depth=d,layout=l,stages=s,style=sty,group=g,sw=sw,scope=1)
def batch(check):
    for n in ([1024] if check else [4096,8192]):
        for k in [128,512]:
            for a,native in [(1,True),(0,False),(2,False)]:
                c=Lab(*io(n,n,k),native=native)
                jobs=dict(configs(a,k,native,check))
                tag=f's6_{a}_{n}_{k}'
                if check:
                    sig={}
                    for i,(q,g) in enumerate(jobs.items()):
                        if i%37==0:print(tag,i,q,flush=True)
                        g['cores']=[1,3,7,20][i%4]
                        c.poison()
                        c.go(**g,count=3)
                        z=c.result()
                        assert np.isfinite(z).all()
                        key=g['depth'] if a==2 else 0
                        assert digest(z)==sig.setdefault(key,digest(z)),q
                    save_json(f'{tag}_hashes',dict(sha=sig,configs=jobs))
                    print(tag,'PASS',len(jobs))
                else:
                    res=timers(c,jobs,warm=3,blocks=(5,5,5))
                    res.update(m=n,n=n,k=k,native=native,seed=17)
                    save_json(tag,res)
                    best={}
                    for key,t in sorted(res['raw_us'].items(),key=lambda x:np.median(x[1])):
                        typ=('nd' if jobs[key]['layout']==0 else 'packed',jobs[key]['style'])
                        if typ not in best:
                            print(tag,key,*np.round(np.percentile(t,[10,50,90]),2),flush=True)
                            best[typ]=True
                c.close()
if __name__=='__main__':batch(len(sys.argv)==1)
