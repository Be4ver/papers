from pathlib import Path
import numpy as np
import json
def image(x,cfg,right):
    """Independent mathematical layout of one or two full operand planes."""
    a=cfg['alg'];tk=32 if a==0 else 64
    c0=8 if a==0 else 16
    bm,bn=cfg['bm'],cfg['bn']
    pa=cfg.get('pa',0)
    E=tk*len(x)
    def orient(v):
        h,w=v.shape
        if right:
            return v.reshape(h//tk,tk,w//bn,bn).transpose(2,0,1,3)
        return v.reshape(h//bm,bm,w//tk,tk).transpose(0,2,1,3)
    a=np.stack([orient(v) for v in x[::-1]],axis=2)
    m,n=a.shape[:2]
    if right and pa&2:
        a=a.reshape(m,n,E//c0,c0,bn//16,16).transpose(0,1,2,4,5,3)
    elif not right and pa&1:
        a=a.reshape(m,n,len(x),bm//16,16,tk//c0,c0).transpose(0,1,2,3,5,4,6)
    else:
        h,w=(E,bn) if right else (bm,E)
        if not right:a=a.transpose(0,1,3,2,4)
        a=a.reshape(m,n,h,w//c0,c0).swapaxes(2,3)
    return np.ascontiguousarray(a).reshape(-1)
def check_layout():
    cases=total=0
    for alg in [0,1,2]:
        c=8 if alg==0 else 16;tk=c*4
        components=2 if alg==2 else 1
        for bm,bn in [(256,128),(128,256)]:
            for pa in (1,2,3):
                for right in (False,True):
                    h,w=(tk,bn) if right else (bm,tk)
                    pos=np.arange(h*w).reshape(h,w)
                    cfg=dict(alg=alg,bm=bm,bn=bn,pa=pa)
                    plane=tuple(pos+i*h*w for i in range(components))
                    expected=image(plane,cfg,right)
                    for chunk in (4096,8192):
                        rows=min(chunk//w,h)
                        actual=np.full_like(expected,-1)
                        assert rows%16==0 and h%rows==0
                        for x,data in enumerate(reversed(plane)):
                            for r in range(0,h,rows):
                                raw=data[r:r+rows]
                                if right and pa&2:
                                    for i in range(0,rows,16):
                                        for k in range(16//c):
                                            ofs=(x*h+r+i+k*c)*w
                                            actual[ofs:ofs+c*w]=raw[i+k*c:i+k*c+c].T.reshape(-1)
                                else:
                                    for j in range(w//c):
                                        stripe=raw[:,j*c:j*c+c].reshape(-1)
                                        if not right and pa&1:
                                            for i in range(0,rows,16):
                                                ofs=x*h*w+(r+i)*w+j*16*c
                                                actual[ofs:ofs+c*16]=stripe[i*c:i*c+16*c]
                                        else:
                                            ofs=((x*h+r+j*components*h) if right else (r+(x*w//c+j)*h))*c
                                            actual[ofs:ofs+rows*c]=stripe
                        assert np.array_equal(actual,expected),(alg,bm,pa,right)
                        cases+=1;total+=len(actual)
    return cases,total
def check_events():
    cases=total=0
    for l in (1,2):
        for n in (4,5,8,128):
            for S in (2,3,4):
                for targets in (1,2,103):
                    for direct in (0,1,2,3):
                        cur=top=0;ready={};l0={};free={};copies=0
                        links=['d']*(direct!=0)+['c']*(direct!=3)
                        for side in links:
                            for t in (0,1):free[side,t]=True
                        cache=direct!=3
                        def send(b,i):
                            nonlocal top
                            assert top not in ready and 0<=i<n and 0<=b<targets
                            ready[top]=b,i
                            top=(top+1)%S
                        for b in range(targets):
                            s=top
                            if cache:
                                if not b:
                                    for i in range(S-1):send(b,i)
                                else:s=(s+1)%S
                            for i in range(n):
                                f=i+S-1
                                if cache:
                                    if f<n:send(b,f)
                                    elif b<targets-1:send(b+1,f-n)
                                for d in range(l):
                                    if cache:assert ready[s]==(b,i)
                                    if d==l-1 and cache:del ready[s]
                                    for side in links:
                                        assert free.pop((side,cur))
                                        assert (side,cur) not in l0
                                        l0[side,cur]=(b,i,d)
                                    for side in links:
                                        assert l0.pop((side,cur))==(b,i,d)
                                        free[side,cur]=True
                                    cur^=1;copies+=1
                                if cache:s=(s+1)%S
                        assert not ready and not l0 and len(free)==len(links)*2
                        assert copies==l*n*targets
                        total+=copies;cases+=1
    return cases,total
if __name__=='__main__':
    p=Path('results/p18')
    p.mkdir(exist_ok=True,parents=True)
    data={'layout_cases_and_words':check_layout(),'ownership_cases_and_steps':check_events()}
    (p/'cpu.json').write_text(json.dumps(data,indent=2))
    print(data)
