"""Quantify the primary normal seed using the full double reference. Host-only."""
import json,csv,sys
from pathlib import Path
import numpy as np
from full_reference import root,sha
from metrics import score
if __name__=='__main__':
    p=Path('results/p23')
    d=json.loads((p/'check_large.json').read_bytes())
    seed=d['rows'][0]['seed']
    meta=json.loads(Path(f'results/full_reference_{seed}.json').read_bytes())
    def read(name):return np.load(root(seed)/(name+'.npy'),mmap_mode='r')
    A=read('full');D=read('full_abs')
    assert sha(A)==meta['full']['sha'] and sha(D)==meta['full_abs']['sha']
    base=next(z for z in csv.DictReader(open('results/paper_full.csv')) if z['name']=='fp' and z['reference']=='full')
    assert int(base['seed'])==seed
    rows=[]
    for record in d['rows']:
        key=record['sha'];v=read(key)
        assert sha(v)==key and v.shape==(8192,8192)
        stat=score(v,A,D,base=float(base['norm']))
        stat.update({f'fail{k}_count':int(round(stat[f'fail{k}']*v.size)) for k in (3,4,5)})
        rows.append(dict(name=record['name'],q=record['q'],difference=record['difference'],seed=seed,
              coverage='full',sha=key,lib=d['lib'],**stat))
        print(record['name'],stat['rf'],stat['fail4'],flush=True)
    with (p/'full.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,list(rows[0]));w.writeheader();w.writerows(rows)
