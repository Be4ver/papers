"""Follow-up to P20. No timings. Rescale each full 8192x8192 input along K.
Compare every AIV code to RN-even and undo the exponents. Separate the
encoded product error from NPU accumulation using a 256 x 256 reference."""
from pathlib import Path
import numpy as np
import json,os,sys,gc
from lab import Lab,digest,one,save_json
from locked import core_set
from matched_data import make
from oracle import unpack,encode_ref,mat_ref
from integer_reference import exact_reference
from metrics import score
root=Path('results/p20')
def check_codes(c,cfg,src,idx,split):
    out=[];info=[]
    for right,x in enumerate(src):
        codes=unpack(c,cfg,right)
        sample=[]
        for word,v in enumerate(codes):
            st=dict(side=right,part=word,num=v.size,sub=0,zeroed=0,raw_diff=0,undo_diff=0,
                    max_undo=0.,normal_changed=0,example=None,sha=digest(np.ascontiguousarray(v)))
            for j in range(0,len(x),256):
                block=x[j:j+256]
                h=v[j:j+256]
                exp=encode_ref(block,cfg['alg'],right)[word]
                st['raw_diff']+=int(np.count_nonzero(exp.view('u2')!=h.view('u2')))
                sh=((block.view('u4')>>23)&255).astype('i4')-127
                assert np.max(abs(sh))<=5
                a=np.ldexp(block,-sh)
                norm=np.ldexp(h.astype('f'),-sh)
                assert np.isfinite(norm).all()
                pref=encode_ref(a,cfg['alg'],right)[word].astype('f')
                diff=(pref!=norm)
                mag=h.view('u2')&32767
                st['sub']+=int(np.count_nonzero((mag>0)&(mag<1024)))
                st['zeroed']+=int(np.count_nonzero((pref!=0)&(mag==0)))
                st['normal_changed']+=int(np.count_nonzero(diff&(mag>=1024)))
                st['undo_diff']+=int(np.count_nonzero(diff))
                st['max_undo']=max(st['max_undo'],float(abs(pref-norm).max()))
                if diff.any() and st['example'] is None:
                    r,s=np.unravel_index(int(np.argmax(diff)),diff.shape)
                    st['example']=dict(i=j+int(r),j=int(s),x=float(a[r,s]),shift=int(sh[r,s]),
                        flat=float(pref[r,s]),shifted=float(h[r,s]),undo=float(norm[r,s]))
            assert st['raw_diff']==0
            if cfg['alg']!=3 or not split or not word:assert st['undo_diff']==0
            info.append(st)
            sample.append(np.array(v[:,idx[1]] if right else v[idx[0],:],order='C'))
        out.append(tuple(sample))
        del codes,h,v,exp
    return out,info
def verify(rep):
    f=root/('reciprocal'+str(rep)+'.json')
    assert not f.exists()
    load=lambda name:json.loads((root/(name+'_'+str(rep)+'.json')).read_bytes())
    ref0=load('flat_exp');ref1=load('split_exp')
    n=8192;seed=ref0['seed']
    rng=np.random.default_rng(seed+521)
    ii,jj=[np.sort(np.r_[0,rng.choice(n-2,254,replace=False)+1,n-1]) for _ in range(2)]
    x,y=make(seed,n,'flat_exp');a,b=make(seed,n,'split_exp')
    assert [digest(x),digest(y)]==ref0['sources'] and [digest(a),digest(b)]==ref1['sources']
    # One power per K. Verify even the bits on reconstruction, over the full matrices.
    shift=((a[0].view('u4')>>23)&255).astype('i4')-127
    for j in range(0,n,256):
        assert np.array_equal(np.ldexp(a[j:j+256],-shift),x[j:j+256])
        assert np.array_equal(np.ldexp(b[j:j+256],shift[j:j+256,None]),y[j:j+256])
    ref,meta=exact_reference(x[ii,:],y[:,jj])
    ref2,meta2=exact_reference(a[ii,:],b[:,jj])
    assert np.array_equal(ref,ref2)
    den=np.abs(x[ii,:].astype('d'))@np.abs(y[:,jj].astype('d'))
    base=core_set(n,n,n)
    c=Lab(x,y)
    d=Lab(a,b)
    rn=np.linalg.norm(ref)
    rows=[]
    for key in ['fp','rot','three','scaled','w64']:
        cfg=base[key]
        data=[]
        for split,(z,src,old) in enumerate([(c,(x,y),ref0),(d,(a,b),ref1)]):
            z.poison();one(z,cfg);out=z.result()
            h=digest(out)
            if key in old['hashes']:assert old['hashes'][key]==h
            v=out[np.ix_(ii,jj)]
            if key=='fp':
                enc=ref;codes=[]
                if not split:fp=np.linalg.norm(v.astype('d')-ref)
            else:
                parts,codes=check_codes(z,cfg,src,(ii,jj),split)
                enc,main,small=mat_ref(*parts,cfg['alg'])
                # Power normalization puts P near [1,2] and Q above 2^-4 for rot.
                # Normalized high parts are multiples of 2^-11, original L of 2^-23.
                # Check the conservative common 2^-35 lattice of all encoded sums.
                # At K=8192 the absolute sum stays below 2^16, so <2^51 units.
                assert np.max(abs(enc))<2**16
                assert np.all(enc*2**35==np.rint(enc*2**35))
            entry=dict(key=key,split=split,sha=h,stats=score(v,ref,den,ii,jj,fp),codes=codes,
                rf_enc=np.linalg.norm(enc-ref)/rn,rf_final=np.linalg.norm(v-enc)/rn)
            data.append((entry,out,enc))
            print('reciprocal',rep,key,split,entry['stats']['rf'],entry['rf_enc'],flush=True)
        left,right=data
        z1,z2=left[1],right[1]
        same=np.count_nonzero(z1.view('u4')!=z2.view('u4'))
        delta=np.linalg.norm(right[2]-left[2])/rn
        assert (same>0)==(key=='three') and (delta>0)==(key=='three')
        rows.append(dict(name=key,plan=cfg,flat=left[0],shift=right[0],changed=same,relative_enc_delta=delta,
                         max_diff=float(np.max(abs(z1-z2)))))
        del z1,z2,left,right,data,out
        gc.collect()
    c.close();d.close()
    save_json('p20/reciprocal'+str(rep),dict(rows=rows,rep=rep,seed=seed,n=n,ii=ii.tolist(),jj=jj.tolist(),
        ref=digest(ref),integer=[meta,meta2],libsha=digest(Path(os.getenv('MPG_LIB')).read_bytes())))
if __name__=='__main__':verify(int(sys.argv[1]))
