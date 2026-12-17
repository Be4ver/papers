"""P12. Distribution sensitivity of latency and accuracy at fixed shape and plan.
The primary normal trial is retained. The second device, if used, is disjoint."""
from pace import *
from locked import *
from accuracy_campaign import generate,indices,add_counts
from metrics import refpair,score
from pathlib import Path
import gc
out=Path('results/loads')
def design():
    shape=(8192,8192,8192,1,0)
    sets={}
    for group,names in {
        'device':['fp','fp_old','fp_nd','fp_vendor','fp_asym','cast','rot','L86','three','w64','scaled','adaptive','onlyA','onlyB'],
        'half':['half_nd','half_pk','half_prepare','half_dev','half_vendor'],
        'phase':['fp_s1','rot_s1','rot_s2','cast_s1','cast_s2','three_s1']
    }.items():
        cfg=variants(group,*shape)
        sets[group]={q:cfg[q] for q in names}
    laws=['normal','chol','signed','half','narrow','sparse','cancel','mag-6']
    rng=np.random.default_rng(202612163)
    trials=[]
    for p in range(3):
        for idx in rng.permutation(len(laws)).tolist():
            trials.append(dict(kind=laws[idx],seed=int(rng.integers(9500000,13500000)),rep=p+1,
                   order=rng.permutation(['device','half','phase']).tolist(),index=len(trials)+1))
    return dict(trials=trials,sets=sets,shape=list(shape),units='microseconds',
        accuracy='256 rows by 256 columns sampled without replacement including endpoints, full K, full-output SHA256. Integer dot then binary64 rounding on cancel, binary64 BLAS otherwise',
        time='separate warmups, 41 device event observations, random 3-call blocks, no inserted pauses',
        secondary='a second physical device repeats identical inputs at the same frozen plans for normal and chol only')
def plan():
    out.mkdir(exist_ok=True,parents=True)
    f=out/'protocol.json';v=design()
    if not f.exists():f.write_text(json.dumps(v,indent=1))
    assert json.loads(f.read_bytes())==v
    return v,digest(f.read_bytes())
def references(x,y,stride,law,seed):
    ii,jj=stride
    a,b=x[ii],y[:,jj]
    result=[];audit=[]
    for label,u,v in [('full',a,b),('half',a.astype('e').astype('f'),b.astype('e').astype('f'))]:
        ref,den=refpair(u,v)
        if law=='cancel':
            from integer_reference import exact_reference
            exact,metadata=exact_reference(u,v)
            assert np.all(exact[:,jj>=4096]==0) and np.any(exact)
            audit.append(dict(seed=seed,reference=label,blas=digest(ref),exact=digest(exact),
                zeros=int(np.sum(exact==0)),blas_zeros=int(np.sum(ref==0)),
                gap=float(np.linalg.norm(exact-ref)/np.linalg.norm(exact)),details=metadata))
            ref=exact
        result.extend((ref,den))
    if audit:
        with (out/f'exact_{law}_{seed}.txt').open('w') as f:json.dump(audit,f,indent=1)
    return result
def check(c,refs,cfg,stride,qset,meta,previous):
    ii,jj=stride
    ref,den,rh,dh=refs
    rows=[]
    for name,g in cfg.items():
        if g.get('scope')==2:continue
        c.poison();one(c,g);z=c.result()
        h=digest(z);v=z[np.ix_(ii,jj)]
        del z
        previous[name]=h
        detail=dict(**meta,name=name,shape=8192,sha=h,coverage='sample_256x256',num_all=8192**2,plan=json.dumps(g))
        rows.append(dict(**detail,reference='full',**add_counts(score(v,ref,den,ii,jj),v)))
        if qset=='half' or name in ['cast','cast_s1']:
            rows.append(dict(**detail,reference='half',**add_counts(score(v,rh,dh,ii,jj),v)))
    return rows
def run(z,planhash,settings,site):
    assert site in ['primary','secondary']
    if site=='secondary':assert z['kind'] in ['normal','chol']
    seed=z['seed'];law=z['kind'];rep=z['rep']
    label=f'{site}_{law}_p{rep}'
    f=out/(label+'_scores.csv')
    if f.exists():raise FileExistsError(f)
    x,y=generate(law,8192,seed)
    stride=indices(8192,seed+555),indices(8192,seed+881)
    np.savez(out/(label+'_indices.npz'),ii=stride[0],jj=stride[1])
    inputs=[digest(x),digest(y)]
    refs=references(x,y,stride,law,seed)
    allrows=[];hashes={}
    for j,mode in enumerate(z['order']):
        cfg=settings[mode]
        c=Lab(x,y,native=mode=='half')
        result=paced(c,cfg,seed+257*j,label=mode)
        result.update(m=8192,n=8192,k=8192,batch=1,share=0,seed=seed,native=c.native,rep=rep,
                site=site,kind=law,physical=int(os.getenv('LAB_PHYSICAL','7')),sources=inputs,protocol=planhash)
        tag='loads/'+label+'_'+mode
        show(tag,result);save_json(tag,result)
        meta=dict(site=site,kind=law,seed=seed,rep=rep,mode=mode,source_a=inputs[0],source_b=inputs[1],protocol=planhash)
        allrows.extend(check(c,refs,cfg,stride,mode,meta,hashes))
        c.close();gc.collect()
    for group in [['fp','fp_vendor','fp_old','fp_nd','fp_asym','fp_s1'],
                  ['cast','cast_s1','half_nd','half_pk','half_dev'],['rot','rot_s1'],['three','three_s1']]:
        assert len({hashes[q] for q in group})==1,(law,group,hashes)
    baseline=next(row['norm'] for row in allrows if row['name']=='fp')
    for row in allrows:
        row['amplification']=row['norm']/baseline if row['reference']=='full' and baseline else ''
    with f.open('w',newline='') as g:
        w=csv.DictWriter(g,allrows[0]);w.writeheader();w.writerows(allrows)
    print('OK',site,law,seed,len(allrows),flush=True)
if __name__=='__main__':
    data,h=plan()
    if sys.argv[1]=='freeze':
        print(h,[(t['index'],t['kind']) for t in data['trials']])
    else:
        t=data['trials'][int(sys.argv[1])-1]
        run(t,h,data['sets'],sys.argv[2])
