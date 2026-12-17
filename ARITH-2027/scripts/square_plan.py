"""Independent trial on new dimensions, no parameter tuning on the measured shapes.
No ACL dependency in the plan or data generator. Run in a staged checkout."""
from pathlib import Path
from locked import variants,primary,sides
import numpy as np
import hashlib,json,sys
root=Path('results/p27')
def h(f):return hashlib.sha256(Path(f).read_bytes()).hexdigest()
def make_plan():
    methods=primary+['adaptive','L86','fp_vendor','fp_old','fp_nd','fp_asym']
    shapes=[768,1280,1792,2304,2816,4608,7168,9216]
    v={}
    for n in shapes:
        nearest=min(sides,key=lambda i:(abs(i-n),i))
        models=variants('device',nearest,nearest,nearest)
        cfg={j:models[j] for j in methods}
        cfg['rot_s1']=dict(cfg['rot'],scope=1)
        half=variants('half',nearest,nearest,nearest)
        cfg.update({k:half[k] for k in ['half_nd','half_pk','half_dev']})
        v[str(n)]=dict(training_n=nearest,configs=cfg,
             frozen=h(f'results/grid_{nearest}_{nearest}_{nearest}_frozen.json'))
    return dict(shapes=v,seed_offsets=[127000021,127000091,127000133],laws=['iid','plus','minus'],order_seeds=[27091,27092,27093],
      selection='Nearest by order among original seven training shapes with ties broken down. No new tuning.',
      design='FP32 with exact denominators 2^19. A=[X,X], B=[Y; +/- (Y+D)] or iid. Uniform signed 20-bit numerators. D signed nonzero integer magnitude <=32 in numerator units.',
      reference='Full binary64 for orders <=1280 else 256 by 256 random rows/columns with all K. Numerator bounds prove exactness for the original input product.',
      warm=10,blocks=[3]*13+[2],gap=0,limits=[1e-3,1e-4,1e-5,1e-6],
      primary='For device speedup use the minimum of five native FP32 medians. Precision eligibility requires all three seeds. All plans and all inputs retained.')
def matrices(n,seed,law):
    """Regenerable exactly using NumPy PCG64. Only the contraction sign changes between plus and minus."""
    rng=np.random.Generator(np.random.PCG64(seed))
    def sample(m,k):return rng.integers(-2**19,2**19,size=(m,k),dtype=np.int32).astype('f')*np.float32(2**-19)
    if law=='iid':return sample(n,n),sample(n,n)
    assert law in ('plus','minus')
    a=np.empty((n,n),'f');b=np.empty_like(a)
    a[:,:n//2]=sample(n,n//2);a[:,n//2:]=a[:,:n//2]
    b[:n//2]=sample(n//2,n)
    for i in range(0,n//2,128):
        # Range {-32,...,-1,1,...,32}. Each entry is exactly representable.
        d=rng.integers(-32,32,size=(128,n),dtype=np.int32)
        d+=d>=0
        l=b[i:i+128];r=b[n//2+i:n//2+i+128]
        r[:]=l+d.astype('f')*np.float32(2**-19)
        if law=='minus':r*=-1
    return a,b
def order(z,rep):
    rng=np.random.default_rng(z['order_seeds'][rep-1])
    jobs=[(int(n),law) for n in z['shapes'] for law in z['laws']]
    return [jobs[i] for i in rng.permutation(len(jobs))]
def subset(n,seed):
    if n<=1280:return np.arange(n),np.arange(n)
    rng=np.random.default_rng(seed+203)
    return tuple(np.sort(rng.choice(n,256,replace=False)) for _ in range(2))
if __name__=='__main__':
    root.mkdir(exist_ok=True)
    plan=make_plan()
    for n in plan['shapes']:
        assert int(n)*2**19*(2**19+32)<2**53
        assert not Path(f'results/grid_{n}_{n}_{n}_frozen.json').exists()
    f=root/'plan.json'
    if not f.exists():f.write_text(json.dumps(plan,indent=1))
    assert json.loads(f.read_bytes())==plan
    for i in (1,2,3):print(i,order(plan,i))
    print(h(f))
