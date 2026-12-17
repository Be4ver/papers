"""Per-block exponent controls, including a K partition with constant product exponent.
Run after sourcing scripts/env.sh. All timers count complete ACL events. No CPU rescue.
"""
import os
os.environ['MPG_LIB']=os.getenv('P9_LIB','tmp/p9/libmpg.so')
from pace import *
from locked import *
from metrics import score,refpair
from accuracy_campaign import add_counts
from oracle import unpack,encode_ref
out=Path('results/p9')
out.mkdir(parents=True,exist_ok=True)
np.seterr(all='ignore')
def tab(name,rows):
    with (out/name).open('w',newline='') as f:
        w=csv.DictWriter(f,list(dict.fromkeys(k for r in rows for k in r)))
        w.writeheader();w.writerows(rows)
def plans(k):
    g=recipe(2,256,128,64,4,4,8,2,5 if k>=256 else 2,4096,7)
    return dict(fp=recipe(0,128,256,128,2,0,2,3,4,4096,0),fp_vendor=dict(alg=-1),
                rot=g,fixed=dict(g,protect=2,pa=12,pb=12),inverse=dict(g,protect=2,pa=-40,pb=40),
                globalmax=dict(g,protect=1),outer=dict(g,protect=1,pa=1),
                kcommon=dict(g,protect=1,pa=2),kinverse=dict(g,protect=1,pa=3))
def generate(label,m,n,k,seed):
    a,b=io(m,n,k,seed=seed)
    if label=='normal':return a,b
    if label=='tiny':return a*1.e-6,b*1.e-6
    if label=='huge':return a*1.e5,b*1.e5
    if label=='tilted':return np.ldexp(a,40),np.ldexp(b,-40)
    zig=lambda n:np.repeat(1-2*(np.arange(n//128,dtype=np.int32)%2),128)
    if label=='outer':
        return np.ldexp(a,zig(m)[:,None]*24),np.ldexp(b,zig(n)*24)
    if label=='outerTiny':return np.ldexp(a,-60+zig(m)[:,None]*2),np.ldexp(b,-59+zig(n)*2)
    if label=='empty':
        a[128:256]=0;b[:,:128]=0;a[:,:128]=0;b[128:256]=0;return a,b
    if label=='zeros':return a*0,b*0
    if label=='pair':
        return np.ldexp(a,zig(k)*80),np.ldexp(b,-zig(k)[:,None]*80)
    if label=='changing':
        e=zig(k)*60
        f=np.repeat((np.arange(k//128,dtype=np.int32)*13)%23-11,128)
        return np.ldexp(a,e),np.ldexp(b,(f-e)[:,None])
    if label=='unbalanced':
        # Alternating good and underflowed K groups. Tiny terms can still
        # determine the residual after cancellation of the two large groups.
        assert k%512==0
        a[:,k//4:k//2]=a[:,:k//4];b[k//4:k//2]=-b[:k//4]
        a[:,k//2:]=np.ldexp(a[:,k//2:],-24);b[k//2:]=np.ldexp(b[k//2:],-24)
        return a,b
    raise ValueError(label)
def reference_shifts(x,y,kind):
    m,k=x.shape;n=y.shape[1]
    if kind==1:
        a=np.max(abs(x).reshape(m//128,-1),1)
        b=np.max(abs(y.T).reshape(n//128,-1),1)
    else:
        a=np.max(abs(x.T).reshape(k//128,-1),1)
        b=np.max(abs(y).reshape(k//128,-1),1)
    def cap(h):return np.array([126 if v==0 else min(126,14-math.frexp(v)[1]) for v in h],dtype=int)
    l,r=cap(a),cap(b)
    S=0;bad=0
    if kind==1:p=l;q=r
    else:
        if kind==2:S=min(l+r)
        bad=int(np.sum(l+r<S))
        p=l-np.trunc((l+r-S)*.5).astype(int)
        p=np.where(l+r<S,np.clip(p,-126,126),np.clip(p,np.maximum(-126,S-r),np.minimum(126,l)))
        q=S-p
    return a,b,p,q,int(S),bad
def verify(c,g,x,y,z,kind):
    a,b,p,q,S,bad=reference_shifts(x,y,kind)
    t=c.get(8,1024)
    for start,h,d in [(0,a,8),(256,b,8),(512,np.ldexp(np.ones(len(p),'f'),p),1),
                      (544,np.ldexp(np.ones(len(q),'f'),q),1),(576,p,1),(608,q,1),(648,[kind,S,bad,len(p),len(q)],1)]:
        np.testing.assert_array_equal(t[start:start+d*len(h):d],h,err_msg=str((kind,start)))
    u,v=p.repeat(128),q.repeat(128)
    xx=np.ldexp(x,u[:,None] if kind==1 else u)
    yy=np.ldexp(y,v if kind==1 else v[:,None])
    nf=sub=zero=0
    for j,d in enumerate((xx,yy)):
        for f,h in zip(unpack(c,g,j),encode_ref(d,2)):
            np.testing.assert_array_equal(f,h)
            nf+=int(np.sum(~np.isfinite(f)))
            sub+=int(np.sum((f!=0)&(abs(f)<2**-14)))
            zero+=int(np.sum((d!=0)&(f==0)))
    c2=Lab(xx,yy);c2.poison()
    one(c2,{k:v1 for k,v1 in g.items() if k not in ('protect','pa','pb')})
    z1=c2.result();c2.close()
    e=-u[:,None]-v if kind==1 else -S
    z2=np.ldexp(np.ldexp(z1,np.clip(e,-126,126)),e-np.clip(e,-126,126))
    np.testing.assert_array_equal(z,z2)
    return dict(left=json.dumps(p.tolist()),right=json.dumps(q.tolist()),S=S,bad=bad,code_nf=nf,code_sub=sub,code_zero=zero,
                scaled_equal=1,scaled_hash=digest(z2),byte_equal=int(digest(z2)==digest(z)),verified_words=2*(x.size+y.size))
def smoke():
    logs=[]
    for s,(m,n,k,bm,depth,route,chunk,cores,label) in enumerate([
        (128,128,128,128,256,0,4096,1,'normal'),(256,384,256,256,128,7,8192,3,'empty'),
        (1024,512,512,256,256,2,8192,7,'pair'),(512,768,384,128,256,3,4096,20,'outer'),
        (256,128,256,256,128,1,4096,7,'changing'),(4096,256,4096,256,128,7,4096,20,'normal'),
        (256,4096,128,256,128,7,4096,20,'huge'),(256,256,256,128,256,3,8192,1,'zeros')]):
        x,y=generate(label,m,n,k,711923+s)
        c=Lab(x,y)
        for kind in (1,2,3):
            g=dict(recipe(2,bm,128,depth//2,2,4,1,0,2,chunk,route),cores=cores,protect=1,pa=kind)
            c.poison();one(c,g)
            z=c.result()
            row=verify(c,g,x,y,z,kind)
            print(s,kind,label,row['bad'],row['byte_equal'],flush=True)
            one(c,dict(g,scope=1));np.testing.assert_array_equal(z,c.result())
            one(c,dict(g,scope=4));one(c,dict(g,scope=5));np.testing.assert_array_equal(z,c.get(7,z.shape))
            logs.append(dict(m=m,n=n,k=k,seed=711923+s,label=label,plan=json.dumps(g),**row))
        c.close()
    tab('smoke.csv',logs)
def accuracy(rep):
    logs=[]
    seed=seeds[rep-1]+4588
    for label in ['normal','tiny','huge','tilted','pair','changing','outer','outerTiny','empty','zeros','unbalanced']:
        m=n=512;k=1024
        x,y=generate(label,m,n,k,seed)
        ref,den=refpair(x,y)
        c=Lab(x,y);base=None
        for name,g in plans(k).items():
            c.poison();one(c,g);z=c.result()
            row=add_counts(score(z,ref,den,base=base),z)
            if name=='fp':base=row['norm']
            if name in ('outer','kcommon','kinverse'):row.update(verify(c,g,x,y,z,g['pa']))
            if name in ('fixed','inverse','globalmax'):
                t=c.get(8,648)
                row.update(left=json.dumps([int(t[646])]),right=json.dumps([int(t[647])]),S=int(t[646]+t[647]))
            logs.append(dict(kind=label,name=name,rep=rep,m=m,n=n,k=k,seed=seed,
                          source_sha_a=digest(x),source_sha_b=digest(y),sha_gemm=digest(z),plan=json.dumps(g),**row))
        c.close()
        print(label,' '.join(f"{d['name']}={d['rf']:.3g}" for d in logs if d['kind']==label),flush=True)
    tab(f'accuracy{rep}.csv',logs)
def timings(rep):
    for dim in (512,2048,4096):
        seed=seeds[rep-1]+4588
        x,y=generate('normal',dim,dim,dim,seed)
        c=Lab(x,y)
        # Scope 2 includes building the table. 6 isolates the table. 5 measures
        # the write into a separate output buffer and is a diagnostic only.
        full=plans(dim)
        phase={}
        for name in ('rot','globalmax','outer','kcommon','kinverse','fixed','inverse'):
            for s in ([2] if name=='rot' else ([2,6] if name=='kinverse' else [2,6,5])):
                phase[f'{name}_{s}']=dict(full[name],scope=s)
        for j,jobs in enumerate((full,phase)):
            res=paced(c,jobs,seed+dim+13*j,label='full' if j==0 else 'split')
            res.update(m=dim,n=dim,k=dim,batch=1,share=0,rep=rep,seed=seed,source_sha_a=digest(x),source_sha_b=digest(y))
            tag=f'p9/time{j}_{dim}_{rep}'
            show(tag,res);save_json(tag,res)
        c.close()
if __name__=='__main__':
    if sys.argv[1]=='smoke':smoke()
    else:
        if sys.argv[1]=='accuracy':accuracy(int(sys.argv[2]))
        elif sys.argv[1]=='time':timings(int(sys.argv[2]))
        else:raise ValueError(sys.argv)
