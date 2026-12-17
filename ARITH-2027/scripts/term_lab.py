"""P24 only. Explicit single-plane sizes and guarded three-plane scratch."""
from tail_lab import *
def threebytes(z):
    return z.get('cores',20)*(z['group']//32)*3*32768*4
class TermLab(TailLab):
    def go(self,**z):
        if z.get('pa')!=24 or z.get('alg')!=7 or z.get('protect',0)>1:
            return super().go(**z)
        opts=dict(cores=20,group=8,sw=0,chunk=4096,route=3,scope=0,style=5,protect=0,pb=0,pa=24,nw=0,count=1,inv=4096.)
        assert set(z).issubset(set(opts)|{'alg','bm','bn','depth','layout','stages'})
        o={**opts,**z}
        alg,bm,bn,depth,stages,lay=[o[k] for k in ('alg','bm','bn','depth','stages','layout')]
        cores,g,sw,chunk,route,scope,style,protect,pb,pa,nw,count,inv=[o[k] for k in opts]
        d=depth//2
        slots,w=divmod(g,32)
        assert self.buf and not self.native and self.batch==1 and self.share==0
        assert (bm,bn) in ((256,128),(128,256)) and self.m%bm==self.n%bn==0
        assert 1<=cores<=20 and slots in (0,2,3,4) and w and sw in range(4)
        assert style==5 and chunk==4096 and route==3 and scope in range(4 if slots else 5)
        assert pb in (0,1) and protect in (0,1) and inv in (1,2048,4096)
        assert nw>=0 and count>0 and lay==4
        assert d in (64,128,256) and 2*d==depth and self.k%d==0
        assert stages in (2,4) and d*stages<=512 and self.k//d>=stages-1
        if protect and not self.buf[8]:
            self.sizes[8]=4096
            self.buf[8]=dll.reserve_gm(self.sizes[8])
        if not slots and scope!=2:
            for index in (6,7):
                if not self.buf[index]:
                    assert self.nc*4+64*1024**2<dll.available()
                    self.sizes[index]=self.nc*4
                    self.buf[index]=dll.reserve_gm(self.sizes[index])
                assert self.sizes[index]>=self.nc*4
        if slots:
            size=threebytes(o)
            if not self.buf[9]:self.create(size)
            assert self.ring>=size
        cfg=PlanV2(3,self.m,self.n,self.k,1,0,cores,alg,bm,bn,lay,depth,stages,g,sw,
            chunk+(route<<16),0,scope,0,style,protect,pa,pb,127/128,inv)
        times=np.empty(count,'d')
        p=self.buf[9]
        if slots:self.buf[9]=p+self.guard
        try:
            dll.measure2(ct.byref(cfg),self.buf,nw,count,V(times.ctypes.data))
        finally:self.buf[9]=p
        return times
