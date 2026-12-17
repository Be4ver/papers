from lab import *
def test(alg=2,native=False):
    n=m=k=8192
    c=Lab(*io(m,n,k),native=native)
    tiles=[(0,0),(8192,0),(512,0),(1280,0),(2560,0),(1280,512),(1280,1024),(1280,2048),(1280,4096),
           (2560,512),(2560,1024),(2560,2048),(1024,640),(512,1280),(512,2560),(256,2560),(5120,512)]
    if alg!=2:tiles=[tiles[i] for i in (0,2,3,5,6,8,9,13)]
    base=dict(alg=alg,bm=256,bn=128,depth=128 if alg else 64,stages=4,group=8,layout=4,sw=2,style=5,chunk=4096)
    jobs={f'r{r}_c{j}':dict(base,stripe=r,cols=j) for r,j in tiles}
    jobs['pure']=dict(base,scope=1)
    jobs['pack']=dict(base,scope=2)
    if native or alg==0:jobs['ND']=dict(base,bm=128,bn=256,layout=0,depth=(256 if alg else 128),stages=2,sw=3,group=2,style=4)
    tag='over_'+str(alg)+('_half' if native else '')
    c.go(**base)
    h=digest(c.result())
    tr={}
    def same(c,key):
        if key=='pack':return
        assert h==digest(c.result()),key
        if jobs[key].get('stripe',0):
            c.go(**jobs[key],trace=True)
            tr[key]=c.get(5,(60,32),'I')[:,:4].tolist()
    results=timers(c,jobs,seed=177,blocks=(4,4,4),warm=3,on_first=same)
    results.update(m=m,n=n,k=k,native=native,seed=17,traces=tr,sha=h)
    save_json(tag,results)
    for key,t in sorted(results['raw_us'].items(),key=lambda x:np.median(x[1])):
        wait=np.zeros(3)
        if key in tr:
            t0=np.array(tr[key])
            wait=[np.median(g[:,ix]/g[:,0])*100 for g,ix in [(t0[:40],1),(t0[40:],1),(t0[40:],2)]]
        print(tag,key,*np.round(np.percentile(t,[10,50,90]),2),*np.round(wait,2),flush=True)
    c.close()
if __name__=='__main__':
    test(2)
    test(1,True)
    test(0)
    test(1)
