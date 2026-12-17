"""Independent exact-dyadic dot sum model compared to outputs, not architecture claims."""
from lab import *
import math
from probes import cases,write,bit
def simulate(terms,block=16,separate=False,flush=False):
    # A binary32 product fits in binary64. math.fsum minimizes intermediate loss.
    # The final binary64-to-32 cast can have a double rounding for hard ties.
    active=-1
    acc=np.float32(0)
    values=[]
    def sumgroup(vals,prev):
        if separate:
            z=np.float32(math.fsum(vals))
            v=np.float32(float(z)+float(prev))
        else:v=np.float32(math.fsum([float(prev)]+vals))
        return np.float32(0) if flush and abs(float(v))<2**-126 else v
    for i,x,y in terms:
        if i//block!=active:
            if values:acc=sumgroup(values,acc)
            active=i//block
            values=[]
        values.append(float(x)*float(y))
    return sumgroup(values,acc)
def main():
    rows=[];bads=[]
    for half in [True,False]:
        w=16 if half else 4
        model={f'joint_{d}':(d,False,not half) for d in [1,2,4,8,16,32,64,128,512]}
        model['separate']=(w,True,not half)
        model['jointNoFTZ']=(w,False,False)
        prefix='half' if half else 'full'
        fixed=list(csv.DictReader(open('results/probes/'+prefix+'.csv')))
        def compare(tag,seed,T,device):
            counts={q:0 for q in model}
            for j,(v,terms) in enumerate(zip(device,T)):
                for q,arg in model.items():
                    g=simulate(terms,*arg)
                    if v!=g:
                        counts[q]+=1
                        if q=='joint_'+str(w) and len(bads)<250:
                            bads.append(dict(kind=tag,seed=seed,id=j,precision=prefix,model=float(g),npu=float(v),
                                      count=len(terms),input=json.dumps(terms[:12]),truncated=int(len(terms)>12)))
            print(prefix,tag,seed,len(T),counts,flush=True)
            rows.append(dict(precision=prefix,kind=tag,seed=seed,count=len(T),**counts))
        dt=np.float16 if half else np.float32
        T=[[(p,float(dt(x)),float(dt(y))) for p,x,y in t] for f,q,t in cases(half)]
        assert len(T)==len(fixed)
        compare('designed',0,T,[np.float32(q['wide']) for q in fixed])
        n=256;k=512
        for tag in ['normal','broad','paired','lose_carry']:
            for seed in [20031,93299,115539]:
                rng=np.random.default_rng(seed)
                x=rng.standard_normal((n,k),dtype='f')
                y=rng.standard_normal((k,n),dtype='f')
                if tag=='broad':
                    for v in [x,y]:v*=np.exp2(rng.integers(-13,14,size=v.shape)).astype('f')
                if tag=='paired':
                    x[:,1::2]=x[:,::2]
                    y[1::2]=-y[::2]
                    y[-1]=rng.standard_normal(n,dtype='f')*np.float32(2**-11)
                if tag=='lose_carry':
                    x*=np.float32(2**-12)
                    y*=np.float32(2**-12)
                    x[:,0]=1.;y[0]=1.
                    x[:,-1]=1.;y[-1]=-1.
                if half:x=x.astype('e').astype('f');y=y.astype('e').astype('f')
                c=Lab(x,y,native=half)
                c.go(alg=int(half),bm=256,bn=128,depth=128 if half else 64,stages=4,layout=4,style=5,count=3)
                z=np.diag(c.result()).copy()
                c.close()
                terms=[[(i,float(x[j,i]),float(y[i,j])) for i in range(k)] for j in range(n)]
                compare(tag,seed,terms,z)
    write('group_predictions',rows)
    if bads:write('counterexamples',bads)
if __name__=='__main__':main()
