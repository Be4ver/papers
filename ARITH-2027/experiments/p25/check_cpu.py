"""P25, CPU placement check before executing MIX kernels."""
from pathlib import Path
import json
def split(g):
    c,code=divmod(g['pb'],8)
    return (0,256*c,code&3) if code&4 else (256*c,0,code&3)
def traffic(m,n,k,g):
    r,c,mask=split(g);e=4 if g['alg']==0 else 2
    h=(r*n if r else c*m)*e*k*3//256
    t=m*n*e*k*3//256
    v=e*k*((m-r if mask&1 else 0)+(n-c if mask&2 else 0))
    return dict(head_bytes=h,tail_bytes=t-h,one_way_pack=v)
def test():
    regs=checks=0
    for m,n in [(512,512),(768,1024),(1536,1280),(1792,2048),(8192,8192)]:
        pairs=set((i,j) for i in range(0,m,128) for j in range(0,n,128))
        for native in (False,True):
            for axis in (0,1):
                for units in sorted(set([1,2,3,4,5,6,8,10,(n if axis else m)//256-1])):
                    if 256*units>=(n if axis else m):continue
                    for mask in (1,2,3):
                        g={'alg':int(native),'pb':units*8+axis*4+mask}
                        r,c,v=split(g)
                        assert v==mask and c+r==256*units
                        for bm,bn in [(128,256),(256,128)]:
                            bh,bw=(128,256) if native else (256,128)
                            tiles=set()
                            for a,b,h,w,u,v in [(0,0,r or m,c or n,bh,bw),(r,c,m,n,bm,bn)]:
                                for i in range(a,h,u):
                                    for j in range(b,w,v):
                                        for x in range(i,i+u,128):
                                            for y in range(j,j+v,128):
                                                assert (x,y) not in tiles
                                                tiles.add((x,y))
                            assert tiles==pairs
                            for left in [True,False]:
                                cut,dim,size=(r,m,bm) if left else (c,n,bn)
                                for d in ([128,256] if native else [64,128]):
                                    k=8192
                                    ncols=(k//d) if left else ((dim-cut)//size)
                                    start=cut*k//(d*size)
                                    nblocks=(dim-cut)*k//(d*size)
                                    blocks={(z%ncols)*(k//d)+z//ncols if not left else z for z in range(nblocks)}
                                    assert blocks==set(range(nblocks))
                                    assert (start+nblocks)*size*d==dim*k
                            t=traffic(m,n,8192,g)
                            assert t['head_bytes']+t['tail_bytes']==m*n*8192*(2 if native else 4)*3//256
                            regs+=1;checks+=len(pairs)
    dst=Path('results/p25')
    dst.mkdir(exist_ok=True,parents=True)
    (dst/'cpu.json').write_text(json.dumps(dict(splits=regs,squares128=checks),indent=1))
    print(regs,checks)
if __name__=='__main__':test()
