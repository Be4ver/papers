"""Cross-check the finite certificate and deliberately overflow the secondary component."""
from experiment import *
from fractions import Fraction as Fr
from oracle import mat_ref
def run():
    vec=[1.,9/8,1+2**-11,1+2**-10,0.,2**-24,2**-25,32784.,65487.75,65488.,65488.25,65504.,65519.,65520.,65536.,70000.,-65487.75]
    dims=len(vec)
    x=np.zeros((128,128),'f')
    x[:dims,0]=vec
    y=x.T.copy()
    g=recipe(2,128,128,128,2,4,1,0,0)
    variants={q:recipe(a,128,128,128,2,4,1,0,0) for a,q in enumerate(primary)}
    variants.update(controls(g))
    variants.update(D64_guard=dict(variants['D64'],protect=1),D853_guard=dict(variants['D853'],protect=1),
                    rot_guard=dict(g,protect=1),adaptive=dict(variants['scaled'],protect=1))
    c=Lab(x,y)
    rows=[]
    for name,cfg in variants.items():
        c.poison();one(c,cfg)
        z=c.result()
        if cfg['alg']==0:
            a=(x,);b=(y,)
        else:a,b=unpack(c,cfg,0),unpack(c,cfg,1)
        sa,sb=map(float,c.get(8,648)[640:642]) if cfg.get('protect') else (1.,1.)
        for i,s in enumerate(vec):
            for j,t in enumerate(vec):
                av=[float(w[i,0]) for w in a];bv=[float(w[0,j]) for w in b]
                e=None
                if all(map(math.isfinite,av+bv)):
                    A,B=list(map(Fr,av)),list(map(Fr,bv))
                    e=A[0]*B[0]
                    if cfg['alg']==2:e+=A[1]*B[1]
                    if cfg['alg']==6:e=(63*e+A[1]*B[1])/64
                    if cfg['alg'] in (3,4,7):e+=A[1]*B[0]/(4096 if cfg['alg']==7 else 1)
                    if cfg['alg'] in (3,5,7):e+=A[0]*B[1]/(4096 if cfg['alg']==7 else 1)
                    e/=Fr(sa)*Fr(sb)
                f=Fr(s)*Fr(t)
                obs=z[i,j]
                row=dict(name=name,x=s,y=t,sa=sa,sb=sb,p_left=av[0],p_right=bv[0],
                         q_left=av[-1] if len(av)>1 else '',q_right=bv[-1] if len(bv)>1 else '',
                         true=str(f),true_32=float(np.float32(float(f))),encoded=str(e) if e!=None else '',
                         encoded_error=str(e-f) if e!=None else '',device=float(obs),
                         eq32=int(obs==np.float32(float(f))),nonfinite=int(not np.isfinite(obs)))
                rows.append(row)
                if name in ['D64','D853','cast','w64'] and s in (1.,9/8) and t in (1.,9/8):assert row['eq32'] and e==f
                if name=='rot' and i==j==0:assert e-f==Fr(1,2**24) and row['eq32']
        print(name,'one',z[0,0],'nine eighths',z[0,1],z[1,1],'overflow',z[8,0],z[0,8],flush=True)
    c.close()
    tab('witness.csv',rows)
if __name__=='__main__':
    np.seterr(all='ignore')
    run()
