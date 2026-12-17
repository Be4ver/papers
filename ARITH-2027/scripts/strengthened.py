"""Rational checks for the sharper uniform version of the two-channel theorem."""
from fractions import Fraction as F
from pathlib import Path
from finite_bound import finite_bound
import json
def uniform():
    u=F(1,16);tau=F(1,4);eps=F(1,512)
    e_over_u=tau/8;r_over_u=tau/128
    assert tau*tau==u and eps==u*e_over_u
    gap=(1-eps)*(1/(2+u)-r_over_u)-e_over_u
    assert gap>F(45,100)
    assert (1-eps)/2>F(49,100)
    gamma=eps*(1+eps/2)
    assert (1+eps/2)/(F(49,100)*F(45,100))<=F(23,5)
    assert (1-eps)/20-eps>0 and gamma<((1-eps)/20-eps)**2
    D=F(23,5)*e_over_u
    frac=F(20,9)*D
    assert frac<F(1,3)
    assert F(40,9)*F(23,5)<=21
    cap=2*(F(1,8)+F(1,128))*(tau+F(21,8))
    assert cap==F(391,512)<1
    return dict(eps_over_u=str(e_over_u),gap_over_u=str(gap),D_upper=str(D),radius_fraction=str(frac),
        cover=str(cap),constant='1/8',min_t=4,finite_bound=finite_bound())
if __name__=='__main__':
    z=uniform()
    p=Path('results/theory/strengthened.json')
    p.parent.mkdir(exist_ok=True,parents=True)
    p.write_text(json.dumps(z,indent=1)+'\n')
    print(z['gap_over_u'],z['radius_fraction'],z['cover'])
