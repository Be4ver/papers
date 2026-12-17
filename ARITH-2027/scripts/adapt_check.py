from lab import *
from oracle import *
def verify():
    out=[]
    for i,(m,n,k,ma,mb) in enumerate([(128,128,128,0.,0.),(256,512,384,1e-6,1e-6),(768,512,512,1.,1.),
                             (512,768,256,1e6,1e-6),(1024,1024,1024,1.e10,1.e-3),(256,256,128,1.e-18,1.e-19),
                             (512,512,512,1.e-12,1.e-5)]):
        x,y=io(m,n,k,seed=49+i)
        x*=np.float32(ma);y*=np.float32(mb)
        maxima=[float(np.max(abs(v))) for v in [x,y]]
        power=lambda v:13-int(np.floor(np.log2(v))) if v else 0
        pa,pb=map(power,maxima)
        c=Lab(x,y)
        for alg in (1,2,3,4,5,6,7):
            for guard in ([1,2] if i in (1,2,3,5) else [1]):
                a,b=(pa,pb) if guard==1 else (pa-1,pb-2)
                opt=dict(alg=alg,bm=128,bn=128,depth=128 if alg==1 else 256,layout=4,route=3,stages=2,
                         cores=[20,3,7,20,20,1,20][i])
                cfg=dict(opt,protect=guard,pa=a if guard==2 else 0,pb=b if guard==2 else 0)
                c.change(x,y)
                c.poison()
                c.go(**cfg,count=3)
                t=c.get(8,648)[640:]
                print(i,alg,guard,'table',t,'expected',maxima,a,b,flush=True)
                assert (t[0]==2.**a and t[1]==2.**b and t[6]==a and t[7]==b)
                if guard==1:assert np.array_equal(t[4:6],maxima)
                z=c.result()
                for right,v in enumerate([x,y]):
                    pred=encode_ref(v,alg,right,scale=float(t[right]))
                    for u,w in zip(unpack(c,cfg,right),pred):assert np.array_equal(u,w)
                c.change(x*t[0],y*t[1])
                c.go(**opt)
                truth=c.result()*t[2]*t[3]
                # The hardware flushes some FP32 subnormal results to zero.
                ok=(truth==z)|((abs(truth)<2.**-126)&(z==0))
                assert ok.all(),(np.max(abs(z-truth)),np.sum(~ok),cfg)
                out.append(dict(config=cfg,i=i,magA=ma,magB=mb,m=m,n=n,k=k,table=t.tolist(),digest=digest(z),
                                bit_same=int(digest(truth)==digest(z)),small_flush=int(np.sum((truth!=z)&ok))))
        c.close()
    save_json('adaptive_checks',out)
    print('PASS',len(out))
if __name__=='__main__':verify()
