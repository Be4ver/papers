from lab import *
def span(c,cfg):
    t=np.empty(6,'f')
    c.go(**{**cfg,'trace':True},count=2)
    dll.phase_times(V(t.ctypes.data))
    assert 0<t[1]<t[2]<=t[5] and t[0]>0 and t[0]<t[3]<t[4]<t[5],t
    return t.tolist()
def check():
    data=[]
    for a,native in [(2,False),(1,True),(0,False),(1,False)]:
        m,n,k=1536,1152,512
        c=Lab(*io(m,n,k),native=native)
        b=dict(alg=a,bm=256,bn=128,depth=128 if a else 64,stages=4,layout=4)
        c.go(**b)
        h=digest(c.result())
        for i,(r,j) in enumerate([(256,128),(256,1024),(1280,640),(512,384),(1024,256)]):
            cfg=dict(b,style=[2,4,5,0,2][i],stripe=r,cols=j,waves=True,cores=[1,3,7,20,20][i],group=4,sw=i%4)
            cfg['layout']=[1,4,5,6,4][i]
            c.poison()
            c.go(**cfg,count=12)
            assert h==digest(c.result())
            c.poison()
            t=span(c,cfg)
            assert h==digest(c.result())
            data.append(dict(native=native,m=m,n=n,k=k,config=cfg,phase=t,sha=h))
            print(a,native,r,j,np.round(t,1),flush=True)
        c.close()
    save_json('s5_check',data)
    print('PASS',len(data))
def explore(a=2,native=False):
    n=8192
    c=Lab(*io(n,n,n),native=native)
    b=dict(alg=a,bm=256,bn=128,depth=128 if a else 64,stages=4,layout=4,style=5,sw=2,group=8)
    jobs={'sep':b,'pure':dict(b,scope=1),'mix':dict(b,stripe=1280)}
    if native or not a:jobs['nd']=dict(b,bm=128,bn=256,depth=256 if a else 128,stages=2,sw=3,group=2,style=4,layout=0)
    for r,j in [(1280,2048),(1280,3072),(1280,4096),(2560,1024),(2560,1536),(2560,2048),(3840,1024),(5120,1024),(1024,2560),(2048,1920)]:
        jobs[f'w{r}_{j}']=dict(b,waves=True,stripe=r,cols=j)
    c.go(**b)
    h=digest(c.result())
    clocks={}
    def validate(c,q):
        assert h==digest(c.result())
        if q.startswith('w'):
            clocks[q]=[span(c,jobs[q]) for _ in range(3)]
    raw=timers(c,jobs,seed=618,blocks=(3,3,3,3,3),warm=3,on_first=validate)
    raw.update(m=n,n=n,k=n,native=native,seed=17,sha=h,phases=clocks)
    tag=f's5_{a}_{int(native)}'
    save_json(tag,raw)
    for q,t in sorted(raw['raw_us'].items(),key=lambda x:np.median(x[1])):
        print(tag,q,*np.round(np.percentile(t,[10,50,90]),1),*np.round(np.median(clocks.get(q,[[0]]),axis=0),1),flush=True)
    c.close()
if __name__=='__main__':
    if len(sys.argv)==1:check()
    else:
        for a,native in [(2,False),(1,True),(0,False),(1,False)]:explore(a,native)
