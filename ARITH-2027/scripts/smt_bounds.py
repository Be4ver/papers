"""Search for real counterexamples to the universal algebraic lemmas.
Optional dependency z3-solver. No floating-point arithmetic in solver goals.
The interval-covering, discrete-grid and function-quantifier arguments remain
in the proof. UNSAT is solver evidence, not a proof-assistant verification."""
import json,hashlib,time,sys
from pathlib import Path
import z3 as z
from z3 import Reals,Q,And,Or,Not
ROOT=Path(__file__).resolve().parent.parent
def audit(target):
    target.mkdir(exist_ok=True,parents=True)
    log=[]
    def goal(label,assume,statement):
        p=z.Tactic('qfnra-nlsat').solver()
        p.set('timeout',25000)
        a=z.Tactic('qfnra-nlsat').solver()
        a.set('timeout',25000)
        a.add(*assume)
        assert a.check()==z.sat,label
        p.add(*assume)
        p.add(Not(statement))
        raw='(set-logic QF_NRA)\n'+p.sexpr()+'\n(check-sat)\n'
        f=target/(label+'.smt2')
        f.write_bytes(raw.encode('ascii'))
        status=p.check()
        sha=hashlib.sha256(f.read_bytes()).hexdigest()
        alt=z.SolverFor('QF_NRA')
        alt.set('timeout',25000)
        alt.from_file(str(f))
        via_file=alt.check()
        assert via_file==status,(label,via_file,status)
        log.append(dict(lemma=label,result=str(status),sha256=sha,assumptions=len(assume),premises='sat',standalone=str(via_file)))
        print(label,status,flush=True)
        if status==z.sat: print(p.model(),flush=True)
        if status==z.unknown:print(p.reason_unknown(),flush=True)
        return status
    u,h,e,s,x,y,w,d,b,a,c,k,l,t,r,g,G,D,R,P,J,B,A,F,U=Reals('u h e s x y w d b a c k l t r g G D R P J B A F U')
    dx,dy,tx,ty,eta,nu=Reals('dx dy tx ty eta nu')
    # Rotation identities modulo a^2+b^2=1. Multiplying by b^2 avoids division.
    # The difference factors as (a^2+b^2-1) times a polynomial when q*=b*x-a*dx/b.
    E=(a*x+dx)*(a*y+dy)+(b*x+tx+eta)*(b*y+ty+nu)-x*y
    goal('rotation', [a*a+b*b==1,b>0,b*tx==-a*dx,b*ty==-a*dy],
         b*b*(E-(b*x+tx)*nu-(b*y+ty)*eta-eta*nu)==dx*dy)
    goal('asymmetric',[l>1,l*(1-a)==1],
        (x+dx)*(a*y+dy)+(x-(l-1)*dx)*((1-a)*y-dy)-x*y==l*dx*dy)
    goal('weighted',[],63*(x+dx)*(y+dy)+(x-63*dx)*(y-63*dy)==64*(x*y+63*dx*dy))
    goal('determinant',[],(a+b)*(a*x*y+b*r*s)-(a*x+b*r)*(a*y+b*s)==a*b*(x-r)*(y-s))
    goal('anchored_product_error',[x>=1,y>=1,e>=0],
         (1+x)*(1+y)*e+2*e*e<=(1+x)*(1+y)*(e+e*e/2))
    goal('grid_crossing',[a>0,a<=B,B<=b,b<=2*a],
        (2*(B-a)+b-B)*b<=2*(b-a)*B)
    goal('gap_image',[u>0,16*u<=1,F>=1+2*u,F<2,F*w==2],
        And(w>=1,w*(1+u)<=2-u))
    goal('gap_normalization',[u>0,w>=1,h>=0,16*u<=1],
        (w*u-h)*(2+u)>=(u-h*(2+u))*(1+w*(1+u)+h))
    # v=abs(d1), r=abs(d2), d=normalized separation bound D,
    # k=r*d. Auxiliary variables avoid division/square-root operators.
    dom=[t>0,4*t<=1,u==t*t,e==t*u/8,h>=0,128*h<=t*u]
    goal('gap_constant',dom,
        (1-e)*(u-h*(2+u))>(e+Q(45,100)*u)*(2+u))
    goal('bounds_at_maximum',dom,And(e<=Q(1,512),2*Q(49,100)<1-e,32*e<=u,512*h<=u))
    goal('width_identity',[d>=0,r>0,w>=r,G==d*d*w*r,k==r*d],
        And(k*k<=G,w*k*d==G))
    goal('width_and_center',[d>=0,w>=Q(49,100),g>Q(45,100)*u,u>0,e>=0,512*e<=1,
          G==e+e*e/2,k>=g,k*k<=G,w*k*d==G],
        And(5*u*d<=23*e,20*(e+k)<1-e))
    goal('count_radius',[u>0,e>=0,32*e<=u,5*u*d<=23*e,d>=0,9*r==20*d],
        And(72*r<=23,2*r*u<=21*e))
    goal('relative_width',[x>=1,10*P>=9*x,d>=0,9*r==20*d],d*(1+x)<=P*r)
    goal('total_length',dom, 2*(e+h)*(u*u+21*e)<=Q(391,512)*(u*u*u))
    dom16=[u==Q(1,2048),h==Q(1,2**24),e==Q(1,2**18),G==e+e*e/2,
           (2+u)*(g+e)==(1-e)*(u-h*(2+u))]
    goal('finite_wide_channel',dom16+[w>=Q(49,50),d>0,w*g*d<=G],60*d<1)
    goal('finite_close_channels',dom16+[w<=Q(49,50),2*w>=1-e,r>=1-e-w,d>0,w*r*d*d==G],60*d<1)
    goal('finite_center',dom16+[k*k<=G],384*(e+k)<1-e)
    goal('finite_counts',dom16+[a==Q(7,4)-Q(1,128),b==2+Q(1,128),P>=a],
        And((b-a)<271*u*b,Q(1,10)<115*u*(P+Q(1,20)),2*(e+h)*272*116<Q(1,4)-u))
    goal('rounding_buffer',dom16+[1<=x,x<=2-u,y>=1,y<=2-u,d==Q(1,2**22)],
        And(x*y-17*d>0,x*y+17*d<4,e==16*d))
    goal('leading_bound',[u>=0,16*u<=1,t>=0,t*t==2*u,F>0,F*F==2],
        2+(2+u)*((1+t)*(1+t))<5*F)
    goal('optimal_lambda',[u>0,16*u<=1,r>0,r*r*u*((1+u)*(1+u))==(2+u)*((1-u)*(1-u)),l>0],
        (l-r)*u*u*((1+u)*(1+u))*l*r+(2*u+u*u)*((1-u)*(1-u))*(r-l)>=0)
    goal('fixed_angle_first',[u>0,16*u<=1,a==Q(127,128),b>0,b*b==1-a*a,
         a*w>=b,a*w<=b*(1+2*u),4*c>=4-u,4*c<=4+u,x==a+b*w*c],
         And(x>=1,x<=2,2*(a*x-1)<u,2*(1-a*x)<u))
    goal('sterbenz',[l>=4,l*(1-a)==1,r>=a-(1-a),r<=a+(1-a)],
         And(2*r>=1,r<=1))
    goal('work_half_cell',[h==Q(1,2**24),u==Q(1,2048)],2*(2*h+h*h)<u)
    goal('determinant_full_error',[],
         (1+a)*(x*y+b)-(x+c)*(y+d)==a*x*y+b-c*y-d*x+a*b-c*d)
    goal('multiply_envelope',[a>=0,b>=0,-a<=x,x<=a,-b<=y,y<=b],
         And(x*y<=a*b,-x*y<=a*b))
    goal('determinant_sum',[x>=1,y>=1,e>=0,
           a<=e*x*y,b<=e,c<=e*y,d<=e*x,g<=e*e,k<=e*e],
           a+b+c+d+g+k<=(1+x)*(1+y)*e+2*e*e)
    goal('dominant_scale',[e>0,16*e<=1,u>0,r>0,w>0,k>0,3*r*k>=u,d>=0,
              w*r*k*d<=9*e+2*e*e],u*w*d<=30*e)
    goal('control_lowword',[u>0,b>0,b*b*l==1,l>=1,x>=0,
             a>=0,a*a+b*b==1,dx<=u*a*x,-dx<=u*a*x,
             b*tx==b*b*x-a*dx],
             And(tx<=b*(1+(l-1)*u)*x,-tx<=b*(1+(l-1)*u)*x))
    goal('round_pair',[],(x+dx)*(y+dy)-x*y==x*dy+y*dx+dx*dy)
    goal('round_pair_sum',[a>=0,b>=0,u>0,x<=a*b*u,y<=a*b*u,k<=a*b*u*u],
          x+y+k<=(2*u+u*u)*a*b)
    goal('rounded_parity_end',[u==Q(1,2048),h==Q(1,2**24),s==1+u],
         And((1+2*s)*(u+h)+s*s*h<Q(1,625),u-Q(41,1000)*u/2-h>Q(97,100)*u))
    goal('dither_free_moment',[], (x*y+x*ty+y*tx+tx*ty+dx*dy)-x*y==
         (x+tx)*ty+tx*y+dx*dy)
    (target/'index.json').write_text(json.dumps(dict(solver='z3',version=z.get_version_string(),
            logic='QF_NRA',status=log),indent=1)+'\n',encoding='utf-8')
    assert all(t['result']=='unsat' for t in log)
if __name__=='__main__':
    audit(Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'results/theory/smt')
