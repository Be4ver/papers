from lab import *
from oracle import unpack
from grid_extrema import coeffs
def run():
    tab=Path('results/theory')
    rows={r['method']:r for r in csv.DictReader((tab/'scalar_extrema.csv').open())}
    extra={r['method']:r for r in csv.DictReader((tab/'integer_lambda.csv').open())}
    n=1<<23
    x=np.arange(n,2*n,dtype='i4').astype('f')*np.float32(1/n)
    c=Lab(x.reshape(2048,4096),x.reshape(4096,2048))
    out=[]
    for tag,aa,inv in [*coeffs(),('L90',np.sqrt(1-1/90),np.sqrt(90)),('L91',np.sqrt(1-1/91),np.sqrt(91))]:
        r=rows[tag] if tag in rows else extra[tag]
        cfg=dict(alg=6 if tag=='W64' else 2,bm=256,bn=128,layout=4,depth=256 if tag=='W64' else 128,
                 stages=4,group=8,style=5,sw=2,route=7 if tag=='rot128' else 3,a=aa,inv=inv,scope=2)
        c.poison()
        c.go(**cfg)
        for side in [False,True]:
            h,l=unpack(c,cfg,side)
            f=lambda z:digest(np.ascontiguousarray(z))
            a,b=f(h),f(l)
            ok=r['shaP']==a and r['shaQ']==b
            out.append(dict(method=tag,right=int(side),size=n,shaP=a,shaQ=b,cpuP=r['shaP'],cpuQ=r['shaQ'],matches=int(ok)))
        print(tag,out[-2]['matches'],out[-1]['matches'],flush=True)
    c.close()
    with (tab/'npu_grid.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,out[0]);w.writeheader();w.writerows(out)
    print('matches',sum(r['matches'] for r in out),'of',len(out))
if __name__=='__main__':run()
