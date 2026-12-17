"""Recompute P26 statistics and match full output hashes to the primary trial."""
from review_ext import verify_trial,verify_monitor,h,read
from aggregate import *
from locked import variants,seeds
def make():
    root=R/'p26'
    plan=read(root/'plan.json')
    assert plan['seeds']==seeds and plan['blocks']==[492]*3
    assert plan['warm']==10 and plan['shape']==[8192]*3+[1,0]
    controls=['fp','fp_asym','fp_nd','fp_old','fp_vendor']
    checks=pd.read_csv(R/'all_full_reference.csv').query('reference=="full"')
    per=[];audits=[];windows=[];dist=[];groups=defaultdict(list)
    for j,seed in enumerate(seeds,1):
        z=read(root/f'run_{j}.json')
        assert z['plan']==h(root/'plan.json') and z['warm']==10 and z['seed']==seed and z['gap_sec']==0
        assert z['libsha']==lib==h('prebuilt/extended.so') and z['blocks']==plan['blocks']
        assert z['configs']==plan['configs'] and z['device']=='1' and len(z['configs'])==13
        assert z['shuffle']==plan['shuffle'][j-1] and z['rep']==j
        assert z['native_keys']==plan['native']==['half_nd','half_pk','half_dev']
        assert z['sources']==read(R/'formal'/f'device_8192_8192_8192_1_0_p{j}.json')['sources']
        verify_trial(z)
        audit=verify_monitor(z,'p26')
        audits.append(audit)
        obs=pd.read_csv(R/'load'/(audit['monitor']+'.csv'))
        assert obs.pid.eq(z['pid']).all()
        rng=np.random.default_rng(z['shuffle'])
        expected=[str(q) for _ in range(4) for q in rng.permutation(list(z['configs']))]
        assert [v['key'] for v in z['timeline']]==expected
        assert all(a['end']<=b['begin'] for a,b in zip(z['timeline'],z['timeline'][1:]))
        for name,cfg in z['configs'].items():
            mode='half' if name in plan['native'] else 'phase' if name=='rot_s1' else 'device'
            key='rot' if name=='rot_s1' else name
            assert cfg==variants(mode,*plan['shape'])[name]
            assert checks[(checks.seed==seed)&(checks.name==key)].sha.item()==z['post_hash'][name]
            ticks=np.asarray(z['raw_us'][name]).reshape(3,-1)
            assert ticks.shape==(3,492)
            groups[name].append(ticks)
            for turn,slice_ in enumerate(ticks):
                row,=[v for v in z['timeline'] if v['turn']==turn and v['key']==name]
                elapsed=(row['end']-row['begin'])*1e6
                assert elapsed>sum(slice_)*.997
                observations=obs[(obs.unix>=row['begin'])&(obs.unix<row['end'])]
                common=dict(name=name,rep=j,seed=seed,window=turn+1)
                windows.append(dict(**common,**summarize(slice_),first41_us=np.median(slice_[:41]),last41_us=np.median(slice_[-41:]),
                    wall_per_call_us=elapsed/492,event_fraction=sum(slice_)/elapsed,observations=len(observations),
                    freq_obs=observations.mhz.median(),watts_obs=observations.power_w.median(),temp_obs=observations.temp_c.median()))
                for d,s in enumerate(slice_.reshape(12,41)):
                    dist.append(dict(**common,position=d+1,**summarize(s)))
    win=pd.DataFrame(windows)
    assert len(set(row['pid'] for row in audits))==3 and len(win)==117
    for j in (1,2,3,0):
        times={k:np.concatenate(t if j==0 else [t[j-1]]).ravel() for k,t in groups.items()}
        base=min(controls,key=lambda k:np.median(times[k]))
        for name,s in times.items():
            w=win[win.name==name]
            if j:w=w[w.rep==j]
            threshold={'half_nd':4500,'half_pk':4500,'rot':10000,'rot_s1':9000}.get(name,np.nan)
            med=np.median(s);mult=multipliers[plan['configs'][name]['alg']]
            ef=2*8192**3/1e6/med
            per.append(dict(name=name,rep=j,count=len(s),windows=len(w),**summarize(s),
                    fastest_fp=base,fp_median_us=np.median(times[base]),ratio=np.median(times[base])/med,
                    eff_tflops=ef,executed_tflops=ef*mult,
                    first41_us=w.first41_us.median(),last41_us=w.last41_us.median(),
                    window_min_us=w.median_us.min(),window_max_us=w.median_us.max(),
                    wall_per_call_us=w.wall_per_call_us.mean(),threshold_us=threshold,
                    calls_below=(s<threshold).sum() if np.isfinite(threshold) else np.nan,
                    windows_below=(w.median_us<threshold).sum() if np.isfinite(threshold) else np.nan))
    out=pd.DataFrame(per)
    assert out.query('rep==0')['count'].sum()==57564
    save(out,'continuous_summary.csv');save(win,'continuous_windows.csv')
    save(pd.DataFrame(dist),'continuous_bins.csv');save(pd.DataFrame(audits),'continuous_load.csv')
    print('39 full checks, 117 windows, 57564 timed calls')
    print(out.query('rep==0')[['name','median_us','ratio','windows_below','calls_below','wall_per_call_us']].round(4).to_string(index=False))
if __name__=='__main__':make()
