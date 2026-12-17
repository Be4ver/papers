"""Offline ownership and logical ring simulation. Device scheduling is tested separately."""
from pathlib import Path
import itertools,json
def visit(bm,bn,elem,slots,d,tiles,cycles,skew):
    tk=32768//elem//max(bm,bn)
    assert slots*d==8*tk and d%(2*tk)==0
    for width in [bm,bn]:
        offset=(512//elem)*skew if width==128 else 0
        base=[i*d*width+(i+1)*offset for i in range(slots)]
        end=[x+width*d for x in base]
        assert end[-1]*elem<=262144
        assert all(left<=right for left,right in zip(end[:-1],base[1:]))
        assert all((x*elem)%512==0 for x in base)
    e=cycles*slots*d
    ready=[None]*slots
    loads=0
    for i in range(slots-1):
        ready[i]=(0,i*d)
        loads+=1
    cnt=0
    for out in range(tiles):
        for beg in range(0,e,d*slots):
            for s in range(slots):
                slot=(s+slots-1)&(slots-1)
                k=beg+(s+slots-1)*d
                assert ready[slot] is None
                if k<e:ready[slot]=(out,k);loads+=1
                elif out+1<tiles:ready[slot]=(out+1,k-e);loads+=1
                assert ready[s]==(out,beg+s*d)
                for off in range(0,d,tk):
                    assert ((off//tk)&1)==(cnt&1)
                    assert (cnt%(e//tk)==0)==(beg==s==off==0)
                    cnt+=1
                    assert (cnt%(e//tk)==0)==(beg+slots*d==e and s==slots-1 and off+tk==d)
                ready[s]=None
    assert ready==[None]*slots and loads==e*tiles//d and cnt==loads*d//tk
    return cnt
if __name__=='__main__':
    records=0;total=0
    for (bm,bn),(elem,slots,d),tiles,cycles,skew in itertools.product([(128,256),(256,128)],
            [(4,2,128),(2,2,256),(2,4,128)],[1,2,3,7,19,41,102,103],[1,2,3,4,7,16,32,64],[0,1]):
        total+=visit(bm,bn,elem,slots,d,tiles,cycles,skew)
        records+=1
    z=dict(logical_traces=records,mmad=total)
    p=Path('results/p16');p.mkdir(exist_ok=True,parents=True)
    (p/'cpu.json').write_text(json.dumps(z,indent=1)+'\n')
    print(z)
