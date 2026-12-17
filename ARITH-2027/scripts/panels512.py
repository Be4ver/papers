"""Read two archived matrices; emit only the selected real panels. No LLT rebuild."""
from pathlib import Path
import sys,numpy as np,hashlib,json
base=Path(sys.argv[1]).expanduser() if len(sys.argv)>1 else Path.home()/'cholesky_bench_8192'
shape=(8192,8192)
a,l=[np.memmap(base/name,'f4','r',shape=shape) for name in ['input/A_gm.bin','output/A_gm.bin']]
digest=lambda x:hashlib.sha256(np.ascontiguousarray(x)).hexdigest()
rows=np.unique(np.r_[0,1,57,142,1215,3117,4178,5689,7151,8153,
                     np.random.default_rng(64133).integers(0,8192,247)])
z=l[rows].astype('d')
z[np.arange(len(l))[None,:]>rows[:,None]]=0.
ref=a[np.ix_(rows,rows)]
rf=np.linalg.norm(z@z.T-ref)/np.linalg.norm(ref)
assert rf<1e-5
print('sample principal',len(rows),rf)
meta=dict(base=base.name,input_file='input/A_gm.bin',factor_file='output/A_gm.bin',
          input_sha=digest(a),factor_sha=digest(l),checked_rows=rows.tolist(),reconstruction_rf=rf,samples=[])
for k in [0,512,1536,3072,4096,5120,6144,6912]:
    i,j=k+1024,k+512
    I,J=slice(i,i+128),slice(j,j+128)
    x=l[I,k:k+512].copy()
    y=l[J,k:k+512].copy()
    assert x.shape==y.shape==(128,512) and min(np.min(x),np.min(y))>0
    c=(a[I,J].astype('d')-l[I,:k].astype('d')@l[J,:k].astype('d').T).astype('f')
    d=(a[I,I].astype('d')-l[I,:k].astype('d')@l[I,:k].astype('d').T).astype('f')
    fname=f'panel512_{k}.npz'
    np.savez('tests/'+fname,x=x,y=y,c=c,d=d)
    meta['samples'].append(dict(k0=k,row_x=i,row_y=j,k=512,sha_x=digest(x),sha_y=digest(y),
                                sha_c=digest(c),sha_d=digest(d),name=fname))
Path('tests/panels512.json').write_text(json.dumps(meta,indent=1))
print(len(meta['samples']))
