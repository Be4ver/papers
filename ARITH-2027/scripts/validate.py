"""Read-only integrity checks of primary evidence. No CANN, compiler, Git, or network needed.
Run with the directory containing CMakeLists.txt as the working directory."""
from collections import Counter,defaultdict
import re,hashlib,csv,sys,json,ast,subprocess,shutil,os
from pathlib import Path
import numpy as np
import pandas as pd
from locked import variants,shape_set,seeds
from recipes import trials,primary
from review_ext import verify_trial
R=Path('results')
def read(p):return json.loads(Path(p).read_bytes())
def h(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def data(s):return pd.read_csv(R/(s+'.csv'),float_precision='round_trip')
def passed(what,**counts):
    print('PASS',what,*(f'{k}={v}' for k,v in counts.items()),flush=True)
def revision():
    n=0;libs={}
    for path in [Path('prebuilt/SHA256SUMS'),*sorted(Path('revisions').glob('*/SHA256SUMS'))]:
        root=Path('.') if path.parent.name=='prebuilt' else path.parent
        for sig in path.read_text().splitlines():
            name,rel=sig.split(None,1)
            assert '..' not in Path(rel).parts and not Path(rel).is_absolute()
            assert h(root/rel)==name,(path,rel)
            if rel.endswith('.so'):libs[name]=str(root/rel)
            n+=1
    assert {h(f) for p in ['prebuilt','revisions'] for f in Path(p).rglob('*.so')}==set(libs)
    assert h('prebuilt/extended.so')==h('revisions/p2/libmpg.so')
    for f in Path('revisions/p2/src').glob('*'):
        assert h(f)==h(Path('src',f.name))
    for name in ['lab.py','pace.py','metrics.py','oracle.py','api.py','build.sh']:
        assert h('scripts/'+name)==h('revisions/p2/scripts/'+name)
    assert h('CMakeLists.txt')==h('revisions/p2/CMakeLists.txt')
    passed('revision hashes',entries=n,unique_binaries=len(libs))
    return libs
def primary_evidence(artifact_sha=None):
    frozen=0
    for f in sorted(R.glob('grid_*_frozen.json')):
        x=read(f);n=x['n']
        assert x['candidates']==12 and x['seed']==230203 and sorted(x['configs'])==sorted(primary)
        c={f'{key}.{i:02d}':g for a,key in enumerate(primary) for i,g in enumerate(trials(a,n))}
        s={k:1. for k in c}
        for mode in ['load','gap']:
            z=read(R/(f.stem[:-6]+mode+'.json'))
            assert c==z['configs'] and z['seed']==230203 and z['warm']==4
            for key in c:
                assert len(z['raw_us'][key])==sum(z['blocks'])
                s[key]*=float(np.median(z['raw_us'][key]))
        assert s==x['score'],f
        assert all(x['configs'][key]==c[min([k for k in c if k.startswith(key+'.')],key=s.get)] for key in primary)
        frozen+=1
    assert frozen==10
    sha=h('prebuilt/extended.so') if artifact_sha is None else artifact_sha
    t=defaultdict(list);inputs={};files=0;calls=0
    keys=['m','n','k','batch','share','condition','name']
    for path in sorted((R/'formal').glob('*.json')):
        x=read(path);mode=x['condition']
        shape=tuple(x[k] for k in keys[:5]);seed=seeds[x['rep']-1]
        assert x['seed']==seed and x['device']=='1' and x['libsha']==sha
        assert x['gap_sec']==(.016 if 'gap' in mode else 0)
        assert int(x['warm'])>=10 and sum(x['blocks'])>=41
        assert x['configs']==variants('phase' if mode=='phase_gap' else mode,*shape)
        assert inputs.setdefault(shape+(seed,),x['sources'])==x['sources']
        verify_trial(x)
        for key,times in x['raw_us'].items():
            t[shape+(mode,key)].append((x['rep'],x['pid'],np.array(times),x['configs'][key]))
            calls+=len(times)
        files+=1
    stats=data('performance').set_index(keys)
    assert len(t)==len(stats)==2018 and files==525
    for key,items in t.items():
        assert len({item[0] for item in items})==len({item[1] for item in items})==len(items)==3
        assert all(p[3]==items[0][3] for p in items)
        y=stats.loc[key];z=np.concatenate([a[2] for a in items])
        assert y['count']==len(z) and y.processes==3 and json.loads(y.plan)==items[0][3]
        a=[z.min(),z.mean(),z.std(ddof=1),*np.percentile(z,[10,50,90])]
        b=[y[k] for k in ['min_us','mean_us','sd_us','p10_us','median_us','p90_us']]
        assert np.allclose(a,b,rtol=1e-12,atol=1e-12),key
    shapes=set(shape_set('main')+shape_set('rect')+shape_set('batch')+shape_set('new')+shape_set('12288,16384'))
    assert {k[:5] for k in t}==shapes
    for shape in shapes:
        for tag,name in [('device','fp'),('device','rot'),('device','three'),('device','onlyA'),('device','onlyB'),('device','scaled'),
                  ('device','w64'),('half','half_pk'),('half','half_nd'),('half','half_dev'),('phase','rot_s1'),('phase','rot_s2'),('host','rot')]:
            assert shape+(tag,name) in t,(shape,tag,name)
    speed=data('speedup')
    for k,rows in speed.groupby(keys[:6]):
        g=stats.loc[k]
        sel=g[g.alg.isin([0,-1]) & g.eligible]
        if k[-1].startswith('phase'):sel=sel[sel.scope==1]
        num=sel.median_us.min()
        assert np.allclose(rows.baseline_us,num) and np.allclose(rows.vs_best,num/rows.median_us)
    passed('tuning and primary event records',grids=frozen,shapes=len(shapes),files=files,per_plan=len(stats),timings=calls)
    return inputs
def profile(libs):
    from pmu import collect
    df=data('profile_summary').set_index('label')
    paths=sorted((R/'profiles').glob('*/config.txt'))
    assert len(paths)==len(df)==404
    counts=Counter()
    for p in paths:
        f,key,kernel,label,stamp,lib=p.read_text().splitlines()
        lib=lib.split()[0]
        z=read(f)
        assert lib in libs and h(f)==stamp.split()[0] and key in z['configs']
        if 'libsha' in z:assert z['libsha']==lib
        assert p.parent.name.startswith(label)
        lines=re.findall(r'\bRUN (\{[^\n]+\}\})',p.with_name('profile.log').read_text(errors='replace'))
        assert len(lines)==1,(p,len(lines))
        a=json.loads(lines[0])
        assert a['config']==z['configs'][key] and a['entry']==key
        assert all(a[k]==z.get(k,{'batch':1,'share':0}.get(k)) for k in ['m','n','k','batch','share'])
        v=collect(p.parent)
        old=df.loc[p.parent.name]
        assert kernel in v['kernel'] and old.kernel==v['kernel']
        for item,value in v.items():
            if item in ('label','kernel','freq'):continue
            assert np.isclose(value,old[item],rtol=1e-11,atol=1e-11),(p,item,value,old[item])
        counts['final' if p.parent.name.startswith('final_') else 'exploration']+=1
    vendor=0
    for p in sorted((R/'vendor_profiles').glob('*/config.txt')):
        f,key,kind,warm,stamp,lib=p.read_text().splitlines()
        x=read(f)
        assert h(f)==stamp.split()[0] and lib.split()[0]==x['libsha'] and key in x['configs']
        assert kind=='all' and lib.split()[0] in libs
        vendor+=1
    assert vendor==10
    passed('matching profile logs, kernels and archived plans',**counts,vendor=vendor)

def accuracy(inputs):
    base=data('all_full_reference')
    assert len(base)==141 and (base['num']==8192**2).all() and (base.coverage=='full').all()
    assert base.nonfinite.sum()==0 and base.groupby(['name','reference']).seed.nunique().min()==3
    for i,seed in enumerate(seeds,1):
        prefix='paper'+('' if i==1 else str(i))
        plans=read(R/(prefix+'_inputs.json'))
        raw=read(R/(prefix+'_raw.json'))
        ref=read(R/f'full_reference_{seed}.json')
        assert plans['inputs']==raw['inputs']==inputs[8192,8192,8192,1,0,seed]==ref['inputs']
        assert ref['n']==8192 and ref['seed']==seed
        for label in ['half','full','full_abs','half_abs']:
            assert len(ref[label]['checks'])==5
            for z in ref[label]['checks']:
                assert abs(z['value']-z['fsum'])==z['diff']
        t=base[base.seed==seed]
        full=t[t.reference=='full'].set_index('name')
        assert {k:v for k,v in full.sha.items()}=={o['name']:o['sha'] for o in raw['rows']}
        assert len(set(full.loc[['fp','fp_asym','fp_nd','fp_vendor','fp_old','controlled_fp'],'sha']))==1
        assert len(set(full.loc[['half_pk','half_dev','half_nd','cast','cast_old'],'sha']))==1
        assert len(set(full.loc[['rot','L86','L90'],'sha']))==3
        assert full.at['half_vendor','sha']!=full.at['half_nd','sha']
        for key,g in plans['configs'].items():
            if g.get('scope',0)==2:continue
            mode='fixed' if key.startswith('controlled_') else ('half' if key in plans['native_keys'] else 'device')
            f=read(R/f'formal/{mode}_8192_8192_8192_1_0_p{i}.json')
            assert f['configs'][key.replace('controlled_','')]==g and f['libsha']==plans['libsha']
        for tol in ['fail3','fail4','fail5']:
            assert (np.rint(t['num']*t[tol])==t[tol+'_count']).all()
        for row in t.itertuples():
            assert row.sha==full.at[row.name,'sha']
            assert 0<=row.worst_i<8192 and 0<=row.worst_j<8192
            # NumPy writes the shortest round-trip decimal of the original float32.
            assert abs(abs(float(np.float32(row.worst_out))-row.worst_ref)-row.max_abs)<1e-12
    stress=data('stress')
    assert stress.kind.nunique()==43 and len(stress)==2442
    assert stress.groupby(['kind','name']).seed.nunique().min()==3 and (stress['num']==256**2).all()
    grid=data('theory/npu_grid')
    assert len(grid)==36 and grid.method.nunique()==18 and grid['size'].eq(2**23).all()
    assert grid.shaP.eq(grid.cpuP).all() and grid.shaQ.eq(grid.cpuQ).all()
    t=data('theory/weighted_integer').set_index('method')
    extra=data('p23/fullgrid')
    assert len(extra)==8
    for q in extra.itertuples():
        assert q.sha_H==t.at['W'+str(q.q),'shaP'] and q.sha_T==t.at['W'+str(q.q),'shaQ']
    pair=data('scalar_pairs')
    assert len(pair)==7 and pair.num.eq(63488**2).all()
    matched=read(R/'full_archive_check.json')
    assert len(matched)==102 and sum(v['words'] for v in matched)==102*8192**2
    for version in ['p23','p24']:
        for rep in (1,2,3):
            z=data(f'{version}/matched_full_{rep}')
            assert set(z.sha)=={v['sha'] for v in matched if v['version']==version and v['rep']==rep}
    passed('full references and grid evidence',primary_rows=len(base),outputs_per_method=8192**2*3,
         stress_rows=len(stress),checked_arrays=len(matched),pairs_per_scheme=63488**2)
def portability():
    from portable_normal import plans,src
    rows={k:(n,sha) for k,n,sha in plans(True)}
    assert len(rows)==27
    for platform in ['arm','windows']:
        t=read(R/f'portable_{platform}.json')
        assert len(t)==len(rows) and all(r['correct'] and not r['bad'] and not r['fallback'] for r in t)
        assert {r['seed']:(r['n'],r['sha']) for r in t}==rows
        for r in t:
            with np.load(src(r['seed']),allow_pickle=False) as z:
                assert z['operands'].tolist()==r['sha'] and int(z['n'])==r['n']
    passed('portable normal inputs',pairs=len(rows),fp32_words=2*sum(n for n,s in rows.values()))
def theory():
    z=read(R/'theory/lean/verification.json')
    assert len(z['files'])==55 and len(z['axioms'])==29 and sum(q['lines'] for q in z['files'])==5219
    assert set(Path('formal').rglob('Rotation*.lean'))<=set(Path('formal')/r['file'] for r in z['files'])
    assert set(Path('formal/Rotation').glob('*.lean'))==set(Path('formal')/r['file'] for r in z['files'] if r['file']!='Rotation.lean')
    assert h('scripts/check_formal.py')==z['tool_sha256']
    for name,sha in z['settings'].items():assert h(Path('formal')/name)==sha
    for r in z['files']:
        assert h(Path('formal')/r['file'])==r['sha256'] and r['status']=='passed' and not r['warnings'] and not r['errors']
    assert all(set(a)<={'propext','Classical.choice','Quot.sound'} for a in z['axioms'].values())
    t=read(R/'theory/smt/index.json')
    assert len(t['status'])==34
    for row in t['status']:
        f=R/'theory/smt'/(row['lemma']+'.smt2')
        assert row['premises']=='sat' and row['result']==row['standalone']=='unsat'
        assert h(f)==row['sha256'],row['lemma']
    passed('proof source and certificate integrity',lean_sources=55,axiom_reports=29,smt=34)

def recompiled():
    root=R/'recompiled'
    counts={'main':31,'smoke':20,'p23':24,'p24':27,'p25':21}
    seen={}
    for label,names in [('primary',['extended']),('extensions',['p23','p24','p25'])]:
        builds=(root/label/'binaries.txt').read_text().splitlines()
        assert [line.split()[0] for line in builds]==[h('prebuilt/'+key+'.so') for key in names]
        for p in sorted((root/label).glob('replay_*.json')):
            a=read(p);case=a['case'];n=a['n'];seed=a['seed'];rows=a['outputs']
            assert a['physical']=='7' and a['acl']=='1'
            assert a['rep']==1 and a['new_lib']==a['source_lib']==h('prebuilt/'+(case if label=='extensions' else 'extended')+'.so')
            assert a['checked_whole_words']==n**2*len(rows) and len(rows)==counts[case]
            assert (n==512 and case=='smoke') or (n==8192 and case!='smoke')
            if case=='smoke':
                z=data('curve')
                ref=dict(z[(z.m==512)&(z.n==512)&(z.k==512)&(z.seed==seed)].set_index('name').sha_gemm)
                for k in ['half_nd','half_pk','half_dev']:ref[k]=ref['cast']
            elif case=='main':
                z=data('all_full_reference')
                ref=dict(z[(z.reference=='full')&(z.seed==seed)].set_index('name').sha)
            else:
                ref=read(R/case/('device_8192_1.json' if case=='p24' else 'device_1.json'))['outputs']
            for rec in rows:
                if case=='p25' and rec['native']:
                    gold=read(R/case/'native_1.json')['outputs']
                else:gold=ref
                assert rec['sha']==gold[rec['method']] and np.isfinite(rec['rf_original'])
            seen[case]=len(rows)
    assert seen==counts
    passed('recompiled binary, full outputs',binaries=4,large=103,smoke=20)


def adapter():
    from apply_npy import modes
    df=read(R/'adapter/adapter/adapter.json')
    assert len(df)==80 and {v['method'] for v in df}==set(modes)
    assert len(set((v['m'],v['n'],v['k'],v['method']) for v in df))==80
    assert all(np.isfinite(v['full_rf']) and v['full_rf']<v['limit'] and len(v['sha'])==64 for v in df)
    x=read(R/'adapter/verify.json')
    assert x['coverage']=='full' and x['method']=='rot' and x['rf']<1.5e-5
    assert (x['m'],x['n'],x['k'])==(513,259,769)
    one,=re.findall(r'^RESULT (.*)$',(R/'adapter/apply.log').read_text(errors='replace'),re.M)
    j=json.loads(one)
    assert j['shape']==[513,259,769] and j['physical_shape']==[768,512,1024]
    assert j['output_sha256']==x['sha256'][2] and j['nonfinite']==0
    for family in ('apply','adapter'):
        assert (R/'adapter'/family/'binaries.txt').read_text().split()[0]==h('prebuilt/extended.so')
    passed('unaligned adapter and file IO',full=80,npy=1)
def documents():
    from PIL import Image
    png=sorted(Path('figures').glob('*.png'))
    assert len(png)==len(list(Path('figures').glob('*.pdf')))==35
    for i,f in enumerate(png,1):
        assert f.name.startswith('%02d_'%i)
        with Image.open(f) as x:
            assert min(x.info['dpi'])>=300 and min(x.size)>400
            x.verify()
        assert f.with_suffix('.pdf').read_bytes().startswith(b'%PDF-')
    if shutil.which('pdffonts') and shutil.which('pdfinfo') and shutil.which('pdftotext'):
        pdf='paper/paper.pdf'
        info=subprocess.check_output(['pdfinfo',pdf]).decode('utf8','replace')
        assert re.search(r'Pages:\s+8\b',info)
        lines=subprocess.check_output(['pdffonts',pdf],text=True).splitlines()[2:]
        assert len(lines)>5 and all('Type 3' not in line and line.split()[-5]=='yes' for line in lines)
        text=subprocess.check_output(['pdftotext',pdf,'-']).decode('utf8')
        assert 'Anonymous submission' in text and 'OpenAI Codex' in text and '??' not in text
    checked=0
    for p in [Path('README.md'),*Path('report').glob('*.md'),*Path('paper').glob('*.md'),Path('formal/README.md'),*Path('notes').glob('*.md')]:
        for link in re.findall(r'!?\[[^\]\n]*\]\(([^)\n]+)\)',p.read_text(encoding='utf8')):
            if link.startswith(('https:','http:','#')):continue
            file=(p.parent/link.split('#')[0]).resolve()
            assert Path.cwd() in file.parents and file.exists(),(p,link)
            checked+=1
    passed('figures and document links',figures=len(png),internal_links=checked)
def sources():
    n=0
    for folder in ['scripts','experiments']:
        for p in Path(folder).rglob('*.py'):
            ast.parse(p.read_text(encoding='utf8'),str(p))
            n+=1
    passed('Python syntax',files=n)
def main():
    if not __debug__:raise RuntimeError('This audit requires assertions')
    libs=revision();inputs=primary_evidence();profile(libs);accuracy(inputs);portability();theory();recompiled();adapter();sources()
    from audit_review import windows,transfer
    windows();transfer()
    if 'data' not in sys.argv[1:]:documents()
if __name__=='__main__':main()
