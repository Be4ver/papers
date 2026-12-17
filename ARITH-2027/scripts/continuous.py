"""P26. Block-interleaved sustained calls, measured after the original trials.
Freeze once, then start three separate processes. No parameter fitting."""
from pace import *
from locked import *
out=Path('results/p26')
def plan():
    shape=(8192,8192,8192,1,0)
    pieces={'device':['fp','fp_nd','fp_asym','fp_vendor','fp_old','rot','cast','three','L86'],
            'phase':['rot_s1'],'half':['half_nd','half_pk','half_dev']}
    cfg={j:variants(key,*shape)[j] for key,js in pieces.items() for j in js}
    return dict(shape=list(shape),seeds=seeds,configs=cfg,native=pieces['half'],blocks=[492]*3,warm=10,
                units='us',gap=0,shuffle=[2673001,2673002,2673003],
                primary='Pooled median per plan. Minimum of five FP32 medians over all three processes for full-device ratios.',
                sensitivity='Report each process, first and last 41 of each window, host-bracket throughput including setup and synchronization. No frequency normalization.',
                check='Output hashes by rerunning each frozen plan once outside all timing windows on the identical inputs.')
def run(rep):
    out.mkdir(exist_ok=True)
    f=out/'plan.json'
    if rep==0:
        if not f.exists():f.write_text(json.dumps(plan(),indent=1))
        assert json.loads(f.read_text())==plan()
        print(digest(f.read_bytes()))
        return
    z=json.loads(f.read_text())
    assert z==plan() and rep in (1,2,3)
    name=f'run_{rep}'
    assert not (out/(name+'.json')).exists()
    seed=z['seeds'][rep-1]
    a,b=io(*z['shape'],seed)
    c=Lab(a,b)
    h=Lab(a,b,native=True)
    jobs=z['configs']
    cases={q:(h if q in z['native'] else c) for q in jobs}
    data=paced(cases,jobs,z['shuffle'][rep-1],blocks=z['blocks'],warm=z['warm'],label='homogeneous')
    data.update(m=8192,n=8192,k=8192,batch=1,share=0,seed=seed,native_keys=z['native'],rep=rep,
                sources=[digest(a),digest(b)],plan=digest(f.read_bytes()),post_hash={})
    show(name,data)
    for q,g in jobs.items():
        v=cases[q]
        v.poison()
        one(v,g)
        data['post_hash'][q]=digest(v.get(2,(8192,8192)))
    save_json('p26/'+name,data)
    c.close()
    h.close()
if __name__=='__main__':run(int(sys.argv[1]))
