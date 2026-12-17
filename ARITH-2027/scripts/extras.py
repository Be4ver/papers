"""Postprocessing for separate verification cohorts. Timings never pooled across binary or schedule suites."""
from aggregate import *
def pool(source,tag,pattern,groupkey,admit=lambda p:True):
    regs=defaultdict(list)
    paths=sorted((R/source).glob(pattern))
    for path in paths:
        if not admit(path):continue
        z=json.loads(path.read_bytes())
        if 'raw_us' not in z or 'configs' not in z:continue
        n=z['n'];m=z.get('m',n);k=z.get('k',n);b=z.get('batch',1);sh=z.get('share',0);cond=groupkey(path,z)
        for key,g in z['configs'].items():
            v=z['raw_us'][key]
            assert len(v)==sum(z['blocks']) and len(v) in (41,123) and z['warm']>=10
            meta=(cond,m,n,k,b,sh,z.get('fixed',0),z.get('repeat',1),key)
            regs[meta].append((z['rep'],z['pid'],z['libsha'],json.dumps(g,sort_keys=True,separators=(',',':')),v))
    rows=[]
    for (cond,m,n,k,b,sh,fixed,r,key),block in sorted(regs.items()):
        reps,ids,libs,plans,ts=zip(*block)
        assert len(set(reps))==len(set(ids))==len(block)
        assert len(set(libs))==len(set(plans))==1
        obs=np.array(ts)
        med=np.median(obs,axis=1)
        rows.append(dict(suite=tag,condition=cond,m=m,n=n,k=k,batch=b,share=sh,fixed=fixed,repeat=r,name=key,plan=plans[0],libsha=libs[0],
                     processes=len(obs),count=obs.size,proc_min_us=med.min(),proc_max_us=med.max(),**summarize(obs)))
    if not rows:return pd.DataFrame()
    t=pd.DataFrame(rows)
    gr=t.groupby(['condition','m','n','k','batch','share','fixed','repeat'])
    for _,x in gr:
        fp=x[x.name.isin(['fp','fp_s1','fp_nd','fp_asym','fp_old','fp_vendor','fp_new','vendor','fp_tuned','fp_cache','fp_edge','fp_128','fp_16','fp_gemm','fp_matmul','fp_mm','fp_split','fp_front','fp_pair','fp_group','fp_pin','fp_usual','fp_rect','fp_hybrid','fp_serial','fp_mask1','fp_mask3'])]
        fp=fp[fp.plan.apply(lambda g:json.loads(g).get("scope",0) in [0,1,3])]
        if not len(fp):continue
        ref=fp.loc[fp.median_us.idxmin()]
        t.loc[x.index,'baseline']=ref['name']
        t.loc[x.index,'best_fp_us']=ref.median_us
        valid=x.plan.apply(lambda a:json.loads(a).get('scope',0) in [0,1,3])
        t.loc[x.index[valid],'vs_best']=ref.median_us/x.loc[valid,'median_us']
    save(t,tag+'.csv')
    return t
def mains():
    for which in ['p3','p4','p6']:
        t=pool(which,which+'_timings','*.json',lambda p,x:p.stem.rsplit('_',1)[0],lambda p:p.stem.split('_')[-1].isdigit())
        print(which,len(t))
    pool('batch_tuned','batch_tuned_timings','test_*.json',lambda p,x:'tuned')
    pool('p5','p5_timings','formal_*.json',lambda p,x:'fusion')
    pool('p7','p7_timings','formal_*.json',lambda p,x:'local')
    pool('p8','p8_timings','formal_*.json',lambda p,x:'panel')
    pool('p8','cache_timings','square_*_[123].json',lambda p,x:x['condition'])
    pool('p9','guard_times','time*.json',lambda p,x:x['condition'])
    pool('p15','rings_times','*_[123].json',lambda p,x:x['condition'])
    pool('p16','cycle_times','*_[123].json',lambda p,x:x['condition'])
    pool('p13','pair_times','formal_*.json',lambda p,x:'paired')
    pool('loads','load_laws_times','*.json',lambda p,x:x['site']+'_'+x['kind']+'_'+x['condition'],lambda p: p.stem!='protocol')
    pool('p20','matched_times','*_[123].json',lambda p,x:x['condition'])
    # P25 mask2 duplicates the frozen hybrid in both families. Keep it visible,
    # but allow the identical plan to enter the set of controls only once.
    pool('p25','hybrid_times','*_[123].json',lambda p,x:x['condition'])
    pool('p24','term_times','*_[123].json',lambda p,x:x['condition'])
    pool('p23','weight_times','*_[123].json',lambda p,x:x['condition'])
    pool('p22','rect_times','*_[123].json',lambda p,x:x['condition'],lambda p:not p.stem.startswith('grid_'))
    pool('p21','pin_times','*_[123].json',lambda p,x:x['condition'],lambda p:not p.stem.startswith('grid_'))
    pool('p19','tail_times','*_[123].json',lambda p,x:x['condition'],lambda p: not p.stem.startswith(('grid_','trace_')))
    pool('p18','bypass_times','*_[123].json',lambda p,x:x['condition'],lambda p:not p.stem.startswith('grid_'))
    pool('p17','wide_times','*_[123].json',lambda p,x:x['condition'])
    pool('p11','front_times','*_[123].json',lambda p,x:x['condition'])
    pool('p10','vendor_times','*_[123].json',lambda p,x:x['condition'])
    pool('reuse','reuse','run_*.json',lambda p,x:'device')
    pool('transfer','transfer_times','*_p*.json',lambda p,x:'frozen8192')
    pool('edge','edge_times','n*.json',lambda p,x:'edge')
    for kind in ['edge','transfer','batch_ext','local_ext','panel_ext','pair_ext']:
        paths=sorted((R/'accuracy').glob(kind+'_*_scores.csv'))
        if paths:
            data=pd.concat([pd.read_csv(p) for p in paths],ignore_index=True)
            if kind=='transfer':
                # Early raw runs used the maximum sample label on narrow rectangles.
                # Only the stored indices determine their actual coverage.
                data['source_coverage']=data.coverage
                for token in data.idx.dropna().unique():
                    if not token:continue
                    ix=np.load(R/'accuracy/indices'/(token+'.npz'))
                    rows=len(ix['ii']);cols=len(ix['jj'])
                    assert (data.loc[data.idx==token,'num']==rows*cols).all()
                    data.loc[data.idx==token,'coverage']=f'sample{rows}x{cols}'
            save(data,kind+'_accuracy.csv')
def thermal():
    points=[]
    files=[]
    for f in (R/'load').glob('*.csv'):
        if not f.name.startswith(('f_','phase_gap')):continue
        z=pd.read_csv(f)
        if z.empty:continue
        files.append(z.assign(tag=f.stem))
    df=pd.concat(files,ignore_index=True)
    for f in sorted((R/'formal').glob('*.json')):
        z=json.loads(f.read_bytes())
        start,end=z['timeline'][0]['begin'],z['timeline'][-1]['end']
        piece=df[(df.pid==z['pid'])&(df.unix>=start)&(df.unix<=end)].copy()
        if len(piece)==0:continue
        # Only coarse time bins can be associated with a mode. Never attribute a sample to one kernel.
        piece=piece.assign(m=z['m'],n=z['n'],k=z['k'],condition=z['condition'],rep=z['rep'],manifest=f.name)
        points.append(piece)
    t=pd.concat(points,ignore_index=True)
    save(t,'load_points.csv')
    busy=t[t.core_pct>0].copy()
    busy['below']=busy.mhz<1800
    g=busy.groupby(['m','n','k','condition'],as_index=False).agg(samples=('mhz','size'),below=('below','sum'),mhz_min=('mhz','min'),
        mhz_med=('mhz','median'),mhz_max=('mhz','max'),power_med=('power_w','median'),power_max=('power_w','max'),
        temp_max=('temp_c','max'),core_med=('core_pct','median'),hbm_bw_med=('hbm_bw_pct','median'),hbm_bw_max=('hbm_bw_pct','max'))
    save(g,'load_by_mode.csv')
def anchor():
    d=pd.read_csv(R/'performance.csv')
    t=pd.read_csv(R/'paper_full.csv')
    v=d[(d.m==8192)&(d.k==8192)&(d.condition.isin(['device','half','fixed']))].copy()
    v['method']=np.where(v.condition=='fixed','controlled_'+v.name,v.name)
    for label,ref in [('full','original'),('half','rounded')]:
        e=t[t.reference==label][['name','rf','fail3','fail4','fail5','max_rel','max_abs','p99','p999','component','nonfinite','amplification']].copy()
        e.columns=['method']+[ref+'_'+s for s in list(e)[1:]]
        v=v.merge(e,on='method',how='left',validate='one_to_one')
    save(v,'anchor.csv')
def batch_check():
    if not (R/'batch.csv').exists():return
    t=pd.read_csv(R/'batch.csv')
    good=t[t.reference=='full'].pivot(index=['k','share','seed'],columns='name',values='sha_gemm')
    assert (good.fp==good.fp_old).all() and (good.cast==good.cast_old).all()
    for q in ['half_nd','half_dev','half_pk']:assert (good[q]==good.cast).all()
    print('batch full hashes, expected different order counts',len(good),(good.rot!=good.rot_old).sum(),(good.three!=good.three_old).sum())
if __name__=='__main__':
    mains();thermal();anchor();batch_check()
