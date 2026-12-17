"""P23 matched rotation/weighted coefficient and merge controls on a 910B3."""
import os
os.environ['MPG_LIB']=os.getenv('P23_LIB','tmp/p23/libmpg.so')
from pace import *
from locked import *
from tail_lab import *
from accuracy_campaign import generate,indices,add_counts
from oracle import unpack,encode_ref
from metrics import score,refpair
from integer_reference import exact_reference
import gc
out=Path('results/p23')
out.mkdir(exist_ok=True)
binary=digest(Path(os.getenv('MPG_LIB')).read_bytes())
v19=Path('results/p19/freeze.json')
p19=json.loads(v19.read_bytes())['plans']['w64']
assert p19['group']==104 and p19['depth']==256
bank=[64,69,86,90]
def name(q,d):return ('WD' if d else 'W')+str(q)
def job(q,d,tail=True,scope=0,cores=20):
    assert isinstance(q,int) and 16<=q<=192 and d in (0,1)
    if tail:assert scope in (0,1)
    return dict(p19,group=p19['group'] if tail else p19['group']%32,pa=q,pb=d,scope=scope,cores=cores)
def fn(x,q):
    h=x.astype('e')
    a=h.astype('f')
    t=(a+np.float32(q)*(x-a)).astype('e')
    return h,t
def merge(m,u,q,d):
    w=np.float32(1./q)
    if d:return m+((u-m)*w)
    return (np.float32(q-1)*m+u)*w
def write(label,rows):
    with (out/(label+'.csv')).open('w',newline='') as f:
        v=csv.DictWriter(f,list(dict.fromkeys(k for r in rows for k in r)))
        v.writeheader();v.writerows(rows)
def hs(q,d,a,b):
    return dict(name=name(q,d),q=q,difference=d,correct=int((a==b).sum()),num=a.size,
                changed=int((a.view('u4')!=b.view('u4')).sum()),max_delta=float(abs(a-b).max()),
                sha=digest(a),reference=digest(b))
def check(level):
    cases={'smoke':[(512,512,512,1)],'verify':[(512,768,512,3),(768,1280,1024,7),(1792,2048,2048,20)],
           'large':[(8192,8192,8192,20)]}
    rows=[]
    for m,n,k,g in cases[level]:
        seed=seeds[0] if m==8192 else 9823203+g*101
        x,y=io(m,n,k,seed=seed)
        c=TailLab(x,y)
        c.create(g*3*2*32768*4,True)
        for q in (bank if m==8192 else [16,*bank,192]):
            cfg=job(q,0,False,4,g)
            print(level,m,n,k,g,q,flush=True)
            c.poison();one(c,cfg)
            M=c.result()
            U=c.get(6,M.shape)
            assert M.dtype==np.float32 and U.dtype==np.float32
            codes=[]
            for side,z in enumerate([x,y]):
                actual=unpack(c,cfg,bool(side))
                expected=fn(z,q)
                for a,b in zip(actual,expected):
                    a,b=map(np.ascontiguousarray,(a,b))
                    assert digest(a)==digest(b)
                    codes.append(digest(a))
                del actual,expected
            if m==8192:
                full={t['name']:t for t in csv.DictReader(open('results/paper_full.csv')) if t['reference']=='full'}
                assert digest(M)==full['cast']['sha']
            ctrl=None
            for d in (0,1):
                expected=merge(M,U,q,d)
                if not d:ctrl=expected
                h=digest(expected)
                if m==8192 and q==64 and d==0:assert h==full['w64']['sha']
                out_row=dict(m=m,n=n,k=k,seed=seed,g=g,lib=binary,codes=codes,partial_m=digest(M),partial_u=digest(U))
                passes=[]
                for fused in (False,True):
                    for scope in (0,1):
                        plan=job(q,d,fused,scope,g)
                        c.poison();one(c,plan,0,2 if m<8192 else 1)
                        z=c.result()
                        assert digest(z)==h,(q,d,plan,digest(z),h,np.max(abs(z-expected)))
                        passes.append(plan)
                        c.guards()
                rows.append(dict(**out_row,plans=passes,**hs(q,d,expected,ctrl)))
                if level=='large':
                    target=Path('tmp','fp64_'+str(seed),h+'.npy')
                    if not target.exists():np.save(target,z)
            del M,U,z,expected,ctrl
        c.release_ring();c.close()
    save_json('p23/check_'+level,dict(lib=binary,rows=rows))
def protocol():
    f=out/'protocol.json'
    ref=Path('results/theory/weighted_integer.csv')
    first=min(csv.DictReader(ref.open()),key=lambda z:float(z['worst_relative']))
    assert first['method']=='W69'
    jobs=core_set(8192,8192,8192)
    jobs={key:jobs[key] for key in ('fp','fp_vendor','fp_nd','fp_asym','cast','rot','L64','L86','L90','w64','three','scaled','onlyA','onlyB')}
    jobs.update(fp_old=old(0),L69=dict(jobs['L64'],a=math.sqrt(1-1/69),inv=math.sqrt(69)))
    for q in bank:
        for d in (0,1):jobs[name(q,d)]=job(q,d)
    doc=dict(freeze_p19=digest(v19.read_bytes()),weighted_extrema=digest(ref.read_bytes()),configs=jobs,
             denominators=bank,extent='8192 full output normal. Pre-encoded and full trials, independent seeds. Warm 10 and 41 calls with 14 randomized blocks. Hash every result.',
             seeds=[12617031,12617037,12617069],p17=digest(Path('results/p17/protocol.json').read_bytes()),
             stress='Repeat all P17 laws at K=128/512/2048/8192 with the same seeds. Native FP32, four matched lambdas, raw and scaled triples, cast, and weighted controls. No timing during stress. Independent CPU comparison of encoded arrays and merge arithmetic.')
    if not f.exists():f.write_text(json.dumps(doc,indent=1))
    assert json.loads(f.read_bytes())==doc
    return doc,digest(f.read_bytes())
def timed(rep):
    doc,h=protocol();n=8192;seed=doc['seeds'][rep-1]
    x,y=io(n,n,n,seed=seed);src=[digest(x),digest(y)]
    c=TailLab(x,y)
    c.create(20*3*2*32768*4)
    ii=indices(n,seed);jj=indices(n,seed+17)
    ref,den=refpair(x[ii],y[:,jj])
    full={}
    for i,mode in enumerate(['device','pure','gap']):
        jobs={k:dict(g) for k,g in doc['configs'].items()}
        if mode=='pure':
            for key,g in jobs.items():
                if g['alg']>0:g['scope']=1
        t=paced(c,jobs,seed+i*301,label=mode,gap=.016 if mode=='gap' else 0.)
        t.update(m=n,n=n,k=n,batch=1,share=0,native=False,protocol=h,sources=src,rep=rep,seed=seed)
        zhash={};scores={}
        for key,plan in jobs.items():
            c.poison();one(c,plan);z=c.result()
            zhash[key]=digest(z)
            if i:
                assert full[key]==zhash[key],(key,i)
            else:
                assert np.isfinite(z).all()
                scores[key]=score(z[np.ix_(ii,jj)],ref,den,ii,jj,base=scores.get('fp',{}).get('norm'))
        if not i:
            full=zhash
            assert len({full[q] for q in ['fp','fp_vendor','fp_nd','fp_asym','fp_old']})==1
            assert full['W64']==full['w64']
            t['scores']=dict(coverage='sample256x256',ii=ii.tolist(),jj=jj.tolist(),ref=digest(ref),values=scores)
        t['outputs']=zhash
        key=f'p23/{mode}_{rep}';save_json(key,t);show(key,t)
    c.release_ring();c.close()
def stress(rep):
    doc,h=protocol()
    p17=json.loads(Path('results/p17/protocol.json').read_bytes())
    t=[z for z in p17['trials'] if z['rep']==rep and z['k'] in [128,512,2048,8192]]
    assert len(t)==40
    n=128
    rows=[];counts=[]
    for trial in t:
        kind,k,seed=trial['kind'],trial['k'],trial['seed']
        print('stress',rep,kind,k,seed,flush=True)
        x,y=generate(kind,n,seed,k)
        c=Lab(x,y)
        ref,den=refpair(x,y)
        if kind=='cancel':ref,_=exact_reference(x,y,'cancel')
        common=dict(**trial,src_a=digest(x),src_b=digest(y),ref=digest(ref),protocol=h,lib=binary)
        anchor=None
        def log(tag,cfg,z):
            nonlocal anchor
            stats=add_counts(score(z,ref,den,base=anchor),z)
            if anchor is None:anchor=stats['norm']
            rows.append(dict(**common,name=tag,cfg=json.dumps(cfg,sort_keys=True),sha=digest(z),**stats))
        for tag,v in [('fp',0),('cast',1),('three',3),('scaled',7),('rot',2),('L64',2),('L69',2),('L86',2),('L90',2)]:
            cfg=recipe(v,128,128,128 if v else 64,2,4 if v else 0,4,2,0,4096,3)
            if tag.startswith('L'):
                l=int(tag[1:])
                cfg.update(a=math.sqrt(1-1/l),inv=math.sqrt(l))
            if v==7:cfg.update(inv=4096.)
            c.poison();one(c,cfg);log(tag,cfg,c.result())
        for q in bank:
            cfg=dict(recipe(6,128,128,128,2,4,4,2,0,4096,3),pa=q,pb=0)
            c.poison();one(c,dict(cfg,scope=4))
            M=c.result();U=c.get(6,M.shape)
            words=0
            for side,v in enumerate([x,y]):
                for got,exp in zip(unpack(c,cfg,side),fn(v,q)):
                    got,exp=map(np.ascontiguousarray,(got,exp))
                    assert digest(got)==digest(exp),(trial,side,q)
                    words+=exp.size
            if kind=='half':assert digest(M)==digest(U)
            z0=merge(M,U,q,0)
            for d in (0,1):
                plan=dict(cfg,pb=d)
                c.poison();one(c,plan);z=c.result()
                assert digest(z)==digest(merge(M,U,q,d))
                if kind=='half' and d:assert np.array_equal(z,M)
                log(name(q,d),plan,z)
            counts.append(dict(**trial,codes=words,**hs(q,1,z,z0)))
        c.close()
    write('stress_'+str(rep),rows);write('diff_'+str(rep),counts)
if __name__=='__main__':
    act=sys.argv[1]
    if act=='freeze':print(protocol()[1])
    elif act.isdigit():timed(int(act))
    elif act.startswith('stress'):stress(int(act[-1]))
    else:check(act)
