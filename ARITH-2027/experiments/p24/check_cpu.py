from pathlib import Path
from collections import Counter
import json
exec(Path('experiments/p19/check_cpu.py').read_text().split('def test():')[0])
def test():
    cases=checks=handoff=0
    for nx,ny in [(1,2),(2,1),(2,3),(4,7),(13,11),(32,64),(64,32)]:
        for w in [1,2,5,8,10,13,20,31]:
            for sw in range(4):
                seq=cube(0,nx,ny,w,sw)
                assert sorted(seq)==[(i,j) for i in range(nx) for j in range(ny)]
                for t,q in enumerate(seq):assert vector(t,nx,ny,w,sw)==q
                for g in (1,3,7,20):
                    for slots in (2,3,4):
                        total=0
                        ff=set()
                        for b in range(g):
                            length=(nx*ny+g-1-b)//g
                            ready=Counter(i%slots for i in range(length))
                            done=Counter(i%slots for i in range(slots,length))
                            done.update(i%slots for i in range(max(0,length-slots),length))
                            assert ready==done
                            assert length==len(seq[b::g])
                            total+=length
                            for j in range(slots):
                                for plane in range(3):
                                    for lane in range(2):
                                        for offset in range(0,16384,4096):
                                            lo=((b*slots+j)*3+plane)*32768+lane*16384+offset
                                            assert lo not in ff and lo%4096==0
                                            ff.add(lo)
                        assert ff==set(range(0,g*slots*3*32768,4096))
                        assert total==nx*ny
                        checks+=total;cases+=1;handoff+=len(ff)
    for steps in [1,2,3,4,5,7,8,9,16,32,64,128]:
        for s in (2,4):
            n=s-1
            if steps<n:continue
            for count in (3,6,9,15):
                bank={}
                top=0
                for stream in range(count):
                    def put(v):
                        nonlocal top
                        assert top not in bank
                        bank[top]=v
                        top=(top+1)%s
                    if stream==0:
                        for k in range(n):put((0,k))
                    i=(top+s-n)%s
                    for k in range(steps):
                        if k+n<steps:put((stream,k+n))
                        elif stream+1<count:put((stream+1,k+n-steps))
                        assert bank.pop(i)==(stream,k)
                        i=(i+1)%s
                assert not bank
    dst=Path('results/p24');dst.mkdir(exist_ok=True,parents=True)
    (dst/'cpu.json').write_text(json.dumps(dict(shapes=cases,tiles=checks,strips=handoff),indent=1))
    print(cases,checks,handoff)
if __name__=='__main__':test()
