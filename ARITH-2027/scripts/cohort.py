"""Independent repeated-process validation for the fixed 8192 recipes.
Each group is a whole new process including its own warm-up. No clock changes.
"""
from pace import *
from locked import *
import gc
out=Path('results/cohort');out.mkdir(exist_ok=True)
def plan():
    # New independent seeds. Distinct from the P2, P3-6 and all grid searches.
    shape=(8192,8192,8192,1,0)
    cfg=variants('device',*shape)
    half=variants('half',*shape)
    return dict(shape=list(shape),seeds=np.random.default_rng(2026121607).integers(8000001,8900000,size=15).tolist(),
        device={q:cfg[q] for q in ['fp','fp_old','fp_nd','fp_vendor','fp_asym','rot_old','cast','rot','L86','three','onlyA','onlyB','w64','scaled','adaptive','rot_wave']},
        native={q:half[q] for q in ['half_nd','half_pk','half_dev','half_prepare']},
        phase={q:variants('phase',*shape)[q] for q in ['fp_s1','rot_s1','rot_s2','cast_s1','three_s1']},
        statistic='min of native FP32 pooled medians / mixed pooled median. Resample whole processes with replacement. Re-select the baseline within each resample.',
        additional='Nonparametric sign interval on the median of per-process speedups. No individual calls treated as independent replicates.')
def run(rep):
    h=out/'plan.json'
    if not rep:
        if not h.exists():h.write_text(json.dumps(plan(),indent=1))
        print(hashlib.sha256(h.read_bytes()).hexdigest())
        return
    z=json.loads(h.read_text())
    assert z==plan()
    seed=z['seeds'][rep-1];shape=z['shape']
    a,b=io(*shape,seed)
    names=['device','native','phase']
    orders=list(itertools.permutations(names))
    for mode in orders[(rep-1)%6]:
        f=f'{mode}_{rep:02}'
        if (out/(f+'.json')).exists():continue
        c=Lab(a,b,native=mode=='native')
        data=paced(c,z[mode],seed+3077*names.index(mode),label=mode)
        data.update(m=8192,n=8192,k=8192,batch=1,share=0,seed=seed,native=mode=='native',rep=rep,
                    sources=[digest(a),digest(b)],experiment_sha=hashlib.sha256(h.read_bytes()).hexdigest())
        save_json('cohort/'+f,data)
        show(f,data);c.close()
if __name__=='__main__':run(int(sys.argv[1]))
