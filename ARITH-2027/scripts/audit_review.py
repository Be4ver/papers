"""Offline validation of the evidence shared with the manuscript.
The public material includes historical binary digests, no compiled NPU binaries or login paths."""
from validate import primary_evidence,accuracy,portability,theory,sources,read,passed,h,data
from aggregate import lib,R
from review_ext import verify_trial
import json,os,sys
import numpy as np
import pandas as pd
def windows():
    plan=read(R/'p26/plan.json')
    reference=data('all_full_reference').query("reference=='full'")
    a=data('continuous_summary')
    calls=0
    ids=set()
    for j in (1,2,3):
        z=read(R/f'p26/run_{j}.json')
        assert z['plan']==h(R/'p26/plan.json') and z['libsha']==lib and z['rep']==j
        assert z['blocks']==[492]*3 and z['configs']==plan['configs'] and z['seed']==plan['seeds'][j-1]
        ids.add(z['pid'])
        verify_trial(z)
        for name,raw in z['raw_us'].items():
            calls+=len(raw)
            k='rot' if name=='rot_s1' else name
            assert z['post_hash'][name]==reference[(reference.seed==z['seed'])&(reference.name==k)].sha.item()
            assert abs(np.median(raw)-a.query('rep==@j and name==@name').median_us.item())<1e-7
    assert len(ids)==3 and calls==57564
    for key in plan['configs']:
        v=[read(R/f'p26/run_{j}.json')['raw_us'][key] for j in [1,2,3]]
        assert abs(np.median(v)-a.query('rep==0 and name==@key').median_us.item())<1e-7
    passed('sustained windows, measured values and post-run hashes',timings=calls)
def transfer():
    from square_plan import make_plan,order
    plan=read(R/'p27/plan.json')
    assert plan==make_plan()
    summary=data('square_statistics').set_index(['n','law','name'])
    refs=data('square_regeneration').set_index(['n','law','rep'])
    calls=0;ids=set();series={};pairs={}
    for j in (1,2,3):
        for idx,(n,law) in enumerate(order(plan,j)):
            z=read(R/f'p27/run_{n}_{law}_{j}.json')
            assert z['plan']==h(R/'p27/plan.json') and z['libsha']==lib and z['rep']==j and z['ordinal']==idx
            assert z['configs']==plan['shapes'][str(n)]['configs'] and z['seed']==plan['seed_offsets'][j-1]+n
            ids.add(z['pid'])
            verify_trial(z)
            if law!='iid':assert pairs.setdefault((j,n),z['magnitudes'])==z['magnitudes']
            rec=refs.loc[n,law,j]
            assert rec.sha==z['refsha'] and [rec.source_a,rec.source_b]==z['sources']
            assert rec.bound==n*(2**19)*(2**19+32)<2**53 and rec.integer_checks==5
            for name,raw in z['raw_us'].items():
                calls+=len(raw)
                series.setdefault((n,law,name),[]).append([np.array(raw),z['scores'][name]['rf']])
    assert calls==53136 and len(ids)==3 and len(series)==432
    for key,vals in series.items():
        assert len(vals)==3
        assert np.isclose(np.median([v[0] for v in vals]),summary.loc[key].median_us,rtol=1e-11,atol=1e-9)
        assert np.isclose(np.median([v[1] for v in vals]),summary.loc[key].median_rf,rtol=1e-11,atol=1e-16)
    passed('unseen dimensions, paired magnitudes and reference hashes',timings=calls,datasets=72)
def main():
    if not __debug__:raise RuntimeError('Enable Python assertions')
    inputs=primary_evidence(artifact_sha=lib)
    accuracy(inputs);portability();theory();sources()
    windows();transfer()
    print('This validates archived evidence. To check hardware outputs, use bash scripts/replay.sh verify 1.')
if __name__=='__main__':main()
