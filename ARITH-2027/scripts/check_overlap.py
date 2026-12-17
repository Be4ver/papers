from lab import *
def check():
    rows=[]
    m,n,k=1536,1280,512
    x,y=io(m,n,k)
    for alg,native in ((1,True),(2,False),(1,False),(0,False)):
        c=Lab(x,y,native=native)
        b=dict(alg=alg,bm=256,bn=128,layout=4,depth=64 if alg==0 else 128,stages=4)
        c.go(**b)
        ref=c.result()
        for i,(r,co) in enumerate([(1536,0),(768,0),(512,128),(256,512),(1024,768),(1280,1024)]):
            opt={**b,'layout':[4,1,5,6,4,4][i],'style':[5,4,0,2,5,0][i],
                 'group':3,'sw':i%4,'cores':[1,3,7,20,20,20][i],'stripe':r,'cols':co}
            c.poison()
            print(alg,native,i,flush=True)
            c.go(**opt,count=3)
            z=c.result()
            assert digest(z)==digest(ref),(opt,np.count_nonzero(z!=ref))
            c.poison()
            c.go(**opt,trace=True)
            trace=c.get(5,(60,32),'I')[:opt['cores']*3,:4]
            assert digest(c.result())==digest(ref)
            assert (trace[:,0]>0).all() and (trace[:,3]==((m+r-1)//r+(n+(co or n)-1)//(co or n)-1)).all(),trace
            rows.append(dict(cfg=opt,native=native,m=m,n=n,k=k,trace=trace.tolist(),sha=digest(z)))
        c.close()
    save_json('check_overlap',rows)
    print('PASS',len(rows))
if __name__=='__main__':check()
