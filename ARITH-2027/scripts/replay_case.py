"""Replay output hashes with newly built kernels. No historical measurements are updated."""
import argparse,json,csv,os,sys,hashlib
from pathlib import Path
from lab import *
from metrics import score,refpair
from locked import seeds
from portable_normal import reconstruct,src
from quiet_core import sample
from tail_lab import TailLab
from term_lab import TermLab
def run(root,case,rep):
    if not __debug__:raise RuntimeError('Enable Python assertions')
    import re
    physical=os.getenv('LAB_PHYSICAL','7')
    pid=os.getpid()
    live=[s for s in sample().splitlines() if re.search(r'^\|\s*'+re.escape(physical)+r'\s+\d+\s*\|\s*'+str(pid)+r'\s+',s)]
    if not live:raise RuntimeError('Cannot confirm the physical device for the current PID')
    print('Mapped device',live[0],flush=True)
    original=root/'results'
    def data(k):return json.loads((original/(k+'.json')).read_bytes())
    def table(k):
        with (original/(k+'.csv')).open(encoding='utf8') as f:return list(csv.DictReader(f))
    if case in ('smoke','main'):
        n=512 if case=='smoke' else 8192
        manifests=[data(f'formal/{mode}_{n}_{n}_{n}_1_0_p{rep}') for mode in ('device','half')]
        a=manifests[0]
        assert a['seed']==seeds[rep-1]
        if n==512:
            rows=[t for t in table('curve') if int(t['m'])==n==int(t['n'])==int(t['k']) and int(t['seed'])==a['seed']]
            expected={t['name']:t['sha_gemm'] for t in rows}
            for name in ['half_nd','half_pk','half_dev']:expected[name]=expected['cast']
        else:
            expected={t['name']:t['sha'] for t in table('all_full_reference') if int(t['seed'])==a['seed'] and t['reference']=='full'}
        obj=Lab
    else:
        assert case in ['p23','p24','p25']
        n=8192;obj={'p23':TailLab,'p24':TermLab,'p25':Lab}[case]
        manifest={'p23':'p23/device_','p24':'p24/device_8192_','p25':'p25/device_'}[case]
        a=data(manifest+str(rep));manifests=[a];expected=dict(a['outputs'])
        if case=='p25':
            b=data('p25/native_'+str(rep))
            manifests.append(b);expected.update(b['outputs'])
    seed=a['seed']
    if n==8192 and src(seed).exists():
        operands=[]
        rebuilt=reconstruct(seed,sink=operands)
        assert rebuilt['correct'] and rebuilt['n']==n*n
        x,y=[s.reshape(n,n) for s in operands]
    else:x,y=io(n,n,n,seed=seed)
    inputs=[digest(x),digest(y)]
    assert all(man['sources']==inputs for man in manifests)
    indices=np.arange(n) if n==512 else np.sort(np.random.default_rng(seed+509).choice(n,256,replace=False))
    refs=[refpair(x[indices],y[:,indices]),refpair(x[indices].astype('e'),y[:,indices].astype('e'))]
    totals=[]
    for man in manifests:
        native=bool(man.get('native',False))
        c=obj(x,y,native=native)
        if case in ('p23','p24'):c.create(20*4*3*32768*4,True)
        try:
            for name,cfg in man['configs'].items():
                if cfg.get('scope',0)==2 or name not in expected:continue
                c.poison()
                one(c,cfg)
                z=c.result()
                if case in ('p23','p24'):c.guards()
                actual=digest(z)
                t=z[np.ix_(indices,indices)]
                rf=score(t,*refs[0])['rf']
                rfh=score(t,*refs[1])['rf'] if native or name=='cast' else None
                print(case,name,actual[:12],rf,rfh,flush=True)
                if actual!=expected[name]:raise AssertionError((case,name,actual,expected[name]))
                totals.append(dict(method=name,native=native,config=cfg,sha=actual,rf_original=rf,rf_rounded=rfh))
        finally:c.close()
    if case in ('smoke','main'):
        assert {'fp','fp_vendor','cast','rot','onlyA','onlyB','three','w64','scaled','adaptive','half_nd','half_pk','half_dev'}<={t['method'] for t in totals}
    elif case in ('p23','p24','p25'):
        assert len(totals)==sum(len(m['configs']) for m in manifests)
    lib=Path(os.environ['MPG_LIB'])
    fact=dict(case=case,rep=rep,seed=seed,inputs=inputs,new_lib=digest(lib.read_bytes()),source_lib=a['libsha'],
       n=n,outputs=totals,checked_whole_words=n*n*len(totals),rf_coverage='full' if n==512 else 'sample256x256',
       rows=indices.tolist(),columns=indices.tolist(),acl=os.getenv('MPG_DEVICE'),physical=physical)
    out=Path('results')/f'replay_{case}_{rep}.json'
    with out.open('x') as f:json.dump(fact,f,indent=1)
    print('REPLAY PASS',case,rep,len(totals),'full output hashes',n*n*len(totals),'words',flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('archive',type=Path);p.add_argument('case',choices=['smoke','main','p23','p24','p25'])
    p.add_argument('rep',type=int,choices=[1,2,3],default=1,nargs='?')
    t=p.parse_args()
    run(t.archive,t.case,t.rep)
