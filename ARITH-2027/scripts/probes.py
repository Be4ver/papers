"""Constructive probes of the 910B3 pipeline. Evidence about cases, no microarchitecture assumption."""
from lab import *
from oracle import unpack
from fractions import Fraction
import math,collections
out=Path('results/probes')
out.mkdir(parents=True,exist_ok=True)
def write(file,rows):
    with (out/(file+'.csv')).open('w',newline='') as f:
        w=csv.DictWriter(f,rows[0]);w.writeheader();w.writerows(rows)
def cases(half):
    def tiny(r,mul=1.):
        return 2.**(-r//2)*mul,2.**(-r-(-r//2))
    if half:
        for x,y in [(2.**-24,1.),(2.**-24,2.**-24),(2.**-15,2.**15),(2.**-24,2.**15),(2.**-14,1.),(65504.,65504.),(1+2.**-10,1+2.**-10)]:
            yield 'range',str(x)+'x'+str(y),[(0,x,y)]
    else:
        for x,y in [(2.**-149,1.),(2.**-149,2.**100),(2.**-126,.5),(2.**-126,1.),(1+2.**-12,1+2.**-13),(1+2.**-23,1.),(1+2.**-13,1+2.**-13),(1.99999988,.912335157)]:
            yield 'range',str(x)+'x'+str(y),[(0,x,y)]
        for r in range(11,24):
            yield 'no_hf',f'bit{r}',[(0,1.+2.**-r,1.)]
    # Exactly representable products, varied mantissas at 0.25,0.5,... ULP.
    for sign in (1,-1):
        for s,t in [(0,1),(0,8),(0,16),(0,32),(0,64),(0,128),(0,256)]:
            for j in (1,2,3,4,5,6,7,9,10,11):
                yield 'halfway',f'{sign}_{t}_{j}',[(s,sign,1.),(t,*tiny(25,sign*j))]
    # Vary the position at which the leading value is cancelled.
    for e in [23,24,25,26,27,28,30,32,36,40,44,48]:
        for t in list(range(2,34))+[47,48,63,64,65,95,96,127,128,129,255,256,257,511]:
            yield 'end',f'{e}_{t}',[(0,1.,1.),(1,*tiny(e)),(t,-1.,1.)]
            yield 'carry',f'{e}_{t}',[(0,1.,1.),(t-1,*tiny(e)),(t,-1.,1.)]
        for t in [2,7,8,15,16,31,32,63,64,127,128,255,256]:
            yield 'reverse',f'{e}_{t}',[(0,1.,1.),(1,-1.,1.),(t,*tiny(e))]
    # Does accumulation remember repeated contributions smaller than one ULP?
    for e in (24,25,26,27,28,30):
        for count in [2,3,4,7,8,9,15,16,17,31,32,33,63,64,65,127,128,255,256,510]:
            yield 'train',f'{e}_{count}',[(0,1.,1.)]+[(i,*tiny(e)) for i in range(1,count+1)]+[(count+1,-1.,1.)]
def bit(z):
    return f'{np.float32(z).view("u4"):08x}'
def cubes(half):
    n,k=256,512
    group=list(cases(half))
    configs={'wide':dict(alg=int(half),bm=256,bn=128,depth=128 if half else 64,stages=4,layout=4,style=5),
             'square':dict(alg=int(half),bm=128,bn=128,depth=256 if half else 128,stages=2,layout=0,style=2),
             'vendor':dict(alg=-2 if half else -1)}
    rows=[]
    for start in range(0,len(group),n):
        samples=group[start:start+n]
        a,b=np.zeros((n,k),'f'),np.zeros((k,n),'f')
        for j,(_,_,terms) in enumerate(samples):
            for pos,x,y in terms:a[j,pos]=x;b[pos,j]=y
        if half:a=a.astype('e').astype('f');b=b.astype('e').astype('f')
        c=Lab(a,b,native=half)
        z={}
        for q,cfg in configs.items():
            c.poison()
            c.go(**cfg,count=3)
            z[q]=np.diag(c.result()).copy()
        c.close()
        for j,(family,name,terms) in enumerate(samples):
            terms=[(i,float(a[j,i]),float(b[i,j])) for i,_,_ in terms]
            exact=sum(Fraction(x)*Fraction(y) for _,x,y in terms)
            rn=np.float32(float(exact))
            seq=np.float32(0.)
            for _,x,y in terms:seq=np.float32(float(seq)+x*y)
            rows.append(dict(dtype='fp16' if half else 'fp32',family=family,name=name,nnz=len(terms),
                             exact=float(exact),rn=float(rn),sequential=float(seq),wide=float(z['wide'][j]),
                             square=float(z['square'][j]),vendor=float(z['vendor'][j]),
                             rn_hex=bit(rn),seq_hex=bit(seq),wide_hex=bit(z['wide'][j]),square_hex=bit(z['square'][j]),vendor_hex=bit(z['vendor'][j])))
    write('half' if half else 'full',rows)
    for cat in dict.fromkeys(r['family'] for r in rows):
        s=[r for r in rows if r['family']==cat]
        print(half,cat,len(s),*[sum(r['wide_hex']!=r[key+'_hex'] for r in s) for key in ['rn','seq','square','vendor']],flush=True)
def vector():
    vals=[0.,2.**-149,2.**-127,2.**-126,2.**-26,2.**-25,2.**-24,2.**-23,2.**-20,2.**-15,2.**-14,
          1.-2.**-12,1.,1+2.**-11,1+3*2.**-11,32768.,65504.,65519.,65520.,65536.,1e5]
    v=[]
    for x in vals:
        for t in (np.float32(x),np.nextafter(np.float32(x),np.float32(np.inf)),np.nextafter(np.float32(x),np.float32(-np.inf))):v.extend([t,-t])
    a=np.resize(v,(128,128)).astype('f')
    c=Lab(a,a.copy())
    res=[]
    for alg in [1,2,3,6,7]:
        cfg=dict(alg=alg,bm=128,bn=128,depth=128 if alg==1 else 256,layout=4,stages=2)
        c.go(**cfg,scope=2)
        pack=unpack(c,cfg,False)
        with np.errstate(over='ignore',invalid='ignore',under='ignore'):
            from oracle import encode_ref
            pred=encode_ref(a,alg)
        for ch,(g,h) in enumerate(zip(pack,pred)):
            for i,x in enumerate(v):
                u=g.ravel()[i];w=h.ravel()[i]
                res.append(dict(alg=alg,component=ch,input32=float(x),x_hex=bit(x),npu=float(u),cpu=float(w),
                                npu_bits=f'{u.view("u2"):04x}',cpu_bits=f'{w.view("u2"):04x}',
                                same=int((np.isnan(u) and np.isnan(w)) or u==w)))
    c.close()
    write('vector',res)
    print('encode matches',sum(r['same'] for r in res),len(res))
if __name__=='__main__':
    vector();cubes(True);cubes(False)
