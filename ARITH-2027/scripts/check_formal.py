"""Clean Lean compilation, with checks on the imports and proof dependencies.
Run from any directory, with Lean 4.24.0 on PATH. No downloads or installs here.
Pass --mathlib /path/to/clean/mathlib4-v4.24.0 if not using formal/.lake.
"""
from pathlib import Path
import hashlib,json,sys,re,os,tempfile,subprocess,argparse,time
base=Path(__file__).resolve().parents[1]
src=base/'formal'
pin='f897ebcf72cd16f89ab4577d0c826cd14afaafc7'
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
def command(args,cwd):
    return subprocess.check_output(args,cwd=cwd,encoding='utf8').strip()
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mathlib',type=Path,default=src/'.lake/packages/mathlib')
    parser.add_argument('--report',type=Path,default=base/'results/theory/lean')
    parser.add_argument('--jobs',type=int,default=2)
    args=parser.parse_args()
    m=args.mathlib.resolve()
    if not __debug__:raise RuntimeError('Python assertions must be enabled')
    version=command(['lean','--version'],src)
    assert '4.24.0' in version,version
    dep={}
    def verify(f,rev):
        assert f.is_dir(),f
        head=command(['git','rev-parse','HEAD'],f)
        assert head==rev,(f,head,rev)
        assert not command(['git','status','--porcelain','--untracked-files=no'],f),f
        return head
    dep['mathlib']=verify(m,pin)
    paths=[m/'.lake/build/lib/lean']
    for p in json.loads((m/'lake-manifest.json').read_bytes())['packages']:
        assert re.fullmatch('[a-zA-Z0-9_-]+',p['name'])
        d=m/'.lake/packages'/p['name']
        if not d.is_dir():d=m.parent/p['name']
        dep[p['name']]=verify(d,p['rev'])
        paths.append(d/'.lake/build/lib/lean')
    ordered={}
    def walk(name):
        if name in ordered:return
        f=src/(name.replace('.','/')+'.lean')
        code=f.read_text(encoding='utf8')
        assert not re.search(r'\b(sorry|admit|axiom|unsafe|native_decide|implemented_by|extern|run_tac|run_cmd)\b',code),f
        for t in re.findall(r'^import ([A-Za-z0-9_.]+)',code,re.M):
            if t.startswith('Rotation.'):walk(t)
            else:assert t.startswith('Mathlib.'),t
        ordered[name]=f
    walk('Rotation')
    assert set(ordered.values())==set((src/'Rotation').glob('*.lean'))|{src/'Rotation.lean'}
    out=args.report
    out.mkdir(exist_ok=True,parents=True)
    expected=set(re.findall(r'^#print axioms (.+)$',(src/'Rotation.lean').read_text(encoding='utf8'),re.M))
    assert {'Rotation.Weight.sandwich','Rotation.Weight.pell_order','Rotation.Weight.variable_order','Rotation.Weight.rational_order','Rotation.Dual.all_half_pairs','Rotation.Dual.one_anchor','Rotation.Dual.exact_subset','Rotation.Local.rigidity','Rotation.Lattice.rounded_band','Rotation.Shell.three_anchors','Rotation.Shell.certificate','Rotation.Work.balanced','Rotation.Work.rot128','Rotation.Work.work_error','Rotation.minimax','Rotation.balanced_upper','Rotation.small_two_products','Rotation.Fixed.fixed_angle','Rotation.Local.binary16_to_binary32'} <= expected
    rows=[]
    seen={}
    print(version,dep,flush=True)
    scratch=base/'tmp'
    scratch.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=scratch,prefix='olean_') as temp:
        obj=Path(temp)
        (obj/'Rotation').mkdir()
        env=dict(os.environ,LEAN_PATH=os.pathsep.join(map(str,[obj]+paths)))
        for module,file in ordered.items():
            name=file.relative_to(src).as_posix()
            target=obj/(name[:-5]+'.olean')
            t0=time.monotonic()
            p=subprocess.run(['lean','-j'+str(args.jobs),'--json','-o',str(target),name],
                    cwd=src,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
            if p.returncode:raise RuntimeError((name,p.stdout.decode('utf8',errors='replace')[:1700]))
            assert target.stat().st_size>0
            data=[json.loads(s) for s in p.stdout.splitlines() if s.strip()]
            assert not any(e['severity']!='information' for e in data),data
            for e in data:
                entry=e['data']
                match=re.fullmatch(r"'([^']+)' depends on axioms: \[([^\]]*)\]",entry)
                none=re.fullmatch(r"'([^']+)' does not depend on any axioms",entry)
                assert match or none,entry
                key=(match or none)[1]
                axioms=match[2].split(', ') if match else []
                assert set(axioms)<={'propext','Classical.choice','Quot.sound'},entry
                seen[key]=axioms
            rows.append(dict(module=module,file=name,sha256=sha(file),lines=len(file.read_text(encoding='utf8').splitlines()),
                            status='passed',warnings=0,errors=0,messages=data))
            print(module,'OK',round(time.monotonic()-t0,2),flush=True)
    assert set(seen)==expected
    result=dict(version=version,dependencies=dep,files=rows,axioms=seen,tool_sha256=sha(Path(__file__)),
                settings={k:sha(src/k) for k in ('lean-toolchain','lakefile.toml')})
    (out/'verification.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
    print(len(rows),'sources,',sum(r['lines'] for r in rows),'lines,',len(seen),'axiom audits')
if __name__=='__main__':main()
