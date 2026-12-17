from pace import *
def cov():
    count=0
    for a,native in [(1,True),(2,False),(1,False),(0,False)]:
        for m,n,k,b,sh in [(1024,768,512,1,0),(128,128,384,7,1),(128,128,512,11,2)]:
            c=Lab(*io(m,n,k,b,sh),b,sh,native)
            d=128 if a!=2 or b==1 else 256
            for la in ([1,4,5,6] if b==1 else [1,4]):
                base=dict(alg=a,bm=256 if m>128 else 128,bn=128,depth=d if a else d//2,stages=2,
                          sw=3,layout=la)
                c.go(**base)
                hashes=[digest(c.result())]+[digest(c.get(j,c.sizes[j],'B')) for j in (3,4) if a!=1 or native]
                for route in range(1,8 if a==2 else 4):
                    c.poison()
                    kw=dict(base,route=route,chunk=[2048,4096,8192][route%3],cores=[1,7,20][route%3])
                    if b==1 and route%2:kw.update(stripe=512,cols=384,waves=(route%3!=0))
                    c.go(**kw,count=2)
                    actual=[digest(c.result())]+[digest(c.get(j,c.sizes[j],'B')) for j in (3,4) if a!=1 or native]
                    assert hashes==actual,(kw,hashes,actual)
                    count+=1
            c.close()
            print('coverage',a,native,m,n,k,count,flush=True)
    print('PASS',count)
def sweep():
    n=8192
    for a,native in [(2,False),(1,True),(1,False),(0,False)]:
        c=Lab(*io(n,n,n),native=native)
        jobs={}
        for layout in [1,4,5,6]:
            for chunk in [2048,4096,8192]:
                for rt in range(8 if a==2 else 4):
                    key=f'l{layout}c{chunk}r{rt}'
                    jobs[key]=dict(alg=a,bm=256,bn=128,depth=128 if a else 64,stages=4,
                                   layout=layout,scope=2,group=8,sw=2,style=5,chunk=chunk,route=rt)
        res=timers(c,jobs,seed=3040,blocks=(7,7,7),warm=4)
        res.update(m=n,n=n,k=n,native=native,seed=17)
        tag=f's7_{a}_{int(native)}'
        save_json(tag,res)
        for layout in [1,4,5,6]:
            options=[key for key in jobs if jobs[key]['layout']==layout]
            best=sorted(options,key=lambda q:np.median(res['raw_us'][q]))
            for q in [f'l{layout}c4096r0']+best[:3]:
                print(tag,q,*np.round(np.percentile(res['raw_us'][q],[10,50,90]),1),flush=True)
        c.close()
if __name__=='__main__':cov() if len(sys.argv)==1 else sweep()
