"""Audits additional to the primary protocols. Requires only imported CSV and JSON files."""
from aggregate import *
import itertools
def read(p):return json.loads(Path(p).read_bytes())
def h(p):return sha256(Path(p).read_bytes()).hexdigest()
def verify_monitor(x,head):
    root=R/'load'
    matches=[p for p in root.glob(head+'*.pids') if p.stat().st_size>0 and int(p.read_text().splitlines()[0].split(',')[1])==x['pid']]
    assert len(matches)==1,(x['pid'],matches)
    p=matches[0];count=active=0
    for line in p.read_text().splitlines():
        t,worker,ps=line.split(',')
        assert int(worker)==x['pid'] and set(map(int,ps.split()))<={x['pid']},line
        count+=1;active+=bool(ps)
    assert all('No running processes found in NPU 7' in p.with_suffix('.'+z).read_text() for z in ['start','end'])
    df=pd.read_csv(p.with_suffix('.csv'))
    hot=df[df.core_pct>0].copy()
    return dict(monitor=p.stem,pid=x['pid'],count_pids=count,active=active,freq_obs=len(hot),
                freq_min=hot.mhz.min(),freq_med=hot.mhz.median(),freq_max=hot.mhz.max(),watts_med=hot.power_w.median(),
                watts_max=hot.power_w.max(),temp_max=hot.temp_c.max())
def verify_trial(x):
    jobs=x['configs'];b=x['blocks']
    assert x['warm']>=10 and sum(b)>=41
    assert set(jobs)==set(x['raw_us'])
    for i in range(-1,len(b)):
        t=[r for r in x['timeline'] if r['turn']==i]
        assert sorted(q['key'] for q in t)==sorted(jobs)
        for q in t:
            assert q['count']+q['warm']==(x['warm'] if i<0 else b[i])
            assert q['end']>=q['begin']
    for v in x['raw_us'].values():assert len(v)==sum(b) and min(v)>0
def tail():
    root=R/'p19'
    proto=h(root/'protocol.json');locked=h(root/'freeze.json')
    assert read(root/'freeze.json')['protocol']==proto
    audits=[];loads={};meas=[];traces=[]
    for p in sorted(root.glob('*_[123].json')):
        x=read(p);n=x['n'];mode=x['condition']
        verify_trial(x)
        assert x['protocol']==proto and x['freeze_sha']==locked
        assert x['libsha']==h('prebuilt/p19.so')
        if mode=='device' and n==8192:loads[x['rep']]=verify_monitor(x,'p19')
        obs={k:np.median(v) for k,v in x['raw_us'].items()}
        for q in ('w64','scaled','adaptive'):
            for how in ('','_match','_tail'):
                assert q+how in obs
            meas.append(dict(n=n,rep=x['rep'],mode=mode,name=q,baseline_us=obs[q],match_us=obs[q+'_match'],tail_us=obs[q+'_tail'],
                     rot_us=obs['rot'],tail_saving=1-obs[q+'_tail']/obs[q+'_match'],vs_rot=obs[q+'_tail']/obs['rot']))
        if mode=='gap':continue
        v=x['audit'];out=x['outputs'];scores=v['scores']
        assert len(v['ii'])==len(v['jj'])==(n if n==1024 else 256)
        for q in ('w64','scaled','adaptive'):
            assert out[q+'_match']==out[q+'_tail']
            assert scores[q+'_tail']==scores[q+'_match']
        assert len({out[q] for q in ['fp','fp_asym','fp_nd','fp_old']})==1
        if n==8192:assert out['fp_vendor']==out['fp']
        for name,s in scores.items():
            assert s['num']==len(v['ii'])*len(v['jj']) and s['nonfinite']==0
            audits.append(dict(n=n,mode=mode,name=name,seed=x['seed'],rep=x['rep'],sha=out[name],ref=v['reference'],
               coverage='full' if n==1024 else 'sample_256x256',**dict(s,amplification=s['norm']/scores['fp']['norm'])))
    assert len(loads)==3
    for p in sorted(root.glob('trace_*.json')):
        x=read(p);n=x['n']
        y=read(root/f'device_{n}_1.json')
        for q,t in x['records'].items():
            assert y['outputs'][q]==t['sha'] and y['configs'][q]==t['config']
            assert t['scratch']==(t['config']['group']//32)*20*32768*8
            for i,row in enumerate(t['times']):
                elapsed,wait,drain,num,slots,g,stage,version=row
                assert elapsed>=wait+drain and elapsed>0 and version==19 and stage==1+(i<40)
                assert g==(i-40 if i>=40 else i//2) and num==(n*n//32768+19-g)//20
                traces.append(dict(n=n,name=q,ordinal=i,unit='AIC' if i>=40 else 'AIV',group=g,tiles=num,
                   slots=slots,MiB=t['scratch']/2**20,elapsed_ticks=elapsed,wait_ticks=wait,drain_ticks=drain,
                   wait_percent=100*wait/elapsed,drain_percent=100*drain/elapsed))
    t=pd.DataFrame(traces)
    save(t,'tail_trace.csv')
    save(t.groupby(['n','name','unit'],as_index=False).agg(MiB=('MiB','first'),ticks=('elapsed_ticks','mean'),
        wait_pct=('wait_percent','mean'),drain_pct=('drain_percent','mean'),maxwait_pct=('wait_percent','max')),'tail_stalls.csv')
    save(pd.DataFrame(audits),'tail_accuracy.csv');save(pd.DataFrame(meas),'tail_by_process.csv')
    save(pd.DataFrame(loads.values()),'tail_load.csv')
    print('tail',len(audits),len(meas),len(traces))
def vendor():
    rows=[]
    for p in sorted((R/'vendor_profiles').glob('*_all_8')):
        a=(p/'config.txt').read_text().splitlines()
        v=read(a[0])
        assert a[1] in v['configs'] and a[3]=='8' and a[4].split()[0]==h(a[0]) and a[5].split()[0]==v['libsha']
        for row in sorted(p.glob('part_*/OpBasicInfo.csv')):
            d=next(csv.DictReader(row.open()))
            rows.append(dict(entry=a[1],n=v['n'],manifest=a[0],part=row.parent.name,
                op=d['Op Name'],type=d['Op Type'],duration_us=d['Task Duration(us)'],freq=d['Current Freq'],blocks=d['Block Dim']))
    assert len(rows)==11
    save(pd.DataFrame(rows),'vendor_replays.csv')
    print('vendor',len(rows))

def matched():
    root=R/'p20'
    rows=[];loads=[];pairs=[]
    proto=h(root/'protocol.json');doc=read(root/'protocol.json')
    assert len(doc['trials'])==33
    for rep in [1,2,3]:
        z={};med={}
        for a in doc['cases']:
            x=read(root/f'{a}_{rep}.json')
            verify_trial(x)
            assert x['condition']==a and x['configs']==doc['jobs'] and x['libsha']==lib
            assert x['spec']==doc['trials'][x['spec']['id']-1] and x['protocol']==proto
            assert x['spec']['name']==a and x['spec']['rep']==rep and x['blocks']==[41]*3
            z[a]=x;med[a]={k:np.median(v) for k,v in x['raw_us'].items()}
            loads.append(dict(rep=rep,seed=x['seed'],condition=a,id=x['spec']['id'],**verify_monitor(x,'p20run')))
            for name,v in x['raw_us'].items():
                rows.append(dict(rep=rep,seed=x['seed'],condition=a,name=name,id=x['spec']['id'],**summarize(v)))
        assert len({x['seed'] for x in z.values()})==1
        for a in ('abs','abs_k','one_signed','rank_sign','normal_k'):
            assert z[a]['magnitudes']==z['normal']['magnitudes']
        assert z['chol']['magnitudes']==z['chol_signed']['magnitudes']
        for a,b in [('normal','normal_k'),('abs','abs_k'),('abs','rank_sign'),('flat_exp','split_exp'),
                    ('normal','normal_half'),('abs','normal'),('abs','one_signed'),('chol','chol_signed')]:
            for key in doc['jobs']:
                same=z[a]['hashes'][key]==z[b]['hashes'][key]
                sameabs=z[a]['abs_hashes'][key]==z[b]['abs_hashes'][key]
                if b in ('normal_k','abs_k'):assert same
                if b=='rank_sign':assert sameabs
                if b=='normal_half' and key in doc['native']+['cast']:assert same
                if b=='split_exp':assert same==(key!='three')
                pairs.append(dict(rep=rep,seed=z[a]['seed'],name=key,left=a,right=b,
                   first_us=med[a][key],second_us=med[b][key],ratio=med[b][key]/med[a][key],same=same,sameabs=sameabs))
    a=pd.DataFrame(rows);b=pd.DataFrame(loads);c=pd.DataFrame(pairs)
    assert len(set(b.pid))==len(b)==33 and b.seed.nunique()==3
    save(a,'matched_processes.csv');save(b,'matched_load.csv');save(c,'matched_pairs.csv')
    save(c.groupby(['name','left','right'],as_index=False).agg(
       same=('same','sum'),sameabs=('sameabs','sum'),ratio=('ratio','median'),
       min_ratio=('ratio','min'),max_ratio=('ratio','max')),'matched_effects.csv')
    print('matched',len(a),len(c),len(b))
def reciprocal():
    root=R/'p20'
    codes=[];stats=[]
    for f in sorted(root.glob('reciprocal[123].json')):
        x=read(f)
        assert x['libsha']==lib and len(x['ii'])==len(x['jj'])==256
        for r in x['rows']:
            for q in ('flat','shift'):
                z=r[q];common=dict(name=r['name'],law=q,rep=x['rep'],seed=x['seed'])
                p=read(root/(({'flat':'flat_exp','shift':'split_exp'}[q])+f"_{x['rep']}.json"))
                assert p['seed']==x['seed']
                if r['name'] in p['hashes']:assert z['sha']==p['hashes'][r['name']]
                for item in z['codes']:
                    codes.append(dict(**common,**item))
                v=dict(**common,sha=z['sha'],ref=x['ref'],rf_encoding=z['rf_enc'],rf_reduction=z['rf_final'],
                             encoding_delta=r['relative_enc_delta'],changed=r['changed'],max_diff=r['max_diff'])
                stats.append(dict(**v,**z['stats']))
    assert len(stats)==30 and len(codes)==96
    save(pd.DataFrame(codes),'reciprocal_codes.csv')
    save(pd.DataFrame(stats),'reciprocal_error.csv')
    print('reciprocal',len(stats),len(codes))
def pins():
    sys.path.insert(0,str(Path('experiments/p21').resolve()))
    from check_cpu import traffic
    root=R/'p21'
    proto=h(root/'protocol.json');lock=h(root/'freeze.json')
    b=h('prebuilt/p21.so')
    sel=read(root/'freeze.json');assert sel['protocol']==proto
    loads=[];counts=[];pm=[];fp=[]
    for p in sorted(root.glob('check*.json')):
        t=read(p)
        assert t['lib']==b
        for a in t['rows']:
            assert a['gm_bytes']==traffic(a['m'],a['n'],a['k'],**a['config'])
        counts.append((p.stem,len(t['rows'])))
    for f in sorted(root.glob('grid*.json')):
        x=read(f)
        assert x['protocol']==proto and x['libsha']==b
        assert x['blocks']==[3]*5 and len(x['configs'])==36
        keys=[k for k,g in x['configs'].items() if g['pb'] and (g['alg']!=2 or g['depth']==128)]
        assert min(keys,key=lambda k:np.median(x['raw_us'][k]))==x['winner']
        for k,plan in x['configs'].items():
            fp.append(dict(entry=k,family=k.split('_')[0],scope=plan['scope'],bm=plan['bm'],depth=plan['depth'],
                          stages=plan['stages'],q=plan['pa'],pin=plan['pb'],winner=x['winner']==k,
                          GiB=traffic(8192,8192,8192,**plan)/2**30,**summarize(x['raw_us'][k])))
    for p in sorted(root.glob('*_[123].json')):
        if p.stem.startswith('grid'):continue
        x=read(p);verify_trial(x)
        assert x['protocol']==proto and x['freeze_sha']==lock and x['libsha']==b
        if x['condition']=='native':loads.append(verify_monitor(x,'p21'))
        if '_' not in x['condition']:
            for k,g in x['configs'].items():
                if k.endswith(('_pin','_group')):assert x['outputs'][k]==x['outputs'][k.rsplit('_',1)[0]]
    assert len(loads)==3
    for _,t in pd.read_csv(R/'profile_summary.csv').query('label.str.startswith("final_p21_")',engine='python').iterrows():
        p=R/'profiles'/t.label
        raw=(p/'config.txt').read_text().splitlines()
        x=read(raw[0]);entry=raw[1];g=x['configs'][entry]
        assert x['libsha']==b and h(raw[0])==raw[4].split()[0] and b==raw[5].split()[0]
        pred=traffic(x['m'],x['n'],x['k'],**g)/2**30
        pm.append(dict(label=t.label,manifest=raw[0],entry=entry,expected_GiB=pred,actual_GiB=t.GM_to_L1_GiB,
                       delta_bytes=(t.GM_to_L1_GiB-pred)*2**30,cube=t.aic_cube_pct,mte1=t.aic_mte1_pct,
                       mte2=t.aic_mte2_pct,l2=t.aic_L2_hit,task_us=t.task_us))
    assert len(pm)==27
    save(pd.DataFrame(fp),'pin_grid.csv');save(pd.DataFrame(pm),'pin_profile.csv');save(pd.DataFrame(loads),'pin_load.csv')
    print('pins',counts,len(fp),len(pm),max(abs(x['delta_bytes']) for x in pm))
def rect():
    import importlib.util
    spec=importlib.util.spec_from_file_location('rect_cpu','experiments/p22/check_cpu.py')
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    traffic=mod.traffic
    root=R/'p22'
    proto=h(root/'protocol.json');lock=h(root/'freeze.json')
    b=h('prebuilt/p22.so')
    sel=read(root/'freeze.json');assert sel['protocol']==proto
    loads=[];counts=[];pm=[];fp=[]
    for p in sorted(root.glob('check*.json')):
        t=read(p)
        assert t['lib']==b
        for a in t['rows']:
            assert a['gm_bytes']==traffic(a['m'],a['n'],a['k'],**a['config'])
        counts.append((p.stem,len(t['rows']),sum(len(y['packed_sha']) for y in t['rows'])))
    for f in sorted(root.glob('grid*.json')):
        x=read(f)
        assert x['protocol']==proto and x['libsha']==b
        assert x['blocks']==[3]*5 and len(x['configs'])==28
        keys=[k for k,g in x['configs'].items() if max(g['bm'],g['bn'])<256]
        assert min(keys,key=lambda k:np.median(x['raw_us'][k]))==x['winner']
        for k,g in x['configs'].items():
            nt,ratio=mod.points(x['m'],x['n'],g['bm'],g['bn'],g['group'],g['sw'],20)
            assert sel['selected'][k.split('_')[0]+str(g['scope'])]==x['winner']
            fp.append(dict(entry=k,family=k.split('_')[0],scope=g['scope'],bm=g['bm'],bn=g['bn'],depth=g['depth'],
                          stages=g['stages'],group=g['group'],sw=g['sw'],winner=x['winner']==k,
                          GiB=traffic(8192,8192,8192,**g)/2**30,tiles=nt,imbalance=ratio,**summarize(x['raw_us'][k])))
    for p in sorted(root.glob('*_[123].json')):
        if p.stem.startswith('grid'):continue
        x=read(p);verify_trial(x)
        assert x['protocol']==proto and x['freeze_sha']==lock and x['libsha']==b
        if x['condition']=='native':loads.append(verify_monitor(x,'p22'))
        if '_' not in x['condition']:
            for k,g in x['configs'].items():
                if k.endswith(('_rect','_usual')):assert x['outputs'][k]==x['outputs'][k.rsplit('_',1)[0]]
    assert len(loads)==3 and len(fp)==224
    for _,t in pd.read_csv(R/'profile_summary.csv').query('label.str.startswith("final_p22_")',engine='python').iterrows():
        p=R/'profiles'/t.label
        raw=(p/'config.txt').read_text().splitlines()
        x=read(raw[0]);entry=raw[1];g=x['configs'][entry]
        assert x['libsha']==b and h(raw[0])==raw[4].split()[0] and b==raw[5].split()[0]
        pred=(0 if raw[2]=='ar_retile' else traffic(x['m'],x['n'],x['k'],**g))/2**30
        pm.append(dict(label=t.label,manifest=raw[0],entry=entry,expected_GiB=pred,actual_GiB=t.GM_to_L1_GiB,
                       delta_bytes=(t.GM_to_L1_GiB-pred)*2**30,cube=t.aic_cube_pct,mte1=t.aic_mte1_pct,
                       mte2=t.aic_mte2_pct,l2=t.aic_L2_hit,task_us=t.task_us,bm=g['bm'],bn=g['bn'],balance=t.balance))
    assert len(pm)==30
    save(pd.DataFrame(fp),'rect_grid.csv');save(pd.DataFrame(pm),'rect_profile.csv');save(pd.DataFrame(loads),'rect_load.csv')
    print('rect',counts,len(fp),len(pm),max(abs(x['delta_bytes']) for x in pm))
def weights():
    root=R/'p23'
    proto=h(root/'protocol.json');doc=read(root/'protocol.json')
    lib23=h('prebuilt/p23.so')
    assert h(R/'p19/freeze.json')==doc['freeze_p19'] and h(R/'theory/weighted_integer.csv')==doc['weighted_extrema']
    assert h(R/'p17/protocol.json')==doc['p17']
    trials=[x for x in read(R/'p17/protocol.json')['trials'] if x['k'] in (128,512,2048,8192)]
    dkeys=['kind','k','rep','seed']
    assert len(trials)==120
    cpu=pd.read_csv(R/'theory/weighted_merges.csv').set_index('q')
    exact=pd.read_csv(R/'theory/weighted_integer.csv').set_index('method')
    def frame(t,libcheck=True):
        a=pd.read_csv(root/(t+'.csv'))
        if libcheck:assert (a.lib==lib23).all()
        return a
    grid=frame('fullgrid')
    assert len(grid)==8 and np.all(grid.words==2**24)
    assert set(zip(grid.q,grid.side))==set(itertools.product(doc['denominators'],(0,1)))
    for z in grid.itertuples():
        q=exact.loc['W'+str(z.q)]
        assert q.shaP==z.sha_H and q.shaQ==z.sha_T
    sig=frame('normalized')
    assert len(sig)==354
    assert set(zip(sig.q,sig.difference))==set(itertools.product(range(16,193),(0,1)))
    for z in sig.itertuples():
        q=cpu.loc[z.q]
        assert z.outputs==1048576
        assert z.sha==(q.sha_M if z.difference else q.sha_direct) and z.mismatch==(0 if z.difference else q.mismatches)
    pairs=frame('allpairs')
    assert len(pairs)==128
    assert set(zip(pairs.row,pairs.col,pairs.difference))==set(itertools.product(range(0,63488,3968),range(0,63488,15872),(0,1)))
    by=pairs.groupby('difference')[['num','mismatch','bitdiff']].sum()
    assert (by.num==63488**2).all() and by.loc[0,'mismatch']==cpu.at[69,'inferred_mismatch'] and by.loc[1,'mismatch']==0
    assert (by.bitdiff-by.mismatch==126974).all()
    full=frame('full')
    assert (full.num==8192**2).all() and len(full)==8 and (full.nonfinite==0).all()
    for case,n in [('smoke',12),('verify',36),('large',8)]:
        v=read(root/('check_'+case+'.json'))
        assert v['lib']==lib23 and len(v['rows'])==n
        for row in v['rows']:
            assert len(row['plans'])==4 and len(row['codes'])==4
            if case=='large':
                assert row['sha']==full.set_index('name').at[row['name'],'sha']
    scores=[];diff=[];loads=[];samples=[]
    for rep in range(1,4):
        a=frame('stress_'+str(rep))
        assert len(a)==680 and (a.protocol==proto).all() and (a.num==128**2).all()
        assert (a.nonfinite==0).all()
        assert set(map(tuple,a[dkeys].values.tolist()))==set(tuple(t[k] for k in dkeys) for t in trials if t['rep']==rep)
        assert a.groupby(dkeys).name.nunique().min()==17
        ctrl=pd.read_csv(R/f'p17/accuracy{rep}.csv')
        ctrl=ctrl[(ctrl.k.isin([128,512,2048,8192]))&ctrl.name.isin(['rot','L64','L86','L90'])]
        j=ctrl.merge(a,on=dkeys+['name'],suffixes=('_17','_23'),validate='one_to_one')
        assert len(j)==160 and (j.source_a==j.src_a).all() and (j.source_b==j.src_b).all()
        assert (j.ref_sha==j.ref).all() and (j.sha_17==j.sha_23).all()
        j=ctrl[ctrl.name=='rot'].merge(a[a.name=='fp'],on=dkeys,suffixes=('_17','_23'),validate='one_to_one')
        assert len(j)==40 and (j.fp_hash==j.sha_23).all()
        d=frame('diff_'+str(rep),False)
        assert len(d)==160 and (d.codes==4*128*d.k).all()
        j=d.merge(a,on=dkeys+['name'],suffixes=('_diff','_23'),validate='one_to_one')
        assert len(j)==160 and (j.sha_diff==j.sha_23).all()
        j=d.assign(name='W'+d.q.astype(str)).merge(a,on=dkeys+['name'],suffixes=('_diff','_23'),validate='one_to_one')
        assert len(j)==160 and (j.reference==j.sha_23).all()
        scores.append(a);diff.append(d)
        for mode in ('device','pure','gap'):
            x=read(root/f'{mode}_{rep}.json')
            verify_trial(x)
            assert x['protocol']==proto and x['libsha']==lib23 and x['seed']==doc['seeds'][rep-1]
            assert x['condition']==mode and x['rep']==rep
            assert x['configs']=={k:dict(g,scope=1) if mode=='pure' and g['alg']>0 else g for k,g in doc['configs'].items()}
            if mode=='device':
                loads.append(verify_monitor(x,'p23'))
                assert len(x['scores']['ii'])==len(x['scores']['jj'])==256
                old=x
                for name,v in x['scores']['values'].items():
                    assert v['num']==256**2 and v['nonfinite']==0
                    samples.append(dict(rep=rep,seed=x['seed'],name=name,sha=x['outputs'][name],
                          ref=x['scores']['ref'],coverage='sample256x256',**v))
            assert x['outputs']==old['outputs'] and x['sources']==old['sources']
            assert x['outputs']['w64']==x['outputs']['W64']
    assert len(set(a['pid'] for a in loads))==3
    a=pd.concat(scores,ignore_index=True)
    diff=pd.concat(diff,ignore_index=True)
    summary=a.groupby(['kind','k','name'],as_index=False).agg(rf=('rf','median'),worst_rf=('rf','max'),fail4=('fail4','median'),
           p999=('p999','median'),amplification=('amplification','median'),n=('rep','nunique'))
    assert len(summary)==680 and (summary.n==3).all()
    table=summary.pivot(index=['kind','k'],columns='name',values='rf')
    for family,names in [('rotation',['L64','L69','L86','L90']),('direct',['W64','W69','W86','W90']),('difference',['WD64','WD69','WD86','WD90'])]:
        table['best_'+family]=table[names].min(axis=1)
        table['ties_'+family]=table.apply(lambda s:'|'.join(q for q in names if s[q]==s['best_'+family]),axis=1)
    table['WD_to_rotation']=table.best_difference/table.best_rotation
    table['W_to_rotation']=table.best_direct/table.best_rotation
    table['WD_to_W']=table.best_difference/table.best_direct
    save(pd.DataFrame(loads),'weight_load.csv')
    save(pd.DataFrame(samples),'weight_sample.csv')
    save(pd.concat(scores,ignore_index=True),'weight_stress.csv')
    save(diff,'weight_differences.csv')
    save(summary,'weight_summary.csv')
    save(table.reset_index(),'weight_by_case.csv')
    save(by.reset_index(),'weight_pairs.csv')
    print('weights',len(a),len(diff),int(diff.codes.sum()),len(samples),by.to_dict())
def audit_full(version,stem):
    root=R/version
    count=24 if version=='p23' else 27
    binary=h('prebuilt/'+version+'.so')
    trials=[]
    for rep in (1,2,3):
        m=root/('device_'+('' if version=='p23' else '8192_')+str(rep)+'.json')
        obj=read(m);cert=read(root/f'capture_{rep}.json');ref=read(root/f'reference_{rep}.json')
        assert obj['libsha']==binary==cert['lib']==ref['lib']
        assert h(m)==cert['manifest']==ref['manifest']
        assert cert['sources']==ref['input']==obj['sources']
        assert cert['hashes']==obj['outputs']
        assert len(ref['checks'])==6 and ref['coverage']=='full'
        assert all(c['delta']<1e-8 for c in ref['checks'])
        a=pd.read_csv(root/f'matched_full_{rep}.csv',float_precision='round_trip')
        assert len(a)==count and a.name.nunique()==count
        assert (a.seed==ref['seed']).all() and (a.rep==rep).all() and (a.lib==binary).all()
        assert (a.reference==ref['sha']).all() and (a.coverage=='full').all()
        assert (a.num==8192**2).all() and (a.nonfinite==0).all()
        assert a.set_index('name').sha.to_dict()==obj['outputs']
        for c in a.itertuples():
            assert c.sample_rf==obj['scores']['values'][c.name]['rf']
            for j in '345':
                assert getattr(c,'fail'+j+'_count')==getattr(c,'fail'+j)*c.num
        assert (a[a.name.str.startswith('fp')].sha.nunique()==1)
        assert np.allclose(a.norm/a[a.name=='fp'].norm.iloc[0],a.amplification,rtol=1e-14)
        if version=='p24':
            r23=read(R/f'p23/reference_{rep}.json')
            assert r23['sha']==ref['sha'] and r23['den']==ref['den']
            matched=pd.read_csv(R/f'p23/matched_full_{rep}.csv',float_precision='round_trip').merge(a,on=['rep','seed','name'])
            assert len(matched)==len(obj['match']['controls'])>=12
            assert (matched.sha_x==matched.sha_y).all() and (matched.rf_x==matched.rf_y).all()
        trials.append(a)
    d=pd.concat(trials,ignore_index=True)
    stats=d.groupby('name',as_index=False).agg(
        seeds=('seed','nunique'),num=('num','sum'),rf_min=('rf','min'),rf_median=('rf','median'),rf_max=('rf','max'),
        max_abs=('max_abs','max'),max_rel=('max_rel','max'),p99=('p99','median'),p999=('p999','median'),
        fail3_count=('fail3_count','sum'),fail4_count=('fail4_count','sum'),fail5_count=('fail5_count','sum'),
        amp=('amplification','median'),nonfinite=('nonfinite','sum'))
    for k in ('fail3','fail4','fail5'):stats[k]=stats[k+'_count']/stats.num
    t=pd.read_csv(R/(stem+'_times.csv'))
    t=t[t.n==8192].pivot(index='name',columns='condition',values='median_us').add_suffix('_us')
    stats=stats.join(t,on='name',validate='one_to_one')
    assert stats.device_us.notna().all()
    stats['speedup']=stats[stats.name.str.startswith('fp')].device_us.min()/stats.device_us
    assert (stats.seeds==3).all()
    save(d,stem+'_full.csv');save(stats,stem+'_full_summary.csv')
    print('Matched',version,len(d),'methods',count,'total per method',stats.num.iloc[0])
def weight_full():audit_full('p23','weight')
def term_full():audit_full('p24','term')

def terms():
    root=R/'p24';b=h('prebuilt/p24.so')
    proto=h(root/'protocol.json');doc=read(root/'protocol.json')
    lock=h(root/'freeze.json');plans=read(root/'freeze.json')
    g=read(root/'grid.json')
    assert g['libsha']==b==plans['sha'] and h(root/'grid.json')==plans['grid']
    assert g['protocol']==proto==plans['protocol'] and len(set(g['outputs'].values()))==1
    assert len(g['raw_us'])==24 and sum(g['blocks'])==15
    for mode,bank in doc['bank'].items():
        assert len(bank)==12
        w=min(bank,key=lambda t:np.median(g['raw_us'][t]))
        assert bank[w]==plans['plans'][mode]
    tests=[]
    for suffix,count in [('smoke',8),('check',720),('large',20)]:
        obj=read(root/f'check_{suffix}.json')
        assert len(obj['rows'])==count and obj['libsha']==b
        for row in obj['rows']:
            assert row['sha']==row['host'] and row['guard']==1024 and len(row['array'])==3
            assert row['rf']<3e-6
            tests.append(row)
    assert read(R/'excluded/p24_activity/large_first.json')==read(root/'check_large.json')
    traces=[];loads=[];scores=[];cases=[];merge=[]
    for n in doc['sizes']:
        for rep in (1,2,3):
            p=root/f'device_{n}_{rep}.json'
            x=read(p)
            assert x['seed']==doc['seeds'][rep]
            assert x['configs']['term_array']==plans['plans']['array']
            assert x['configs']['term_ring']==plans['plans']['ring']
            assert len(x['configs'])==27
            for c in ['term','left','s0','s11','guard']:assert x['outputs'][c+'_array']==x['outputs'][c+'_ring']
            for c in ['scaled','w64','adaptive']:assert x['outputs'][c+'_tail']==x['outputs'][c]
            if n==8192:loads.append(verify_monitor(x,'p24'))
            for label in (['device','pure','gap','host'] if n==8192 else ['device']):
                y=read(root/f'{label}_{n}_{rep}.json')
                verify_trial(y)
                assert y['libsha']==b and y['protocol']==proto and y['freeze_sha']==lock
                assert y['condition']==label and y['pid']==x['pid'] and y['sources']==x['sources']
                assert set(y['configs'])==set(y['outputs'])
                for key,cfg in y['configs'].items():
                    assert x['outputs'][key]==y['outputs'][key]
                    orig=x['configs'][key]
                    expect=dict(orig,scope=3) if label=='host' else dict(orig,scope=1) if label=='pure' and orig['alg']>0 else orig
                    assert cfg==expect,(key,label)
            a=x['scores']
            for name,v in a['values'].items():
                assert v['num']==(n*n if n==1024 else 256**2) and v['nonfinite']==0
                scores.append(dict(rep=rep,seed=x['seed'],n=n,name=name,sha=x['outputs'][name],ref=a['ref'],coverage=a['coverage'],**v))
            if rep!=1:continue
            txt=read(root/f'trace_{n}.json')
            for tag,rec in txt['records'].items():
                assert rec['sha']==x['outputs'][tag] and rec['config']==x['configs'][tag]
                assert rec['scratch']==20*(rec['config']['group']//32)*3*32768*4
                for i,entry in enumerate(rec['times']):
                    elapsed,wait,drain,num,slots,group,stage,version=entry
                    assert elapsed>=wait+drain and elapsed>0 and version==24 and stage==1+(i<40)
                    assert group==(i-40 if i>=40 else i//2) and num==(n*n//32768+19-group)//20
                    traces.append(dict(n=n,name=tag,ordinal=i,unit='AIC' if i>=40 else 'AIV',group=group,tiles=num,
                       slots=slots,MiB=rec['scratch']/2**20,elapsed_ticks=elapsed,wait_ticks=wait,drain_ticks=drain,
                       wait_percent=100*wait/elapsed,drain_percent=100*drain/elapsed))
    assert len(set(x['pid'] for x in loads))==3
    for rep in (1,2,3):
        a=pd.read_csv(root/f'stress_{rep}.csv',float_precision='round_trip')
        m=pd.read_csv(root/f'merge_{rep}.csv')
        assert len(a)==91*18 and len(m)==91*5 and a.kind.nunique()==43
        assert a.groupby(['kind','k']).name.nunique().min()==18
        assert (m.words==m.k*4*256).all() and (m.mismatch==0).all()
        assert (a['num']==256**2).all() and (a.coverage=='full').all()
        for v in (a,m):assert (v.lib==b).all() and (v.protocol==proto).all()
        j=m.merge(a,on=['kind','k','name','src_a','src_b','ref','rep','seed'],validate='one_to_one')
        assert len(j)==len(m) and (j.ring==j.sha).all()
        assert (j[j.nonfinite==0].ring==j[j.nonfinite==0].array).all()
        assert (a[a.name=='guard'].nonfinite==0).all()
        p2=pd.read_csv(R/f'accuracy/stress{a.seed.iloc[0]}_scores.csv')
        joint=a[a.k==256].merge(p2,on=['kind','seed','name'],validate='one_to_one')
        assert len(joint)==43*13
        assert (joint.src_a==joint.source_sha_a).all() and (joint.src_b==joint.source_sha_b).all()
        assert (joint.sha==joint.sha_gemm).all()
        cases.append(a);merge.append(m)
    d=pd.concat(cases,ignore_index=True);m=pd.concat(merge,ignore_index=True);v=pd.DataFrame(traces)
    save(d,'term_stress.csv');save(m,'term_merge.csv')
    save(d.groupby(['kind','k','name'],as_index=False).agg(rf=('rf','median'),rf_max=('rf','max'),fail4=('fail4','median'),
         p999=('p999','median'),amp=('amplification','median'),nonfinite=('nonfinite','sum'),seeds=('rep','nunique')),'term_summary.csv')
    save(v,'term_trace.csv')
    save(v.groupby(['n','name','unit'],as_index=False).agg(MiB=('MiB','first'),ticks=('elapsed_ticks','mean'),
        wait_pct=('wait_percent','mean'),drain_pct=('drain_percent','mean'),maxwait_pct=('wait_percent','max')),'term_stalls.csv')
    save(pd.DataFrame(scores),'term_sample.csv');save(pd.DataFrame(loads),'term_load.csv')
    print('Independent reductions',len(tests),len(d),len(m),int(m.words.sum()),len(traces),len(scores))

def hybrids():
    """Independent check of placement, training selection, paired traces and counters."""
    import importlib.util
    spec=importlib.util.spec_from_file_location('head_cpu','experiments/p25/check_cpu.py')
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    root=R/'p25';lib=h('prebuilt/p25.so')
    protocol=h(root/'protocol.json');freeze=h(root/'freeze.json')
    doc=read(root/'protocol.json');bank=read(root/'freeze.json')
    assert bank['protocol']==protocol and bank['sha']==lib
    assert read(root/'cpu.json')=={'splits':564,'squares128':935904}
    tests=0;rows=[];scores=[];traces=[];loads=[];checks=[];train=[]
    gold=pd.read_csv(R/'paper_full.csv')
    for step,n in [('smoke',16),('check',576),('large',48)]:
        d=read(root/f'check_{step}.json')
        assert d['libsha']==lib and len(d['rows'])==n
        for x in d['rows']:
            g=x['plan'];t=mod.traffic(x['m'],x['n'],x['k'],g)
            assert all(t[q]==x[q] for q in t)
            if g['scope']!=2:assert x['output']==x['ref']
            if g['scope']!=1:
                assert sum(v['live'] for v in x['pack'])*(2 if x['native'] else 4)==t['one_way_pack']
            if step=='large':
                tag='half_nd' if x['native'] else 'fp'
                assert gold[(gold.name==tag)&(gold.reference=='full')].sha.item()==x['ref']
            tests+=1
    for q,name,base in [('nd','native','half_nd'),('fp','device','fp')]:
        v=root/f'grid_{q}.json';j=read(v)
        assert h(v)==bank['grids'][q] and j['seed']==doc['seeds'][0] and j['protocol']==protocol and j['libsha']==lib
        jobs=doc['candidates'][q];picked=bank['picked'][q]
        assert j['configs']==jobs and len(jobs)==72 and j['warm']==5 and j['blocks']==[3]*5
        assert set(j['outputs'])==set(jobs)==set(j['raw_us']) and len(set(j['outputs'].values()))==1
        for key,g in jobs.items():
            a,b,mask=mod.split(g)
            ts=j['raw_us'][key]
            assert len(ts)==15 and min(ts)>0
            train.append(dict(family=q,name=key,seed=j['seed'],mask=mask,cut_m=a,cut_n=b,**summarize(ts)))
        order=sorted(jobs,key=lambda key:np.median(j['raw_us'][key]))
        assert picked=={str(mask):next(k for k in order if not mask or jobs[k]['pb']%4==mask) for mask in range(4)}
        assert picked['0']==picked['2']
        g=jobs[picked['0']]
        for rep in (1,2,3):
            x=read(root/f'{name}_{rep}.json')
            if q=='fp':loads.append(verify_monitor(x,'p25'))
            s=x['scores']
            assert len(set(s['ii']))==len(set(s['jj']))==256
            for key,score in s['values'].items():
                assert score['num']==256**2 and score['nonfinite']==0
                key_,separator,unused=key.partition('_half_input')
                ref='half_ref' if separator else 'ref'
                scores.append(dict(rep=rep,seed=x['seed'],family=q,name=key_,reference=ref,
                     sha=x['outputs'][key_],ref=s[ref],coverage=s['coverage'],**score))
            for mask in (1,2,3):assert jobs[picked[str(mask)]]==x['configs'][q+'_mask'+str(mask)]
            assert g==x['configs'][q+'_hybrid'] and dict(g,pa=26)==x['configs'][q+'_serial']
            for tag in ('','_gap','_long','_split','_host'):
                label=name+tag
                u=read(root/f'{label}_{rep}.json')
                verify_trial(u)
                assert u['protocol']==protocol and u['freeze']==freeze and u['libsha']==lib
                assert u['condition']==label and u['seed']==doc['seeds'][rep] and u['rep']==rep
                assert u['pid']==x['pid'] and u['sources']==x['sources']
                assert u['blocks']==([41]*3 if tag=='_long' else [3]*13+[2])
                assert u['gap_sec']==(.016 if tag=='_gap' else 0.)
                if tag=='_split':
                    assert u['configs'][q+'_aic']==dict(g,scope=1)
                    assert u['configs'][q+'_pack']==dict(g,scope=2)
                    assert u['configs'][q+'_pack_full']==dict(g,scope=2,pa=0,pb=0)
                elif tag=='_host':
                    assert all(plan==dict(x['configs'][key],scope=3) for key,plan in u['configs'].items())
                else:assert u['configs']==x['configs']
                assert set(u['outputs'])=={key for key,plan in u['configs'].items() if plan.get('scope')!=2}
                for key,a in u['outputs'].items():
                    assert a==x['outputs'][key if key in ('rot','cast','three') else base]
                for key,obs in u['raw_us'].items():
                    rows.append(dict(rep=rep,seed=u['seed'],pid=u['pid'],name=key,condition=label,**summarize(obs)))
            c=read(root/f'clock_{name}_{rep}.json')
            assert c['libsha']==lib and c['rep']==rep and len(c['records'])==4
            for r in c['records']:
                key=r['name'];plan=x['configs'][key]
                assert plan==r['config'] and len(r['us_raw_ticks'])==60
                for i,a in enumerate(r['us_raw_ticks']):
                    assert a[0]>0 and a[1:]==[i,*mod.split(plan),25]
                    traces.append(dict(rep=rep,family=q,name=key,ordinal=i,unit='AIC' if i>=40 else 'AIV',ticks=a[0]))
            if rep==1:
                for key,plan in x['configs'].items():
                    if not key.startswith(q+'_') or plan.get('pa') not in (25,26):continue
                    t=mod.traffic(8192,8192,8192,plan)
                    for kernel in (['ar_head','ar_suffix'] if plan['pa']==25 else ['ar_cube','ar_pack','ar_suffix']):
                        a=t['tail_bytes'] if kernel=='ar_suffix' else t['head_bytes'] if kernel!='ar_pack' else 0
                        b=t['one_way_pack'] if kernel in ('ar_head','ar_pack') else 0
                        checks.append(dict(label='final_p25_'+key+'_'+kernel,expect_L1=a/2**30,expect_UB=b/2**30))
        checks.append(dict(label='final_p25_'+q+'_base',expect_L1=12 if q=='nd' else 24,expect_UB=0))
    assert len(set(a['pid'] for a in loads))==3
    pp=pd.read_csv(R/'profile_summary.csv')
    e=pd.DataFrame(checks).merge(pp,on='label',validate='one_to_one')
    assert len(e)==24,sorted(set(x['label'] for x in checks)-set(e.label))
    for col,pred in [('GM_to_L1_GiB','expect_L1'),('GM_to_UB_GiB','expect_UB'),('UB_to_GM_GiB','expect_UB')]:
        e[col+'_diff_B']=np.rint((e[col]-e[pred])*2**30).astype(int)
    assert (e.filter(like='_diff_B').abs()==0).all().all()
    save(e,'hybrid_pmu.csv')
    t=pd.DataFrame(traces)
    save(t,'hybrid_trace.csv')
    save(t.groupby(['family','name','unit','rep'],as_index=False).agg(min_ticks=('ticks','min'),
         mean_ticks=('ticks','mean'),max_ticks=('ticks','max')),'hybrid_groups.csv')
    save(pd.DataFrame(scores),'hybrid_accuracy.csv')
    save(pd.DataFrame(loads),'hybrid_load.csv')
    save(pd.DataFrame(train),'hybrid_train.csv')
    save(pd.DataFrame(rows),'hybrid_by_process.csv')
    print('P25 layouts',tests,len(train),len(scores),len(rows),len(t),len(e),e.filter(like='_diff_B').abs().max().to_dict())

if __name__=='__main__':
    for name in (sys.argv[1:] or ['tail','vendor','matched','reciprocal','pins','rect','weights','weight_full','terms','term_full','hybrids']):
        globals()[name]()
