"""Symbolic enumeration of tighter panels and the cross-output ring."""
import itertools,json
from pathlib import Path
from math import ceil
import numpy as np
shapes=((256,128),(128,256),(224,144),(144,224),(192,160),(160,192),(176,176))
def borders(cap,wide):
    assert cap%128==0 and wide>=128
    groups=ceil(cap/wide)
    base,extra=divmod(cap//16,groups)
    marks=[16*(j*base+min(j,extra)) for j in range(groups+1)]
    assert marks[0]==0 and marks[-1]==cap and all(128<=h-l<=wide for l,h in zip(marks,marks[1:]))
    return np.asarray(marks,dtype=np.int64)
def traffic(m,n,k,alg,bm,bn,**unused):
    return (4 if alg==0 else 2)*k*(2 if alg==2 else 1)*(m*ceil(n/bn)+n*ceil(m/bm))
def points(m,n,bm,bn,order,sw,cores):
    nx,ny=ceil(m/bm),ceil(n/bn)
    j=np.arange(nx*ny,dtype=np.int64)
    if sw&1:
        col=j//(nx*order)*order
        rem=j-col*nx
        w=np.minimum(ny-col,order)
        v=col+rem%w;u=rem//w
        if sw&2:u=np.where((col//order)%2,nx-1-u,u)
    else:
        row=j//(ny*order)*order
        rem=j-row*ny
        w=np.minimum(nx-row,order)
        u=row+rem%w;v=rem//w
        if sw&2:v=np.where((row//order)%2,ny-1-v,v)
    assert min(u)>=0 and min(v)>=0 and max(u)<nx and max(v)<ny
    assert np.array_equal(np.sort(u*ny+v),j)
    h=np.diff(borders(m,bm))[u];w=np.diff(borders(n,bn))[v]
    assert np.all(h%16==0) and np.all(w%16==0)
    work=np.bincount(j%cores,weights=h*w,minlength=cores)
    assert int(work.sum())==m*n and max(h*w)<=32768
    assert np.sum(h+w)==traffic(m,n,1,1,bm,bn)/2
    return len(u),float(max(work)*cores/(m*n))
def packed(right,cap,wide,chunk,k,L,alg,route):
    D=L//2 if alg==2 else L
    full=D if right else wide
    step=min(full,chunk//(wide if right else D)//8*8)
    groups,panels,slices=ceil(cap/wide),k//D,ceil(full/step)
    pos=np.arange(groups*panels*slices,dtype=np.int64)
    if route:
        cols=groups if right else panels
        line=pos//cols
        r=line%slices*step
        g=pos%cols if right else line//slices
        u=line//slices if right else pos%cols
    else:
        g=(pos//slices)//panels;u=(pos//slices)%panels;r=pos%slices*step
    assert np.array_equal(np.sort((g*panels+u)*slices+r//step),pos)
    partition=borders(cap,wide)
    edge=np.diff(partition)[g]
    ok=(r<D) if right else (r<edge)
    edge,r,g,u=[a[ok] for a in [edge,r,g,u]]
    rows=np.minimum(step,(D if right else edge)-r)
    tw=edge if right else D
    assert np.all((rows>0)&(rows*tw<=chunk))
    read=(u*D+r)*cap+partition[g] if right else (partition[g]+r)*k+u*D
    assert np.all(read>=0) and np.all(read+(rows-1)*(cap if right else k)+tw<=cap*k)
    assert int(np.sum(rows*tw))==cap*k
    # In [column block,row,C0] order each slice covers [r,r+rows)
    # in all participating column blocks. Check contiguous partition of
    # every panel and reconstruction at each component boundary.
    c0=8 if alg==0 else 16
    off=partition[g]*panels*L+u*edge*L
    h=L if right else edge
    assert np.all(off%c0==0) and np.all((off>=0)&(off+edge*L<=cap*panels*L))
    begin=off+r*c0
    final=begin+(tw//c0-1)*h*c0+rows*c0
    if alg==2:final=final+(D*c0 if right else D*edge)
    assert np.all(final<=off+edge*L)
    assert max(final)==cap*panels*L
    # The expected tight panel starts use cumulative edges rather than strides.
    origin=0;expected=[]
    for size in np.diff(partition):
        for _ in range(panels):
            expected.append(origin)
            origin+=size*L
    assert origin==cap*panels*L
    assert np.array_equal(np.sort(off[r==0]),expected)
    return int(len(g))
def ring(S,P,J):
    slots=[None]*S
    def read(i,t):
        assert slots[i] is None
        slots[i]=t
    if J:
        for s in range(S-1):read(s,s)
        for j in range(J):
            for k in range(P):
                nextk=k+S-1;seq=j*P+k
                if nextk<P or j+1<J:read(nextk%S,seq+S-1)
                assert slots[k%S]==seq
                slots[k%S]=None
    assert not any(s is not None for s in slots)
    return P*J
if __name__=='__main__':
    cnt=entries=slices=loads=rings=0
    for cap in range(128,16385,128):
        for wide in sorted(set(x[0] for x in shapes)):borders(cap,wide)
    for m,n in [(128,128),(512,768),(640,896),(1536,1280),(1024,2048),(8192,8192),(16384,16384)]:
        for (bm,bn),o,s,g in itertools.product(shapes,[2,5,8,13,256],range(4),[1,3,7,20]):
            nt,ratio=points(m,n,bm,bn,o,s,g)
            entries+=nt;cnt+=1
    for right,b in itertools.product([0,1],sorted(set(t[0] for t in shapes))):
        for cap,k in [(128,512),(896,512),(2048,1024),(8192,8192),(16384,16384)]:
            for chunk,(alg,d),route in itertools.product([2048,4096,8192],[(0,64),(0,128),(1,128),(1,256),(2,128)],range(2)):
                slices+=packed(right,cap,b,chunk,k,d,alg,route);loads+=1
    for s,J,mult in itertools.product([2,4],[0,1,2,3,21,103,409],[1,2,8,16,64,128]):
        rings+=ring(s,s*mult,J)
    d=dict(schedules=cnt,output_tiles=entries,packs=loads,vector_slices=slices,ring_slots=rings)
    p=Path('results/p22');p.mkdir(exist_ok=True,parents=True)
    (p/'symbolic.json').write_text(json.dumps(d))
    print(d)
