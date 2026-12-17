"""Build the internal reproduction ZIP and/or the restricted-content review candidate.
Use a full writable checkout. Every member is verified after compression."""
from pathlib import Path,PurePosixPath
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED
import os,re,stat,hashlib,sys,argparse,io
root=Path(__file__).resolve().parents[1]
os.chdir(root)
FOLDERS='scripts src experiments formal results tests figures paper notes report revisions prebuilt'.split()
def sha(b):return hashlib.sha256(b).hexdigest()
def safe(name):
    p=PurePosixPath(name)
    assert not p.is_absolute() and all(k not in name for k in ['\\',':','\n','\r','\0']) and '..' not in p.parts
    assert p.as_posix()==name and all(q.rstrip(' .')==q and q for q in p.parts)
def files():
    for name in ['README.md','CMakeLists.txt','requirements.txt']:
        p=Path(name)
        if p.is_file():yield p
    for folder in FOLDERS:
        for p in sorted(Path(folder).rglob('*')):
            if set(p.parts)&{'.lake','.git','__pycache__','.mypy_cache','.pytest_cache'}:continue
            if p.is_dir():continue
            assert p.is_file() and not p.is_symlink() and root in p.resolve().parents,p
            if p.suffix in ['.pyc','.pyo','.aux','.swp','.tmp'] or p.name in ['.DS_Store','Thumbs.db']:continue
            if folder=='paper' and (p.suffix in ['.log','.out','.fls','.fdb_latexmk'] or p.name=='paper.txt'):continue
            yield p
def allowed(p):
    name=p.as_posix();folder=p.parts[0]
    if folder in ('CMakeLists.txt','requirements.txt','src','experiments','formal','figures','paper'):return True
    if folder=='scripts':
        return p.name not in ['package.py','panels512.py','rebuild.py','archive_vendor.py','report_tables.py']
    if folder=='tests':
        return (p.parts[1]=='normal' and p.suffix=='.npz') or (p.parts[1]=='witnesses' and p.suffix in ('.md','.py','.csv'))
    if folder!='results':return False
    if p.parts[1] in ['excluded','load','adapter','recompiled','build','verification','vendor_profiles']:return False
    if p.parts[1]=='profiles':return p.parts[2].startswith('final_') and p.suffix=='.csv'
    if p.suffix not in ['.json','.csv','.smt2']:return False
    if name.startswith('results/theory/') or p.parts[1] in ('probes','cohort','holdout','formal','target','p23','p24','p25','p26','p27'):return True
    if name.startswith('results/p9/accuracy'):return True
    if len(p.parts)!=2:return False
    if p.suffix=='.csv':return not p.stem.startswith(('panel_','load_points_private'))
    return p.stem.startswith(('grid_','full_reference_','paper','portable_','full_archive_check'))
def content(kind):
    view=kind=='review'
    if view:yield 'README.md',Path('notes/reviewer.md').read_bytes().replace(b'](../',b'](')
    for p in files():
        if view and not allowed(p):continue
        key=p.as_posix()
        raw=p.read_bytes()
        if view:
            blocked=rb'(?i)(/home/|[a-z]:[\\/]Users[\\/]|\.codex[\\/]|/dev/shm/arith|(?:[a-z0-9_+.-]{1,64})@[a-z0-9_+-]+\.(?:edu|cn|com|org)\b)'
            if re.search(blocked,raw):raise RuntimeError('Remove identifying material before packaging '+key)
            assert p.suffix not in ['.so','.dll','.exe','.log','.pids']
        yield key,raw
def verify(file,stem,compare=False):
    with ZipFile(file) as z:
        n=z.namelist()
        assert len(n)==len(set(a.casefold() for a in n))
        sums=stem+'/SHA256SUMS'
        lines=z.read(sums).decode().splitlines()
        seen=[]
        for line in lines:
            sig,rel=line.split('  ',1)
            safe(rel)
            member=stem+'/'+rel
            info=z.getinfo(member)
            assert stat.S_ISREG(info.external_attr>>16) and sha(z.read(info))==sig,rel
            if compare:assert sha(Path(rel).read_bytes())==sig,rel
            seen.append(member)
        assert n==seen+[sums]
        return len(lines)
def make(kind,dest):
    view=kind=='review'
    stem='two_products' if view else 'gemm_910b3'
    name='arith2027_review.zip' if view else 'gemm_910b3_20261216.zip'
    out=dest/name
    manifest=[];tmp=out.with_suffix('.zip.new')
    with ZipFile(tmp,'w',compression=ZIP_DEFLATED,compresslevel=5) as z:
        def put(key,raw):
            safe(key)
            info=ZipInfo(stem+'/'+key,date_time=(2026,1,1,0,0,0))
            info.create_system=3
            info.external_attr=(stat.S_IFREG|(0o755 if key.endswith('.sh') else 0o644))<<16
            z.writestr(info,raw,compress_type=ZIP_DEFLATED,compresslevel=5)
        for key,data in content(kind):
            manifest.append(sha(data)+'  '+key+'\n')
            put(key,data)
        b=''.join(manifest).encode('utf8')
        put('SHA256SUMS',b)
    count=verify(tmp,stem,not view)
    tmp.replace(out)
    digest=sha(out.read_bytes())
    out.with_suffix('.zip.sha256').write_bytes(f'{digest}  {name}\n'.encode())
    if not view:Path('SHA256SUMS').write_bytes(b)
    print('PASS',kind,count,'members plus SHA256SUMS',out.stat().st_size,digest,flush=True)
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=['review','full','both'])
    parser.add_argument('--dest',type=Path,default=root.parent)
    a=parser.parse_args()
    assert __debug__
    dest=a.dest.resolve()
    assert dest!=root and (root not in dest.parents or root/'tmp'==dest or root/'tmp' in dest.parents)
    dest.mkdir(parents=True,exist_ok=True)
    for kind in (['review','full'] if a.mode=='both' else [a.mode]):make(kind,dest)
