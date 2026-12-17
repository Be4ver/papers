"""Finite resource and address checks. Integer logic only, no NPU required."""
from pathlib import Path
import json
def coords(i,h,w,x,y,sw):
    row=i//(y*h)*h
    hh=min(h,x-row)
    rem=i-row*y
    col=rem//(hh*w)*w
    ww=min(w,y-col)
    rem-=col*hh
    if sw&1:u,v=row+rem//ww,col+rem%ww
    else:u,v=row+rem%hh,col+rem//hh
    if sw&2 and (row//h)&1:v=y-1-v
    return u,v
def simulate(s,count,blocks):
    # slots[t] is empty, or contains one pending token and physical index.
    slots=[None]*(2*s)
    def load(a,narrow):
        slot=a%s if not narrow else s+a//2%s
        assert slots[slot] is None
        assert 0<=a<blocks*count
        if narrow:assert a%2==0 and a+1<blocks*count
        slots[slot]=a
    for i in range(s-1):load(i,False);load(2*i,True)
    for i in range(count*blocks):
        if i+s-1<count*blocks:load(i+s-1,False)
        if i%2==0 and i+2*(s-1)<count*blocks:load(i+2*(s-1),True)
        w=i%s;n=s+i//2%s
        assert slots[w]==i and slots[n]==(i//2)*2
        # narrow panel physical offset must be zero or S panels beyond w.
        assert i%(2*s)==w+(s if i//s%2 else 0)
        slots[w]=None
        if i%2:slots[n]=None
    assert not any(v is not None for v in slots)
def main(path):
    tests=0
    for x,y in [(1,1),(2,5),(3,7),(7,3),(6,9),(4,8),(32,64),(64,32)]:
        target={(u,v) for u in range(x) for v in range(y)}
        for h in range(1,11):
            for w in range(1,13):
                for sw in range(4):
                    assert {coords(i,h,w,x,y,sw) for i in range(x*y)}==target
                    tests+=1
    cases=0
    for s in [2,4]:
        for multiple in range(1,18):
            for blocks in [1,2,3,4,7,12,102,103]:
                simulate(s,multiple*2*s,blocks);cases+=1
    path.parent.mkdir(exist_ok=True,parents=True)
    path.write_text(json.dumps(dict(permutations=tests,events=cases,slots=[2,4]),indent=1))
    print(tests,cases)
if __name__=='__main__':
    import sys
    main(Path(sys.argv[1] if len(sys.argv)>1 else 'results/p15/cpu.json'))
