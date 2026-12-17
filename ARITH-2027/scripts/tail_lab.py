"""Bounded scratch for P19. buf[9] is private to this extension."""
from lab import *
GUARD=1024
def ringbytes(z):
    return z.get('cores',20)*(z['group']//32)*2*32768*4
class TailLab(Lab):
    def create(self,amount,guarded=False):
        assert not self.buf[9]
        assert amount>0 and amount+64*1024**2<dll.available()
        self.guard=GUARD if guarded else 0
        self.ring=amount
        self.sizes[9]=amount+2*self.guard
        self.buf[9]=dll.reserve_gm(self.sizes[9])
        if guarded:dll.poison(self.buf[9],self.sizes[9])
    def guards(self):
        assert self.guard and self.buf[9]
        guard=np.empty(GUARD,'u1')
        for offset in (0,self.guard+self.ring):
            dll.download(guard.ctypes.data,self.buf[9]+offset,GUARD)
            assert (guard==255).all()
    def release_ring(self):
        dll.release_gm(self.buf[9]);self.buf[9]=None;self.sizes[9]=0
    def trace(self,on):
        if on:
            assert not self.buf[5]
            self.sizes[5]=60*32*4
            self.buf[5]=dll.reserve_gm(self.sizes[5])
            dll.poison(self.buf[5],self.sizes[5])
        elif self.buf[5]:
            dll.release_gm(self.buf[5]);self.buf[5]=None;self.sizes[5]=0
    def run(self,**kw):
        # Legacy descriptor: a non-null slot 9 requests input scaling.
        # It has no role in P19's FP32 control and must not see our private ring.
        assert not self.odd and not self.scaled and kw['alg']==0
        p=self.buf[9];self.buf[9]=None
        try:
            return super().run(**kw)
        finally:
            self.buf[9]=p
    def go(self,**kw):
        if kw.get('alg',0)<6 or kw.get('group',1)<64:
            return super().go(**kw)
        size=ringbytes(kw)
        if not self.buf[9]:self.create(size)
        assert size<=self.ring and kw.get('protect',0) in (0,1)
        assert kw['layout']==4 and kw.get('scope',0) in (0,1)
        assert kw['bm']*kw['bn']==32768
        extra=self.buf[6];p=self.buf[9]
        # P2 normally allocates buf[6] for an entire result. This path only uses
        # the compact ring in buf[9]. The temporary alias suppresses that allocation.
        self.buf[9]=p+self.guard;self.buf[6]=self.buf[9]
        try:
            return super().go(**kw)
        finally:
            self.buf[6]=extra;self.buf[9]=p
