"""Small numerical audit of selected 8192 outputs, retaining the full inner dimension.
This script performs no device calls. Run python tests/witnesses/check.py check from the root.
Collection uses read-only memory maps of the full captures in a private scratch area."""
import csv, hashlib, json, math, struct, argparse, os, sys
from pathlib import Path
from collections import defaultdict
import numpy as np
D=Path(__file__).resolve().parent
P=D.parents[1]
R=P/'results'
sys.path.insert(0,str(P/'scripts'))
from portable_normal import reconstruct
seeds=[3102401,3102417,3102429]
methods='fp cast onlyA onlyB w64 rot L86 three scaled adaptive'.split()
refs=['full','full_abs','half','half_abs']
def digest(x):return hashlib.sha256(memoryview(np.ascontiguousarray(x))).hexdigest()
def csvdata(p):
    with p.open('r',encoding='utf8') as f:return list(csv.DictReader(f))
def write_rows(out,rows):
    with out.open('w',newline='',encoding='utf8') as f:
        w=csv.DictWriter(f,list(rows[0]),lineterminator='\n')
        w.writeheader();w.writerows(rows)
def selection(seed):
    assert seed in seeds
    k=seeds.index(seed)
    name=['paper','paper2','paper3'][k]
    targets={q['name']:q for q in csvdata(R/(name+'_full.csv')) if q['reference']=='full' and q['name'] in methods}
    targets['rounded_cast']=next(q for q in csvdata(R/(name+'_full.csv')) if q['reference']=='half' and q['name']=='cast')
    assert len(targets)==11 and targets['rounded_cast']['sha']==targets['cast']['sha']
    rng=np.random.Generator(np.random.PCG64(40961017+seed))
    rows,cols=[sorted(map(int,rng.choice(8192,32,replace=False))) for _ in range(2)]
    specs={(i,j):['random'] for i in rows for j in cols}
    for key,s in targets.items():
        ij=(int(s['worst_i']),int(s['worst_j']))
        specs.setdefault(ij,[]).append(key)
    info=json.loads((R/f'full_reference_{seed}.json').read_bytes())
    return specs,targets,info
def collect(seed,folder):
    specs,targets,meta=selection(seed)
    assert folder.name=='fp64_'+str(seed)
    records=[dict(seed=seed,i=i,j=j,why='|'.join(c)) for (i,j),c in specs.items()]
    for m in refs+methods:
        key=meta[m]['sha'] if m in refs else targets[m]['sha']
        name=m if m in refs else key
        z=np.load(folder/(name+'.npy'),mmap_mode='r',allow_pickle=False)
        assert z.flags.c_contiguous and z.shape==(8192,8192) and digest(z)==key,(m,key)
        assert z.dtype==(np.dtype('<f8') if m in refs else np.dtype('<f4'))
        for r in records:
            w=z[r['i'],r['j']]
            r[m]=struct.pack('>d' if m in refs else '>f',w).hex()
        del z
    target=D/f'sample_{seed}.csv'
    if target.exists():raise FileExistsError(target)
    write_rows(target,records)
    print('Captured',seed,len(records),len(refs)+len(methods),'full arrays checked',digest(target.read_bytes()),flush=True)
def integer149(v):
    # Binary32 operands are exact multiples of 2^-149, including all subnormals.
    n,d=float(v).as_integer_ratio()
    assert (1<<149)%d==0
    return n*((1<<149)//d)
def integer298(v):
    n,d=float(v).as_integer_ratio()
    assert (1<<298)%d==0
    return n*((1<<298)//d)
def dot(a,b):
    signed=absolute=0
    for x,y in zip(a,b):
        p=x*y
        signed+=p
        absolute+=abs(p)
    return signed,absolute
def as_float(u):
    # Python integer true division rounds once. None of these test ratios is subnormal.
    return u/(1<<298)
def check(seed):
    specs,targets,meta=selection(seed)
    samples=csvdata(D/f'sample_{seed}.csv')
    assert len(samples)==len(specs)
    operands=[]
    ok=reconstruct(seed,sink=operands)
    assert ok['correct'] and ok['sha']==meta['inputs']
    x,y=[a.reshape(8192,8192) for a in operands]
    a={i:x[i] for i,j in specs};b={j:y[:,j] for i,j in specs}
    def vectors(d,rnd):
        return {k:list(map(integer149,w.astype('e') if rnd else w)) for k,w in d.items()}
    nums=[(vectors(a,rnd),vectors(b,rnd)) for rnd in (False,True)]
    t=defaultdict(lambda:defaultdict(int));worst=[]
    for sr,((i,j),why) in zip(samples,specs.items()):
        assert sr['why']=='|'.join(why) and (int(sr['i']),int(sr['j']),int(sr['seed']))==(i,j,seed)
        values={m:struct.unpack('>d' if m in refs else '>f',bytes.fromhex(sr[m]))[0] for m in methods+refs}
        for half,(l,r) in enumerate(nums):
            q='half' if half else 'full'
            exact,cond=dot(l[i],r[j])
            referr=abs(integer298(values[q])-exact)
            conderr=abs(integer298(values[q+'_abs'])-cond)
            # A loose error budget for a binary64 reference of length 8192.
            assert max(referr,conderr)*(1<<38)<=cond
            for nm in (['rounded_cast'] if half else methods):
                m='cast' if nm=='rounded_cast' else nm
                g=values[m]
                err=abs(integer298(g)-exact)
                if nm in why:
                    expected=targets[nm]
                    assert sr[m]==struct.pack('>f',float(expected['worst_out'])).hex()
                    assert sr[q]==struct.pack('>d',float(expected['worst_ref'])).hex()
                    assert abs(g-values[q])==float(expected['max_abs'])
                    worst.append(dict(seed=seed,name=nm,i=i,j=j,exact_numerator=exact,power=-298,
                         device_bits=sr[m],reference_bits=sr[q],abs_fp64_error=as_float(referr),
                         exact_abs_error=as_float(err),archived_abs_error=expected['max_abs']))
                if 'random' in why:
                    d=t[nm]
                    d['n']+=1;d['sqerr']+=err**2;d['sqref']+=exact**2;d['sq64']+=referr**2
                    d['max64']=max(d['max64'],referr);d['maxe']=max(d['maxe'],err)
                    d['fail4']+=int(err*1000000 > (1<<298)+100*abs(exact))
    rows=[]
    for nm,d in t.items():
        assert d['n']==1024 and d['sqref']>0
        rows.append(dict(seed=seed,name=nm,num=d['n'],k=8192,grid='sample32x32',
         exact_rf=math.sqrt(d['sqerr']/d['sqref']),fp64_rf=math.sqrt(d['sq64']/d['sqref']),
         max_output_error=as_float(d['maxe']),max_reference_error=as_float(d['max64']),fail4_count=d['fail4']))
    assert len(rows)==len(worst)==11
    print('PASS',seed,len(samples),'locations',len(worst),'worst-value checks',flush=True)
    return rows,worst
if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable Python assertions')
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=['collect','check'])
    p.add_argument('--seed',type=int,choices=seeds);p.add_argument('--folder',type=Path)
    p.add_argument('--out',type=Path,default=P/'tmp'/'witnesses')
    args=p.parse_args()
    if args.action=='collect':
        assert args.folder and args.seed
        collect(args.seed,args.folder)
    else:
        os.chdir(P)
        allrows=[];allworst=[]
        for seed in seeds:
            r,w=check(seed);allrows+=r;allworst+=w
        args.out.mkdir(parents=True,exist_ok=True)
        write_rows(args.out/'summary.csv',allrows);write_rows(args.out/'maxima.csv',allworst)
        print('PASS. Fixed sample with complete K. Separate worst-value checks. This is not a full verification.')
