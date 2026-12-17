"""Validation of follow-up cohorts, without loading ACL. Run after extras and aggregate."""
from aggregate import *
def full():
    records=[]
    for name in ['paper','paper2','paper3']:
        p=R/(name+'_full.csv')
        if not p.exists():continue
        t=pd.read_csv(p)
        assert t['num'].eq(8192**2).all()
        src=json.loads((R/(name+'_raw.json')).read_bytes())
        reference=json.loads((R/f"full_reference_{src['seed']}.json").read_bytes())
        assert src['inputs']==reference['inputs']
        m=json.loads(Path(src['manifest']).read_bytes())
        assert m['inputs']==src['inputs']
        assert m['libsha']==lib
        for v in src['rows']:
            z=t[t.name==v['name']]
            assert len(z) and set(z.sha)=={v['sha']}
        for scheme in [['fp','fp_vendor','fp_nd','fp_asym','fp_old','controlled_fp'],
                       ['rot','rot_wave','rot_mix'],['rot_old','rot_QP128','controlled_rot'],
                       ['cast','half_nd','half_pk','half_dev','cast_old']]:
            d=t[t.reference.eq('full')&t.name.isin(scheme)]
            assert len(d)==len(scheme) and d.sha.nunique()==1,(name,scheme,d[['name','sha']])
        records.append(t)
    if not records:return
    z=pd.concat(records,ignore_index=True)
    save(z,'all_full_reference.csv')
    g=z.groupby(['reference','name'],as_index=False)
    w=g.agg(seeds=('seed','nunique'),outputs=('num','sum'),best_rf=('rf','min'),median_rf=('rf','median'),
        worst_rf=('rf','max'),max_abs=('max_abs','max'),max_relative=('max_rel','max'),p999_max=('p999','max'),
        fail3=('fail3_count','sum'),fail4=('fail4_count','sum'),fail5=('fail5_count','sum'),bad=('nonfinite','sum'))
    w['fail4_rate']=w.fail4/w.outputs
    save(w,'all_full_summary.csv')
    print('Full references',len(records),len(w))
def distributions():
    root=R/'loads'
    p=root/'protocol.json'
    if not p.exists():return
    plan=json.loads(p.read_bytes());checksum=sha256(p.read_bytes()).hexdigest()
    seen=[];hashes={}
    for f in sorted(root.glob('*_scores.csv')):
        d=pd.read_csv(f)
        prefix=f.stem[:-7]
        r=d.iloc[0]
        assert set(d.protocol)=={checksum}
        ii=np.load(root/(prefix+'_indices.npz'))
        assert len(set(ii['ii']))==len(set(ii['jj']))==256
        assert d.num.eq(65536).all() and d.num_all.eq(8192**2).all()
        trial=next(w for w in plan['trials'] if w['kind']==r.kind and w['rep']==r.rep)
        assert trial['seed']==r.seed
        for mode in trial['order']:
            v=json.loads((root/(prefix+'_'+mode+'.json')).read_bytes())
            assert v['protocol']==checksum and v['configs']==plan['sets'][mode]
            assert v['libsha']==lib and [r.source_a,r.source_b]==v['sources']
            assert v['site']==r.site and v['rep']==int(r.rep) and v['seed']==int(r.seed)
        for row in d.itertuples():
            key=(row.seed,row.name,row.mode)
            assert hashes.setdefault(key,row.sha)==row.sha,(row.site,key)
        seen.append(d)
    if not seen:return
    z=pd.concat(seen,ignore_index=True)
    save(z,'load_laws_accuracy.csv')
    w=z.groupby(['site','kind','reference','name','mode'],as_index=False).agg(
        reps=('rep','nunique'),rf=('rf','median'),rf_max=('rf','max'),worst=('max_abs','max'),nf=('nonfinite','sum'),
        amp=('amplification','median'),fail4=('fail4','median'),component=('component','median'),cancellation=('cancel_f','median'))
    t=pd.read_csv(R/'load_laws_times.csv')
    w['condition']=w.site+'_'+w.kind+'_'+w['mode']
    cols=['condition','name','processes','median_us','p10_us','p90_us','sd_us','vs_best','baseline']
    merged=w.merge(t[cols],on=['condition','name'],how='left',validate='m:1')
    assert (merged.reps==merged.processes).all()
    save(merged,'load_laws_summary.csv')
    print('Load sensitivity',len(seen),len(w))
def queued():
    root=R/'p14'
    if not (root/'protocol.json').is_file():return
    p=root/'protocol.json';design=json.loads(p.read_bytes())
    proto=sha256(p.read_bytes()).hexdigest()
    records=[];groups=defaultdict(list);plan={};census=defaultdict(set)
    for f in sorted(root.glob('run_*.json')):
        z=json.loads(f.read_bytes())
        keyid=tuple(z[q] for q in S+['native'])
        assert z['protocol']==proto and z['warm']==10
        assert design['seeds'][z['rep']-1]==z['seed']
        assert design['variants']['_'.join(map(str,keyid[:-1]))+'_'+str(int(keyid[-1]))]==z['configs']
        seen=set()
        for d in z['records']:
            mode,size,turn,q=[d[v] for v in ['mode','size','turn','key']]
            sig=(size,mode,turn,q)
            assert sig not in seen
            seen.add(sig)
            v=d['values']
            if turn<0:
                assert d['count']==1
                continue
            assert d['count']==size
            assert len(v)==(0 if mode=='pair' else size)
            if mode=='sync':
                assert d['events'] is None and d['wall'] is None
            else:
                assert d['events']>0 and d['wall']>0
                if mode=='markers':assert abs(sum(v)-d['events'])<=.25*size+.003*d['events']
            meta=dict(**dict(zip(S+['native'],keyid)),rep=z['rep'],pid=z['pid'],key=q,mode=mode,size=size,turn=turn,seed=z['seed'],
                      event_us=d['events'],host_us=d['wall'],sync_sum_us=sum(v) if mode=='sync' else np.nan,
                      first_us=v[0] if len(v) else np.nan,last_us=v[-1] if len(v) else np.nan,
                      begin=d['begin'],end=d['end'],source=f.name,libsha=z['libsha'])
            records.append(meta)
            common=keyid+(size,mode,q)
            census[common].add(z['pid'])
            cfg=json.dumps(z['configs'][q],sort_keys=True)
            assert plan.setdefault(common,cfg)==cfg
            if len(v):groups[common+('adjacent' if mode=='markers' else 'individual',)].extend(v)
            if mode!='sync':
                groups[common+('window',)].append(d['events']/size)
                groups[common+('wall',)].append(d['wall']/size)
            else:groups[common+('mean_individual',)].append(np.mean(v))
        assert len(seen)==sum((rounds+1)*len(design['methods'])*len(z['configs']) for size,rounds in design['blocks'])
    if not records:return
    save(pd.DataFrame(records),'queued_windows.csv')
    t=[]
    for sig,x in groups.items():
        c=sig[:-1]
        temps=dict(zip(S+['native','size','mode','name','unit'],sig))
        t.append(dict(**temps,processes=len(census[c]),observations=len(x),plan=plan[c],**summarize(x)))
    v=pd.DataFrame(t)
    for _,block in v.groupby(S+['native','size','mode','unit']):
        base=block[block.name.isin(['fp','fp_nd','fp_asym','fp_vendor'])]
        if base.empty:continue
        ref=base.median_us.min()
        v.loc[block.index,'baseline']=base.loc[base.median_us.idxmin(),'name']
        v.loc[block.index,'vs_best']=ref/block.median_us
    save(v,'queued_summary.csv')
    print('Queue',len(records),len(v))
if __name__=='__main__':
    full();distributions();queued()
