"""No NPU dependency. Build aligned performance and numerical tables from saved runs."""
from pathlib import Path
from collections import defaultdict
from hashlib import sha256
import csv,json,sys
import numpy as np
import pandas as pd
R=Path('results')
S='m n k batch share'.split()
multipliers={-2:1,-1:1,0:1,1:1,2:2,3:3,4:2,5:2,6:2,7:3}
lib='8f27836cf75db8e45e9b31c5dd7770efab759e81f0f46de5ef477877ee8ba232'
def summarize(raw):
    t=np.asarray(raw,dtype='d')
    assert np.all(np.isfinite(t)) and t.min()>0
    p10,med,p90=np.percentile(t,[10,50,90])
    return dict(min_us=t.min(),median_us=med,mean_us=t.mean(),p10_us=p10,p90_us=p90,sd_us=t.std(ddof=1))
def save(x,file):
    x.to_csv(R/file,index=False,float_format='%.15g',lineterminator='\n')
def build():
    runs=[];groups=defaultdict(list)
    src={}
    for path in sorted((R/'formal').glob('*.json')):
        z=json.loads(path.read_bytes())
        shape=tuple(z[k] for k in S);mode=z['condition']
        assert z['warm']>=10 and sum(z['blocks'])>=41
        assert z['libsha']==lib
        assert mode.startswith('half')==z['native']
        assert z['gap_sec']==(.016 if 'gap' in mode else 0.)
        for tr in range(-1,len(z['blocks'])):
            assert sorted(i['key'] for i in z['timeline'] if i['turn']==tr)==sorted(z['configs'])
        assert src.setdefault(shape+(z['seed'],),z['sources'])==z['sources']
        for key,g in z['configs'].items():
            raw=z['raw_us'][key]
            assert len(raw)==sum(z['blocks'])
            plan=json.dumps(g,sort_keys=True,separators=(',',':'))
            scope=g.get('scope',0);alg=g['alg']
            row=dict(**dict(zip(S,shape)),condition=mode,name=key,native=z['native'],alg=alg,scope=scope,plan=plan,
                     rep=z['rep'],pid=z['pid'],seed=z['seed'],count=len(raw),warm=z['warm'],gap_ms=1000*z['gap_sec'],
                     path=path.as_posix(),**summarize(raw))
            groups[shape+(mode,key)].append((row,raw))
            runs.append(row)
    save(pd.DataFrame(runs),'processes.csv')
    rows=[];rawmap={}
    for uid,items in sorted(groups.items()):
        assert len({w['plan'] for w,_ in items})==1
        assert len({w['rep'] for w,_ in items})==len(items)
        assert len({w['pid'] for w,_ in items})==len(items)
        raw=np.array([obs for w,obs in items])
        rawmap[uid]=raw
        med=np.median(raw,axis=1)
        u=items[0][0]
        r={k:v for k,v in u.items() if k not in ['rep','pid','seed','path']}
        r.update(summarize(raw))
        r.update(processes=len(med),count=raw.size,proc_min_us=med.min(),proc_max_us=med.max(),
                 proc_median_us=np.median(med),proc_cv=np.std(med)/np.mean(med))
        if r['scope'] in (0,1,3,4):
            work=2*r['m']*r['n']*r['k']*r['batch']
            multiplier=multipliers[r['alg']]
            r.update(effective_ops=work,cube_ops=work*multiplier,effective_TF=work*1e-6/r['median_us'],
                     cube_TF=work*multiplier*1e-6/r['median_us'],
                     peak_fraction=work*multiplier*1e-6/r['median_us']/(73.728 if r['alg'] in (0,-1) else 294.912))
        r.update(eligible=r['alg']!=-2 and r['scope'] in (0,1,3))
        rows.append(r)
    df=pd.DataFrame(rows)
    # A vendor half-input plan must preserve extra bits in the actual tested shape.
    if (R/'vendor_precision.csv').exists():
        e=pd.read_csv(R/'vendor_precision.csv')
        ok=e[(e.name=='half_vendor')&e.retained]
        for x in ok.itertuples():
            mask=(df.m==x.m)&(df.n==x.n)&(df.k==x.k)&(df.alg==-2)
            df.loc[mask,'eligible']=True
    save(df,'performance.csv')
    # The denominator is held constant across an algorithm comparison. The old self kernel is eligible.
    compare=[]
    for group,sub in df.groupby(S+['condition']):
        shape=group[:5];mode=group[-1]
        if mode.startswith('half'):continue
        sub=sub.set_index('name')
        if mode in ('phase','phase_gap'):
            if 'fp_s1' not in sub.index:continue
            sub=sub[sub.scope==1].copy()
        good=sub[(sub.alg.isin([-1,0]))&sub.eligible]
        selfs=good.loc[[key for key in ('fp','fp_nd','fp_asym','fp_s1') if key in good.index]]
        if len(selfs)==0:continue
        selfkey=selfs.median_us.idxmin()
        baseline=good.median_us.idxmin()
        base=good.at[baseline,'median_us']
        for name,row in sub.iterrows():
            if not row.eligible:continue
            t=row.median_us
            rp={k:base/t for k in ['vs_best']}
            for col,key in [('old','fp_old'),('self',selfkey),('vendor','fp_vendor'),('tuned','fp')]:
                if key in good.index:rp['vs_'+col]=good.at[key,'median_us']/t
            raw=rawmap[shape+(mode,name)]
            rfp=np.stack([np.median(rawmap[shape+(mode,q)],axis=1) for q in good.index])
            byproc=rfp.min(axis=0)/np.median(raw,axis=1)
            three='three_s1' if mode.startswith('phase') else 'three'
            compare.append(dict(**dict(zip(S,shape)),condition=mode,name=name,baseline=baseline,self_best=selfkey,
                         baseline_us=base,median_us=t,**rp,process_low=byproc.min(),process_high=byproc.max(),
                         saving_vs_three=1-t/sub.at[three,'median_us'] if three in sub.index else np.nan))
    sp=pd.DataFrame(compare)
    save(sp,'speedup.csv')
    # Sensitivity to replacement of entire process/seed pairs and then randomization rounds.
    # Kept separate from raw p10/p90 and from between-process observed ranges.
    boot=[]
    for mode in ['device','gap','phase','phase_gap','half','half_gap','host','half_host','fixed']:
        group=(8192,8192,8192,1,0,mode)
        tmp={u[-1]:v for u,v in rawmap.items() if u[:-1]==group}
        if not tmp:continue
        keys=list(tmp)
        mat=np.stack([tmp[k] for k in keys],axis=0)
        n=mat.shape[1]
        if n!=3 or mat.shape[2]!=41:continue
        rng=np.random.default_rng(798421)
        reps=2048
        p=rng.integers(n,size=(reps,n,1))
        # Retain the final short round in each trial, draw the equal-length rounds jointly.
        if 'host' in mode:
            cuts=rng.integers(4,size=(reps,n,4,1))*8+9+np.arange(8)
            inds=np.concatenate([np.broadcast_to(np.arange(9),(reps,n,9)),cuts.reshape(reps,n,-1)],axis=2)
        else:
            cuts=rng.integers(13,size=(reps,n,13,1))*3+np.arange(3)
            inds=np.concatenate([cuts.reshape(reps,n,-1),np.broadcast_to([39,40],(reps,n,2))],axis=2)
        med=np.stack([np.median(a[p,inds].reshape(reps,-1),axis=1) for a in mat])
        bases=[v for k,v in zip(keys,med) if k in ('fp','fp_vendor','fp_old','fp_nd','fp_asym','fp_s1')]
        for key,val in zip(keys,med):
            r=dict(condition=mode,name=key,resamples=reps,seed=798421)
            r['us05'],r['us95']=np.percentile(val,[5,95])
            if bases and (not mode.startswith('phase') or key.endswith('_s1')):
                r['ratio05'],r['ratio95']=np.percentile(np.min(bases,axis=0)/val,[5,95])
            boot.append(r)
    save(pd.DataFrame(boot),'sensitivity.csv')
    load=[]
    for path in sorted((R/'load').glob('*.csv')):
        t=pd.read_csv(path)
        if 'mhz' not in t:continue
        a=t[t.core_pct>0]
        if a.empty:continue
        load.append(dict(tag=path.stem,samples=len(t),busy=len(a),min_mhz=a.mhz.min(),median_mhz=a.mhz.median(),
                         max_mhz=a.mhz.max(),mhz_below1800=(a.mhz<1800).sum(),power_med=a.power_w.median(),
                         power_max=a.power_w.max(),temp_max=a.temp_c.max(),hbm_bw_max=a.hbm_bw_pct.max(),
                         active_med=a.core_pct.median(),active_max=a.core_pct.max()))
    save(pd.DataFrame(load),'load_summary.csv')
    print('observations',int(df['count'].sum()),'groups',len(df),'process rows',len(runs))
def numerical():
    a=R/'accuracy'
    for pattern,out in [('stress*_scores','stress'),('range*_scores','range'),('curve*_scores','curve'),
                        ('batch_[0-9]*_scores','batch'),('stress*_encoded','quantization'),('stress*_decomposition','decomposition')]:
        files=sorted(a.glob(pattern+'.csv'))
        if not files:continue
        t=pd.concat([pd.read_csv(p,low_memory=False) for p in files],ignore_index=True)
        save(t,out+'.csv')
        if out=='stress':
            p=t.groupby(['kind','name'],as_index=False).agg(reps=('seed','size'),median_rf=('rf','median'),worst_rf=('rf','max'),
                median_factor=('amplification','median'),median_fail4=('fail4','median'),median_fail3=('fail3','median'),
                max_abs=('max_abs','max'),max_relative=('max_rel','max'),p999=('p999','median'),bad=('nonfinite','sum'),
                median_cancel=('cancel_f','median'),median_component=('component','median'))
            save(p,'stress_summary.csv')
    h=R/'holdout'
    if not (h/'accuracy.csv').exists():return
    x=pd.read_csv(h/'accuracy.csv')
    p=pd.read_csv(h/'predicted.csv')
    ks=['distribution','k','lam']
    t=x.groupby(ks,as_index=False).median(numeric_only=True).drop(columns='seed').merge(p[ks+['predicted']],on=ks,validate='1:1')
    assert len(t)*3==len(x)
    save(t,'coefficients.csv')
    summary=[]
    for (d,k),b in t.groupby(ks[:2]):
        win=b.loc[b.rf.idxmin()]
        chosen=b.loc[b.predicted.idxmin()]
        fix=b[b.lam==86].iloc[0]
        rot=b[np.abs(b.lam-16384/255)<1e-10].iloc[0]
        summary.append(dict(distribution=d,k=k,oracle=win.lam,oracle_rf=win.rf,model=chosen.lam,model_rf=chosen.rf,
                            pred=chosen.predicted,L86_rf=fix.rf,rot_rf=rot.rf,regret_model=chosen.rf/win.rf-1,
                            regret_86=fix.rf/win.rf-1,regret_rot=rot.rf/win.rf-1))
    save(pd.DataFrame(summary),'model_test.csv')
if __name__=='__main__':
    build()
    numerical()
