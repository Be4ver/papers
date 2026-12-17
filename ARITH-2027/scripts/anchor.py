from pace import *
from pathlib import Path
def legacy(a,scope=0,order=None):
    return dict(legacy=True,alg=a,scope=scope,order=(8 if not a else 108) if order is None else order,group=512 if a==1 else 256,chunk=4096,tm=128,tn=128,cores=20,stripe=1280)
def anchor_configs():
    p=dict(alg=1,bm=256,bn=128,depth=128,stages=4,layout=4,group=8,sw=2,style=5,
           chunk=8192,route=3,cores=20,scope=1)
    nd=dict(p,bm=128,bn=256,depth=256,stages=2,layout=0,group=2,sw=3,style=4,route=0)
    fp=dict(nd,alg=0,depth=128,scope=0)
    cast=dict(p,route=2)
    d=dict(p,alg=2,chunk=4096,route=7)
    dc=dict(d,scope=0)
    wave=dict(dc,waves=True,stripe=1280,cols=2048)
    mix=dict(dc,stripe=1280)
    jobs={'half_nd':nd,'half_pk':p,'half_prepare':dict(p,scope=2),'half_dev':dict(p,scope=0),
          'half_nd_Bfirst':dict(nd,style=9),'half_pk_Bfirst':dict(p,style=8),'half_vendor':dict(alg=-2,scope=0),
          'fp_old':legacy(0),'fp':fp,'fp_Bfirst':dict(fp,style=9),
          'fp_fixed':dict(p,alg=0,scope=1,depth=64,chunk=4096),'fp_dev':dict(p,alg=0,scope=0,depth=64,chunk=4096),
          'fp_vendor':dict(alg=-1,scope=0),
          'cast_old':legacy(1,1),'cast_pure':cast,'cast_encode':dict(cast,scope=2),'cast':dict(cast,scope=0),
          'rot_old':legacy(2),'rot_old_pure':legacy(2,1),'rot_alt':legacy(2,0,116),
          'rot_pure':d,'rot_pure_Bfirst':dict(d,style=8),'rot_pure_unroll':dict(d,style=4),
          'rot_QP128':dict(d,depth=256,stages=2),'rot_QP128_dev':dict(dc,depth=256,stages=2),
          'rot_encode':dict(dc,scope=2),'rot':dc,'rot_nofma':dict(dc,route=3),'rot_mix':mix,'rot_wave':wave,
          'rot_wave2':dict(wave,stripe=2560,cols=1536),'three_old':legacy(3)}
    return jobs
def config_cert(c,h,jobs,seed,label):
    out=[]
    for q,cfg in jobs.items():
        t=h if q.startswith('half_') else c
        if cfg.get('scope')==2: continue
        t.poison()
        one(t,cfg)
        z=t.result()
        assert np.isfinite(z).all(),q
        out.append(dict(name=q,sha=digest(z),exact_half=np.mean(z==z.astype('e').astype('f'))))
        print(q,out[-1],flush=True)
    save_json(label,dict(m=c.m,n=c.n,k=c.k,batch=1,share=0,native_keys=[q for q in jobs if q.startswith('half_')],seed=seed,digests=out,configs=jobs))
def big(rep,mode):
    seed=927202
    A,B=io(8192,8192,8192,seed=seed)
    c=Lab(A,B)
    h=Lab(A,B,native=True)
    alljobs=anchor_configs()
    prefix=os.environ.get('ANCHOR','anchor')
    if mode=='hash':config_cert(c,h,alljobs,seed,prefix+'_exact')
    else:
        for case in mode.split('+'):
            label=f'{prefix}_{case}_{rep}'
            jobs=alljobs.copy()
            if case=='host':
                jobs={q:dict(jobs[q],scope=3) for q in ['half_nd','half_dev','half_vendor','fp_old','fp','fp_vendor','cast','rot_old','rot','rot_wave','rot_mix','three_old']}
            if case=='long':
                jobs={q:jobs[q] for q in ['fp','fp_vendor','rot','rot_wave','rot_mix','rot_pure','half_pk','half_nd','half_dev']}
            mapping={q:(h if q.startswith('half_') else c) for q in jobs}
            res=paced(mapping,jobs,37210+rep,blocks=(41,41,41) if case=='long' else ((9,8,8,8,8) if case=='host' else (3,)*13+(2,)),warm=10,
                      gap=.016 if case=='gap' else 0.,label=label)
            res.update(m=8192,n=8192,k=8192,batch=1,share=0,native_keys=[q for q in jobs if mapping[q].native],seed=seed)
            save_json(label,res)
            show(label,res)
    h.close();c.close()
if __name__=='__main__':big(int(sys.argv[1]),sys.argv[2])
