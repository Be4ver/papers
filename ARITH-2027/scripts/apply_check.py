"""NPU tests of the .npy inference adapter on nonaligned matrices. No timing."""
from apply_npy import run, modes
from pathlib import Path
import numpy as np,json,hashlib
def main():
    records=[]
    for k,(m,n,d) in enumerate([(7,5,3),(127,255,129),(257,383,513),(513,129,991),(295,191,1825)]):
        rng=np.random.default_rng(2340501+k)
        a,b=[rng.standard_normal(size,dtype='f') for size in [(m,d),(d,n)]]
        ref=a.astype('d')@b.astype('d')
        half=a.astype('e').astype('d')@b.astype('e').astype('d')
        for method in modes:
            native=method.startswith('half_')
            x,y=(a.astype('e'),b.astype('e')) if native else (a,b)
            z=run(method,x,y)
            goal=half if native else ref
            rf=np.linalg.norm(z-goal)/np.linalg.norm(goal)
            assert z.shape==(m,n) and z.dtype==np.float32 and np.isfinite(z).all()
            limit=2e-3 if method in ('cast','onlyA','onlyB') else (2e-5 if method in ('L64','L86','L90','w64','rot','rot_guard') else 3e-6)
            assert rf<limit,(m,n,d,method,rf)
            records.append(dict(m=m,n=n,k=d,method=method,seed=2340501+k,full_rf=rf,limit=limit,sha=hashlib.sha256(z).hexdigest()))
    with Path('results/adapter.json').open('x') as f:json.dump(records,f,indent=1)
    print('PASS',len(records),'complete FP64 checks of native shape output')
if __name__=='__main__':main()
