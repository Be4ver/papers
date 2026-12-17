"""Offline supplemental tables. No device imports, data fabrication or extrapolation."""
from aggregate import *
def csvs(parent,pattern):
    fs=sorted((R/parent).glob(pattern))
    return pd.concat([pd.read_csv(p) for p in fs],ignore_index=True) if fs else pd.DataFrame()
def subset():
    t=csvs('p6','subset_*.csv')
    if not len(t):return
    assert not t.duplicated(['name','kind','k','seed']).any() and (t.num==t.m*t.n).all()
    save(t,'subset_words.csv')
    u=t.groupby(['name','kind','k'],as_index=False).agg(seeds=('seed','nunique'),rf=('rf','median'),max_rf=('rf','max'),
          enc=('enc','median'),red=('red','median'),nonfinite=('nonfinite','sum'),fail4=('fail4','median'),amplification=('amplification','median'))
    save(u,'subset_summary.csv')
def protect():
    u=csvs('p9','accuracy*.csv')
    if not len(u):return
    assert len(u)==3*11*9
    v=u[u.byte_equal.notna()]
    assert len(v)==99 and v.byte_equal.min()==1 and v.verified_words.sum()==207618048
    for r in v.itertuples():
        if r.name=='outer':continue
        g=np.array(json.loads(r.left))+np.array(json.loads(r.right))
        assert (g==r.S).all()
        if r.name=='kinverse':assert r.S==0
    save(u,'guard_accuracy.csv')
    t=u.groupby(['kind','name'],as_index=False).agg(rf=('rf','median'),worst=('rf','max'),amp=('amplification','median'),
       cancellation=('cancel_f','median'),nf=('nonfinite','sum'),max_abs=('max_abs','max'),infeasible=('bad','max'),
       max_fail4=('fail4','max'),component=('component','max'),subnormal_max=('code_sub','max'),zero_max=('code_zero','max'))
    save(t,'guard_summary.csv')
def vendor():
    v=csvs('p10','precmap*.csv');p=R/'p10/probe.csv'
    if not p.exists() or v.empty or v.rep.nunique()!=3:return
    z=pd.read_csv(p)
    save(v,'vendor_map_details.csv')
    a=['m','n','k','name']
    q=v.groupby(a,as_index=False).agg(reps=('rep','size'),samples=('num','sum'),rf=('rf','median'),max_rf=('rf','max'),
         all_finite=('all_finite','sum'),all_num=('all_num','sum'),fraction_half=('as_half_fraction','median'),exact_hash=('matching_nd','min'))
    assert (q.reps==3).all()
    t=q.merge(z[z.native][a+['expected','observed','correct','num','to_one']],on=a,validate='1:1')
    assert len(q)==len(t) and (z[~z.native]['correct']==z[~z.native]['num']).all()
    t['retained']=(t.correct==t.num)&(t.max_rf<1e-5)&(t.all_finite==t.all_num)
    save(t,'vendor_precision.csv')
    print('Vendor',t[t.name=='half_vendor'].groupby('retained').size().to_dict())
def summary_target():
    p=R/'target_decisions.csv'
    if not p.exists():return
    t=pd.read_csv(p)
    result=[]
    for (crit,limit),y in t.groupby(['criterion','limit']):
        rot=y.rot!='none'
        fixed=y.winner=='rot'
        family=y.winner.isin(['rot','L86','L90','rot_guard'])
        result.append(dict(criterion=crit,limit=limit,total=len(y),eligible=(y.winner!='none').sum(),unmet=(y.winner=='none').sum(),
            fp_eligible=(y.fp!='none').sum(),rot_eligible=rot.sum(),rot_faster=(y.rot_speed>1).sum(),rot_min=fixed.sum(),
            rotation_min=family.sum(),two_products_min=(family|(y.winner=='w64')|y.winner.isin(['onlyA','onlyB'])).sum(),
            max_rot_speed=y.rot_speed.max(),median_rot_speed=y.rot_speed.median() if y.rot_speed.notna().any() else np.nan))
    save(pd.DataFrame(result),'target_summary.csv')
    # Additional sensitivity to choice of denominator. The preregistered factor uses
    # the P2 custom FP32 error, the following uses the fastest implementation per shape/law.
    v=pd.read_csv(R/'target_methods.csv')
    a=pd.read_csv(R/'target_accuracy.csv')
    g=['m','n','k','kind'];ks=g+['seed']
    bases=v[v.name==v.baseline][g+['name']].drop_duplicates()
    ref=a.merge(bases,on=g+['name'],validate='many_to_one')
    assert not ref.duplicated(ks).any()
    alt=a.merge(ref[ks+['norm','name']].rename(columns={'norm':'best_norm','name':'best_fp'}),on=ks,validate='many_to_one')
    alt['factor_best']=alt.norm/alt.best_norm
    z=alt.groupby(g+['best_fp','name'],as_index=False).agg(factor_best=('factor_best','max'),factor_custom=('amplification','max'))
    save(z,'target_factor_check.csv')
def front():
    f=R/'p11/check_large.json'
    if not f.exists():return
    log=[]
    for v in json.loads(f.read_bytes()):
        trace=np.array(v['trace'])
        assert len(trace)==60 and np.min(trace[:,0])>0
        row=dict(name=v['name'],stripe=v['plan']['stripe'],cols=v['plan']['cols'],mode=v['plan']['pa'],sha=v['sha'])
        for q,r in [('vector',trace[:40]),('cube',trace[40:])]:
            row[q+'_wait_fraction']=np.median(r[:,1]/r[:,0])
            row[q+'_first_fraction']=np.median(r[:,2]/r[:,0])
            row[q+'_balance']=np.mean(r[:,0])/np.max(r[:,0])
        log.append(row)
    save(pd.DataFrame(log),'front_trace.csv')
def thermal_ext():
    frames=[]
    for root in ('p8','p11','cohort','p10','loads'):
        valid=('.json',)
        for f in sorted((R/root).glob('*.json')):
            if not f.name.endswith(valid) or f.name.startswith(('grid','check','policy','jobs','plan')):continue
            z=json.loads(f.read_bytes())
            if 'timeline' not in z or not z['timeline']:continue
            frames.append(dict(f=f.as_posix(),root=root,n=z.get('n'),mode=z['condition'],rep=z.get('rep'),
                               pid=z['pid'],t0=z['timeline'][0]['begin'],t1=z['timeline'][-1]['end']))
    if not frames:return
    all_samples=csvs('load','*.csv')
    points=[]
    for v in frames:
        x=all_samples[(all_samples.pid==v['pid'])&(all_samples.unix>=v['t0'])&(all_samples.unix<=v['t1'])]
        if len(x):points.append(x.assign(**v))
    if not points:return
    z=pd.concat(points,ignore_index=True)
    save(z,'supplement_samples.csv')
    z=z[z.core_pct>0]
    s=z.groupby(['root','n','mode'],as_index=False).agg(samples=('unix','size'),m_mhz=('mhz','median'),min_mhz=('mhz','min'),
         below=('mhz',lambda t:(t<1800).sum()),temp_max=('temp_c','max'),power_med=('power_w','median'),max_hbm_pct=('hbm_bw_pct','max'))
    save(s,'supplement_thermal.csv')
if __name__=='__main__':
    for fn in (subset,protect,vendor,summary_target,front,thermal_ext):fn()
