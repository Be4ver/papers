from lab import *
def tests():
    for a,native in [(1,True),(0,False),(1,False),(2,False)]:
        for bm,bn in [(128,256),(256,128),(128,128)]:
            for sh in ([0,1,2] if bm==bn else [0]):
                m,n,k,batch=(128,128,512,53) if bm==bn else (768,512,1024,1)
                yield a,native,bm,bn,sh,m,n,k,batch
def verify():
    out=[]
    for a,native,bm,bn,sh,m,n,k,batch in tests():
        A,B=io(m,n,k,batch,sh)
        c=Lab(A,B,batch,sh,native)
        dep=256 if bm==bn or a==2 else 128
        if a==0:dep//=2
        base=dict(alg=a,bm=bm,bn=bn,depth=dep,layout=1)
        c.go(**base)
        ref=c.result()
        x=A.astype('e') if native or a==1 else A
        y=B.astype('e') if native or a==1 else B
        fp=x.astype('d')@y.astype('d')
        assert np.linalg.norm((ref-fp).ravel())/np.linalg.norm(fp.ravel())<(1e-4 if a==2 else 1e-5)
        for sty in [2,4,5]+([3] if sh else []):
            for i,layout in enumerate([0,1,4,5,6]):
                st=4 if dep*max(bm,bn)*(4 if not a else 2)*4<=262144 and k*(2 if a==2 else 1)>=3*dep else 2
                opts={**base,'style':sty,'layout':layout,'sw':i%4,'group':3,'cores':[1,3,7,20,20][i],'stages':st}
                c.poison()
                c.go(**opts,count=3)
                got=c.result()
                assert digest(ref)==digest(got),(opts,np.count_nonzero(ref!=got))
                out.append(dict(config=opts,m=m,n=n,k=k,batch=batch,share=sh,native=native,sha=digest(got)))
        c.close()
        print(base,sh,native,'ok',len(out),flush=True)
    save_json('flow_s3',out)
    print('PASS',len(out))
if __name__=='__main__':verify()
