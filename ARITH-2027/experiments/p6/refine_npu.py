"""Validate the extremal dyadic coefficient without using the NPU to select it."""
from experiment import *
from fractions import Fraction as F
from metrics import make
from oracle import mat_ref
def spec():
    f=Path('results/theory/dyadic_grid.csv')
    rows=list(csv.DictReader(f.open()))
    assert [int(d['j']) for d in rows]==list(range(16,513))
    rec=min(rows,key=lambda row:max(abs(F(row[k+'_error'])) for k in ['low','high']))
    assert int(rec['j'])==104
    lam=8192/104
    if lam not in allowed:allowed.append(lam)
    return lam,rec,digest(f.read_bytes())
def codecheck():
    lam,rec,h=spec()
    cfg=skew(recipe(2,256,128,64,4,4,8,2,5),lam)
    n=1<<23
    x=np.arange(n,2*n,dtype='i8').astype('f')*np.float32(2**-23)
    a=x.reshape(2048,4096);b=x.reshape(4096,2048)
    c=Lab(a,b)
    c.poison();one(c,dict(cfg,scope=2))
    row=dict(j=104,lam=lam,plan=json.dumps(cfg),grid=h,n=n)
    for k,z in zip('HTPV',(*unpack(c,cfg,0),*unpack(c,cfg,1))):
        row[k]=digest(np.ascontiguousarray(z))
        assert rec[k]==row[k]
    c.close()
    tab('winner_grid.csv',[row])
    # Check every finite binary16 word in both positions, including signed zero.
    x=alphabet()
    xx=np.pad(x,(0,65536-len(x))).reshape(256,256)
    c=Lab(xx,xx);one(c,dict(cfg,scope=2))
    for j in range(2):
        for w,v in zip(unpack(c,cfg,j),words(xx,cfg,j)):
            np.testing.assert_array_equal(w,v)
    c.close()
    print('Matched winner and complete alphabet',lam,h,flush=True)
    # All four extrema-related combinations plus two boundary examples.
    a=np.zeros((256,256),'f');b=np.zeros_like(a)
    a[:4,0]=[rec['low_x'],rec['high_x'],65487.75,1.]
    b[0,:4]=[rec['low_y'],rec['high_y'],1.,65487.75]
    c=Lab(a,b);one(c,cfg)
    f,g=unpack(c,cfg,0);p,v=unpack(c,cfg,1)
    outp=c.result()
    rows=[]
    for i in range(4):
        for j in range(4):
            x,y=map(float,(a[i,0],b[0,j]))
            ht=map(float,(f[i,0],g[i,0],p[0,j],v[0,j]))
            d,e,l,m=ht
            rat=''
            if all(map(math.isfinite,(d,e,l,m))):
                rat=str((F(d)*F(l)+F(e)*F(m))/(F(x)*F(y))-1)
            if i==j and i<2:assert F(rat)==F(rec[('low' if i==0 else 'high')+'_error'])
            rows.append(dict(i=i,j=j,x=x,y=y,H=d,T=e,P=l,V=m,relative=rat,result=outp[i,j]))
    c.close();tab('winner_extreme.csv',rows)
def allpairs():
    lam,rec,grid=spec()
    base=recipe(2,128,128,128,2,4,1,0,2)
    cfg=skew(base,lam)
    vec=alphabet();m,n,k=3968,15872,128
    a=np.zeros((m,k),'f');b=np.zeros((k,n),'f')
    c=Lab(a,b);rows=[]
    for i in range(0,len(vec),m):
        a[:,0]=vec[i:i+m]
        for j in range(0,len(vec),n):
            b[0,:]=vec[j:j+n]
            c.change(a,b);c.poison();one(c,cfg)
            z=c.result();ref=a[:,0,None]*b[0,None,:]
            mismatch=np.count_nonzero(z!=ref)
            bits=np.count_nonzero(z.view('u4')!=ref.view('u4'))
            rows.append(dict(name='D79',row=i,col=j,m=m,n=n,num=m*n,mismatches=mismatch,bitdiff=bits,
                             nonfinite=np.sum(~np.isfinite(z)),max_error=np.max(abs(z-ref)),example='',sha=digest(z),ref=digest(ref),
                             lam=lam,j0=104,grid=grid))
            print(i,j,mismatch,bits,flush=True)
        tab('allpairs_D79.csv',rows)
    c.close()
    assert len(rows)==64 and sum(v['mismatches'] for v in rows)==0
def jobs(n):
    base=core_set(n,n,n)
    return {**{q:base[q] for q in ['fp','fp_nd','fp_vendor','cast','rot','w64','three','scaled','L86','L90']},
            'D64':skew(base['rot'],64.),'D79':skew(base['rot'],spec()[0]),'D853':skew(base['rot'],256/3)}
def campaign(rep):
    n=8192;seed=seeds[rep-1]+35077
    x,y=io(n,n,n,seed=seed)
    c=Lab(x,y)
    for label in ['joint','encode']:
        g=jobs(n)
        if label=='encode':g={q+'_encoder':dict(d,scope=2) for q,d in g.items() if q in ['D64','D853','rot','L86','L90','D79','cast','w64']}
        t=paced(c,g,seed+13,label=label)
        t.update(m=n,n=n,k=n,native=False,batch=1,share=0,seed=seed,rep=rep,sources=[digest(x),digest(y)],grid=spec()[2])
        dest='p6/refined_'+label+'_'+str(rep)
        save_json(dest,t);show(dest,t)
    c.close()
def numerical():
    seed=seeds[0]
    n=8192;x,y=io(n,n,n,seed=seed)
    c=Lab(x,y);g=jobs(n)['D79']
    p=root(seed)
    ref,den=[np.load(p/v,mmap_mode='r') for v in ['full.npy','full_abs.npy']]
    meta=json.loads(Path('results/full_reference_3102401.json').read_text())
    assert meta['inputs']==[digest(x),digest(y)] and digest(ref)==meta['full']['sha'] and digest(den)==meta['full_abs']['sha']
    base=next(float(r['norm']) for r in csv.DictReader(open('results/paper_full.csv')) if r['name']=='fp' and r['reference']=='full')
    one(c,g);z=c.result()
    row=add_counts(score(z,ref,den,base=base),z)
    tab('refined_full.csv',[dict(name='D79',m=n,n=n,k=n,kind='normal',seed=seed,sha=digest(z),**row)])
    print('D79 full',row['rf'],flush=True)
    for i,w in enumerate((x,y)):
        for a,b in zip(unpack(c,g,i),words(w,g,i)):np.testing.assert_array_equal(a,b)
    c.close();del ref,den,x,y,z,a,b,w
    logs=[]
    for kind in laws:
        for seed in checks:
            x,y=generate(kind,256,seed);c=Lab(x,y)
            ref,den=refpair(x,y)
            one(c,recipe(0,256,128,128,2,4,8,2));basis=score(c.result(),ref,den)['norm']
            cfg=skew(recipe(2,256,128,128,2,4,8,2),spec()[0]);one(c,cfg);z=c.result()
            for i,w in enumerate((x,y)):
                for a,b in zip(unpack(c,cfg,i),words(w,cfg,i)):np.testing.assert_array_equal(a,b)
            row=add_counts(score(z,ref,den,base=basis),z)
            logs.append(dict(name='D79',m=256,n=256,k=256,kind=kind,seed=seed,sha=digest(z),**row))
            c.close()
    tab('refined_numerical.csv',logs)
if __name__=='__main__':
    np.seterr(all='ignore')
    for mode in sys.argv[1:]:
        if mode=='check':codecheck()
        elif mode=='pairs':allpairs()
        elif mode=='accuracy':numerical()
        else:campaign(int(mode))
