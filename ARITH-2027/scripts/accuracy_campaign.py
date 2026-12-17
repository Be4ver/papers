"""Uncropped held-out values. Every subsampled result carries coverage and reversible indices."""
from lab import *
from locked import *
from metrics import make,refpair,score,quant_info
from oracle import unpack,encode_ref,mat_ref,rf
from glob import glob
from contextlib import ExitStack
import gc
AC=Path('results/accuracy')
AC.mkdir(parents=True,exist_ok=True)
laws=['normal','pos','chol','signed','laplace','narrow','mag-6','mag-4','mag-2','mag0','mag2','mag4',
      'log2','log4','log6','log8','log10','cancel','cancelA','svd0','svd1','svd2','svd3','svd4','svd5','svd6',
      'identity','diagonal','sparse','rank8','almost8','repeat','sym','spd','half',
      'big','under','edge','zero','ones','imbalanced','biased','ties']
checks=[671901,671919,671947]
def generate(kind,n,seed,k=None):
    if k is None:k=n
    rng=np.random.default_rng(seed)
    if kind=='cancelA':
        x,y=make('cancel',n,n,k,seed)
        return y.T.copy(),x.T.copy()
    if kind in ('zero','ones'):
        return (np.full((n,k),float(kind=='ones'),'f'),np.ones((k,n),'f'))
    if kind in ('laplace','narrow'):
        from predeclare import sample
        return sample(kind,(n,k),rng),sample(kind,(k,n),rng)
    if kind in ('big','under','edge','imbalanced','biased','ties'):
        x,y=make('normal',n,n,k,seed)
        if kind=='big':x*=1e5;y*=1e5
        if kind=='under':x*=1e-10;y*=1e-10
        if kind=='edge':
            x[0,:8]=np.array([65504,65519,65520,65521,65535,65536,65537,70000],'f')
            y[:8,0]=np.array([1.,-1,1,-1,1,-1,1,-1],'f')
        if kind=='imbalanced':x*=1e8;y*=1e-8
        if kind=='biased':x=x*1e-5+1.;y=y*1e-5+1.
        if kind=='ties':
            x[:,::8]=np.float32(32784.);y[::8,:]=np.float32(-32784.)
        return x,y
    return make(kind,n,n,k,seed)
def indices(n,seed):
    if n<=2048:return np.arange(n)
    return np.sort(np.r_[0,np.random.default_rng(seed).choice(np.arange(1,n-1),254,replace=False),n-1])
def put(rows,path):
    if not rows:return
    fields=list(dict.fromkeys(k for r in rows for k in r))
    with (AC/(path+'.csv')).open('w',newline='') as f:
        w=csv.DictWriter(f,fields);w.writeheader();w.writerows(rows)
def cfig(m,n,k,pattern):
    if pattern=='matched':
        return comparison(m,n,k,extent='short')
    ctrls={q:(fixed(a) if min(m,n)>=256 else recipe(a,128,128,128,2,4,1,0)) for a,q in enumerate(primary)}
    return dict(extra(ctrls),fp_vendor=dict(alg=-1))
def add_counts(row,z):
    for i in (3,4,5):row['fail%d_count'%i]=int(round(row['fail%d'%i]*row['num']))
    row['nan']=int(np.isnan(z).sum());row['inf']=int(np.isinf(z).sum())
    return row
def evaluate(data,label,seed,pattern,cfg=None,schur=None,components=True,decompose=True,csv_key=''):
    x,y=data
    m,k=x.shape;n=y.shape[1]
    if cfg is None:cfg=cfig(m,n,k,pattern)
    ii=indices(m,seed+555);jj=indices(n,seed+881)
    full=len(ii)==m and len(jj)==n
    if not full:(AC/'indices').mkdir(exist_ok=True)
    token='' if full else (csv_key+'_'+str(seed)+'_'+str(m)+'_'+str(n)+'_'+str(k))
    if not full:np.savez(AC/'indices'/(token+'.npz'),ii=ii,jj=jj)
    xa=x[ii];yb=y[:,jj]
    ref,den=refpair(xa,yb)
    if schur is not None:
        C=schur[np.ix_(ii,jj)]
        ref=C.astype('d')-ref
        den=den+abs(C.astype('d'))
    cm=Lab(x,y)
    acc=[];quant=[];dec=[];baseline=None
    cond={}
    if label.startswith('svd'):
        cond={'cond_a':np.linalg.cond(x.astype('d')),'cond_b':np.linalg.cond(y.astype('d'))}
    meta=dict(kind=label,m=m,n=n,k=k,seed=seed,coverage='full' if full else f'sample{len(ii)}x{len(jj)}',
              idx=token,source_sha_a=digest(x),source_sha_b=digest(y),**cond)
    for key,g in cfg.items():
        assert not g.get('legacy',False) or key.endswith('_old')
        alg=g['alg']
        cm.poison()
        one(cm,g)
        zall=cm.result()
        hashout=digest(zall)
        z=zall if full else zall[np.ix_(ii,jj)]
        if schur is not None:z=(C-z).astype('f')
        row=add_counts(score(z,ref,den,ii,jj,base=baseline),z)
        if key=='fp':baseline=row['norm']
        assert baseline is not None
        sa=sb=1.
        if g.get('protect'):sa,sb=map(float,cm.get(8,648)[640:642])
        fields=dict(**meta,name=key,sha_gemm=hashout,scale_a=sa,scale_b=sb,plan=json.dumps(g,sort_keys=True,separators=(',',':')))
        acc.append(dict(**fields,**row))
        if key=='cast' and schur is None:
            target,wh=refpair(xa.astype('e'),yb.astype('e'))
            if np.isfinite(target).all():
                hf=add_counts(score(z,target,wh,ii,jj),z)
                hf['amplification']=''
                acc.append({**fields,'name':'half_input_ref',**hf})
        if alg<1 or g.get('legacy') or not (components or decompose):continue
        fact=g.get('inv',4096. if alg==7 else 1/math.sqrt(1-g.get('a',127/128)**2))
        if g['layout'] not in [1,4,5,6]:continue
        parts=[]
        for side,X,scale in [(0,x,sa),(1,y,sb)]:
            reads=unpack(cm,g,side)
            if components:
                scaled=X*np.float32(scale)
                exp=encode_ref(X,alg,bool(side),g.get('a',127/128),fact,scale)
                ah=np.float32(g.get('a',127/128) if alg==2 else 1.)
                h=reads[0].astype('f')
                v=scaled-ah*h
                if alg==2 or alg==7:v=v*np.float32(fact)
                if alg==6:v=h+np.float32(64.)*v
                for part,raw in enumerate(reads):
                    point=ah*scaled if part==0 else v
                    quant.append(dict(**meta,name=key,side='B' if side else 'A',component='Q/L/T' if part else 'P/H',
                                      expected_diff=int(np.sum((raw!=exp[part])&~(np.isnan(raw)&np.isnan(exp[part])))),
                                      **quant_info(point,raw.astype('f'))))
            parts.append([r[:,jj] if side else r[ii] for r in reads])
        if decompose and np.isfinite(z).all() and all(np.isfinite(v).all() for a in parts for v in a):
            target,_,_=mat_ref(*parts,alg,fact)
            target=target/(sa*sb)
            if schur is not None:target=C.astype('d')-target
            E=target-ref
            R=z.astype('d')-target
            magnitude=np.linalg.norm(ref)
            div=lambda a:a/magnitude if magnitude else np.nan
            dec.append(dict(**meta,name=key,rf_encoding=div(np.linalg.norm(E)),rf_remaining=div(np.linalg.norm(R)),
                            total=row['rf'],mean_encoding=E.mean(),mean_remaining=R.mean(),cross=div(div(2*np.sum(E*R)))))
    cm.close()
    return acc,quant,dec
def simple(tag,items):
    rows=[[],[],[]]
    for data,kind,seed,options in items:
        t=evaluate(data,kind,seed,**options,csv_key=tag)
        for r,v in zip(rows,t):r.extend(v)
        print(tag,kind,seed,len(rows[0]),flush=True)
    for key,r in zip(['scores','encoded','decomposition'],rows):put(r,tag+'_'+key)
def stress():
    for seed in checks:
        inputs=((generate(kind,256,seed),kind,seed,dict(pattern='fixed')) for kind in laws)
        simple('stress'+str(seed),inputs)
def panels():
    def generate_rows():
        for p in sorted(Path('tests').glob('panel*.npz')):
            k0=int(p.stem.split('_')[-1].replace('panel',''))
            s=np.load(p)
            x,y=s['x'],s['y']
            for typ,v in [('X',x),('Y',y)]:
                m=(x,v.T.copy())
                yield m,'panel_X'+typ,k0,dict(pattern='fixed')
                field='d' if typ=='X' else 'c'
                if field in s:
                    yield m,'schur_X'+typ,k0,dict(pattern='fixed',schur=s[field],components=False)
                if typ=='Y':
                    artificial=(x.astype('d')@v.astype('d').T*(1+1e-6)).astype('f')
                    yield m,'artificial_cancel_XY',k0,dict(pattern='fixed',schur=artificial,components=False)
    simple('panel',generate_rows())
def curve(sizes,rep):
    seed=seeds[rep-1]
    for m,n,k,b,sh in sizes:
        tag=f'curve_{m}_{n}_{k}_p{rep}'
        if (AC/(tag+'_scores.csv')).exists():continue
        kw=dict(pattern='matched',components=False,decompose=False)
        simple(tag,[(io(m,n,k,seed=seed),'normal',seed,kw)])
        gc.collect()
def heat():
    for seed in checks:
        inputs=((generate('mag'+str(e),n,seed),'mag'+str(e),seed,dict(pattern='fixed',components=False,decompose=False,
                 cfg={q:z for q,z in cfig(n,n,n,'fixed').items() if q in ['fp','cast','rot','L86','scaled','adaptive','rot_guard']}))
                for n in (128,512,1024) for e in (-10,-6,-4,-2,0,2,4,5))
        simple('range'+str(seed),inputs)
if __name__=='__main__':
    np.seterr(over='ignore',invalid='ignore',under='ignore',divide='ignore')
    for part in sys.argv[1:]:
        if part=='panels':panels()
        elif part=='stress':stress()
        elif part=='heat':heat()
        elif part.startswith('curve'):_,group,rep=part.split(':');curve(shape_set(group),int(rep))
        else:raise KeyError(part)
