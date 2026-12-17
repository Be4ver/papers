from lab import *
from oracle import *
def check():
    proof=[]
    for m,n,k,b,sh in [(768,512,512,1,0),(128,128,384,7,1),(128,128,512,13,2)]:
        x,y=io(m,n,k,b,sh)
        c=Lab(x,y,b,sh)
        for alg in [2,3,4,5,6,7,1,0]:
            high,other=encode_ref(x,alg),encode_ref(y,alg,True)
            ref,H,T=mat_ref(high,other,alg)
            for i,layout in enumerate([4,1,5,6]):
                bm,bn=[(256,128),(128,256),(128,128),(256,128)][i] if b==1 else (128,128)
                d=128 if alg>=2 or alg==1 else 64
                cfg=dict(alg=alg,layout=layout,bm=bm,bn=bn,depth=d*(1+(alg>=2)),stages=2,
                         group=3,sw=i,cores=[1,3,7,20][i],chunk=[4096,8192,2048,4096][i],
                         route=(7 if alg==2 else 3) if i%2 else 0,style=5 if i%2 else 0)
                print(m,n,k,b,sh,alg,i,flush=True)
                c.poison()
                c.go(**cfg,count=3)
                z=c.result()
                rec=dict(m=m,n=n,k=k,batch=b,share=sh,config=cfg,sha=digest(z),rf=rf(z,ref))
                for right,desired in enumerate([high,other]):
                    got=unpack(c,cfg,right)
                    assert len(got)==len(desired)
                    for j,(a,g) in enumerate(zip(desired,got)):
                        assert a.shape==g.shape,(a.shape,g.shape)
                        assert np.array_equal(a,g),(cfg,right,j,np.sum(a!=g),a.ravel()[:8],g.ravel()[:8])
                assert rec['rf']<2e-6,(cfg,rec['rf'],z.ravel()[:8],ref.ravel()[:8])
                if alg in (6,7):
                    c.go(**cfg,scope=4,count=2)
                    h,t=c.result(),c.get(6,z.shape)
                    rec.update(rf_h=rf(h,H),rf_other=rf(t,T))
                    assert max(rec['rf_h'],rec['rf_other'])<2e-6,rec
                    assert digest(z)==digest(restore(h,t,alg)),np.sum(z!=restore(h,t,alg))
                    c.go(**cfg,scope=5,count=2)
                    assert digest(z)==digest(c.get(7,z.shape))
                proof.append(rec)
        c.close()
    save_json('control_hashes',proof)
    print('PASS',len(proof))
if __name__=='__main__':check()
