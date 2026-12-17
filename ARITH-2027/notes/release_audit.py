"""Check the independent archive replay, including nonpublic machine logs.
Usage from the full tree: python notes/release_audit.py [--review PATH].
No calls to the device. No files are modified. A separate integer-dot check lives in tests/witnesses.
"""
import argparse,csv,hashlib,json,math,os
from pathlib import Path
from zipfile import ZipFile

P=Path(__file__).resolve().parents[1]
R=P/'results'
T=R/'pack_test'
V=R/'verification'
seeds=[3102401,3102417,3102429]
four={'main':'extended','smoke':'extended','p23':'p23','p24':'p24','p25':'p25'}
def read(p):return json.loads(p.read_bytes())
def csvread(p):
    with p.open('r',encoding='utf8') as f:return list(csv.DictReader(f))
def hashfile(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def manifest(b):
    entries={}
    for line in b.decode('utf8').splitlines():
        sig,rel=line.split('  ',1)
        assert rel not in entries and len(sig)==64 and int(sig,16)>=0
        entries[rel]=sig
    return entries
def compare(path):
    base=manifest((V/'core_review_manifest.txt').read_bytes())
    assert len(base)==4024
    d=R/'final_replay'
    assert hashfile(path)==(d/'arith2027_review.zip.sha256').read_text().split()[0]
    with ZipFile(path) as z:
        assert hashlib.sha256(z.read('two_products/SHA256SUMS')).hexdigest()==(d/'sha.txt').read_text().split()[0]
        names=z.namelist()
        new=manifest(z.read('two_products/SHA256SUMS'))
        assert names==['two_products/'+n for n in new]+['two_products/SHA256SUMS']
        assert not (base.keys()-new.keys())
        changed={n for n,h in base.items() if new[n]!=h}
        added=new.keys()-base.keys()
        assert changed=={'README.md'}
        assert added=={'tests/witnesses/'+n for n in ('check.py','README.md','evidence/maxima.csv','evidence/summary.csv',
            'sample_3102401.csv','sample_3102417.csv','sample_3102429.csv')},added
        for name,h in new.items():
            if name!='README.md':assert hashfile(P/name)==h,name
            assert hashlib.sha256(z.read('two_products/'+name)).hexdigest()==h,name
        assert z.read('two_products/README.md')==(P/'notes/reviewer.md').read_bytes().replace(b'](../',b'](')
        print('PASS archive',len(new),'files. Identical core',len(base)-len(changed),'changed',sorted(changed),'new witnesses',len(added))
def load_run(p):
    logs=list((p/'load').glob('*.vacant'))
    assert logs and (p/'before.txt').exists() and (p/'after.txt').exists()
    for s in logs:
        slots=[a for a in csvread(s) if a['device']=='7']
        assert len(slots)>=2 and slots[-1]['no_visible_process']=='True' and slots[-1]['usage']=='0',s
        if not s.stem.startswith('prof_'):
            pids=[t.split(',') for t in s.with_suffix('.pids').read_text().splitlines()]
            assert pids
            for t in pids:assert all(pid in ('',t[1]) for pid in t[2:]),(s,t)
        assert s.with_suffix('.end').stat().st_size>0
    return len(logs)
def trial(p):
    a=read(p)
    mode,rep,seed,n=a['case'],a['rep'],a['seed'],a['n']
    assert p.name=='replay_%s_%d.json'%(mode,rep)
    assert (int(a['physical']),int(a['acl']))==(7,1)
    assert a['source_lib']==a['new_lib']==hashfile(P/'prebuilt'/(four[mode]+'.so'))
    assert a['source_lib'] in (p.parent/'binaries.txt').read_text()
    if mode in ('smoke','main'):
        assert seed==seeds[rep-1]
        man=[read(R/'formal'/(t+f'_{n}_{n}_{n}_1_0_p{rep}.json')) for t in ('device','half')]
        if mode=='smoke':
            assert n==512
            expected={t['name']:t['sha_gemm'] for t in csvread(R/'curve.csv') if
                int(t['m'])==n==int(t['n'])==int(t['k']) and int(t['seed'])==seed}
            for name in ['half_nd','half_pk','half_dev']:expected[name]=expected['cast']
        else:
            assert n==8192
            expected={t['name']:t['sha'] for t in csvread(R/'all_full_reference.csv') if int(t['seed'])==seed and t['reference']=='full'}
    else:
        prefix='device_8192_' if mode=='p24' else 'device_'
        man=[read(R/mode/f'{prefix}{rep}.json')]
        if mode=='p25':man.append(read(R/mode/f'native_{rep}.json'))
        expected={k:v for g in man for k,v in g['outputs'].items()}
    assert all(t['seed']==seed and t['sources']==a['inputs'] for t in man)
    conf={k:v for t in man for k,v in t['configs'].items() if v.get('scope')!=2 and k in expected}
    rows=a['outputs']
    assert len(rows)==len(conf) and {t['method']:t['config'] for t in rows}==conf
    for t in rows:
        assert t['sha']==expected[t['method']] and math.isfinite(t['rf_original'])
    assert a['checked_whole_words']==n*n*len(rows)
    assert len(a['columns'])==len(a['rows'])==(512 if n==512 else 256)
    return n,len(rows)
def bench(p):
    count=0
    for f in sorted((p/'formal').glob('*.json')):
        a,b=read(f),read(R/'formal'/f.name)
        assert a.keys()==b.keys()
        assert all(a[k]==b[k] for k in a if k not in ('pid','raw_us','timeline','script'))
        assert [{k:d[k] for k in ('key','turn','warm','count')} for d in a['timeline']]==[
            {k:d[k] for k in ('key','turn','warm','count')} for d in b['timeline']]
        assert set(a['raw_us'])==set(a['configs']) and a['warm']==10
        for x in a['raw_us'].values():
            assert len(x)==41 and all(0<y<math.inf for y in x)
            count+=len(x)
    assert count==2501
    print('PASS independent timing schedule',count,'observations outside paper table')
def profiles(p):
    rows=csvread(p/'profile_summary.csv')
    assert {v['label'] for v in rows}=={'fp_ar_cube','half_pk_ar_cube','rot_ar_cube','rot_ar_pack'}
    for d in rows:
        g=p/'profiles'/d['label']
        path,m,k,tag,u,b=(g/'config.txt').read_text().splitlines()
        assert tag==m+'_'+k==d['label']
        assert u.split()[0]==hashfile(p/Path(path).relative_to('results'))==hashfile(P/path)
        assert b.split()[0]==read(P/path)['libsha'] and m in read(P/path)['configs']
        op=csvread(g/'OpBasicInfo.csv')[0]
        assert op['Op Name']==d['kernel'] and op['Device Id']=='1'
        assert abs(float(d['task_us'])-float(op['Task Duration(us)']))<1e-5
        assert int(op['Block Dim'])==(40 if k=='ar_pack' else 20)
        assert len(list(g.glob('*.csv')))>=6
    print('PASS profiles',len(rows),'exact recorded configurations and binaries')

def references(rep):
    assert rep in (2,3)
    d=T/f'reference{rep}'
    for rel in (f'paper{rep}_inputs.json',f'paper{rep}_raw.json'):
        assert hashfile(d/rel)==hashfile(R/rel)
    raw=read(d/f'paper{rep}_raw.json')
    assert len(raw['rows'])==39 and all(t['source']=='capture' for t in raw['rows'])
    seed=seeds[rep-1]
    fn=f'full_reference_{seed}.json'
    a,b=read(d/fn),read(R/fn)
    for key in ('full','full_abs','half','half_abs'):
        for obj in (a,b):assert obj[key].pop('sec')>0
    assert a==b
    table=f'paper{rep}_full.csv'
    x,y=csvread(d/table),csvread(R/table)
    assert x==y and len(x)==47
    assert all(z['coverage']=='full' and int(z['num'])==8192**2 for z in x)
    print('PASS',seed,'39 captures, four complete FP64 checksums and',len(x),'full score records')
def witnesses():
    d=P/'tests'/'witnesses'
    for rep,seed in enumerate(seeds,1):
        f=d/f'sample_{seed}.csv'
        stamp=f'Captured {seed} {len(csvread(f))} 14 full arrays checked {hashfile(f)}'
        assert (R/f'witness_{rep}.log').read_text().strip()==stamp
    summ=csvread(d/'evidence/summary.csv')
    worst=csvread(d/'evidence/maxima.csv')
    assert len(worst)==len(summ)==33
    for z in summ:
        assert int(z['num'])==1024 and int(z['k'])==8192 and float(z['fp64_rf'])<1e-14
        assert float(z['exact_rf'])>=float(z['fp64_rf'])
    assert {(z['name'],z['seed']) for z in summ}=={(z['name'],z['seed']) for z in worst}
    assert (V/'witness.log').read_text(encoding='utf8').count('11 worst-value checks')==3
    print('PASS retained integer-dot records and collection digests')
def check():
    assert __debug__
    core=(T/'review.sha256').read_text().split()
    assert core==['e84b6ad7090c99e657225894ba8d7904a8c9a9453caf854e3fa1253da46377d2','arith2027_review.zip']
    assert '55 sources, 5219 lines, 29 axiom audits' in (V/'public_lean.log').read_text()
    assert len([a for a in (V/'public_smt.log').read_text().splitlines() if a.endswith(' unsat')])==34
    assert read(V/'browser.json')==dict(states=1194,rows=2787,groups=199,page_errors=[],external_requests=[])
    total={512:0,8192:0}
    checks=0
    for lab in ('bench1','profile3','extensions2','reference2','reference3'):
        d=T/lab
        assert 'Replay complete.' in d.with_suffix('.log').read_text(encoding='utf8')
        checks+=load_run(d)
        for file in sorted(d.glob('replay_*.json')):
            n,count=trial(file)
            total[n]+=count
    assert total=={512:80,8192:196} and checks==18
    print('PASS archive hardware replay kernels, configurations and full hashes',total,'including repeats. Load checks',checks)
    bench(T/'bench1')
    profiles(T/'profile3')
    for rep in (2,3):references(rep)
    witnesses()
    print('PASS clean proof and browser check records')
    d=R/'final_replay'
    assert load_run(d/'smoke3')==1 and trial(d/'smoke3'/'replay_smoke_3.json')==(512,20)
    assert (d/'witness_linux.log').read_text()==(V/'witness.log').read_text()
    lines=(d/'sha.txt').read_text().splitlines()
    assert 'PASS identical integer reports on aarch64' in lines
    for fn in ('summary.csv','maxima.csv'):
        h=hashfile(P/'tests/witnesses/evidence'/fn)
        assert (h+'  tests/witnesses/evidence/'+fn) in lines and (h+'  tmp/witnesses/'+fn) in lines
    text=(V/'final_public.log').read_text()
    assert 'PASS SHA256SUMS 4031 files' in text and text.count('PASS identical integer evidence')==2
    print('PASS final candidate smoke and independent ARM / Windows dot-product records')
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--review',type=Path)
    args=parser.parse_args()
    check()
    if args.review:compare(args.review)
