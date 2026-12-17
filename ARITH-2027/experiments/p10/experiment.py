"""Extended vendor study. Timings are separate from the frozen P2 primary comparison."""
from pace import *
from locked import *
from accuracy_campaign import add_counts
from metrics import refpair,score
from full_reference import root
import atexit
so=Path(os.getenv('VENDOR_LIB','tmp/p10/vendor.so'))
ext=ct.CDLL(str(so))
ext.vendor_event.argtypes=[ct.c_int]*5+[V]*4+[ct.c_int]*2+[V,ct.POINTER(ct.c_uint64)]
ext.vendor_event.restype=ct.c_int
ext.vendor_start()
atexit.register(ext.vendor_end)
out=Path('results/p10');out.mkdir(exist_ok=True,parents=True)
class XLab(Lab):
    def __init__(self,x,y,native):
        super().__init__(x,y,native=native)
        z=np.zeros((self.m,self.n),'f')
        self.zero=dll.reserve_gm(z.nbytes)
        dll.upload(self.zero,z.ctypes.data,z.nbytes)
        self.ws=None
    def go(self,external=0,nw=0,count=1,**kw):
        self.ws=None
        if not external:return super().go(nw=nw,count=count,**kw)
        assert len(kw)==0 and external in [1,2,3]
        v=np.zeros(count,'d');w=ct.c_uint64()
        r=ext.vendor_event(external,int(self.native),self.m,self.n,self.k,self.buf[0],self.buf[1],self.buf[2],
                           self.zero,nw,count,v.ctypes.data,ct.byref(w))
        self.ws=w.value
        if r:raise ValueError('aclnn code '+str(r))
        return v
    def close(self):
        if self.zero:dll.release_gm(self.zero);self.zero=None
        super().close()
def configs(n,native):
    a=schedule(n,n,n)
    if native:
        t=native_jobs(n,n,n)
        jobs={k:t[k] for k in ['half_nd','half_pk','half_prepare','half_dev','half_vendor']}
    else:
        jobs={k:comparison(n,n,n)[k] for k in ['fp','fp_nd','fp_old','fp_vendor','fp_asym','rot','L86','three','cast']}
    jobs.update({('half_' if native else 'fp_')+key:dict(external=i) for i,key in enumerate(['mm','matmul','gemm'],1)})
    return jobs
def tab(path,rows):
    with path.open('w',newline='') as f:
        w=csv.DictWriter(f,list(dict.fromkeys(k for r in rows for k in r)))
        w.writeheader();w.writerows(rows)
def check(n,seed,profile=None):
    x,y=io(n,n,n,seed=seed)
    seen=[];active={}
    for native in (False,True):
        mode='native' if native else 'device'
        jobs=configs(n,native)
        if profile is not None:
            if profile not in jobs:continue
            c=XLab(x,y,native)
            print('RUN',profile,jobs[profile],flush=True);print(one(c,jobs[profile]));c.close();return
        c=XLab(x,y,native)
        if n==8192:
            a='half' if native else 'full'
            p=root(seed);info=json.loads(Path('results/full_reference_'+str(seed)+'.json').read_text())
            assert info['inputs']==[digest(x),digest(y)]
            ref=np.load(p/(a+'.npy'),mmap_mode='r')
            den=np.load(p/(a+'_abs.npy'),mmap_mode='r')
            assert digest(ref)==info[a]['sha'] and digest(den)==info[a+'_abs']['sha']
        elif native:ref,den=refpair(x.astype('e'),y.astype('e'))
        else:ref,den=refpair(x,y)
        cache={};basis=None;active[mode]={}
        for q,g in jobs.items():
            if q=='half_prepare':active[mode][q]=g;continue
            row=dict(name=q,n=n,seed=seed,reference=mode,source_sha_a=digest(x),source_sha_b=digest(y),plan=json.dumps(g))
            c.poison()
            try:one(c,g,0,2)
            except ValueError as err:
                print('not accepted',q,str(err),flush=True)
                seen.append(dict(**row,status=str(err)));continue
            z=c.result();h=digest(z)
            if basis is None:basis=h
            if h not in cache:
                val=add_counts(score(z,ref,den),z)
                val['fp16_fraction']=np.mean(z==z.astype('e').astype('f'))
                cache[h]=val
            active[mode][q]=g
            same=(h==basis)
            seen.append(dict(**row,status='ok',ws=c.ws,sha=h,same_as_custom=int(same),**cache[h]))
            print(n,q,c.ws,same,cache[h]['rf'],cache[h]['fp16_fraction'],flush=True)
        c.close()
    tab(out/f'check_{n}.csv',seen)
    (out/f'jobs_{n}.json').write_text(json.dumps(active,indent=1))
def time_run(rep):
    seed=seeds[rep-1]
    for n in (1024,4096,8192):
        x,y=io(n,n,n,seed=seed)
        p=out/f'jobs_{n}.json'
        for mode,jobs in json.loads(p.read_text()).items():
            tag=f'p10/{mode}_{n}_{rep}'
            if Path('results',tag+'.json').exists():continue
            c=XLab(x,y,mode=='native')
            data=paced(c,jobs,seed+3441+n,label=mode)
            data.update(m=n,n=n,k=n,batch=1,share=0,rep=rep,native=c.native,seed=seed,sources=[digest(x),digest(y)],
                        vendor_sha=digest(so.read_bytes()),jobs_sha=digest(p.read_bytes()))
            show(tag,data);save_json(tag,data)
            c.close()
if __name__=='__main__':
    np.seterr(all='ignore')
    if sys.argv[1]=='check':
        for n in ([int(sys.argv[2])] if len(sys.argv)>2 else [1024,4096,8192]):check(n,seeds[0])
    elif sys.argv[1]=='profile':check(8192,seeds[0],sys.argv[2])
    else:time_run(int(sys.argv[1]))
