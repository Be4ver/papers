"""Independent draws for the orientation, range and channel-input conditions.
All GEMM arithmetic is executed by the same P6 device library.
"""
from experiment import *
from oracle import mat_ref
from metrics import make
def draw(n,k,kind,seed):
    rng=np.random.default_rng(seed+k)
    def side(shape,tag):
        if tag.startswith('tiny'):
            z=rng.standard_normal(shape,dtype='f')*np.float32(10**int(tag[4:]))
        elif tag=='positive':z=rng.random(shape,dtype='f')+np.float32(.1)
        else:z=rng.standard_normal(shape,dtype='f')
        if tag=='near':
            z=z.astype('e').astype('f')+np.float32(1e-6)*rng.standard_normal(shape,dtype='f')
        if tag=='half':z=z.astype('e').astype('f')
        if tag.startswith('mix'):
            frac=int(tag[3:])/100
            choice=rng.random(shape,dtype='f')<frac
            z[choice]=z[choice].astype('e').astype('f')
        if tag=='max':
            # Near the upper finite binade boundary. These values round up in magnitude.
            # The opposite-side residual that overflows D64 at 65487.75 is tested in witness.py.
            z*=np.float32(1024)
            z[:,::16]=rng.choice(np.array([65488.25,-65488.25,65503.,-65503.],'f'),size=z[:,::16].shape)
        return z
    left,right=kind.split('_')
    return side((n,k),left),side((k,n),right)
def run():
    g=recipe(2,128,128,128,2,4,1,0)
    raw={q:recipe(i,128,128,128,2,4,1,0) for i,q in enumerate(primary)}
    cfg={**raw,**controls(g),'D853T':skew(g,256/3,1,True),'D853s8':skew(g,256/3,8),
           'D64_guard':dict(skew(g),protect=1),'D853_guard':dict(skew(g,256/3),protect=1),
           'rot_guard':dict(g,protect=1),'adaptive':dict(raw['scaled'],protect=1)}
    kinds=['normal_normal','half_normal','normal_half','half_half','near_near',
           'mix25_mix25','mix50_mix50','mix75_mix75','mix90_mix90','mix99_mix99',
           'tiny-6_tiny-6','tiny-6_normal','normal_tiny-6','max_normal','normal_max','positive_positive']
    seeds=[9651037,9651041,9651073]
    schema=dict(seeds=seeds,k=[128,512,4096],forms=kinds,configs=cfg,m=128,n=128)
    (out/'subset_plan.json').write_text(json.dumps(schema,indent=1))
    for seed in seeds:
        rows=[]
        target=out/f'subset_{seed}.csv'
        if target.exists():continue
        for k in schema['k']:
            for kind in kinds:
                x,y=draw(128,k,kind,seed)
                ref,den=refpair(x,y);c=Lab(x,y)
                base=None
                for name,plan in cfg.items():
                    c.poison();one(c,plan)
                    z=c.result()
                    data=add_counts(score(z,ref,den,base=base),z)
                    if name=='fp':base=data['norm']
                    sa,sb=map(float,c.get(8,648)[640:642]) if plan.get('protect') else (1.,1.)
                    d=dict(enc=np.nan,red=np.nan,sf_a=sa,sf_b=sb)
                    if name.startswith('D') or name in ['rot','L86','rot_guard','cast']:
                        a,b=[unpack(c,plan,j) for j in [0,1]]
                        if name.startswith('D'):
                            for q,pair,source,scale in [(0,a,x,sa),(1,b,y,sb)]:
                                for u,v in zip(pair,words(source*np.float32(scale),plan,q)):
                                    assert np.all((u==v)|(np.isnan(u)&np.isnan(v))),(name,q,kind)
                        for j,w in enumerate(a+b):
                            t=abs(w)
                            d['w%d_sub'%j]=np.sum((t>0)&(t<2**-14));d['w%d_nf'%j]=np.sum(~np.isfinite(w))
                        if np.all(np.isfinite(z)):
                            exact=sum(u.astype('d')@v.astype('d') for u,v in zip(a,b))/(sa*sb)
                            d.update(enc=np.linalg.norm(exact-ref)/np.linalg.norm(ref),red=np.linalg.norm(z-exact)/np.linalg.norm(ref))
                            if kind=='half_half' and name in ('D64','D64T','D853','D853T','cast'):
                                assert d['enc']<2e-12,(name,d)
                    rows.append(dict(name=name,seed=seed,kind=kind,m=128,n=128,k=k,sha=digest(z),**data,**d))
                c.close()
                print(seed,k,kind,len(rows),flush=True)
        fields=list(dict.fromkeys(q for row in rows for q in row))
        with target.open('w',newline='') as f:
            w=csv.DictWriter(f,fields);w.writeheader();w.writerows(rows)
if __name__=='__main__':
    np.seterr(all='ignore')
    run()
