"""Independent exact arithmetic in Z[sqrt(2)] for the weight-net theorem.
No ACL calls. Units of d are 1/q. Units of cost are 1/(2*q*2^(2t)).
For reciprocal weights the closed-form gap avoids huge point sets.
All comparisons are on integers. Decimal rendering is for the tables only.
"""
import bisect,csv,math,heapq,decimal
from pathlib import Path
from dataclasses import dataclass
decimal.getcontext().prec=80
D=decimal.Decimal
root=Path('results/theory')
@dataclass(frozen=True)
class Z:
    a:int
    b:int=0
    def __neg__(s):return Z(-s.a,-s.b)
    def __add__(s,v):return Z(s.a+v.a,s.b+v.b)
    def __sub__(s,v):return s+-v
    def __mul__(s,n):return Z(s.a*n,s.b*n)
    def neg(s):
        if not s.b:return s.a<0
        if s.b<0:return s.a<=0 or s.a*s.a<2*s.b*s.b
        return s.a<0 and s.a*s.a>2*s.b*s.b
    def __lt__(s,v):return (s-v).neg()
    def __le__(s,v):return not v<s
    def floor(s):
        r=math.isqrt(2*s.b*s.b)
        return s.a+(r if s.b>=0 else -1-r)
    def __abs__(s):return -s if s.neg() else s
    def decimal(s,den=1):return float((D(s.a)+D(s.b)*D(2).sqrt())/den)
zero=Z(0)
def frac(num,q):
    k=num.floor()//q
    x=num-Z(k*q)
    assert zero<=x<Z(q)
    return x
def brute_gap(P,q,n):
    points=sorted(set([frac(P*j,q) for j in range(-n,n+1)]+[Z(q)]))
    return max(b-a for a,b in zip(points,points[1:]))
class Circle:
    def __init__(self,P,q):
        self.P=P;self.q=q
        self.pts=[zero,Z(q)]
        self.queue=[(-Z(q),zero,Z(q))]
        self.next={zero:Z(q)}
    def insert(self,x):
        j=bisect.bisect_left(self.pts,x)
        if self.pts[j]==x:return
        l,h=self.pts[j-1:j+1]
        self.pts.insert(j,x)
        for a,b in [(l,x),(x,h)]:
            self.next[a]=b
            heapq.heappush(self.queue,(a-b,a,b))
    def grow(self,n):
        for v in [n,-n]:self.insert(frac(self.P*v,self.q))
        while True:
            neg,a,b=self.queue[0]
            if self.next[a]==b:return -neg
            heapq.heappop(self.queue)
def exact(t,P,q):
    assert 0<P.decimal(q)<=.5 and q>0
    m=1<<t
    def price(n,gap):return gap*m+P*(2*n*n)
    if P==Z(1):
        # Gap = max(1,q-2N). On the decreasing part the vertex is at m/2.
        # Beyond saturation only the penalty grows.
        v=min(q//2,m//2)
        choices=[]
        for n in sorted(set([0,v,max(0,v-1),v+1])):
            gap=Z(max(1,q-2*n))
            if n<=65:assert gap==brute_gap(P,q,n)
            choices.append((price(n,gap),n,gap))
        return min(choices)
    circle=Circle(P,q)
    best=None
    for n in range(100000):
        if best is not None and best[0]<=P*(2*n*n):break
        gap=circle.grow(n)
        if n<16 or n in [17,30,48,87,150,999]:assert gap==brute_gap(P,q,n)
        z=(price(n,gap),n,gap)
        if best is None or z<best:best=z
        if not P.b and 2*n+1>=q:
            assert gap==Z(math.gcd(P.a,q))
            # the entire subgroup has now been generated
            break
    else:raise AssertionError('uncertified search')
    return best
def laws(t):
    m=1<<t
    return dict(W64=(Z(1),64),equal=(Z(1),2),pelld=(Z(-1,1),1),
       moving=(Z(1),1<<((t+1)//2)),small=(Z(1),m*m),
       rational=(Z(17),41),nearhalf=(Z(127),255))
def numerical():
    rows=[]
    for t in range(11,34):
        for name,(P,q) in laws(t).items():
            m=1<<t
            price,n,gap=exact(t,P,q)
            assert price<=Z(m*q)
            assert Z(q)<=gap*(2*n+2) and Z(q)<=gap+P*(2*n)
            assert P.b or price>=Z(m)
            if name=='moving':
                assert price.a**2 <= 4*q*q*m
            if name=='small':assert Z(m*q)<=price*2
            if name=='pelld':
                # C^3 between (u^(4/3)/8)^3 and (10u^(4/3))^3.
                a,b=price.a,price.b
                power=Z(a*a*a+6*a*b*b,3*a*a*b+2*b*b*b)
                assert Z(8*m*m)<=power*512 and power<=Z(8000*m*m)
            rows.append(dict(t=t,kind=name,da=P.a,db=P.b,q=q,N=n,gap_a=gap.a,gap_b=gap.b,
                cost_a=price.a,cost_b=price.b,cost_den=2*q*m*m,weight=P.decimal(q),
                radius=gap.decimal(2*q),u=1/m,phi=price.decimal(2*q*m*m)))
    return rows
def stress(t=11):
    m=1<<t
    # x_i = raw/(64*m). The set crosses the two endpoints, the first
    # rounding midpoint, and interior channel steps.
    raw=sorted({base+j for base in (64*m,72*m,96*m,128*m-128) for j in range(0,129,2)})
    rows=[]
    for name,(P,q) in laws(t).items():
        price,n,gap=exact(t,P,q)
        def code(x):
            if x%128==0:return x,x
            if Z(q*m)<=price*2:
                p=128*((x+64)//128)
                return p,p
            assert n<=256
            candidates=[]
            for j in range(-n,n+1):
                # x/(4u) in these units equals x_raw/256.
                z=Z(x*q)-P*(j*256)
                near=(z.floor()+128*q)//(256*q)
                candidates.append((abs(Z(near*256*q)-z),256*near,256*(near+j)))
            distance,p,r=min(candidates)
            assert distance<=gap*128
            assert abs(p-r)<=256*n and max(abs(p),abs(r))<=4*64*m
            return p,r
        words=[code(x) for x in raw]
        def valid(j):
            return not j or abs(j).bit_length()-((abs(j)&-abs(j)).bit_length()-1)<=t
        assert all(valid(j) for pair in words for j in pair)
        assert all(words[i]==(x,x) for i,x in enumerate(raw) if x%128==0)
        worst=zero;arg=None
        for i,(x,(a,b)) in enumerate(zip(raw,words)):
            for y,(c,h) in list(zip(raw,words))[:i+1]:
                diff=abs(Z(q*(a*c-x*y))+P*(b*h-a*c))
                if worst<diff:worst=diff;arg=(x,y)
        # denominator q*(64*m)^2. The sample is not a lower-bound proof.
        assert worst<=price*(17*2048)
        rows.append(dict(t=t,kind=name,inputs=len(raw),ordered_pairs=len(raw)**2,da=P.a,db=P.b,q=q,N=n,
                x_numer=arg[0],y_numer=arg[1],input_denom=64*m,error_a=worst.a,error_b=worst.b,
                error_den=q*(64*m)**2,max_sample_error=worst.decimal(q*(64*m)**2),phi=price.decimal(2*q*m*m)))
    return rows
def save(rows,kind):
    root.mkdir(parents=True,exist_ok=True)
    with (root/(kind+'.csv')).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0])
        w.writeheader();w.writerows(rows)
if __name__=='__main__':
    a=numerical();b=stress()
    save(a,'weight_net');save(b,'weight_stress')
    print('exact optima',len(a),'sample checks',sum(v['ordered_pairs'] for v in b))
    for z in b:print(z['kind'],z['N'],z['max_sample_error'],z['phi'])
