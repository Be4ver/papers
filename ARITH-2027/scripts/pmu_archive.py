import shutil,sys,hashlib,re
from pathlib import Path
def keep(path,tag,manifest,key,log,count):
    out=Path('results/profiles')
    d=Path(path).resolve()
    assert d.parent==Path('tmp').resolve() and re.fullmatch(r'op\.[a-zA-Z0-9]{8}',d.name)
    files=sorted(d.glob('OPPROF_*/*/*/OpBasicInfo_*.csv'))
    assert len(files)==int(count),files
    h=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
    for info in files:
        t=info.parent
        dest=out/f'{tag}_{t.parent.name}_{t.name}'
        dest.mkdir(exist_ok=False,parents=True)
        for f in t.glob('*.csv'):
            name=re.sub(r'_\d+\.csv$','.csv',f.name)
            shutil.copyfile(f,dest/name)
        (dest/'config.txt').write_text('\n'.join([manifest,key,t.parent.name,tag,h(manifest),h('tmp/build/libmpg.so')])+'\n')
        shutil.copyfile(log,dest/'profile.log')
        assert (dest/'PipeUtilization.csv').stat().st_size>200
        print(dest,(dest/'OpBasicInfo.csv').read_text().splitlines()[-1])
    shutil.rmtree(d)
if __name__=='__main__':keep(*sys.argv[1:])
