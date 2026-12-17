"""Link the integer replay to immutable binary64 reports and reconsider every tolerance."""
from aggregate import *
def main():
    root=R/'cancellation'
    allr=[];allmeta=[]
    for f in sorted(root.glob('*.json')):
        q=json.loads(f.read_bytes())
        src=Path(q['archive'])
        assert q['record']==sha256(src.read_bytes()).hexdigest()
        assert q['checks']==28 and q['max_partial']<2**53
        prev=pd.read_csv(src)
        prev=prev[prev.kind==q['kind']].set_index('name')
        assert set(prev.source_sha_a)=={q['inputs'][0]} and set(prev.source_sha_b)=={q['inputs'][1]}
        z=pd.read_csv(f.with_suffix('.csv'))
        assert z.name.nunique()==len(z) and len(z)>0
        old=prev.reindex(z.name)
        assert (z.sha.to_numpy()==old.sha_gemm.to_numpy()).all()
        for what in ('fail4','rf'):
            assert np.allclose(z['original_'+what],old[what],rtol=1e-13,atol=0,equal_nan=True)
        for what in ['zero_ref','near_count','near_max_abs','zero_max','p999','max_rel','cancel_f','rel_count','fail3_count','fail4_count','fail5_count']:
            z['original_'+what]=old[what].values
        for c in '345':z[f'delta_fail{c}']=z[f'fail{c}_count']-z[f'original_fail{c}_count']
        assert (z.num==q['m']*q['n']).all()
        assert (z.zero_ref==q['exact_zero']).all()
        if q['source']!='guard':assert (z.zero_ref>=z.num/2).all()
        if q['source']!='guard':assert q['lib']==lib
        allr.append(z);allmeta.append(q)
    if not allr:return
    t=pd.concat(allr,ignore_index=True)
    save(t,'cancellation_all.csv')
    v=pd.DataFrame(allmeta)
    save(v,'cancellation_ref.csv')
    keys=['source','m','n','k','kind','name']
    agg=t.groupby(keys,as_index=False).agg(
        reps=('seed','nunique'),rf=('rf','median'),original=('original_rf','median'),worst=('rf','max'),
        amp=('amplification','median'),cancel=('cancel_f','median'),fail4=('fail4','median'),
        max_zero=('zero_max','max'),zeros=('zero_ref','sum'),blas_zeros=('original_zero_ref','sum'),
        max_abs=('max_abs','max'),max_rel=('max_rel','max'),p999=('p999','median'),
        old_p999=('original_p999','median'),delta3=('delta_fail3','sum'),delta4=('delta_fail4','sum'),
        delta5=('delta_fail5','sum'),nonfinite=('nonfinite','sum'))
    save(agg,'cancellation_summary.csv')
    print('Integer replay matrices',v.groupby('source').size().to_dict(),'worst reference gaps',v.groupby('source').gap.max().to_dict())
    print('Absolute changes in exceedance counts (three tolerances):',t[['delta_fail3','delta_fail4','delta_fail5']].abs().sum().tolist())
    target=t[t.source=='target']
    if target.empty:return
    dims=['kind','m','n','k']
    p=target.groupby(dims+['name'],as_index=False).agg(
        reps=('seed','nunique'),nf=('nonfinite','sum'),abs_rf=('rf','max'),
        fp_factor=('amplification','max'),frac_at_1e_4=('fail4','max'))
    if (p.reps!=3).any() or len(p)!=120:
        print('Waiting for remaining target replays.');return
    z=pd.read_csv(R/'target_methods.csv')
    d=p.merge(z[dims+['name','median_us']],on=dims+['name'],validate='one_to_one')
    assert len(d)==120 and len(d)==len(p)
    decision=pd.read_csv(R/'target_decisions.csv',keep_default_na=False)
    res=[]
    for group,block in d.groupby(dims):
        old=decision
        for item,val in zip(dims,group):old=old[old[item]==val]
        assert len(old)==9
        for row in old.itertuples():
            allowed=block[(block.nf==0)&(block[row.criterion]<=row.limit)].sort_values('median_us')
            winner=allowed.iloc[0]['name'] if len(allowed) else 'none'
            names=' '.join(allowed.name)
            res.append(dict(**dict(zip(dims,group)),criterion=row.criterion,limit=row.limit,
                before=row.all_eligible,after=names,before_min=row.winner,after_min=winner,
                changed=int(names!=row.all_eligible),new_min=int(winner!=row.winner)))
    v=pd.DataFrame(res)
    assert len(v)==72
    save(v,'cancellation_decisions.csv')
    print('Eligibility changes',v.changed.sum(),'winner changes',v.new_min.sum())
if __name__=='__main__':main()
