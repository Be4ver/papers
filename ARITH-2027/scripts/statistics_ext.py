"""Post-process independent suites. The primary run never changes when these suites are added."""
from extras import pool
from aggregate import *
import math
def exact_pairs():
    rows=[]
    for f in sorted((R/'p6').glob('allpairs_*.csv')):
        z=pd.read_csv(f)
        for key,t in z.groupby('name'):
            if len(t)!=64:continue
            assert not t.duplicated(['row','col']).any() and t.num.sum()==63488**2
            assert sorted(t.row.unique())==list(range(0,63488,3968)) and sorted(t.col.unique())==list(range(0,63488,15872))
            assert (t.num==3968*15872).all()
            rows.append(dict(name=key,numerical_mismatch=t.mismatches.sum(),zero_sign_only=t.bitdiff.sum()-t.mismatches.sum(),
                        bit_mismatch=t.bitdiff.sum(),nonfinite=t.nonfinite.sum(),num=t.num.sum(),
                        exact_fraction=1.-t.mismatches.sum()/t.num.sum(),max_error=t.max_error.max(),
                        ref_fingerprint=sha256(''.join(t.sort_values(['row','col']).ref).encode()).hexdigest(),
                        source=f.as_posix()))
    if rows:
        q=pd.DataFrame(rows)
        assert q.ref_fingerprint.nunique()==1
        assert q.nonfinite.sum()==0 and q.name.nunique()==len(q)
        save(q,'scalar_pairs.csv')
        print('Pairs',q[['name','numerical_mismatch','zero_sign_only']].to_string(index=False))
    f=R/'p6/numerical.csv'
    if f.exists():
        v=pd.read_csv(f)
        if (f.parent/'refined_numerical.csv').exists():v=pd.concat([v,pd.read_csv(f.parent/'refined_numerical.csv')],ignore_index=True)
        a=v.groupby(['kind','name'],as_index=False).agg(rf=('rf','median'),worst=('rf','max'),fail4=('fail4','median'),
                    factor=('amplification','median'),nonfinite=('nonfinite','sum'),p999=('p999','median'),max_abs=('max_abs','max'))
        save(a,'dyadic.csv')
def target():
    f=R/'target/plan.json'
    if not f.exists():return
    t=pool('target','target_times','*_p*.json',lambda p,x:x['kind'])
    plan=json.loads(f.read_bytes())
    if not len(t) or (t.processes!=3).any() or len(t)!=sum(len(a) for a in plan['configs'].values())*len(plan['kinds']):return
    checks=[]
    paths=sorted((R/'accuracy').glob('target_*_scores.csv'))
    if len(paths)!=len(plan['kinds'])*len(plan['dims'])*len(plan['seeds']):return
    for g in paths:
        jj=R/'target'/(g.stem[7:-7]+'.json')
        z=json.loads(jj.read_bytes())
        assert z['frozen_sha256']==sha256(f.read_bytes()).hexdigest()
        w=pd.read_csv(g)
        assert set(w.name)==set(z['configs']) and all(w.seed==z['seed'])
        assert (w.source_sha_a==z['sources'][0]).all() and (w.source_sha_b==z['sources'][1]).all()
        assert w.num.min()==w.num.max()==z['m']*z['n']
        checks.append(w)
    w=pd.concat(checks,ignore_index=True)
    save(w,'target_accuracy.csv')
    dims=['kind','m','n','k','name']
    v=w.groupby(dims,as_index=False).agg(worst_rf=('rf','max'),median_rf=('rf','median'),worst_factor=('amplification','max'),
        med_factor=('amplification','median'),nonfinite=('nonfinite','sum'),max_fail4=('fail4','max'),max_abs=('max_abs','max'),
        max_component=('component','max'),cancel=('cancel_f','median'),seeds=('seed','nunique'))
    assert (v.seeds==3).all()
    table=t.rename(columns={'condition':'kind'}).merge(v,on=dims,how='inner',validate='one_to_one')
    assert len(table)==len(t)
    save(table,'target_methods.csv')
    control={'abs_rf':'worst_rf','fp_factor':'worst_factor','frac_at_1e_4':'max_fail4'}
    rows=[]
    for group,q in table.groupby(dims[:-1]):
        q=q.sort_values('median_us')
        for crit,limits in plan['criteria'].items():
            for limit in limits:
                valid=q[(q.nonfinite==0)&(q[control[crit]]<=limit)]
                normal=q.iloc[0].best_fp_us
                fp=valid[valid.name.str.startswith('fp')]
                mix=valid[~valid.name.str.startswith('fp')]
                dual=valid[valid.name.isin(['rot','L86','L90','rot_guard','w64'])]
                data={**dict(zip(dims,group)), 'criterion':crit,'limit':limit,
                     'eligible':len(valid),'all_eligible':' '.join(valid.name),'baseline':q.iloc[0].baseline,'best_fp_us':normal}
                for h,sub in [('winner',valid),('fp',fp),('mixed',mix),('dual',dual),('rot',valid[valid.name=='rot'])]:
                    data[h]='none'
                    if len(sub):
                        r=sub.iloc[0]
                        data[h]=r['name']
                        data[h+'_time_us']=r.median_us
                        data[h+'_rf']=r.worst_rf
                        if len(fp):data[h+'_speed']=fp.iloc[0].median_us/r.median_us
                rows.append(data)
    winners=pd.DataFrame(rows)
    save(winners,'target_decisions.csv')
    print('targets',len(winners),'no pass',sum(winners.winner=='none'))
def cluster():
    plan=R/'cohort/plan.json'
    if not plan.exists():return
    cfg=json.loads(plan.read_bytes())
    if len(list(plan.parent.glob('*_*.json')))!=3*len(cfg['seeds']):return
    frames=[];stats=[]
    count=10000
    for mode in ['device','native','phase']:
        raw=[]
        pids=set()
        for j in range(1,len(cfg['seeds'])+1):
            path=plan.parent/(mode+f'_{j:02}.json')
            z=json.loads(path.read_bytes())
            assert z['seed']==cfg['seeds'][j-1] and z['configs']==cfg[mode] and z['libsha']==lib
            assert z['experiment_sha']==sha256(plan.read_bytes()).hexdigest() and z['pid'] not in pids
            pids.add(z['pid'])
            assert z['warm']>=10 and z['blocks']==[3]*13+[2]
            assert all(sorted(b['key'] for b in z['timeline'] if b['turn']==it)==sorted(cfg[mode]) for it in range(-1,14))
            raw.append(z['raw_us'])
        keys=list(cfg[mode])
        data=np.stack([np.array([t[q] for t in raw]) for q in keys])
        assert data.shape==(len(keys),15,41)
        n=data.shape[1]
        seed=427271
        picks=np.random.default_rng(seed).integers(n,size=(count,n))
        isfp=[i for i,key in enumerate(keys) if cfg[mode][key]['alg'] in (-1,0)]
        md=np.median(data,axis=2)
        probs=[]
        for v in data:
            # All calls belonging to a selected process travel together.
            probs.append(np.concatenate([np.median(v[ix].reshape(len(ix),-1),axis=1) for ix in np.array_split(picks,20)]))
        pr=np.stack(probs)
        if isfp:
            bootbase=pr[isfp].min(axis=0)
            medbase=md[isfp].min(axis=0)
            obsbase=min(np.median(data[q]) for q in isfp)
        # With n=15 the 4th and 12th ordered observations cover the population median with >=96.48% probability for iid clusters.
        order=4
        coverage=1-2*sum(math.comb(n,i) for i in range(order))/2**n
        for i,key in enumerate(keys):
            row=dict(condition=mode,name=key,processes=n,count=n*41,resamples=count,resampling_seed=seed,**summarize(data[i]))
            row['boot_us025'],row['boot_us975']=np.quantile(pr[i],[.025,.975])
            use=isfp and not key.endswith('_s2')
            if use:
                row['pooled_ratio']=obsbase/row['median_us']
                row['boot_ratio025'],row['boot_ratio975']=np.quantile(bootbase/pr[i],[.025,.975])
                v=np.sort(medbase/md[i])
                row.update(proc_ratio_min=v[0],proc_ratio_max=v[-1],proc_ratio_med=np.median(v),sign_lower=v[order-1],sign_upper=v[-order],sign_coverage=coverage)
            stats.append(row)
            for j in range(n):
                frames.append(dict(condition=mode,name=key,rep=j+1,seed=cfg['seeds'][j],ratio=medbase[j]/md[i,j] if use else np.nan,
                                   **summarize(data[i,j])))
    save(pd.DataFrame(stats),'cohort_summary.csv');save(pd.DataFrame(frames),'cohort_details.csv')
    print('process resampling',len(stats))
def workspaces():
    # Minimum auxiliary storage of each reported code layout. Excludes the three external arguments and allocator alignment.
    t=pd.read_csv(R/'performance.csv')
    p=t[(t.m==8192)&(t.k==8192)&t.condition.isin(['device','half'])].copy()
    rows=[]
    for x in p.itertuples():
        g=json.loads(x.plan)
        if g.get('legacy') or x.alg<0 or x.scope!=0:continue
        full=(x.m*x.k+x.k*x.n)*4
        ext=full//2 if x.native else full
        code=(0 if g['layout']==0 else ext) if x.native or x.alg==0 else full//2 if x.alg==1 else full
        if x.alg in (4,5):code=full*3//4
        partial=x.m*x.n*4 if x.alg>=6 else 0
        table=4096 if g.get('protect') else 0
        fixed=ext+table+partial
        rows.append(dict(name=x.name,argument_bytes=ext+x.m*x.n*4,encoded_bytes=code,partial_bytes=partial,table_bytes=table,
            logical_workspace=code+partial+table,reserved_for_single_config=fixed,reserved_overhead=fixed-code-partial-table))
    save(pd.DataFrame(rows),'workspace.csv')
if __name__=='__main__':
    exact_pairs();workspaces();target();cluster()
