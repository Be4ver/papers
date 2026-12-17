from lab import *
def test(alg,native,m=512,n=512,k=512):
    print('test',alg,native,m,n,k,flush=True)
    a,b=io(m,n,k)
    c=Lab(a,b,native=native)
    x=a.astype('e').astype('d') if alg==1 else a.astype('d')
    y=b.astype('e').astype('d') if alg==1 else b.astype('d')
    ref=x@y
    expected=None
    if not native:
        c.run(alg,order=108,group=128 if alg==2 else 256)
        expected=c.result()
    for bm,bn in [(128,256),(256,128),(128,128)]:
        for layout in [0,1,2,3]:
            for depth,stages in [(256,2),(128,4)] if alg!=0 else [(128,2),(64,4)]:
                if alg==2 and depth==128 and bm==bn: continue
                c.poison()
                us=c.go(alg,bm=bm,bn=bn,layout=layout,depth=depth,stages=stages,cores=3,group=2,sw=layout)
                z=c.result()
                if expected is None:expected=z
                rf=np.linalg.norm(z-ref)/np.linalg.norm(ref)
                neq=np.count_nonzero(z!=expected)
                print(bm,bn,depth,layout,round(us[0],2),'rf',round(rf,10),'neq',neq,flush=True)
                if not rf<([2e-6,2e-6,1e-5][alg]):
                    print(z[:3,:3],ref[:3,:3],flush=True)
                    raise AssertionError('accuracy')
                if alg!=2 or depth==256: assert digest(z)==digest(expected)
    c.close()
if __name__=='__main__':
    for alg,native in [(1,1),(1,0),(2,0),(0,0)]:
        test(alg,native)
