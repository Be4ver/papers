"""Reproduce a checksum difference without assuming identical reduction orders."""
from reuse import *
from metrics import refpair,score
def examine():
    n=1024;r=4;fixed=1;rep=1;seed=seeds[rep-1]+831
    x,y=io(n,n,n,seed=seed)
    c=Lab(x,y)
    rng=np.random.default_rng(seed+8)
    zs=[rng.standard_normal((n,n),dtype='f') for _ in range(r)]
    seq=dll.reserve_gm(x.nbytes*r)
    for i,t in enumerate(zs):dll.upload(seq+i*x.nbytes,t.ctypes.data,t.nbytes)
    ref,den=refpair(x,zs[-1])
    last=Lab(x,zs[-1])
    jobs={'fp':schedule(n,n,n)['fp'],'vendor':dict(alg=-1),'rot':schedule(n,n,n)['rot']}
    rows=[]
    for name,g in jobs.items():
        last.poison();one(last,g)
        z0=last.result()
        c.poison();sequence(c,seq,g,fixed,r,0,0,1)
        got=c.result()
        h=digest(got);h0=digest(z0)
        print(name,h,h0,'rf',score(got,ref,den)['rf'],flush=True)
        rows.append(dict(name=name,obs=h,direct=h0,seed=seed,plan=g,n=n,r=r,fixed=fixed,
                       last_inputs=[digest(x),digest(zs[-1])],**score(got,ref,den)))
        assert h==h0
    save_json('reuse/audit',rows)
    dll.release_gm(seq);c.close();last.close()
if __name__=='__main__':examine()
