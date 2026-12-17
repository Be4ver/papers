"""A rational certificate of codeword collisions. sqrt(255) enters via squared comparisons."""
from fractions import Fraction as F
from math import isqrt
import sys,csv,json
from pathlib import Path
O=Path('results/theory')
O.mkdir(exist_ok=True,parents=True)
def nearest_root_scaled(n,d,s):
    z=isqrt(n*s*s//d)
    return z+int(4*n*s*s>d*(2*z+1)**2)
def produce(t):
    a=F(127,128)
    b2=F(255,16384)
    u=F(1,2**t)
    iq=isqrt((255<< (2*(t+2)))//(127**2))+1
    q=F(iq,1<<(t+2))
    assert (q-u/4)**2<b2/(a*a)<=q*q and F(1,8)<=q<F(1,4)
    # Grid of a working format with 2t+2 significant bits, including the implicit one.
    s=2**(2*t+1)
    xs=[]
    for sign in [-1,1]:
        y2=b2*q*q*(1+sign*u/4)**2
        x=a+F(nearest_root_scaled(y2.numerator,y2.denominator,s),s)
        assert x*s==int(x*s)
        assert 1<=x<=2 and 1-u/2<a*x<1+u
        assert b2*(q-u/8)**2<(x-a)**2<b2*(q+u/8)**2
        xs.append(x)
    assert xs[1]>xs[0]
    diff=(xs[1]-xs[0])/2
    return dict(t=t,work=2*t+2,q=float(q),xlo=float(xs[0]),xhi=float(xs[1]),q_exact=str(q),
                lo_exact=str(xs[0]),hi_exact=str(xs[1]),lower=float(diff),
                lower_over_u=float(diff/u),lower_over_u15=float(diff)/float(u)**1.5)
def make():
    out=[produce(t) for t in range(8,101)]
    with (O/'fixed_collisions.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,out[0]);w.writeheader();w.writerows(out)
    print(out[3])
def device():
    from lab import Lab,one,np,digest
    from oracle import unpack
    from locked import recipe
    w=produce(11)
    lo,hi=np.float32(w['xlo']),np.float32(w['xhi'])
    a,b=np.zeros((128,128),'f'),np.zeros((128,128),'f')
    a[:3,0]=[lo,hi,1.0103213787078857]
    b[0,:3]=[1,1.,1.0103213787078857]
    a[3,2:4]=[1,-1];b[2:4,3]=[lo,hi]
    ref=a.astype('d')@b.astype('d')
    c=Lab(a,b)
    rows=[]
    labels=['fp','cast','rot','three','onlyA','onlyB','w64','scaled']
    for i,key in enumerate(labels):
        cfg=recipe(i,128,128,128,2,4,1,0)
        if i==7:cfg['inv']=4096.
        c.poison();one(c,cfg)
        z=c.result()
        if key=='rot':
            p,q=unpack(c,cfg,False)
            assert p[0,0]==p[1,0]==1.0 and q[0,0]==q[1,0]==w['q']
            assert z[0,0]==z[1,1] and z[3,3]==0 and ref[3,3]!=0
            print('rot P,Q',p[:2,0].astype('f'),q[:2,0].astype('f'))
        for j,label in enumerate(['lower','upper','worst_diagonal','cancel']):
            x=float(z[j,j]);target=ref[j,j]
            rows.append(dict(name=key,case=label,reference=target,result=x,error=x-target,
                             relative=(x-target)/target,sha=digest(z)))
    c.close()
    with (O/'npu_witness.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,rows[0]);w.writeheader();w.writerows(rows)
    for row in rows:
        if row['name']=='rot':print(row)
if __name__=='__main__':
    if len(sys.argv)>1:device()
    else:make()
