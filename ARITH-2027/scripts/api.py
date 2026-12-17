import ctypes as ct, numpy as np, os, atexit
V=ct.c_void_p
default_lib='./tmp/build/libmpg.so' if os.path.isfile('./tmp/build/libmpg.so') else './prebuilt/extended.so'
dll=ct.CDLL(os.getenv('MPG_LIB',default_lib),mode=ct.RTLD_GLOBAL)
dll.reserve_gm.restype=V
dll.reserve_gm.argtypes=[ct.c_size_t]
dll.release_gm.argtypes=[V]
dll.upload.argtypes=dll.download.argtypes=[V,V,ct.c_size_t]
dll.start(int(os.getenv('MPG_DEVICE','0')))
atexit.register(dll.finish)
names=['fp32','fp16','rot128','three','ext','vendor','fused','concat','strict3']
scopes=['device','pure','encode','host','fixedA','fixedB','fixedAB']
class Plan(ct.Structure):
    _fields_=[(w,ct.c_int) for w in 'm n k batch share cores alg tm tn group order chunk scope repeat stripe rm rn rk'.split()]+[('a',ct.c_float),('inv',ct.c_float)]

def pad(x,unit=16):
    m,n=x.shape[-2:]
    if m%unit or n%unit:
        x=np.pad(x,[(0,0)]*(x.ndim-2)+[(0,-m%unit),(0,-n%unit)])
    return np.ascontiguousarray(x,'f')
class Case:
    def __init__(self,A,B,batch=1,share=0,bank=0,scale=None,unit=16):
        self.M,self.K=A.shape[-2:]
        self.N=B.shape[-1]
        assert B.shape[-2]==self.K and min(self.M,self.N,self.K)>0
        assert share in (0,1,2) and batch>=1 and bank in (0,4,5)
        assert unit in (16,128)
        x,y=pad(A,unit),pad(B,unit)
        self.m,self.k=x.shape[-2:]
        self.n=y.shape[-1]
        self.batch,self.share,self.bank=batch,share,bank
        self.na=self.m*self.k*(1 if share==1 else batch)
        self.nb=self.n*self.k*(1 if share==2 else batch)
        assert (x.size==self.na or (bank==5 and x.size%self.na==0)) and (y.size==self.nb or (bank==4 and y.size%self.nb==0))
        self.cap=max(x.size//self.na,y.size//self.nb)
        assert max(x.size,y.size,self.m*self.n*batch)<2**29
        self.buf=(V*10)(*[dll.reserve_gm(s*4) for s in (x.size,y.size,self.m*self.n*batch,self.na,self.nb)])
        self.odd=(self.m,self.n,self.k)!=(self.M,self.N,self.K)
        self.scaled=scale is not None
        self.compact=False
        assert max(self.m,self.n,self.k)<=10240
        if self.odd or self.scaled:
            assert batch==1 and bank==0
            self.buf[6]=dll.reserve_gm(A.size*4)
            self.buf[7]=dll.reserve_gm(B.size*4)
            for i,v in enumerate((A,B)):
                t=np.ascontiguousarray(v,'f')
                dll.upload(self.buf[6+i],t.ctypes.data,t.nbytes)
            if self.odd: self.buf[8]=dll.reserve_gm(self.M*self.N*4)
            if self.scaled:
                assert self.m%128==self.n%128==self.k%128==0 and not self.odd
                scale=np.ascontiguousarray(scale,'f')
                assert scale.shape==(256,)
                self.buf[9]=dll.reserve_gm(scale.nbytes)
                dll.upload(self.buf[9],scale.ctypes.data,scale.nbytes)
        dll.upload(self.buf[0],x.ctypes.data,x.nbytes)
        dll.upload(self.buf[1],y.ctypes.data,y.nbytes)
    def close(self):
        for p in self.buf:
            if p: dll.release_gm(p)
        self.buf=[]
    def run(self,alg,scope=0,nw=0,count=1,cores=20,tm=128,tn=128,group=256,order=0,chunk=4096,
            a=127/128,inv=None,repeat=1,stripe=512):
        assert alg in range(len(names)) and scope in range(7)
        assert self.buf and repeat>0 and nw>=0 and count>0
        if self.odd or self.scaled:assert repeat==1 and scope<=3
        if scope==1:assert not self.scaled
        assert 0<=order<200 and (order<100 or alg not in (4,5,7,8))
        assert 1<=cores<=20 and tm in range(16,129,16) and tn in range(16,129,16)
        assert chunk in range(16,8193,16) and group in range(16,513,16)
        if scope in (4,5): assert scope==self.bank and repeat<=self.cap
        if alg in (7,8):
            assert self.batch==1 and not self.odd and not self.scaled and order<100 and tm==tn==128
            assert self.m%128==self.n%128==self.k%128==0
            if alg==7: assert self.k%chunk==0
            if alg==8: assert group%128==0 and self.k%group==0
        if order>=100:
            assert self.batch==1 and self.m%128==self.k%128==self.n%128==stripe%128==group%128==0
            assert tm==tn==128 and chunk in (2048,4096,8192) and alg in (0,1,2,3,6)
        assert stripe>0 and stripe%16==0
        if alg in (5,6): assert self.batch==1 and scope in (0,3)
        if inv is None: inv=1/np.sqrt(1-a*a)
        desc=Plan(self.m,self.n,self.k,self.batch,self.share,cores,alg,tm,tn,group,order,chunk,scope,repeat,stripe,self.M,self.N,self.K,a,inv)
        if scope!=2: self.compact=self.odd and scope!=1
        times=np.empty(count,'d')
        dll.measure(ct.byref(desc),self.buf,nw,count,V(times.ctypes.data))
        return times
    def result(self):
        if self.compact:
            z=np.empty((self.M,self.N),'f')
            dll.download(z.ctypes.data,self.buf[8],z.nbytes)
            return z
        x=np.empty((self.batch,self.m,self.n),'f')
        dll.download(x.ctypes.data,self.buf[2],x.nbytes)
        x=x[:,:self.M,:self.N]
        return x[0] if self.batch==1 else x
    def components(self,side,parts=2):
        r,c,v,w=(self.m,self.k,self.M,self.K) if side==0 else (self.k,self.n,self.K,self.N)
        x=np.empty((parts,r,c),'e')
        dll.download(x.ctypes.data,self.buf[3+side],x.nbytes)
        return x[:,:v,:w].astype('f')
def random(m,n,k,seed=17):
    rng=np.random.default_rng(seed)
    return rng.standard_normal((m,k),dtype='f'),rng.standard_normal((k,n),dtype='f')
