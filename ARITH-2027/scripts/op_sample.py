"""Load the exact Plan used in an ACL campaign. No second source of defaults."""
from lab import *
manifest=json.loads(Path(sys.argv[1]).read_text())
entry=sys.argv[2]
m,n,k=[manifest[q] for q in ('m','n','k')]
batch=manifest.get('batch',1)
share=manifest.get('share',0)
cfg=manifest['configs'][entry]
if cfg.get('alg',0)>=6 and cfg.get('group',0)>=64 and Path(sys.argv[1]).parent.name in ('p19','p23'):
    from tail_lab import TailLab as Lab
if Path(sys.argv[1]).parent.name=='p24':
    from term_lab import TermLab as Lab
if Path(sys.argv[1]).parent.name=='p22' and cfg.get('pa')==22:
    from flex_lab import FlexLab as Lab
c=Lab(*io(m,n,k,batch,share,manifest.get('seed',17)),batch,share,manifest.get('native',entry in manifest.get('native_keys',[])))
print('RUN',json.dumps(dict(m=m,n=n,k=k,entry=entry,batch=batch,share=share,config=cfg)),flush=True)
print(one(c,cfg))
c.close()
