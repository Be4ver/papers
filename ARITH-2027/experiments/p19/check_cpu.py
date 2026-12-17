"""P19 coordinate and slot ownership before running mixed kernels."""
from collections import Counter
from pathlib import Path
import json
def cube(t,nx,ny,w,sw):
    # Generate coordinates directly by group traversal and compare to AIV decode.
    out=[]
    if sw&1:
        for j in range(0,ny,w):
            u=list(range(nx))
            if sw&2 and j//w%2:u.reverse()
            out.extend((r,c) for r in u for c in range(j,min(ny,j+w)))
    else:
        for i in range(0,nx,w):
            v=list(range(ny))
            if sw&2 and i//w%2:v.reverse()
            out.extend((r,c) for c in v for r in range(i,min(nx,i+w)))
    return out
def vector(t,nx,ny,w,sw):
    if sw&1:
        col=t//(nx*w)*w; rem=t-col*nx
        v=col+rem%min(ny-col,w);u=rem//min(ny-col,w)
        if sw&2 and col//w%2:u=nx-1-u
    else:
        row=t//(ny*w)*w; rem=t-row*ny
        u=row+rem%min(nx-row,w);v=rem//min(nx-row,w)
        if sw&2 and row//w%2:v=ny-1-v
    return u,v
def test():
    jobs=checks=0
    for nx,ny in [(1,2),(2,3),(4,7),(13,11),(32,64),(64,32)]:
        for w in [1,2,5,8,10,13,20,31]:
            for sw in range(4):
                seq=cube(0,nx,ny,w,sw)
                assert sorted(seq)==[(i,j) for i in range(nx) for j in range(ny)]
                for t,q in enumerate(seq):assert vector(t,nx,ny,w,sw)==q
                for g in (1,3,7,20):
                    for slots in (2,3,4):
                        total=0
                        for b in range(g):
                            length=(nx*ny+g-1-b)//g
                            ready=Counter(i%slots for i in range(length))
                            done=Counter(i%slots for i in range(slots,length))
                            done.update(i%slots for i in range(max(0,length-slots),length))
                            assert ready==done
                            assert length==len(seq[b::g])
                            total+=length
                        assert total==nx*ny
                        checks+=total;jobs+=1
    dst=Path('results/p19');dst.mkdir(exist_ok=True,parents=True)
    (dst/'cpu.json').write_text(json.dumps(dict(shapes=jobs,tiles=checks),indent=1))
    print(jobs,checks)
if __name__=='__main__':test()
