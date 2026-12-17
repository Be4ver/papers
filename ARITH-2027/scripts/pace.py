"""Uniform block-randomized test protocol. Do not combine pace levels."""
from lab import *
import platform
def paced(cases,jobs,seed,blocks=(3,3,3,3,3,3,3,3,3,3,3,3,3,2),warm=10,gap=0.,label=''):
    rng=np.random.default_rng(seed)
    obs={q:[] for q in jobs}
    trace=[]
    def execute(q,nw,n,turn):
        c=cases[q] if isinstance(cases,dict) else cases
        t0=time.time()
        times=one(c,jobs[q],nw,n)
        t1=time.time()
        assert np.isfinite(times).all() and min(times)>0
        if turn>=0:obs[q].extend(times.tolist())
        trace.append(dict(key=q,turn=turn,begin=t0,end=t1,warm=nw,count=n))
        # A host-only pause after the complete timed block. Equal for all variants.
        if gap:time.sleep(gap)
    for q in rng.permutation(list(jobs)):execute(str(q),warm-1,1,-1)
    for turn,block in enumerate(blocks):
        for q in rng.permutation(list(jobs)):execute(str(q),0,block,turn)
    return dict(configs=jobs,raw_us=obs,timeline=trace,blocks=blocks,warm=warm,gap_sec=gap,shuffle=seed,
                pid=os.getpid(),device=os.getenv('MPG_DEVICE'),condition=label,script=sys.argv,
                libsha=hashlib.sha256(Path(os.getenv('MPG_LIB','tmp/build/libmpg.so')).read_bytes()).hexdigest())
def show(label,res):
    for q,t in res['raw_us'].items():print(label,q,*np.round(np.percentile(t,[10,50,90]),2),flush=True)
def pilot(tag,seed):
    m=n=k=8192
    A,B=io(m,n,k,seed=927202)
    c=Lab(A,B)
    h=Lab(A,B,native=True)
    packed=dict(alg=1,bm=256,bn=128,layout=4,depth=128,stages=4,sw=2,group=8,style=5,scope=1)
    dual=dict(packed,alg=2)
    nd=dict(alg=1,bm=128,bn=256,layout=0,depth=256,stages=2,sw=3,group=2,style=4,scope=1)
    fp=dict(nd,alg=0,depth=128,scope=0)
    jobs={'native16_nd':nd,'native16_nz':packed,'native16_device':dict(packed,scope=0),
          'fp32':fp,'fp32_asym':dict(fp,depth=64,style=1,group=20),
          'fp32vendor':dict(alg=-1),'old32':dict(legacy=True,alg=0,group=256,order=8),
          'oldrot':dict(legacy=True,alg=2,group=256,order=108),
          'rot_pure':dual,'rot128_pureQP128':dict(dual,depth=256,stages=2),
          'rot':dict(dual,scope=0),'mix':dict(dual,scope=0,stripe=1280),
          'waves':dict(dual,scope=0,stripe=1280,cols=2048,waves=True)}
    cases={q:(h if q.startswith('native16') else c) for q in jobs}
    for gap in [0.,.016]:
        label=tag+('_load' if not gap else '_gap')
        res=paced(cases,jobs,seed,gap=gap,label=label)
        res.update(m=m,n=n,k=k,batch=1,share=0,seed=927202,native_keys=[q for q in jobs if cases[q].native])
        save_json(label,res)
        show(label,res)
    c.close();h.close()
if __name__=='__main__':pilot(sys.argv[1],int(sys.argv[2]))
