"""Rational certificates for a finite binary16-to-binary32 lower bound.
The written proof establishes the universal quantifiers. This script independently
checks every normalized significand gap, the grid counts and all relaxations."""
from fractions import Fraction as F
from pathlib import Path
from bisect import bisect_left,bisect_right
import json,math
def max_count(a,b):
    # Any denominator is a power of two times m, 1024 <= m < 2048.
    # Enumerate a superset of the binary16 grid via the unbounded model.
    assert F(3,2)<a<b<F(5,2)
    ints=sorted([j*(2**i) for i in range(4) for j in range(1024,2048)])
    return max(bisect_right(ints,m*b)-bisect_left(ints,m*a) for m in range(1024,2048))
def finite_bound():
    u=F(1,2048)
    h=F(1,2**24)
    e=F(1,2**18)
    # Test all normalized gap midpoints against adjacent members of the input grid.
    radii=[]
    for m in range(1024,2048):
        f=F(m,1024)
        z=1 if m==1024 else 2/f
        c=z*(1+u)
        assert 1<=c<=2-u
        den=2**23
        xy=F(round(c*den),den)
        assert 1<=xy<=2-u and abs(c-xy)<=h
        gap=min(xy-z,z*(1+2*u)-xy)
        radii.append(gap/(1+xy))
        assert (u*z-h)/(1+z*(1+u)+h)>=u/(2+u)-h
    assert min(radii)>=u/(2+u)-h
    g=(1-e)*(u/(2+u)-h)-e
    C=e+e*e/2
    assert g>0
    r=F(49,50)
    # |d1| >= r, or (1-e)/2 <= |d1| <= r.
    assert C/(r*g)<F(1,60)
    assert (1-e)/2<r<1-e
    assert C/(r*(1-e-r))<F(1,60)**2
    assert (1-e)/384-e>0 and C<((1-e)/384-e)**2
    a=F(7,4)-F(1,128)
    b=2+F(1,128)
    radius=F(3,60)
    # For half-open binades [B/2,B) the step is u*B. This is the
    # integral-of-reciprocal-spacing bound in the text.
    count1=1+(b-a)/(u*b)
    count2=1+2*radius/(u*(a+radius))
    assert max_count(a,b)<=count1<272
    assert max_count(a-radius,a+radius)<=count2<116
    cap=2*(e+h)*272*116
    assert cap<F(1,4)-u
    ulp=F(1,2**22)
    assert 16*ulp==e and (2-u)**2+17*ulp<4 and 1-17*ulp>0
    return dict(u=str(u),E=str(e),input_cardinality=2**23-4096+1,
                interval_high=str(2-u),interval_length=str(F(1,4)-u),
                grid_steps_examined=len(radii),relative_gap_measured=str(min(radii)),g=str(g),
                d_max_large=str(C/(r*g)),d2_max_small=str(C/(r*(1-e-r))),
                count1=str(count1),count2=str(count2),count1_exact=max_count(a,b),
                count2_left_exact=max_count(a-radius,a+radius),cover=str(cap),min_neighbour_steps=16)
if __name__=='__main__':
    data=finite_bound()
    path=Path('results/theory/finite_bound.json')
    path.parent.mkdir(exist_ok=True,parents=True)
    path.write_text(json.dumps(data,indent=1)+'\n')
    print(data)
