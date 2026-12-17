"""Complete all three original 8192 input seeds with binary64 references.
Only generated scratch in tmp is read by quantify. The hash archive is the durable record."""
from full_reference import *
import shutil
from locked import label,seeds
def collect(rep):
    seed=seeds[rep-1]
    assert rep in [2,3]
    group='paper'+str(rep)
    src=Path('results')
    sh=(8192,8192,8192,1,0)
    inputs={}
    for k in ('device','half','fixed'):
        inputs[k]=json.loads((src/(label(k,sh,rep)+'.json')).read_text())
    f,h,t=inputs.values()
    assert f['seed']==h['seed']==t['seed']==seed
    assert f['sources']==h['sources']==t['sources']
    assert f['libsha']==h['libsha']==t['libsha']==hashlib.sha256(Path(os.environ['MPG_LIB']).read_bytes()).hexdigest()
    z={**f['configs'],**h['configs']}
    for q,cfg in t['configs'].items():z['controlled_'+q]=cfg
    out=dict(m=8192,n=8192,k=8192,seed=seed,batch=1,share=0,configs=z,
            native_keys=list(h['configs']),inputs=f['sources'],libsha=f['libsha'])
    manifest=src/(group+'_inputs.json')
    manifest.write_text(json.dumps(out,indent=1))
    assert shutil.disk_usage('tmp').free>20*2**30
    capture(str(manifest),group)
    assert json.loads((src/(group+'_raw.json')).read_text())['inputs']==f['sources']
def cpu(rep):
    seed=seeds[rep-1]
    assert rep in [2,3]
    group='paper'+str(rep)
    f=Path('results/full_reference_'+str(seed)+'.json')
    if not (f.exists() and all((root(seed)/(q+'.npy')).exists() for q in ['full','half','full_abs','half_abs'])):
        assert shutil.disk_usage('tmp').free>16*2**30
        prepare(seed,8192,'_'+str(seed))
    quantify(group)
    rows=list(csv.DictReader(open('results/'+group+'_full.csv')))
    full={r['name']:r for r in rows if r['reference']=='full'}
    assert all(int(row['num'])==8192**2 for row in rows)
    assert len({full[q]['sha'] for q in ['fp','fp_nd','fp_asym','fp_old','fp_vendor','controlled_fp']})==1
    assert len({full[q]['sha'] for q in ['cast','half_nd','half_pk','half_dev']})==1
    assert len({full[q]['sha'] for q in ['rot','L86','L90']})==3
    print('complete',rep,seed,len(rows))
if __name__=='__main__':
    for arg in sys.argv[2:]:{'capture':collect,'cpu':cpu}[sys.argv[1]](int(arg))
