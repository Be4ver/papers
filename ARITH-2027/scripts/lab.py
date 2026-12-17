"""Aligned fast path and reference adapter. All shape fields in M,N,K order."""
from api import dll,V,Case,ct,random,scopes,np,os
from benchmark import stats
from pathlib import Path
import csv,json,sys,hashlib,itertools,time
dll.available.restype=ct.c_size_t
dll.poison.argtypes=[V,ct.c_size_t]
FIELDS='version m n k batch share cores alg bm bn layout depth stages group sw chunk native scope stripe style protect pa pb'
class PlanV2(ct.Structure):
    _fields_=[(name,ct.c_int) for name in FIELDS.split()]+[('a',ct.c_float),('inv',ct.c_float)]
class Lab(Case):
    def __init__(self,A,B,batch=1,share=0,native=False):
        self.m,self.k=A.shape[-2:]
        self.n=B.shape[-1]
        self.M,self.N,self.K=self.m,self.n,self.k
        self.batch=batch;self.share=share;self.native=native
        self.bank=0;self.odd=self.scaled=self.compact=False;self.cap=1
        self.na=self.m*self.k*(1 if share==1 else batch)
        self.nb=self.n*self.k*(1 if share==2 else batch)
        self.nc=self.m*self.n*batch
        assert self.m%128==self.n%128==self.k%128==0
        assert min(self.m,self.n,self.k,batch)>0 and share in (0,1,2)
        assert max(self.m,self.n,self.k)<=16384 and max(self.na,self.nb,self.nc)<=2**28
        assert A.size==self.na and B.size==self.nb and self.k==B.shape[-2]
        t=2 if native else 4
        self.sizes=[self.na*t,self.nb*t,self.nc*4,self.na*t,self.nb*t]
        free=dll.available()
        if sum(self.sizes)+64*1024**2>free:
            raise MemoryError((sum(self.sizes),free))
        self.buf=(V*10)(*[dll.reserve_gm(s) for s in self.sizes])
        self.sizes.extend([0]*(10-len(self.sizes)))
        self.change(A,B)
    def change(self,A,B):
        for i,v in enumerate([A,B]):
            a=np.ascontiguousarray(v,'e' if self.native else 'f')
            assert a.nbytes==self.sizes[i]
            dll.upload(self.buf[i],a.ctypes.data,a.nbytes)
    def poison(self):
        for i in (2,3,4):
            dll.poison(self.buf[i],self.sizes[i])
    def get(self,index,shape,dtype='f'):
        z=np.empty(shape,dtype)
        assert z.nbytes<=self.sizes[index]
        dll.download(z.ctypes.data,self.buf[index],z.nbytes)
        return z
    def go(self,alg=1,scope=0,nw=0,count=1,cores=20,bm=128,bn=256,depth=256,stages=2,
           group=8,sw=0,layout=1,chunk=4096,stripe=0,style=0,cols=0,trace=False,waves=False,route=0,protect=0,pa=0,pb=0,a=127/128,inv=None):
        m,n,k=self.m,self.n,self.k
        assert self.buf and 1<=cores<=20 and scope in range(7) and count>0 and nw>=0
        assert alg in range(-2,8) and (not self.native or alg in (-2,1))
        if protect:
            assert not self.native and alg>0 and stripe==0
            assert protect in (1,2) and -126<=pa<=126 and -126<=pb<=126
            if not self.buf[8]:
                self.buf[8]=dll.reserve_gm(4096)
                self.sizes[8]=4096
            if scope==5 and not self.buf[7]:
                assert dll.available()>self.nc*4+32*1024**2
                self.buf[7]=dll.reserve_gm(self.nc*4)
                self.sizes[7]=self.nc*4
        if scope>=4:assert protect or (scope!=6 and alg in (6,7))
        if alg>=3:
            assert layout in (1,4,5,6) and style in (0,2,4,5) and stripe==0
            if alg!=6:assert style in (0,5)
            if alg>=6 and scope!=2:
                for index in ([6,7] if scope==5 else [6]):
                    if not self.buf[index]:
                        if dll.available()<self.nc*4+32*1024**2:raise MemoryError('partial GEMM storage')
                        self.buf[index]=dll.reserve_gm(self.nc*4)
                        self.sizes[index]=self.nc*4
            if alg==7:
                if inv is None:inv=4096.
                assert inv>0 and float(np.log2(inv)).is_integer()
        if alg<0:
            assert self.native==(alg==-2) and self.batch==1 and scope!=2
            layout=0
        else:
            assert (bm,bn) in [(128,256),(256,128),(128,128)]
            assert m%bm==n%bn==0 and 1<=group<=256 and sw in range(4)
            assert layout in range(7) and 2<=stages<=4 and style in range(10)
            elem=4 if alg==0 else 2
            tk=32768//elem//max(bm,bn)
            d=depth//(2 if alg>=2 else 1)
            assert d%tk==0 and d>0 and k%d==0
            cache_d=d if alg==6 else depth
            assert (bm+bn)*cache_d*stages*elem<=524288
            assert max(bm,bn)*cache_d*stages*elem<=262144
            if style==3:assert self.share and m==n==128 and k*(2 if alg>=2 else 1)*128*elem<=262144
            if style==4:assert cache_d%(2*tk)==0
            if style in (5,8) and alg in (0,1,2,6,7):assert k//d>=stages-1
            if style in (6,7):
                assert not stripe and self.batch==1 and self.share==0
                assert (n//bn if style==6 else m//bm)%group==0
                assert k*(2 if alg>=2 else 1)*(bm if style==6 else bn)*elem<=262144
            if style==1:assert max(bm,bn)*depth*stages*elem<=262144
            if style==1:assert bm!=bn and layout==0 and stages==2 and k%(2*d)==0
            for tw,th in [(d,bm),(bn,d)]:
                assert 0<chunk<=8192 and chunk%tw==0 and th%min(th,chunk//tw)==0
            assert scope!=2 or layout!=0 or (not self.native and alg>0)
        if stripe:
            assert self.batch==1 and bm==256 and bn==128 and layout in (1,4,5,6)
            assert scope in (0,3) and alg>=0 and 256<=stripe<=m and stripe%256==0
            assert 0<=cols<=n and cols%128==0
            if waves:assert stripe<m and 0<cols<n
            stripe+=cols<<16
            if waves:stripe=-stripe
            if trace and not self.buf[5]:
                self.buf[5]=dll.reserve_gm(60*32*4)
                self.sizes[5]=60*32*4
            if not trace and self.buf[5]:
                dll.release_gm(self.buf[5]);self.buf[5]=None
                self.sizes[5]=0
        else:assert cols==0 and not trace and not waves
        assert route in range(8)
        if route&4:assert alg==2 and a==127/128
        chunk+=route<<16
        if inv is None: inv=1/np.sqrt(1-a*a)
        cfg=PlanV2(3,m,n,k,self.batch,self.share,cores,alg,bm,bn,layout,depth,stages,group,sw,chunk,self.native,scope,stripe,style,protect,pa,pb,a,inv)
        times=np.empty(count,'d')
        dll.measure2(ct.byref(cfg),self.buf,nw,count,V(times.ctypes.data))
        return times
def io(m,n,k,batch=1,share=0,seed=17):
    rng=np.random.default_rng(seed)
    r=lambda sh:rng.standard_normal(sh,dtype='f')
    return r((m,k) if batch==1 or share==1 else (batch,m,k)),r((k,n) if batch==1 or share==2 else (batch,k,n))
def digest(z):
    return hashlib.sha256(z).hexdigest()
def save_json(name,obj):
    Path('results').mkdir(exist_ok=True)
    Path('results',name+'.json').write_text(json.dumps(obj,indent=1,default=lambda x:x.item()))
def one(c,cfg,nw=0,count=1):
    kw=cfg.copy()
    legacy=kw.pop('legacy',False)
    if legacy: assert not c.native
    return (c.run if legacy else c.go)(nw=nw,count=count,**kw)
def timers(c,jobs,seed=37,blocks=(9,8,8,8,8),warm=10,on_first=None):
    saved={q:[] for q in jobs}
    seq=[]
    rng=np.random.default_rng(seed)
    for turn,reps in enumerate(blocks):
        for name in rng.permutation(list(jobs)):
            seq.append(str(name))
            raw=one(c,jobs[name],warm if turn==0 else 2,reps)
            assert np.isfinite(raw).all() and np.min(raw)>0
            saved[name].extend(raw.tolist())
            if turn==0 and on_first is not None:on_first(c,name)
    return dict(configs=jobs,raw_us=saved,order=seq,blocks=blocks,warm=warm)
