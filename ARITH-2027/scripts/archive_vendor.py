"""Retain per-task summaries for every task in one actual vendor call."""
from pathlib import Path
import hashlib,sys,shutil,re
root=Path(sys.argv[1]).resolve()
target=Path(sys.argv[2]).resolve()
assert root.parent==Path('tmp').resolve() and re.fullmatch(r'vop\.[A-Za-z0-9]{8}',root.name)
assert target.parent==Path('results/vendor_profiles').resolve()
assert (target/'config.txt').is_file()
info=sorted(root.rglob('OpBasicInfo*.csv'))
assert info,root
for index,f in enumerate(info):
    rel=f.relative_to(root)
    dst=target/('part_'+str(index))
    dst.mkdir(exist_ok=False)
    files=sorted(f.parent.glob('*.csv'))
    for p in files:
        assert p.resolve().is_relative_to(root)
        name=re.sub(r'_\d+\.csv$','.csv',p.name)
        assert not (dst/name).exists()
        shutil.copyfile(p,dst/name)
    (dst/'index.txt').write_text(rel.as_posix()+'\n')
    print(index,f.read_text().splitlines()[-1])
    assert (dst/'PipeUtilization.csv').stat().st_size>200
shutil.rmtree(root)
