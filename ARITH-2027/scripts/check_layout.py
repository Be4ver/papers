from lab import *
def test():
    total=0
    for a,native in [(1,True),(1,False),(0,False),(2,False)]:
        for m,n,k in [(512,768,512),(768,512,1024)]:
            x,y=io(m,n,k)
            c=Lab(x,y,native=native)
            for bm,bn in [(128,256),(256,128)]:
                dep=128 if a==0 else 256
                c.go(a,depth=dep,bm=bm,bn=bn,layout=1)
                wanted=c.result()
                for i,lay in enumerate([4,5,6,0]):
                    cfg=dict(alg=a,bm=bm,bn=bn,layout=lay,style=int(lay==0),
                             sw=i,group=3,cores=[1,3,7,20][i],depth=dep)
                    c.poison()
                    c.go(**cfg,count=3)
                    z=c.result()
                    print(m,n,k,a,int(native),bm,bn,lay,'neq',np.count_nonzero(z!=wanted),flush=True)
                    assert digest(z)==digest(wanted),cfg
                    total+=1
            c.close()
    print('PASS',total)
if __name__=='__main__':test()
