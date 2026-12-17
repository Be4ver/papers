"""Integer reference: exact binary products and an RN-even binary32 round per candidate group."""
from lab import *
from probes import bit,write,cases
import math,collections
def units(x):
    a,b=float(x).as_integer_ratio()
    return a<< (150-b.bit_length())
def rn_units(v,flush):
    if v==0:return 0
    sign=1 if v>0 else -1
    v=abs(v)
    # v is in units 2^-298. A binary32 subnormal has smallest step 2^-149.
    discard=max(149,v.bit_length()-24)
    kept=v>>discard
    rem=v-(kept<<discard)
    mid=1<<(discard-1)
    if rem>mid or (rem==mid and kept&1):kept+=1
    y=kept<<(discard-149)
    if flush and y<(1<<23):y=0
    return sign*y
def dot(a,b,w,flush=True):
    acc=0
    for i in range(0,len(a),w):
        total=(acc<<149)+sum(units(x)*units(y) for x,y in zip(a[i:i+w],b[i:i+w]) if x and y)
        acc=rn_units(total,flush)
    return math.ldexp(float(acc),-149)
def pair(e,s=1):
    return s*2.**(e//2),2.**(e-e//2)
def tests(half):
    for e in ([-12,0,12,30] if half else [-64,0,64,100]):
        for d in range(22,min(78 if half else 240,e+(48 if half else 126))+1):
            for kind,entries in [
                    ('cancel', [pair(e),pair(e-d),pair(e,-1)]),
                    ('cancel2',[pair(e),pair(e,-1),pair(e-d)]),
                    ('tie',[pair(e),pair(e-24),pair(e-d)]),
                    ('carry',[pair(e),pair(e-24),pair(e-d,-1)])]:
                yield kind,e,d,entries
def scan(is_half):
    n,k=256,128
    width=16 if is_half else 4
    exp=list(tests(is_half))
    rows=[]
    for start in range(0,len(exp),n):
        ss=exp[start:start+n]
        x=np.zeros((n,k),'f');y=np.zeros((k,n),'f')
        for j,(_,e,d,terms) in enumerate(ss):
            for i,(v,h) in enumerate(terms):x[j,i]=v;y[i,j]=h
        if is_half:
            assert np.array_equal(x,x.astype('e')) and np.array_equal(y,y.astype('e'))
        c=Lab(x,y,native=is_half)
        c.go(int(is_half),layout=4,depth=128,stages=2,bm=256,bn=128,count=3)
        z=np.diag(c.result()).copy()
        c.close()
        for j,(kind,e,d,terms) in enumerate(ss):
            pred=dot(x[j],y[:,j],width)
            rows.append(dict(dtype='half' if is_half else 'full',kind=kind,exp=e,diff=d,exact_group=pred,
                             npu=float(z[j]),npu_hex=bit(z[j]),ref_hex=bit(pred),matches=int(z[j]==pred)))
    for typ,e in dict.fromkeys((r['kind'],r['exp']) for r in rows):
        t=[r['diff'] for r in rows if r['kind']==typ and e==r['exp'] and not r['matches']]
        print(is_half,typ,e,'first miss',min(t) if t else None,len(t),flush=True)
    return rows
def lost():
    out=[]
    n,k=256,512
    for seed in [20031,93299,115539]:
        r=np.random.default_rng(seed)
        x=r.standard_normal((n,k),dtype='f')*np.float32(2**-12)
        y=r.standard_normal((k,n),dtype='f')*np.float32(2**-12)
        x[:,0]=1.;x[:,-1]=1.;y[0]=1.;y[-1]=-1.
        c=Lab(x,y)
        c.go(0,layout=4,bm=256,bn=128,depth=64,stages=4,style=5)
        z=np.diag(c.result()).copy()
        c.close()
        for j in range(n):
            pred=dot(x[j],y[:,j],4)
            out.append(dict(seed=seed,index=j,pred=pred,npu=float(z[j]),ref_hex=bit(pred),npu_hex=bit(z[j]),matches=int(pred==float(z[j]))))
    write('lost_exact',out)
    print('exact FP32 group 4 mismatch',sum(1-r['matches'] for r in out))
if __name__=='__main__':
    # Halfway, odd and even LSB, sign and gradual-underflow sanity checks.
    for j in range(32):
        for s in [1,-1]:
            x=s*(1+j*2**-24)
            assert rn_units(units(x)<<149,False)==units(np.float32(x))
    for x in [2.**-148,2.**-149,2.**-150,2.**-151,3*2.**-150,2.**-126]:
        assert rn_units(units(x*4)<<147,False)==units(np.float32(x))
    write('extreme',scan(True)+scan(False))
    lost()
