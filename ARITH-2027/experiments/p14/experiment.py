"""One-stream saturation under per-call and per-group synchronization."""
import os
os.environ['MPG_LIB']=os.getenv('P14_LIB','tmp/p14/libmpg.so')
from pace import *
from locked import *
out=Path('results/p14')
out.mkdir(exist_ok=True,parents=True)
dll.epoch_time.argtypes=[V];dll.epoch_time.restype=None
def recipes(shape,native=False):
    m,n,k,b,sh=shape
    if native:
        t=native_jobs(*shape)
        return {q:t[q] for q in ('half_nd','half_pk','half_dev')}
    t=variants('device',*shape)
    jobs={q:t[q] for q in ['fp','fp_nd','fp_asym','fp_vendor','cast','rot','three'] if q in t}
    jobs['rot_s1']=dict(t['rot'],scope=1)
    return jobs
def plan():
    a={'seeds':[4017101,4017127,4017143],
       'units':'us','warm':10,'methods':['sync','markers','pair'],
       'blocks':[[8,41],[41,3]],'shapes':[[512,512,512,1,0],[8192,8192,8192,1,0],[4096,4096,128,1,0],[128,128,512,320,0]],
       'rules':'three methods share runs and seeds, randomized once per round. The pair method collects one observation per block. Length-41 blocks are diagnostics. Packed inputs are prepared per group before the first stamp.'}
    a['variants']={caseid(s)+'_'+str(int(n)):recipes(s,n) for s in a['shapes'] for n in [False,True]}
    path=out/'protocol.json'
    if not path.exists():path.write_text(json.dumps(a,indent=1))
    assert json.loads(path.read_bytes())==a
    return a,digest(path.read_bytes())
def invoke(c,g,mode,w,n):
    if mode=='sync':
        r=one(c,g,w,n)
        assert len(r)==n and np.all(r>0)
        return r.tolist(),None,None
    r=one(c,dict(g,pa=88,pb=1 if mode=='markers' else 2),w,n)
    a=np.empty(2,'d')
    dll.epoch_time(V(a.ctypes.data))
    assert np.isfinite(a).all() and min(a)>0
    assert abs(float(a[0])-np.sum(r[r>0]))<.25*n+.003*a[0],(mode,a,r)
    if mode=='markers':assert np.all(r>0)
    else:assert np.all(r[1:]==-1)
    return r.tolist() if mode=='markers' else [],float(a[0]),float(a[1])
def verify(tiny):
    a,h=plan()
    logs=[]
    for shape in a['shapes'][:1] if tiny else a['shapes']:
        m,n,k,b,sh=shape;seed=seeds[0]
        x,y=io(*shape,seed)
        table={v['name']:v['sha'] for v in csv.DictReader(open('results/paper_full.csv')) if v['reference']=='full'}
        for native in (False,True):
            c=Lab(x,y,b,sh,native)
            for q,g in recipes(shape,native).items():
                print('verify',caseid(shape),q,flush=True)
                c.poison();one(c,g)
                ref=c.result();hh=digest(ref)
                assert np.isfinite(ref).all()
                if m==8192:assert hh==table['rot' if q=='rot_s1' else q]
                for mode in ('markers','pair'):
                    for count in ([8] if tiny else [1,8,41]):
                        c.poison()
                        v,ev,wall=invoke(c,g,mode,2,count)
                        assert digest(c.result())==hh
                        logs.append(dict(shape=shape,name=q,mode=mode,plan=g,sha=hh,warm=2,calls=count,intervals=v,events=ev,wall=wall))
            c.close()
    save_json('p14/check'+('small' if tiny else 'all'),logs)
    print('OK',len(logs),flush=True)
def measure(rep,select):
    data,sha=plan()
    seed=data['seeds'][rep-1]
    for shape in data['shapes']:
        if select and shape[0]!=select:continue
        m,n,k,b,sh=shape
        x,y=io(*shape,seed)
        for native in ([True,False] if rep%2 else [False,True]):
            name=f'p14/run_{caseid(shape)}_{int(native)}_{rep}'
            if Path('results',name+'.json').exists():continue
            jobs=recipes(shape,native)
            c=Lab(x,y,b,sh,native)
            rng=np.random.default_rng(seed+53*sh+m+k+int(native))
            records=[]
            for size,rounds in data['blocks']:
                for turn in range(-1,rounds):
                    choices=[(q,mode) for mode in data['methods'] for q in jobs]
                    for i in rng.permutation(len(choices)).tolist():
                        q,mode=choices[i]
                        warm=turn<0;count=1 if warm else size
                        t0=time.time()
                        v,ev,wall=invoke(c,jobs[q],mode,data['warm']-1 if warm else 0,count)
                        t1=time.time()
                        records.append(dict(turn=turn,size=size,count=count,key=q,mode=mode,values=v,events=ev,wall=wall,begin=t0,end=t1))
                print('done',name,size,rounds,flush=True)
            sig={}
            for q,g in jobs.items():
                c.poison();invoke(c,g,'pair',0,2);sig[q]=digest(c.result())
            if native:assert len(set(sig.values()))==1
            else:assert sig['rot']==sig['rot_s1']
            save_json(name,dict(m=m,n=n,k=k,batch=b,share=sh,rep=rep,native=native,seed=seed,configs=jobs,sources=[digest(x),digest(y)],
              sha=sig,records=records,protocol=sha,pid=os.getpid(),warm=data['warm'],libsha=digest(Path(os.environ['MPG_LIB']).read_bytes())))
            c.close()
if __name__=='__main__':
    command=sys.argv[1]
    if command=='smoke':verify(True)
    elif command=='verify':verify(False)
    elif command=='freeze':print(plan()[1])
    else:measure(int(command),int(sys.argv[2]) if len(sys.argv)>2 else 0)
