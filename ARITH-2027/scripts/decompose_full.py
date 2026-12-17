"""Read P2 codes and isolate encoding from device reduction on ALL 8192-square entries."""
from pathlib import Path
import json,math,sys,csv,hashlib,numpy as np
from oracle import unpack,encode_ref
from full_reference import sha,root,normal
from metrics import quant_info
R=Path('results')
jobs=['cast','rot','L86','L90','three','onlyA','onlyB','w64','scaled','adaptive','rot_guard']
def save(f,rows):
    cols=list(dict.fromkeys(k for row in rows for k in row))
    with (R/f).open('w',newline='') as o:
        w=csv.DictWriter(o,cols);w.writeheader();w.writerows(rows)
def source():
    man=json.loads((R/'paper_inputs.json').read_bytes())
    rec={q['name']:q['sha'] for q in json.loads((R/'paper_raw.json').read_bytes())['rows']}
    return man,rec,root(man['seed'])
def extract():
    from lab import Lab,one
    man,rec,p=source()
    x,y=normal(man['n'],man['seed'])
    assert [sha(x),sha(y)]==man['inputs']
    c=Lab(x,y)
    codes=[];seen=set()
    for q in jobs:
        g=man['configs'][q]
        one(c,g)
        assert sha(c.result())==rec[q]
        sa,sb=map(float,c.get(8,648)[640:642]) if g.get('protect') else (1.,1.)
        for ix,w,s in [(0,x,sa),(1,y,sb)]:
            got=unpack(c,g,ix)
            pred=encode_ref(w,g['alg'],ix,g.get('a',127/128),g.get('inv'),s)
            assert len(got)==len(pred)
            for part,(z,v) in enumerate(zip(got,pred)):
                key=sha(z)
                assert key==sha(v)
                if key not in seen:
                    np.save(p/(key+'.npy'),z)
                    seen.add(key)
                codes.append(dict(name=q,index=ix,part=part,scale=s,sha=key,num=z.size,
                    exact_encoder_match=1,max_abs=float(np.max(abs(z))),zeros=np.sum(z==0),
                    subnormal=np.sum((abs(z)<2**-14)&(abs(z)>0)),nonfinite=np.sum(~np.isfinite(z))))
            del got,pred
        print('codes',q,len(codes),flush=True)
    c.close()
    save('full_codes.csv',codes)
def decompose():
    man,rec,p=source()
    codes={(r['name'],int(r['index']),int(r['part'])):r for r in csv.DictReader((R/'full_codes.csv').open())}
    def load(name):
        z=np.load(p/(name+'.npy'),mmap_mode='r')
        if len(name)==64:assert sha(z)==name
        return z
    ref=load('full')
    half=load('half')
    s=np.linalg.norm(ref)
    rows=[]
    for key in ['fp']+jobs+['rot_QP128']:
        q='rot' if key=='rot_QP128' else key
        z=load(rec[key])
        g=man['configs'][q];alg=g['alg']
        def product(ia,ib):
            if alg in (1,3,4,5,6,7) and not g.get('protect') and ia==ib==0:return half
            a,b=(load(codes[q,i,j]['sha']).astype('d') for i,j in [(0,ia),(1,ib)])
            ret=np.empty_like(ref)
            for i in range(0,len(a),1024):np.matmul(a[i:i+1024],b,out=ret[i:i+1024])
            for i,j in [(0,0),(1234,5768),(8191,8191)]:
                assert abs(ret[i,j]-math.fsum((a[i]*b[:,j]).tolist()))<=1e-11*np.sum(abs(a[i]*b[:,j]))+1e-30
            return ret
        fac=1.
        if alg:fac=math.prod(float(codes[q,i,0]['scale']) for i in (0,1))
        if alg==0:target=ref
        elif alg==1:target=half
        elif alg==2:
            if key=='rot_QP128':target=load('rot_ideal')
            else:
                target=product(0,0)+product(1,1)
                if key=='rot':np.save(p/'rot_ideal.npy',target)
        elif alg==6:target=(63.*product(0,0)+product(1,1))/64.
        else:
            t=0.
            if alg!=5:t=product(1,0)
            if alg!=4:t=t+product(0,1)
            target=product(0,0)+t/g.get('inv',1.)
            del t
        if fac!=1.:target=target/fac
        enc=target-ref;red=z-target
        mag=np.linalg.norm
        e,r,t=mag(enc)/s,mag(red)/s,mag(z-ref)/s
        cross=2*np.dot(enc.ravel(),red.ravel())/(s*s)
        assert abs(e*e+r*r+cross-t*t)<1e-10*t*t
        rows.append(dict(name=key,seed=man['seed'],n=len(z),num=z.size,coverage='full',sha=sha(z),target_sha=sha(target),
                    rf_encoding=e,rf_reduction=r,rf=t,cross=cross,cosine=cross/(2*e*r) if e*r else None,
                    mean_encoding=enc.mean(),mean_reduction=red.mean(),
                    max_encoding=abs(enc).max(),max_reduction=abs(red).max()))
        save('full_decomposition.csv',rows)
        print(key,e,r,t,flush=True)
        del target,enc,red,z
if __name__=='__main__':
    if sys.argv[1]=='extract':extract()
    else:decompose()
