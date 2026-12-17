"""Out-of-sample tail tests. Test both V1 padding units and a fixed P2 port."""
import os
os.environ['MPG_LIB']=os.getenv('EDGE_LIB','tmp/build/libedge.so')
from lab import *
from metrics import refpair,score
from accuracy_campaign import indices,put,add_counts
from locked import old
from pathlib import Path
dll.edge.argtypes=[ct.c_int,ct.c_int,ct.c_int,ct.POINTER(V),ct.c_int,ct.c_int,V]
cases=[127,255,513,1025,2049,4097,8193,129,509,1001,1409,2305,3327,5071]
def control():
    opt={f'{q}_{t}':dict(old(i,batch=2),unit=t) for i,q in enumerate(['fp','cast','rot','three']) for t in [16,128]}
    # All are single matrices. V1 non-aligned order is 8, old(batch=2) selects order only.
    for i,q in enumerate(['fp','cast','rot']):opt[q+'_edge']=dict(alg=i,edge=True,unit=128)
    opt['fp_vendor']=dict(alg=5,unit=16)
    return opt
def run(n,rep):
    name=f'edge/n{n}_{rep}'
    if Path('results/'+name+'.json').exists():return
    seed=[5427949,5427973,5427991][rep-1]
    x,y=io(n,n,n,seed=seed)
    h={u:Case(x,y,unit=u) for u in (16,128)}
    jobs=control()
    def execute(key,warm,cnt):
        g=jobs[key].copy()
        c=h[g.pop('unit')]
        if g.pop('edge',False):
            t=np.empty(cnt,'d')
            c.compact=True
            dll.edge(n,c.n,g['alg'],c.buf,warm,cnt,V(t.ctypes.data))
            return t
        g.pop('legacy',None)
        return c.run(nw=warm,count=cnt,**g)
    ii=indices(n,seed+991);jj=indices(n,seed+917)
    ref,den=refpair(x[ii],y[:,jj])
    coverage='full' if n==len(ii) else 'sample256x256'
    if coverage!='full':np.savez('results/'+name+'_indices.npz',ii=ii,jj=jj)
    hashes={};met={};scores=[];base=None
    for key,g in jobs.items():
        c=h[g['unit']]
        # Neither padded output nor the freshly allocated padded inputs should leak into the measurement.
        for i,count in [(0,c.na),(1,c.nb),(2,c.m*c.n*c.batch),(8,n*n)]:dll.poison(c.buf[i],count*4)
        execute(key,0,1)
        whole=c.result()
        assert whole.shape==(n,n) and np.isfinite(whole).all(),(key,n)
        hashout=digest(whole)
        z=whole if coverage=='full' else whole[np.ix_(ii,jj)]
        if hashout not in met:met[hashout]=add_counts(score(z,ref,den,ii,jj,base),z)
        if key=='fp_16':base=met[hashout]['norm']
        scores.append(dict(name=key,n=n,seed=seed,kind='normal',coverage=coverage,sha=hashout,**met[hashout]))
        hashes[key]=hashout
    put(scores,'edge_'+str(n)+'_'+str(rep)+'_scores')
    for v in scores:
        if v['name'].startswith('fp'):assert v['rf']<4e-6,(n,v)
        if v['name'].startswith('rot'):assert v['rf']<1e-5,(n,v)
    rng=np.random.default_rng(seed+n)
    raw={q:[] for q in jobs};trace=[]
    blocks=[3]*13+[2]
    for j,cnt in enumerate([1]+blocks):
        for q in rng.permutation(list(jobs)).tolist():
            t0=time.time();ts=execute(q,9 if not j else 0,cnt);t1=time.time()
            trace.append(dict(key=q,turn=j-1,begin=t0,end=t1,count=cnt))
            if j:raw[q].extend(ts.tolist())
    save_json(name,dict(n=n,m=n,k=n,seed=seed,rep=rep,batch=1,share=0,pid=os.getpid(),sources=[digest(x),digest(y)],
                       warm=10,configs=jobs,raw_us=raw,blocks=blocks,timeline=trace,sha=hashes,
                       libsha=hashlib.sha256(Path(os.environ['MPG_LIB']).read_bytes()).hexdigest()))
    print('edge',n,rep,{k:round(np.median(v),2) for k,v in raw.items()},flush=True)
    for c in h.values():c.close()
if __name__=='__main__':
    Path('results/edge').mkdir(exist_ok=True)
    for n in cases:run(n,int(sys.argv[1]))
