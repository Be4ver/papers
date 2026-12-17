"""Exploratory retuning after frozen P2. New test inputs and a separate destination."""
from pace import *
from locked import *
from metrics import refpair,score
from accuracy_campaign import put,add_counts
import gc
base=Path('results/batch_tuned')
base.mkdir(exist_ok=True)
altseeds=[4530123,4530169,4530179]
def trials_short(a,k,sh):
    if a==0:
        items=[(128,2,2),(64,4,5),(128,2,0),(64,4,2),(64,2,0),(128,4,5),
               (128,2,4),(64,2,3),(128,2,3),(128,4,3),(256,2,3),(256,2,4)]
        for d,s,style in items:
            if k%d:d=128
            if style==5 and k//d<s-1:style=2
            if style==3 and not sh:style=2
            yield recipe(0,128,128,d,s,0,1,0,style,4096,0)
    else:
        # Interleave ND, block-ND and block-NZ with the same K groups and sharing options.
        for i,(layout,chunk,route) in enumerate([(4,4096,3),(0,4096,0),(0,4096,3),(1,4096,3),
                  (0,8192,3),(1,8192,0),(1,8192,3),(4,8192,3),(0,8192,0),(1,4096,0),(0,8192,3),(1,8192,3)]):
            d=256 if k%256==0 and (i>=8 or a==1 and i==0) else 128
            s=4 if d*128*(4 if a==2 else 2)*4<=262144 else 2
            style=3 if sh else 2
            if i==2:style=0
            yield recipe(a,128,128,d,s,layout,1,0,style,chunk,route+(4 if a==2 and i else 0))
def train(s):
    m,n,k,b,sh=s;seed=4380201
    name='batch_tuned/train_'+caseid(s)
    if Path('results/'+name+'.json').exists():return
    x,y=io(*s,seed)
    c=Lab(x,y,b,sh)
    jobs={f'{q}_{i:02}':z for a,q in enumerate(['fp','cast','rot']) for i,z in enumerate(trials_short(a,k,sh))}
    hashes={}
    for q,z in jobs.items():
        c.poison();one(c,z);v=c.result()
        assert np.isfinite(v).all()
        group=q.split('_')[0]+('_D256' if z['alg']==2 and z['depth']==512 else '')
        h=digest(v)
        assert hashes.setdefault(group,h)==h,(s,q,z)
    stats=paced(c,jobs,7351+k+sh,blocks=(3,3,3,3,3),warm=5,label='batch_training')
    best={q:min((i for i in jobs if i.startswith(q+'_')),key=lambda k:np.median(stats['raw_us'][k])) for q in ['fp','cast','rot']}
    stats.update(m=m,n=n,k=k,batch=b,share=sh,seed=seed,hashes=hashes,best=best)
    save_json(name,stats)
    print('trained',s,best,flush=True)
    c.close()
def run(s,rep):
    m,n,k,b,sh=s;seed=altseeds[rep-1]
    trainpath=base/('train_'+caseid(s)+'.json')
    name='batch_tuned/test_'+caseid(s)+f'_p{rep}'
    if Path('results/'+name+'.json').exists():return
    stats=json.loads(trainpath.read_text())
    x,y=io(*s,seed)
    c=Lab(x,y,b,sh)
    comp=comparison(m,n,k,b,sh,'batch')
    jobs={k:v for k,v in comp.items() if k in ['fp','cast','rot','fp_old','cast_old','rot_old','three','three_old']}
    for q,u in stats['best'].items():
        cfg=stats['configs'][u]
        jobs[q+'_new']=cfg
        if q!='fp':
            jobs[q+'_prepared']=dict(cfg,scope=1)
            jobs[q+'_encoding']=dict(cfg,scope=2)
    h=paced(c,jobs,seed+13*k+sh,label='batch_new')
    h.update(m=m,n=n,k=k,batch=b,share=sh,seed=seed,rep=rep,native=False,sources=[digest(x),digest(y)],
             choice_sha=hashlib.sha256(trainpath.read_bytes()).hexdigest())
    sums={}
    for q,z in jobs.items():
        if z.get('scope')==2:continue
        c.poison();one(c,z);zm=c.result()
        assert np.isfinite(zm).all()
        sums[q]=digest(zm)
    # V1 batch order 8 with group 256 executes Q for all 256 before P.
    # Compare the P2 D=128 path to an explicitly matched V1 reference.
    one(c,dict(comp['rot_old'],group=128))
    sums['rot_old128']=digest(c.result())
    assert sums['rot']==sums['rot_old128']
    if jobs['rot_new']['depth']==512:assert sums['rot_new']==sums['rot_old']
    for prefix in ['fp','cast','rot']:
        if prefix!='rot' or k==128:assert sums[prefix]==sums[prefix+'_old']
        if prefix!='fp':assert sums[prefix+'_new']==sums[prefix+'_prepared']
        if prefix!='rot' or jobs['rot_new']['depth']==256:assert sums[prefix]==sums[prefix+'_new']
    h['hashes']=sums
    save_json(name,h)
    print('tested',s,rep,{q:round(np.median(v),2) for q,v in h['raw_us'].items()},flush=True)
    c.close();gc.collect()
if __name__=='__main__':
    for s in batches:
        if sys.argv[1]=='train':train(s)
        else:run(s,int(sys.argv[1]))
