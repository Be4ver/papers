from locked import *
import sys
name=sys.argv[1]
s=(8192,8192,8192,1,0)
def file(mode):return json.loads(Path("results",label(mode,s,1)+'.json').read_text())
f=file('device')
h=file('half')
assert f['seed']==h['seed']==seeds[0] and f['sources']==h['sources']
z={**f['configs'],**h['configs']}
fixed=file('fixed')
for key,v in fixed['configs'].items():z['controlled_'+key]=v
# Same-layout and plane-specific probes are computed using exactly these production launches.
out=dict(m=8192,n=8192,k=8192,seed=f['seed'],batch=1,share=0,configs=z,
         native_keys=list(h['configs']),inputs=f['sources'],libsha=f['libsha'])
Path('results/'+name+'_inputs.json').write_text(json.dumps(out,indent=1))
print(len(z),'manifests combined')
