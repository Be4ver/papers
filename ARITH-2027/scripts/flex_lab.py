"""P22 runtime guard. Use exclusively with the P22 DLL, pa=22."""
from lab import *
TILES=((256,128),(128,256),(224,144),(144,224),(192,160),(160,192),(176,176))
class FlexLab(Lab):
    def go(self,**z):
        if not z.get('pa')==22 or z.get('protect'):return super().go(**z)
        opts=dict(cores=20,group=8,sw=0,chunk=4096,route=0,scope=0,style=5,pb=0,pa=22,nw=0,count=1)
        assert set(z).issubset(set(opts)|{'alg','bm','bn','depth','layout','stages'})
        o={**opts,**z}
        alg,bm,bn,depth,stages,lay=[o[k] for k in ('alg','bm','bn','depth','stages','layout')]
        cores,g,sw,chunk,route,scope,style,pb,pa,nw,count=[o[k] for k in opts]
        assert self.buf and self.batch==1 and self.share==0 and (bm,bn) in TILES
        assert 1<=cores<=20 and 1<=g<=256 and sw in range(4) and style==5 and pb==0
        assert 2048<=chunk<=8192 and scope in range(4) and nw>=0 and count>0
        assert alg in [0,1,2] and (not self.native or alg==1) and route in range(8 if alg==2 else 4)
        assert (depth*(4 if alg==0 else 2),stages) in [(256,2),(256,4),(512,2)]
        assert (alg!=2 or depth==128) and self.k*(2 if alg==2 else 1)%(depth*stages)==0
        assert lay==4 or (lay==0 and (alg==0 or self.native) and scope!=2)
        a=127/128
        cfg=PlanV2(3,self.m,self.n,self.k,1,0,cores,alg,bm,bn,lay,depth,stages,g,sw,
            chunk+(route<<16),self.native,scope,0,style,0,pa,0,a,1/np.sqrt(1-a*a))
        times=np.empty(count,'d')
        dll.measure2(ct.byref(cfg),self.buf,nw,count,V(times.ctypes.data))
        return times
