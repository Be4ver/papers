"""P20. Matched magnitudes, signs, exponent changes. No operator changes.
The paired construction is input generation outside the measured intervals.
It is not an optimization of, or a claim of equivalent accuracy on, arbitrary inputs.
"""
from pathlib import Path
import os,sys,hashlib,json,gc
import numpy as np
from locked import *
if __name__=='__main__' and sys.argv[1]!='freeze':
    from pace import *
root=Path('results/p20')
root.mkdir(exist_ok=True,parents=True)
def sha(v):return hashlib.sha256(v).hexdigest()
def manifest():
    p=root/'protocol.json'
    cases=['normal','normal_k','normal_half','abs','abs_k','rank_sign','one_signed',
           'chol','chol_signed','flat_exp','split_exp']
    a=variants('device',8192,8192,8192)
    h=variants('half',8192,8192,8192)
    jobs={q:a[q] for q in ['fp','fp_vendor','fp_nd','fp_old','fp_asym','cast','rot','three','L86']}
    jobs['rot_s1']=dict(a['rot'],scope=1)
    native=['half_nd','half_pk','half_dev']
    for q in native:jobs[q]=h[q]
    trials=[]
    for rep,seed in enumerate([23160257,23160289,23160317],1):
        rng=np.random.default_rng(seed+7)
        for name in rng.permutation(cases):
            trials.append(dict(rep=rep,seed=seed,name=str(name),
                shuffle=int(rng.integers(12320,10**9)),id=1+len(trials)))
    z=dict(n=8192,cases=cases,jobs=jobs,native=native,trials=trials,
           metrics='ACL device event microseconds. Three randomized blocks of 41 per plan after 10 warmups. Long blocks without inserted pauses. Same input across plans within a trial. Mixed and half paths co-resident. scope 1 performs its preparation outside the event at each change of configuration.',
           matched='Pointwise input magnitudes shared in normal,normal_k,abs,abs_k,rank_sign,one_signed. Normal-derived and chol-derived groups are separate. Normal_half is normal rounded to binary16, promoted back. Flat_exp keeps original signs and significands, resets normal exponents to zero, split_exp shifts by reciprocal powers along K, preserving every exact product. All sign vectors are Rademacher. Only paired validation hashes, no new accuracy claims.')
    if not p.exists():p.write_text(json.dumps(z,indent=1))
    assert json.loads(p.read_bytes())==z
    return z,sha(p.read_bytes())
def make(seed,n,name):
    rng=np.random.default_rng(seed)
    rand=lambda:rng.standard_normal((n,n),dtype='f')
    if name.startswith('chol'):
        makeU=lambda:np.float32(.1)+rng.random((n,n),dtype='f')
        a,b=makeU(),makeU()
        if name=='chol_signed':
            for v in (a,b):
                v[rng.integers(0,2,(n,n),dtype='u1')==1]*=-1.
        return a,b
    a,b=rand(),rand()
    signs=lambda:(2*rng.integers(0,2,n,dtype='i1')-1).astype('f')
    if name=='normal':return a,b
    if name=='normal_half':return a.astype('e').astype('f'),b.astype('e').astype('f')
    if name in ['flat_exp','split_exp']:
        for v in (a,b):
            z=v.view('u4')
            z&=0x807fffff;z|=0x3f800000
            assert np.isfinite(v).all()
        if name=='split_exp':
            shift=rng.integers(-5,6,n,dtype='i4')
            a*=np.exp2(shift.astype('f'))
            b*=np.exp2(-shift.astype('f'))[:,None]
        return a,b
    if name!='normal_k':
        np.abs(a,out=a)
        if name=='one_signed':return a,b
        np.abs(b,out=b)
        if name=='abs':return a,b
    assert name in ('normal_k','abs_k','rank_sign')
    sk=signs();a*=sk;b*=sk[:,None]
    if name=='rank_sign':
        a*=signs()[:,None]
        b*=signs()
    return a,b
def run(index):
    doc,h=manifest()
    spec=doc['trials'][index-1]
    name=spec['name'];rep=spec['rep'];seed=spec['seed'];n=doc['n']
    label=f'p20/{name}_{rep}'
    assert spec['id']==index and not Path('results',label+'.json').exists()
    print('input',spec,flush=True)
    x,y=make(seed,n,name);s=[sha(x),sha(y)]
    a=Lab(x,y);b=Lab(x,y,native=True)
    jobs=doc['jobs'];cases={q:b if q in doc['native'] else a for q in jobs}
    t=paced(cases,jobs,spec['shuffle'],blocks=[41]*3,label=name)
    t.update(protocol=h,rep=rep,seed=seed,spec=spec,sources=s,m=n,n=n,k=n,batch=1,share=0,
             native_keys=doc['native'],physical=int(os.getenv('LAB_PHYSICAL','7')))
    checks={};signless={}
    for key,c in cases.items():
        c.poison();one(c,jobs[key]);v=c.result()
        assert np.isfinite(v).all()
        checks[key]=sha(v)
        np.abs(v,out=v);signless[key]=sha(v)
    for keys in [['fp','fp_old','fp_nd','fp_vendor','fp_asym'],['cast',*doc['native']],['rot','rot_s1']]:
        assert len({checks[q] for q in keys})==1,keys
    t['hashes']=checks;t['abs_hashes']=signless
    a.close();b.close();gc.collect()
    t['magnitudes']=[sha(np.abs(x)),sha(np.abs(y))]
    save_json(label,t);show(label,t)
if __name__=='__main__':
    if sys.argv[1]=='freeze':print(manifest()[1])
    else:run(int(sys.argv[1]))
