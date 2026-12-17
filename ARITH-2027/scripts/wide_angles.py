"""Fresh wide coefficient scan. All device references use binary32 source arrays.
This campaign never feeds calibration back into the earlier frozen holdout."""
from pathlib import Path
import sys,json,math,hashlib,os,csv
import numpy as np
if __name__=='__main__' and sys.argv[1:2]==['freeze']:
    # Creating a manifest must not open a device context.
    digest=lambda w:hashlib.sha256(w).hexdigest()
else:
    from pace import *
    from locked import *
    from accuracy_campaign import generate,add_counts
from metrics import refpair,score
from integer_reference import exact_reference
from oracle import encode_ref,unpack
import gc
root=Path('results/p17')
root.mkdir(exist_ok=True,parents=True)
np.seterr(all='ignore')
def angles():
    for lam in (4,8,16,32,64,86,90,128,256,512):
        yield 'L'+str(lam),math.sqrt(1.-1./lam),math.sqrt(lam),True
    for d in (16,32,64,128,256,512):
        a=1-1./d
        yield ('rot' if d==128 else 'a'+str(d)),a,1./math.sqrt(1.-a*a),True
    # An intentional ablation. The reciprocal is not consistent with a.
    yield 'rounded_inv',127/128,8.,False
def protocol():
    trials=[]
    for rep in (1,2,3):
        rng=np.random.default_rng(16121312+rep)
        for kind in ['normal','pos','signed','chol','laplace','log6','narrow','mag-4','half','cancel']:
            for k in [16,32,64,128,256,512,1024,2048,4096,8192]:
                trials.append(dict(kind=kind,k=k,rep=rep,seed=int(rng.integers(14000001,20000000))))
    assert len({q['seed'] for q in trials})==len(trials)
    z=dict(trials=trials,timing_seeds=[801576,801603,801617],angles=[
        dict(name=q,a=a,inv=b,valid=valid,a32=float(np.float32(a)),inv32=float(np.float32(b)),
             lam=1/(1-a*a)) for q,a,b,valid in angles()],calibration='No retuning. Same generic FP32 multiply-subtract for all 17 conditions. Axpy in an extra timing control only.',
        accuracy='128 by 128 full output with logical K, zero padded at K<128 for all device kernels including fp32',
        timing='8192 standard normal inputs, 10 warmups and 41 timed calls per path in randomized blocks, group-specific scope')
    f=root/'protocol.json'
    if not f.exists():f.write_text(json.dumps(z,indent=1))
    assert json.loads(f.read_bytes())==z
    return z,digest(f.read_bytes())
def configs(z,g,scope=0):
    return {a['name']:dict(g,a=a['a'],inv=a['inv'],scope=scope,route=3) for a in z['angles']}
def tab(f,rows):
    with f.open('w',newline='') as h:
        w=csv.DictWriter(h,list(dict.fromkeys(i for t in rows for i in t)))
        w.writeheader();w.writerows(rows)
def numerical(rep,smoke=False):
    z,h=protocol()
    trial=[q for q in z['trials'] if q['rep']==rep]
    if smoke:trial=[trial[0],trial[-1]]
    output=root/('debug.csv' if smoke else f'accuracy{rep}.csv')
    assert not output.exists()
    lib=digest(Path(os.environ['MPG_LIB']).read_bytes())
    cfg=configs(z,recipe(2,128,128,128,2,4,4,2,0,4096,3))
    params={q['name']:q for q in z['angles']}
    rows=[]
    for pos in np.random.default_rng(17711+rep).permutation(len(trial)):
        t=trial[pos];kind=t['kind'];k=t['k'];seed=t['seed']
        a,b=generate(kind,128,seed,k=k)
        ref,den=refpair(a,b)
        if kind=='cancel':ref,_=exact_reference(a,b,'cancel')
        w=max(k,128)
        x=np.zeros((128,w),'f');y=np.zeros((w,128),'f')
        x[:,:k]=a;y[:k,:]=b
        c=Lab(x,y)
        c.poison();one(c,recipe(0,128,128,64,2,0,4,2))
        fp=c.result()
        sig=digest(fp)
        base=score(fp,ref,den)
        meta=dict(**t,m=128,n=128,physical_k=w,source_a=digest(a),source_b=digest(b),protocol=h,
            libsha=lib,fp_hash=sig,fp_rf=base['rf'],ref_sha=digest(ref))
        for name in np.random.default_rng(seed+93).permutation(list(cfg)):
            g=cfg[name];c.poison();one(c,g);res=c.result()
            tdetail={}
            if kind in ['normal','cancel'] and k in [16,128,8192]:
                for side,data in enumerate((x,y)):
                    enc=unpack(c,g,bool(side))
                    model=encode_ref(data,2,a=g['a'],inv=g['inv'])
                    for part,w1,w2 in zip('PQ',enc,model):
                        w1,w2=map(np.ascontiguousarray,(w1,w2))
                        assert digest(w1)==digest(w2),(name,side,part,kind,k,seed)
                        tdetail[part+str(side)]=digest(w1)
                tdetail['checked']=x.size*4
            row=add_counts(score(res,ref,den,base=base['norm']),res)
            rows.append(dict(**meta,**params[str(name)],**row,sha=digest(res),plan=json.dumps(g),**tdetail))
        c.close()
        if len(rows)%(10*len(cfg))==0:print(rep,len(rows),kind,k,flush=True)
    tab(output,rows)
    print('checked',len(rows),sum(d.get('checked',0) for d in rows),flush=True)
def timed(rep):
    z,h=protocol();seed=z['timing_seeds'][rep-1]
    n=8192
    x,y=io(n,n,n,seed=seed)
    c=Lab(x,y)
    d=variants('device',n,n,n)
    refs={}
    for scope in np.random.default_rng(seed+139).permutation([0,1,2]).tolist():
        mode=['joint','prepared','encode'][scope]
        file=f'p17/{mode}_{rep}'
        if (Path('results')/(file+'.json')).is_file():continue
        jobs=configs(z,d['rot'],scope)
        jobs['axpy']=dict(d['rot'],scope=scope)
        if scope!=2:
            for q in ['fp','fp_nd','fp_vendor','fp_old','fp_asym']:
                jobs[q]=d[q]
        v=paced(c,jobs,seed+scope*557,label=mode)
        v.update(m=n,n=n,k=n,rep=rep,seed=seed,batch=1,share=0,native=False,
                 sources=[digest(x),digest(y)],protocol=h)
        if scope!=2:
            hashes={}
            for key,g in jobs.items():
                c.poison();one(c,g);sig=digest(c.result())
                assert refs.setdefault(key,sig)==sig
                hashes[key]=sig
            assert hashes['rot']==hashes['axpy']
            assert len({hashes[q] for q in hashes if q.startswith('fp')})==1
            v['output_sha']=hashes
        save_json(file,v);show(file,v)
    c.close()
if __name__=='__main__':
    cmd=sys.argv[1]
    if cmd=='freeze':print(protocol()[1])
    elif cmd=='smoke':numerical(1,True)
    elif cmd=='numerical':numerical(int(sys.argv[2]))
    elif cmd=='time':timed(int(sys.argv[2]))
    else:raise KeyError(cmd)
