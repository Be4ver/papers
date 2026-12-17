"""Small, lossless ports of the principal normal inputs across tested NumPy/libm builds.
The archive stores PCG64 checkpoints, exact tail values and SHA256, never regenerated
numerical scores. A different rejection path can be repaired using an original chunk."""
from pathlib import Path
from hashlib import sha256
import csv,sys,json,os
import numpy as np
R=Path('results')
D=Path('tests/normal')
CHUNK=65536
def digest(x):
    return sha256(memoryview(np.ascontiguousarray(x))).hexdigest()
def plans(extended=False):
    for i,seed in enumerate([3102401,3102417,3102429],1):
        j=json.loads((R/f'formal/device_8192_8192_8192_1_0_p{i}.json').read_bytes())
        assert j['seed']==seed
        yield seed,8192*8192,j['sources']
        u=next(z for z in csv.DictReader((R/f'p9/accuracy{i}.csv').open()) if z['kind']=='normal')
        yield int(u['seed']),512*1024,[u['source_sha_a'],u['source_sha_b']]
    if extended:
        for f in sorted((R/'cohort').glob('device_*.json')):
            z=json.loads(f.read_bytes())
            yield z['seed'],8192*8192,z['sources']
        for rep in (1,2,3):
            a,b,c=[json.loads((R/f'{tag}_{rep}.json').read_bytes()) for tag in
                   ('p23/device','p24/device_8192','p25/device')]
            assert (a['seed'],a['sources'])==(b['seed'],b['sources'])
            for t in (a,c):yield t['seed'],8192**2,t['sources']
def src(seed):return D/f'n{seed}.npz'
def encode(seed,n,expected):
    D.mkdir(exist_ok=True,parents=True)
    assert n%CHUNK==0
    if src(seed).exists():
        with np.load(src(seed)) as f:
            assert f['operands'].tolist()==expected
        return
    gen=np.random.Generator(np.random.PCG64(seed))
    states=[];bits32=[];checks=[];indices=[];bits=[];found=[]
    for operand in (0,1):
        total=sha256()
        for j in range(n//CHUNK):
            t=gen.bit_generator.state
            bits32.append((t['has_uint32'],t['uinteger']))
            states.append(t['state']['state'].to_bytes(16,'little'))
            x=gen.standard_normal(CHUNK,dtype=np.float32)
            total.update(x)
            checks.append(bytes.fromhex(digest(x)))
            mask=np.flatnonzero(abs(x)>=np.float32(3.65))
            indices.append(mask.astype('u4')+np.uint32(operand*n+j*CHUNK))
            bits.append(x.view('u4')[mask])
        found.append(total.hexdigest())
    assert found==expected,(seed,found,expected)
    np.savez_compressed(src(seed),states=np.frombuffer(b''.join(states),dtype='u1').reshape(-1,16),
        bits32=np.asarray(bits32,dtype=np.uint32),checks=np.frombuffer(b''.join(checks),dtype='u1').reshape(-1,32),index=np.concatenate(indices),
        words=np.concatenate(bits),operands=np.array(expected),seed=np.int64(seed),version=np.__version__,chunk=CHUNK,n=n)
    print('verified source',seed,n,len(np.concatenate(bits)),src(seed).stat().st_size,flush=True)
def reconstruct(seed,destination=None,fail=True,sink=None):
    with np.load(src(seed),allow_pickle=False) as z:
        n=int(z['n']);b=int(z['chunk'])
        assert int(z['seed'])==seed and b==CHUNK
        states=z['states'];bits32=z['bits32'];checks=z['checks'];i=z['index'];w=z['words'];expected=z['operands'].tolist()
    gen=np.random.Generator(np.random.PCG64(seed));state=gen.bit_generator.state
    assert np.all(i[1:]>i[:-1])
    start=0;bad=[];parts=[];repairs=0;changed=[];hashes=[];fallback=0
    for operand in (0,1):
        pure=sha256();total=sha256()
        if destination is not None or sink is not None:raw=np.empty(n,dtype='<f4')
        for j in range(n//b):
            l=operand*(n//b)+j
            state['state']['state']=int.from_bytes(states[l].tobytes(),'little')
            state['has_uint32'],state['uinteger']=map(int,bits32[l])
            gen.bit_generator.state=state
            x=gen.standard_normal(b,dtype='f')
            pure.update(x)
            end=int(i.searchsorted((l+1)*b))
            local=i[start:end]-np.uint32(l*b)
            old=x.view('u4')[local]
            repairs+=int(np.count_nonzero(old!=w[start:end]))
            x.view('u4')[local]=w[start:end];start=end
            if digest(x)!=checks[l].tobytes().hex():
                f=D/f'replacement_{seed}_{l}.npy'
                if f.exists():
                    x=np.load(f,allow_pickle=False);fallback+=1
                    assert x.dtype==np.float32 and x.shape==(b,)
                    assert digest(x)==checks[l].tobytes().hex()
                else:bad.append(l)
            if destination is not None or sink is not None:raw[j*b:(j+1)*b]=x
            total.update(x)
        ok=total.hexdigest()==expected[operand]
        changed.append(pure.hexdigest()!=expected[operand]);hashes.append(total.hexdigest())
        if not ok and fail:raise ArithmeticError((seed,bad))
        if sink is not None:
            assert ok
            sink.append(raw)
        if destination is not None:
            assert ok
            result=destination/(str(seed)+'_'+('A' if operand==0 else 'B')+'.bin')
            with result.open('xb') as f:raw.tofile(f)
    assert start==len(i)
    return dict(seed=seed,n=n,chunk=b,numpy=np.__version__,raw_changed=sum(changed),tail_words=len(i),fixed_positions=repairs,
                fallback=fallback,bad=bad,sha=hashes,correct=hashes==expected)
def export_chunks(log):
    for v in json.loads(Path(log).read_bytes()):
        sid=v['seed']
        if not v['bad']:continue
        with np.load(src(sid)) as z:
            states=z['states'];bits32=z['bits32'];checks=z['checks']
        for idx in v['bad']:
            assert type(idx)==int and 0<=idx<len(states)
            g=np.random.default_rng(sid)
            s=g.bit_generator.state
            s['state']['state']=int.from_bytes(states[idx].tobytes(),'little')
            s['has_uint32'],s['uinteger']=map(int,bits32[idx])
            g.bit_generator.state=s
            x=g.standard_normal(CHUNK,dtype='f')
            assert digest(x)==checks[idx].tobytes().hex()
            with (D/f'replacement_{sid}_{idx}.npy').open('xb') as f:np.save(f,x)
def main():
    cmd=sys.argv[1]
    if cmd=='encode':
        for row in plans('extended' in sys.argv):encode(*row)
    elif cmd=='chunks':export_chunks(sys.argv[2])
    elif cmd=='export':
        p=Path(sys.argv[3]);p.mkdir(exist_ok=True,parents=True)
        print(reconstruct(int(sys.argv[2]),p))
    elif cmd in ('check','diagnose'):
        rows=[]
        for f in sorted(D.glob('n*.npz')):
            row=reconstruct(int(f.stem[1:]),fail=False)
            print(row['seed'],row['fixed_positions'],row['fallback'],len(row['bad']),row['correct'],flush=True)
            rows.append(row)
        target=Path(sys.argv[2]) if len(sys.argv)>2 else Path('tmp/port.json')
        target.parent.mkdir(exist_ok=True,parents=True)
        target.write_text(json.dumps(rows,indent=1)+'\n')
        assert len(rows)>=6 and (cmd=='diagnose' or all(t['correct'] for t in rows))
    else:raise KeyError(cmd)
if __name__=='__main__':main()
