"""Cross-platform verification of SHA256SUMS from the directory that contains it."""
import sys,hashlib
from pathlib import Path,PurePosixPath
def main():
    base=Path(__file__).resolve().parents[1]
    names=set();total=0
    for row in (base/'SHA256SUMS').read_text(encoding='utf8').splitlines():
        wanted,raw=row.split('  ',1)
        rel=PurePosixPath(raw)
        if rel.is_absolute() or raw!=str(rel) or '..' in rel.parts or raw.casefold() in names or ':' in raw or '\\' in raw:
            raise ValueError(raw)
        file=base/rel
        if file.is_symlink() or base not in file.resolve().parents:raise ValueError(raw)
        names.add(raw.casefold())
        data=file.read_bytes()
        if hashlib.sha256(data).hexdigest()!=wanted:raise ValueError('Digest mismatch for '+raw)
        total+=len(data)
    if len(names)<1:raise ValueError('Empty manifest')
    print('PASS SHA256SUMS',len(names),'files',total,'bytes')
if __name__=='__main__':main()
