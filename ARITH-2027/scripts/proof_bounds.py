"""Exact rational sanity checks for the analytic estimates, not a proof assistant."""
from fractions import Fraction as F
from decimal import Decimal as D,getcontext
import json,csv
from pathlib import Path
getcontext().prec=65
def certificate():
    t=F(1,4) # bound on sqrt(u), p>=4
    u=t*t
    rho=t**3/128
    # Symmetric proof
    e=t**3/16
    assert (1-3*e)**2*(1-e)>0 and F(1,1)/((1-e)**2)+F(1,1)/(1-e)<3
    assert 3*e+rho<=u/4
    assert 3*(e/u)*4+3*e<=F(1,2)
    # alpha>=1-3e, |beta|<=3sqrt(e), c>=1/sqrt(2), d<=c
    assert (1-3*e-F(3,32))**2>F(1,2)
    assert e<=F(1,32)**2
    assert 2+3*e+F(3,32)<3
    assert 5*F(1,4)+u<=F(3,2)
    assert F(17,12)**2>2
    sym=3*(F(1,16)+F(1,128))*(t+48*F(17,12)/16)
    assert sym<1
    # General proof
    e=t**3/32
    axis=8*(e+rho)/u
    assert axis<1
    assert (1-e)/2>=F(49,100)
    assert 9+2*e<=10
    assert 10*e<((1-e)*F(1,10)-3*e)**2
    assert (1-e)*(F(1,2)-rho/u)-3*e/u>=F(45,100)
    assert 10/(F(45,100)*F(49,100))<=48
    assert F(9,10)-48*e/u>=F(1,2)
    assert u+F(4,3)<=F(3,2)
    gen=3*(F(1,32)+F(1,128))*(t+192*F(1,32))
    assert gen<1
    # Relative upper bound at lambda=sqrt(2/u)
    upper=F(17,12)+(2+u)*F(3,4)*(1+F(17,12)*t)**2
    assert upper<5
    return {'sym_cover':str(sym),'gen_cover':str(gen),'axis_cover':str(axis),'relative_upper_coeff':str(upper)}
def envelopes(lam,u,h,a_exact=False):
    b=1/lam.sqrt()
    d=(1+u)*(1+h)**(1 if a_exact else 2)-1
    L=b*(1+(lam-1)*d)
    J=(1+u)*(1+h)**3
    H=(J-1)*L
    if not a_exact:H+=J*((1+h)**2-1)*(1-1/lam)*(1+d)/b
    return (lam-1)*d*d+2*L*H+H*H
def bounds():
    result=[]
    for p in [4,5,6,7,8,9,10,11,12,14,16,20,24,28,32,40,48,53]:
        u=D(2)**-p
        h=D(2)**(-2*p-2)
        bopt=(1-u)/(1+u)*((2+u)/u).sqrt()
        main=(2/u).sqrt()
        fixed=D(16384)/255
        r=u*u.sqrt()
        result.append(dict(p=p,u=u,general_abs_lower=r/32,symmetric_abs_lower=r/16,
             lam_lead=main,lam_envelope=bopt,ideal_rel=envelopes(main,u,D(0)),work_rel=envelopes(main,u,h),
             fixed_ideal=envelopes(fixed,u,D(0)),fixed_work=envelopes(fixed,u,h,True),
             fixed_absolute_lower=u*D(255)/16384/(D(127)/128)/4,
             lam86_rel=envelopes(D(86),u,D(0)),lam86_work=envelopes(D(86),u,h)))
    return result
def identities():
    import sympy as s
    u,t=s.symbols('u t',positive=True)
    c=(t-1)*u**2+(2*u+u**2)/t*(1+(t-1)*u)**2
    d=u**2*(1+u)**2-(2*u+u**2)*(1-u)**2/t**2
    assert s.factor(c.diff(t)-d)==0
    x,y,a,b,z,w=s.symbols('x y a b z w')
    expr=(a+b)*(a*x*y+b*z*w)-(a*x+b*z)*(a*y+b*w)
    assert s.expand(expr-a*b*(x-z)*(y-w))==0
    e=s.symbols('e')
    assert s.factor(x*x+e-(x-e)**2/(1+e)-e*(x+1)**2/(1+e))==0
    assert s.expand((a*x+z)*(a*y+w)*b**2+(b**2*x-a*z)*(b**2*y-a*w)-
                    (a**2+b**2)*(b**2*x*y+z*w))==0
    return {'polynomial_identities':4,'sympy':s.__version__}
if __name__=='__main__':
    out=Path('results/theory')
    out.mkdir(parents=True,exist_ok=True)
    cert={**certificate(),**identities()}
    (out/'checks.json').write_text(json.dumps(cert,indent=2))
    lines=bounds()
    with (out/'envelopes.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,lines[0]);writer.writeheader();writer.writerows(lines)
    print(cert)
    print({k:float(v) for k,v in lines[7].items()})
