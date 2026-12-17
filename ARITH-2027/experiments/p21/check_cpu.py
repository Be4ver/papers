"""Symbolic verification independent of the device trace. Include tail rows, empty cores and short panels."""
from pathlib import Path
from itertools import product
import json
def traffic(M,N,K,cores,alg,depth,stages,pa,pb,**unused):
    R=4 if alg==0 else 2
    E=K*(2 if alg==2 else 1)
    P=min(E//depth,(524288-384*depth*R*stages)//(128*depth*R)) if pb else 0
    T=M*N//(256*128)
    return T*384*E*R-(T//(cores*pa))*cores*(pa-1)*P*128*depth*R
def visit(M,N,K,G,bm,alg,ls,order,sw,q,pin):
    bn=32768//bm
    R=4 if alg==0 else 2
    E=K*(2 if alg==2 else 1)
    D=E*R//ls[0]; S=ls[1]; L=ls[0]//R
    P=min(D,(524288-384*L*R*S)//(128*L*R)) if pin else 0
    wide=256*L*R*S
    assert S<=D and D%S==P%S==0 and 128*L*R*(S+P)<=524288-wide
    start=D-P if pin==2 else 0
    nx=(M if bm==256 else N)//(q*256)
    ny=(N if bm==256 else M)//128
    T=nx*ny*q
    full=T//(q*G)*q
    seen=set();total=0;checks=0;loads=[]
    for core in range(G):
        nr=(T+G-1-core)//G
        loads.append(nr)
        seq=[]
        for i in range(nr):
            j=((i//q)*G+core)*q+i%q if i<full else i*G+core
            h,z=divmod(j,q)
            if sw&1:
                col=h//(nx*order)*order
                rem=h-col*nx;w=min(ny-col,order)
                v=col+rem%w;u=rem//w
                if sw&2 and (col//order)&1:u=nx-1-u
            else:
                row=h//(ny*order)*order
                rem=h-row*ny;w=min(nx-row,order)
                u=row+rem%w;v=rem//w
                if sw&2 and (row//order)&1:v=ny-1-v
            u=u*q+z
            idx=(u,v) if bm==256 else (v,u)
            if i<full and i%q:assert seq[-1][1]==v and seq[-1][0]+1==u
            assert idx not in seen and idx[0]<M//bm and idx[1]<N//bn
            seen.add(idx);seq.append((u,v))
        ring=[None]*S;storage=[None]*(S+P)
        free=[True]*S
        for f in range(nr*D+S-1):
            if f<nr*D:
                i,k=divmod(f,D)
                u,v=seq[i]
                s=f%S;t=k-start+S if start<=k<start+P else s
                assert t%S==k%S==s and free[s]
                free[s]=False;ring[s]=(u,k);total+=256
                if t<S or i>=full or i%q==0:
                    storage[t]=(v,k);total+=128
            if f>=S-1:
                step=f-S+1
                i,k=divmod(step,D)
                u,v=seq[i]
                s=k%S;t=k-start+S if start<=k<start+P else s
                assert not free[s] and ring[s]==(u,k) and storage[t]==(v,k)
                free[s]=True;checks+=1
        assert all(free)
    assert len(seen)==T==M*N//(256*128) and max(loads)-min(loads)<=1
    assert total*L*R==traffic(M,N,K,G,alg,L,S,q,pin)
    return T,checks
if __name__=='__main__':
    trials=tiles=panels=0
    # Irregular G, multiple orderings, shapes divisible by 256*q in the wide dimension.
    for bm,alg,ls,q,pin,sw in product((128,256),(0,1,2),[(256,2),(256,4),(512,2)],(2,4,8),(0,1,2),range(4)):
        for w,n,K,G,order in [(1,1,512,20,1),(1,7,1024,3,2),(3,11,2048,7,5),(5,16,1024,20,13)]:
            M,N=q*w*256,n*128
            if bm==128:M,N=N,M
            t,d=visit(M,N,K,G,bm,alg,ls,order,sw,q,pin)
            trials+=1;tiles+=t;panels+=d
    for bm,alg,pin in product((128,256),(0,1,2),(0,1,2)):
        t,d=visit(8192,8192,8192,20,bm,alg,(256,2),8,2,4,pin)
        trials+=1;tiles+=t;panels+=d
    log=dict(trials=trials,tiles=tiles,panels=panels)
    print(log)
    dst=Path('results/p21')
    dst.mkdir(exist_ok=True,parents=True)
    (dst/'cpu.json').write_text(json.dumps(log,indent=1))
