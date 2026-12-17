"""Recompute the displayed numbers of Table 1 from raw primary events and full outputs.
Also check a selection of other values against the text, with no TeX dependency."""
from pathlib import Path
import csv,re,json,hashlib
import numpy as np
import pandas as pd
R=Path('results')
def load(tag):return pd.read_csv(R/(tag+'.csv'),float_precision='round_trip')
def event(mode,key,field='median_us'):
    t=perf[(perf.condition==mode)&(perf.name==key)]
    return t[field].item()/1000
def sc(v,d=2):
    m,e=('%.*e'%(d,v)).split('e')
    return '$'+m+r'{\times}10^{'+str(int(e))+'}$'
def norm(s):return re.sub(r'\s+',' ',s.replace(r'\times',' x ').replace('{ x }',' x ')).strip()
def manuscript(file):return Path('paper',file+'.tex').read_text(encoding='utf8')
def main():
    global perf
    assert __debug__
    perf=load('performance').query('m==8192 and n==8192 and k==8192 and batch==1')
    full=load('all_full_reference')
    table=load('all_full_summary')
    docs=[json.loads((R/f'formal/device_8192_8192_8192_1_0_p{i}.json').read_bytes()) for i in range(1,4)]
    refnames={q for q,g in docs[0]['configs'].items() if g['alg'] in [-1,0]}
    medians={k:np.median(np.concatenate([r['raw_us'][k] for r in docs])) for k in refnames}
    base=min(medians,key=medians.get)
    assert base=='fp'
    mapping=[(base,'Binary32'),('cast','Single'),('onlyA','Correct $A$'),('onlyB','Correct $B$'),
             ('w64','$W_{64}$'),('rot',r'\rname{}'),('L86',r'$\lambda=86$'),('three','Three terms'),
             ('scaled','Scaled three'),('adaptive','Guarded scaled')]
    tex=manuscript('evaluation');results=[]
    for key,title in mapping:
        observed=[t['raw_us'][key] for t in docs]
        assert np.shape(observed)==(3,41)
        p,med,q=np.percentile(observed,[10,50,90])/1000
        scores=full[(full.name==key)&(full.reference=='full')]
        assert len(scores)==3 and set(scores.seed)=={t['seed'] for t in docs}
        assert scores['num'].sum()==201326592 and scores.nonfinite.sum()==0
        failure=scores.fail4_count.sum()/scores['num'].sum()
        rf=scores.rf.median()
        row=title+f' & {med:.2f} & {p:.2f}--{q:.2f} & {sc(rf)} & {100*failure:.2f}'+r'\\'
        assert row in tex,(key,row)
        assert abs(med-event('device',key))<1e-10
        assert abs(table.query('name==@key and reference=="full"').median_rf.item()-rf)<1e-15
        results.append(dict(key=key,observations=123,outputs=scores['num'].sum(),time_ms=med,
             p10_ms=p,p90_ms=q,rf=rf,failures=scores.fail4_count.sum(),fail_pct=100*failure,tex=row))
    text=norm(tex)
    facts=[]
    def check(source,metric,value,format_='.2f'):
        literal=format(value,format_)
        assert literal in text,(source,metric,value,literal)
        facts.append(dict(source=source,quantity=metric,value=value,printed=literal))
    for mode,name in [('half','half_nd'),('half','half_pk'),('half_gap','half_nd'),('half_gap','half_pk'),
       ('device','rot_mix'),('device','rot_wave'),('gap','rot'),('host','rot'),('phase','rot_s1'),('phase','rot_s2'),('phase','w64_s5')]:
        check('performance.csv',mode+'/'+name,event(mode,name))
    for mode in ['host','gap']:
        v=load('speedup').query('m==8192 and k==8192 and name=="rot" and condition==@mode').iloc[0]
        check('speedup.csv',mode+' baseline',v.baseline_us/1000)
    c=load('cohort_summary').query('condition=="device" and name=="rot"').iloc[0]
    for col in ['pooled_ratio','boot_ratio025','boot_ratio975']:check('cohort_summary.csv',col,c[col],'.3f')
    continuous=load('continuous_summary').query('rep==0').set_index('name')
    for nm in ['fp','rot']:check('continuous_summary.csv',nm,continuous.at[nm,'median_us']/1000)
    check('continuous_summary.csv','rot ratio',continuous.at['rot','ratio'],'.3f')
    assert continuous.at['half_pk','windows_below']==0 and continuous.at['half_pk','windows']==9
    for name,keys in [('final_rot_old',['aic_cube_pct']),('final_rot',['aic_cube_pct','aic_mte1_pct','aic_mte2_pct','aic_L2_hit'])]:
        z=load('profile_summary').set_index('label').loc[name]
        for key in keys:check('profile_summary.csv',name+' '+key,z[key],'.1f')
    for name in ['rot','three','strict']:
        us=load('p4_timings').query('name==@name and condition=="load"').median_us.item()
        check('p4_timings.csv',name,us/1000)
    for name in ['rot','term_ring']:
        z=load('term_full_summary').set_index('name').loc[name]
        check('term_full_summary.csv',name+' ms',z.device_us/1000)
        assert norm(sc(z.rf_median)) in text
    for name in ['D79','rot']:
        us=load('p6_timings').query('name==@name and condition=="refined_joint"').median_us.item()
        check('p6_timings.csv',name,us/1000)
    for tag,key in [('integer_lambda','L90'),('dyadic_grid',104),('weighted_integer','W69')]:
        s=load('theory/'+tag);x=s.loc[s.worst_relative.idxmin()]
        assert (x.j if tag=='dyadic_grid' else x.method)==key
        assert norm(sc(x.worst_relative,5)) in text,(key,sc(x.worst_relative,5))
    t=load('scalar_pairs').set_index('name')
    for key in ['cast','w64','D64','D79','D853']:assert t.at[key,'numerical_mismatch']==0 and t.at[key,'num']==63488**2
    for key in ['D64s8','rot']:check('scalar_pairs.csv',key,t.at[key,'numerical_mismatch'],',d')
    z=load('weight_pairs').set_index('difference')
    check('weight_pairs.csv','W69',z.at[0,'mismatch'],',d')
    assert z.at[1,'mismatch']==0
    m=load('model_test')
    assert len(m)==32 and (m.oracle==m.model).sum()==10
    check('model_test.csv','regret model',m.regret_model.median()*100)
    check('model_test.csv','regret 86',m.regret_86.median()*100)
    check('model_test.csv','maximum regret',m.regret_model.max()*100,'.0f')
    for limit,passed,faster in [(1e-5,20,11),(1e-6,8,5)]:
        row=load('target_summary').query('criterion=="abs_rf" and limit==@limit').iloc[0]
        assert (row.total,row.rot_eligible,row.rot_faster)==(36,passed,faster)
        check('target_summary.csv',str(limit),row.max_rot_speed)
    v=load('square_summary').query('n==1280').set_index('law')
    for k in ('rot_rf','fp_rf'):
        assert norm(sc(v.at['plus',k])) in text
        check('square_summary.csv','sign flip '+k,v.at['minus',k],'.3g')
    for tag in ['normal','chol','mag-6']:
        val=load('stress_summary').query('kind==@tag and name=="rot"').median_rf.item()
        assert norm(sc(val)) in text,(tag,sc(val))
    pd.DataFrame(results).to_csv(R/'paper_table.csv',index=False,lineterminator='\n')
    pd.DataFrame(facts).to_csv(R/'paper_crosscheck.csv',index=False,lineterminator='\n')
    print('PASS. All ten table rows reconstructed from events. Other numeric text checks',len(facts))
if __name__=='__main__':main()
