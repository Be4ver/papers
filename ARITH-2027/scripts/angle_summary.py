"""Verify the fresh coefficient bank, keep all ties and the inconsistent-scale control."""
from aggregate import *
from extras import pool
def wide():
    out=R/'p17'
    proto=out/'protocol.json'
    h=sha256(proto.read_bytes()).hexdigest()
    doc=json.loads(proto.read_bytes())
    opt={item['name']:item for item in doc['angles']}
    t=pd.concat([pd.read_csv(out/f'accuracy{i}.csv',float_precision='round_trip') for i in [1,2,3]],ignore_index=True)
    assert t.protocol.eq(h).all() and t.libsha.eq(lib).all()
    assert len(t)==5100 and t.num.eq(128*128).all()
    assert t.physical_k.eq(np.maximum(t.k,128)).all() and t.valid.eq(t.name!='rounded_inv').all()
    assert not t.duplicated(['name','kind','k','rep']).any()
    assert set(t.seed)=={v['seed'] for v in doc['trials']} and t.seed.nunique()==300
    observed=0
    for case in doc['trials']:
        f=t[t.seed==case['seed']]
        assert set(f.name)==set(opt)
        for k0,val in case.items():assert f[k0].eq(val).all()
        for v in ['source_a','source_b','ref_sha','fp_hash','fp_rf']:assert f[v].nunique()==1
        for row in f.itertuples():
            a=opt[row.name];cfg=json.loads(row.plan)
            assert row.a==a['a']==cfg['a'] and row.inv==a['inv']==cfg['inv']
            assert cfg['alg']==2 and cfg['route']==3 and cfg['scope']==0
            assert len(row.sha)==64
        checked=case['kind'] in ('normal','cancel') and case['k'] in (16,128,8192)
        if checked:
            assert f.checked.eq(4*128*max(case['k'],128)).all()
            assert f[['P0','Q0','P1','Q1']].apply(lambda a:a.str.len().eq(64)).all().all()
            observed+=int(f.checked.sum())
        else:assert f.checked.isna().all()
    save(t,'wide_scores.csv')
    d=t.groupby(['kind','k','name','lam','valid'],as_index=False).agg(
        seeds=('seed','nunique'),rf=('rf','median'),rf_min=('rf','min'),rf_max=('rf','max'),
        fp_rf=('fp_rf','median'),amp=('amplification','median'),fail4=('fail4','median'),
        abs_worst=('max_abs','max'),rel_worst=('max_rel','max'),p99=('p99','median'),p999=('p999','median'),
        nonfinite=('nonfinite','sum'),component=('component','median'))
    assert d.seeds.eq(3).all()
    eff=d[d.valid&d.nonfinite.eq(0)]
    v=eff.groupby(['kind','k']).rf.min().rename('best_rf')
    d=d.join(v,on=['kind','k'])
    d['excess']=d.rf/d.best_rf-1
    d['winner']=d.valid&d.rf.eq(d.best_rf)&d.nonfinite.eq(0)
    save(d,'wide_summary.csv')
    w=d[d.winner].copy()
    w['ties']=w.groupby(['kind','k']).winner.transform('size')
    w['credit']=1/w.ties
    assert len(w[['kind','k']].drop_duplicates())==100
    save(w,'wide_winners.csv')
    d=d.merge(w[['kind','k','name','credit']],how='left',on=['kind','k','name'])
    d['credit']=d.credit.fillna(0.)
    for cat in ('kind','k','all'):
        if cat=='all':d['all']='all'
        agg=d.groupby([cat,'name','lam','valid'],as_index=False).agg(num=('rf','size'),excess=('excess','median'),
            wins=('credit','sum'),worst_excess=('excess','max'),med_rf=('rf','median'))
        save(agg,'wide_by_'+cat+'.csv')
    print(len(t),'full outputs;',observed,'encoded words read back;',len(w),'winners including ties')
    checks={}
    for rep in range(1,4):
        for scope,mode in enumerate(('joint','prepared','encode')):
            p=out/f'{mode}_{rep}.json'
            z=json.loads(p.read_bytes())
            assert z['protocol']==h and z['condition']==mode and z['libsha']==lib
            assert doc['timing_seeds'][rep-1]==z['seed'] and z['rep']==rep
            assert checks.setdefault(rep,z['sources'])==z['sources']
            assert len(z['configs'])==18+(0 if mode=='encode' else 5)
            for q,item in opt.items():
                plan=z['configs'][q]
                assert plan['a']==item['a'] and plan['inv']==item['inv'] and plan['scope']==scope
                assert plan['route']==3 and plan['alg']==2
            if scope<2:
                hashes=z['output_sha']
                assert set(hashes)==set(z['configs'])
                assert hashes['rot']==hashes['axpy'] and len({v for k,v in hashes.items() if k.startswith('fp')})==1
                assert checks.setdefault((rep,'sha'),hashes)==hashes
    z=pool('p17','wide_times','*_[123].json',lambda p,x:x['condition'])
    assert z.processes.eq(3).all() and z['count'].eq(123).all()
    print('timings',len(z))
if __name__=='__main__':wide()
