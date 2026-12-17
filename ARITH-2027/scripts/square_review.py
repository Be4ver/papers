"""Audit P27 logs and exact dyadic inputs separately. --regenerate checks the reference bytes."""
from aggregate import *
from square_plan import make_plan,order,subset,matrices
from review_ext import verify_trial,verify_monitor,h,read
from pathlib import Path
def main(regenerate):
    root=R/'p27';p=read(root/'plan.json')
    assert p==make_plan()
    ref=h(root/'plan.json')
    times=defaultdict(list);scores=[];loads=[];pairs={};refs=[];processes=[];samples=0
    for rep in (1,2,3):
        pid=None
        for j,(n,law) in enumerate(order(p,rep)):
            a=read(root/f'run_{n}_{law}_{rep}.json')
            assert a['plan']==ref and a['libsha']==lib and a['ordinal']==j and a['law']==law
            assert a['m']==a['n']==a['k']==n and a['seed']==p['seed_offsets'][rep-1]+n and a['rep']==rep
            assert a['configs']==p['shapes'][str(n)]['configs'] and a['gap_sec']==0
            assert a['warm']==10 and a['blocks']==[3]*13+[2]
            assert a['device']=='1' and a['shuffle']==a['seed']+2000000+j
            if pid is None:loads.append(verify_monitor(a,'p27'));pid=a['pid']
            assert a['pid']==pid
            verify_trial(a)
            rng=np.random.default_rng(a['shuffle'])
            assert [v['key'] for v in a['timeline']]==[str(k) for _ in range(15) for k in rng.permutation(list(a['configs']))]
            ii,jj=subset(n,a['seed'])
            assert ii.tolist()==a['ii'] and jj.tolist()==a['jj']
            assert a['coverage']==('full' if len(ii)==n else 'sample')
            if law in ['plus','minus']:
                assert pairs.setdefault((n,rep),a['magnitudes'])==a['magnitudes']
            if regenerate:
                import hashlib
                digest=lambda v:hashlib.sha256(np.ascontiguousarray(v)).hexdigest()
                x,y=matrices(n,a['seed'],law)
                assert [digest(x),digest(y)]==a['sources'] and [digest(abs(x)),digest(abs(y))]==a['magnitudes']
                l=x[ii].astype('d')*2**19;b=y[:,jj].astype('d')*2**19
                assert np.array_equal(l,np.rint(l)) and np.array_equal(b,np.rint(b))
                assert np.max(abs(l))<=2**19 and np.max(abs(b))<=2**19+32 and n*2**19*(2**19+32)<2**53
                if law!='iid':
                    assert np.array_equal(x[:,:n//2],x[:,n//2:])
                    alt=l[:,:n//2]@(b[:n//2]+b[n//2:])
                else:alt=l@b
                z=np.ldexp(alt,-38)
                assert digest(z)==a['refsha']
                # Five full integer dot products, including two corners of the selected submatrix.
                v=len(ii)
                for i,k in [(0,0),(v-1,v-1),(0,v-1),(v//2,v//3),(2*v//3,v//2)]:
                    assert np.dot(l[i].astype('int64'),b[:,k].astype('int64'))==int(alt[i,k])
                refs.append(dict(n=n,law=law,rep=rep,source_a=a['sources'][0],source_b=a['sources'][1],
                     outputs=z.size,sha=a['refsha'],bound=n*2**19*(2**19+32),integer_checks=5))
                del x,y,z,l,b,alt
                print('Reconstructed',n,law,rep,flush=True)
            assert len(a['outputs'])==len(a['scores'])==len(a['configs'])==18
            assert len(set(a['outputs'][nm] for nm in ['cast','half_pk','half_dev','half_nd']))==1
            assert a['outputs']['rot']==a['outputs']['rot_s1']
            for key,raw in a['raw_us'].items():
                times[n,law,key].append(raw)
                samples+=len(raw)
                processes.append(dict(n=n,law=law,rep=rep,seed=a['seed'],name=key,**summarize(raw)))
                for tag in ['scores','rounded']:
                    if key not in a[tag]:continue
                    row=a[tag][key]
                    assert row['num']==len(ii)**2 and row['nonfinite']==0
                    scores.append(dict(n=n,law=law,name=key,rep=rep,seed=a['seed'],reference=tag,coverage=a['coverage'],sha=a['outputs'][key],**row))
    assert len(set(x['pid'] for x in loads))==3 and samples==53136 and len(pairs)==24
    df=pd.DataFrame(scores);rows=[]
    for (n,law,key),obs in sorted(times.items()):
        metrics=summarize(np.ravel(obs));assert np.shape(obs)==(3,41)
        cfg=p['shapes'][str(n)]
        alg=cfg['configs'][key]['alg']
        s=df[(df.name==key)&(df.n==n)&(df.law==law)&(df.reference=='scores')]
        assert len(s)==3
        med=metrics['median_us']
        rows.append(dict(n=n,law=law,training_n=cfg['training_n'],name=key,alg=alg,
              scope='native' if key.startswith('half_') else ('pre' if key=='rot_s1' else 'device'),count=123,**metrics,
              eff_tflops=2*n**3/med/1e6,executed_tflops=2*n**3*multipliers[alg]/med/1e6,
              coverage=s.coverage.iloc[0],median_rf=s.rf.median(),max_rf=s.rf.max(),
              cancel_f=s.cancel_f.median(),median_fail4=s.fail4.median(),worst_abs=s.max_abs.max()))
    t=pd.DataFrame(rows);chart=[];decisions=[]
    for (n,law),group in t.groupby(['n','law']):
        t0=group[group.scope=='device'].set_index('name')
        fp=t0[t0.alg.isin([0,-1])]
        assert len(fp)==5
        best=fp.median_us.idxmin();f=fp.loc[best];z=t0.loc['rot']
        t.loc[group.index,'vs_best_fp']=f.median_us/group.median_us
        chart.append(dict(n=n,law=law,training_n=z.training_n,fastest=best,fp_us=f.median_us,rot_us=z.median_us,ratio=f.median_us/z.median_us,
            three_saving=1-z.median_us/t0.loc['three'].median_us,coverage=z.coverage,fp_rf=f.median_rf,rot_rf=z.median_rf,
            acceleration_conditioned_on_accuracy=z.max_rf<=1e-5 and f.max_rf<=1e-5 and f.median_us>z.median_us,
            cancel_f=z.cancel_f,rf_amplification=z.median_rf/f.median_rf))
        for limit in p['limits']:
            passed=t0[t0.max_rf<=limit]
            base=fp[fp.max_rf<=limit]
            eligible='rot' in passed.index
            decisions.append(dict(n=n,law=law,limit=limit,coverage=z.coverage,methods=len(passed),
                    best=passed.median_us.idxmin() if len(passed) else 'none',rot_eligible=eligible,fp_eligible=len(base)>0,
                    speed_if_eligible=base.median_us.min()/z.median_us if eligible and len(base) else np.nan))
    out=pd.DataFrame(chart)
    assert len(out)==24 and len(t)==432
    if regenerate:save(pd.DataFrame(refs),'square_regeneration.csv')
    save(df,'square_accuracy.csv');save(t,'square_statistics.csv');save(pd.DataFrame(processes),'square_processes.csv')
    save(pd.DataFrame(decisions),'square_eligibility.csv');save(out,'square_summary.csv');save(pd.DataFrame(loads),'square_load.csv')
    print(out[['n','law','training_n','fastest','ratio','fp_rf','rot_rf','cancel_f']].to_string(index=False))
    print('PASS P27',samples,'events and',len(df),'accuracy records')
if __name__=='__main__':main('--regenerate' in sys.argv)
