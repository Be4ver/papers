"""Measure a sequence, including its initial encode; changing inputs are 128 distinct GM matrices."""
import os
os.environ['MPG_LIB']=os.getenv('REUSE_LIB','tmp/build/libreuse.so')
from lab import *
from locked import *
dll.measure_reuse.argtypes=[ct.POINTER(PlanV2),ct.POINTER(V),V]+[ct.c_int]*5+[V]
def sequence(c,seq,cfg,fixed,r,fresh,warm,num):
    d=dict.fromkeys(FIELDS.split(),0)
    d.update(version=3,m=c.m,n=c.n,k=c.k,batch=1,cores=20)
    d.update(cfg)
    d['chunk']+=d.pop('route',0)<<16
    args=PlanV2(**d,a=127/128,inv=128/np.sqrt(255))
    times=np.empty(num,'d')
    dll.measure_reuse(ct.byref(args),c.buf,seq,fixed,r,int(fresh),warm,num,V(times.ctypes.data))
    return times.tolist()
def run(n,rep,pilot=False):
    seed=seeds[rep-1]+831
    x,y=io(n,n,n,seed=seed)
    c=Lab(x,y)
    s=schedule(n,n,n)
    jobs={'fp':s['fp'],'fp_nd':core_set(n,n,n)['fp_nd'],'vendor':dict(alg=-1),'rot_reuse':s['rot'],'rot_full':s['rot']}
    assert s['fp']['layout']==0
    cnt=128
    size=x.nbytes
    assert cnt*size<dll.available()-128*1024**2
    seq=dll.reserve_gm(size*cnt)
    rs=[1,2,4,8,16,32,64,128] if not pilot else [1,4,128]
    rng=np.random.default_rng(seed+8)
    cache={};dig=[]
    for j in range(cnt):
        z=rng.standard_normal((n,n),dtype='f')
        dll.upload(seq+j*size,z.ctypes.data,size)
        dig.append(digest(z))
        if j+1 in rs:cache[j+1]=z
    assert len(set(dig))==cnt
    order=np.random.default_rng(seed)
    Path('results/reuse').mkdir(exist_ok=True)
    rounds=[1] if pilot else [9,8,8,8,8]
    for fixed,r in order.permutation([(i,j) for i in [1,2,3] for j in rs]).tolist():
        tag=f'reuse/{"pilot" if pilot else "run"}_{n}_{fixed}_{r}_{rep}'
        if Path('results',tag+'.json').exists():continue
        z=cache[r]
        final=Lab(z if fixed==2 else x,z if fixed==1 else y)
        expected={}
        # Keep the vendor's own accumulation order as the reference for that path.
        for key in ('fp','fp_nd','vendor','rot'):
            final.poison()
            one(final,s[key] if key=='rot' else jobs[key])
            expected[key]=digest(final.result())
        final.close()
        times={key:[] for key in jobs};trace=[]
        for turn in range(-1,len(rounds)):
            for q in order.permutation(list(jobs)).tolist():
                if turn<0:c.poison()
                raw=sequence(c,seq,jobs[q],fixed,r,q=='rot_full',0 if turn>=0 or pilot else 9,1 if turn<0 else rounds[turn])
                trace.append((q,turn))
                if turn<0:
                    h=digest(c.result())
                    expect=expected['rot' if q.startswith('rot') else q]
                    if h!=expect:raise ValueError((q,tag,h,expect))
                else:times[q].extend(raw)
        save_json(tag,dict(seed=seed,rep=rep,m=n,n=n,k=n,fixed=fixed,repeat=r,raw_us=times,order=trace,blocks=rounds,
                         warm=1 if pilot else 10,pid=os.getpid(),input_xy=[digest(x),digest(y)],changing=dig[:r] if fixed!=3 else [],
                         final_sha256=expected,configs=jobs,libsha=hashlib.sha256(Path(os.environ['MPG_LIB']).read_bytes()).hexdigest()))
        print(tag,{q:round(np.median(v),2) for q,v in times.items()},flush=True)
    dll.release_gm(seq)
    c.close()
if __name__=='__main__':
    for n in sys.argv[1].split(','):run(int(n),int(sys.argv[2]),len(sys.argv)>3)
