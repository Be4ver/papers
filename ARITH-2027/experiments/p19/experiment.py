"""Weighted and scaled products with streaming AIV epilogues. Never alter P2."""
import os
os.environ['MPG_LIB']=os.getenv('P19_LIB','tmp/p19/libmpg.so')
from pace import *
from locked import *
from tail_lab import *
from metrics import score,refpair
from accuracy_campaign import indices
import gc
out=Path('results/p19');out.mkdir(exist_ok=True)
families=['w64','scaled','adaptive']
standard=core_set(8192,8192,8192)
def plans(key):
    base=standard[key]
    bank={}
    for alt in range(2):
        bm,bn=(256,128) if not alt else (128,256)
        for i,(slots,chunk,g,w) in enumerate([(2,4096,8,2),(2,8192,13,0),(3,4096,2,3),(3,8192,8,2),(4,4096,13,0),(4,8192,8,2)]):
            # D=64 for the cross-term reduction to keep the same arithmetic order.
            style=5 if key=='w64' or i in [1,2,4] else 0
            tag=f'{key}_{alt}{i}'
            bank[tag]=dict(base,bm=bm,bn=bn,style=style,chunk=chunk,group=g+32*slots,sw=w)
    return bank
def verify(level):
    cases={'smoke':[(256,512,512,1)],
        'check':[(256,256,512,3),(768,1024,512,3),(768,1280,1024,7),(1792,2048,2048,20)],
        'large':[(8192,8192,8192,20)]}
    logs=[]
    for m,n,k,g in cases[level]:
        seed=seeds[0] if m==8192 else 8987001+g
        x,y=io(m,n,k,seed=seed)
        c=TailLab(x,y)
        for key in families:
            base=dict(standard[key],cores=g)
            c.poison();one(c,base)
            ref=c.result();h=digest(ref)
            assert np.isfinite(ref).all()
            if m==8192:
                row=next(r for r in csv.DictReader(open('results/paper_full.csv')) if r['name']==key and r['reference']=='full')
                assert row['sha']==h
            if c.buf[6]:
                dll.release_gm(c.buf[6]);c.buf[6]=None;c.sizes[6]=0
            for tag,orig in plans(key).items():
                if level=='smoke' and not tag.endswith(('00','15')):continue
                cfg=dict(orig,cores=g)
                if level=='smoke':print('start',tag,flush=True)
                c.create(ringbytes(cfg),True)
                for scope in ([0,1] if m<8192 else [0]):
                    z=dict(cfg,scope=scope)
                    c.poison();one(c,z,0,1 if m>=8192 else 3);obs=c.result()
                    c.guards()
                    assert not c.buf[6]
                    if digest(obs)!=h:
                        idx=np.where(obs.view('u4')!=ref.view('u4'))
                        ii,jj=(p[:8] for p in idx)
                        print('mismatch',m,key,scope,tag,len(idx[0]),ii,jj,ref[ii,jj],obs[ii,jj],flush=True)
                        raise AssertionError(cfg)
                    logs.append(dict(name=tag,config=z,m=m,n=n,k=k,cores=g,seed=seed,sha=h,bytes=c.ring,guard=GUARD))
                c.release_ring()
            print(level,key,m,n,k,g,len(logs),'OK',flush=True)
        c.close();gc.collect()
    save_json('p19/check_'+level,dict(lib=digest(Path(os.getenv('MPG_LIB')).read_bytes()),rows=logs))
def plan():
    v=dict(bank={q:plans(q) for q in ['w64','scaled']},seeds=[8987013,8987021,8987033,8987047],sizes=[1024,4096,8192],
      selection='12 tail plans each. Only 8192 training on the first seed, rank by pooled median of fifteen complete device events. Fixed plans reused at 1024,4096,8192. Adaptive follows scaled. Three fresh seeds, 41 calls after ten warmups, random blocks of three. Separate gap and pre-encoded cohorts at 8192. Compare distinct outputs to matched two-pass controls for every test.')
    f=out/'protocol.json'
    if not f.exists():f.write_text(json.dumps(v,indent=1))
    assert json.loads(f.read_bytes())==v
    return v,digest(f.read_bytes())
def prep(rep,n):
    v,h=plan()
    seed=v['seeds'][rep]
    x,y=io(n,n,n,seed=seed)
    c=TailLab(x,y);c.create(20*4*2*32768*4)
    return c,dict(m=n,n=n,k=n,batch=1,share=0,protocol=h,sources=[digest(x),digest(y)],rep=rep,seed=seed,native=False)
def train():
    v,h=plan();c,meta=prep(0,8192)
    sel={}
    for i,(q,jobs) in enumerate(v['bank'].items()):
        tag='grid_'+q;file=out/(tag+'.json')
        if file.exists():
            t=json.loads(file.read_bytes())
            assert t['protocol']==h
        else:
            t=paced(c,jobs,meta['seed']+i,blocks=[3]*5,warm=5,label='train')
            t.update(**meta);save_json('p19/'+tag,t)
        win=min(jobs,key=lambda name:np.median(t['raw_us'][name]))
        sel[q]=jobs[win]
        print(q,win,np.median(t['raw_us'][win]),flush=True)
    c.close()
    sel['adaptive']=dict(sel['scaled'],protect=1)
    f=out/'freeze.json'
    assert not f.exists()
    f.write_text(json.dumps(dict(protocol=h,plans=sel),indent=1))
def trace(c,configs):
    c.trace(True)
    tags={}
    for q,z in configs.items():
        if not q.endswith('_tail'):continue
        c.poison()
        one(c,z)
        v=c.get(5,(60,32),'u4')[:,:8].copy()
        slots=z['group']//32
        for i,row in enumerate(v):
            group=i-40 if i>=40 else i//2
            nt=(c.m*c.n//32768+19-group)//20
            assert list(row[3:])==[nt,slots,group,1 if i>=40 else 2,19],(i,row)
            assert row[1]+row[2]<=row[0] and row[0]>0
        tags[q]=dict(config=z,sha=digest(c.result()),scratch=ringbytes(z),times=v.tolist())
    c.trace(False)
    return tags
def timed(rep):
    v,h=plan()
    lock=out/'freeze.json'
    doc=json.loads(lock.read_bytes())
    assert doc['protocol']==h
    for n in v['sizes']:
        c,meta=prep(rep,n)
        base=core_set(n,n,n)
        jobs={k0:base[k0] for k0 in ['fp','fp_vendor','fp_nd','fp_asym','cast','rot','three','w64','scaled','adaptive','onlyA','onlyB','L86']}
        jobs['fp_old']=old(0)
        for q,g in doc['plans'].items():
            jobs[q+'_tail']=g
            jobs[q+'_match']=dict(g,group=g['group']%32)
        for ix,mode in enumerate(['device','prepared','gap'] if n==8192 else ['device']):
            tag=f'{mode}_{n}_{rep}'
            if (out/(tag+'.json')).exists():continue
            rows=jobs
            if ix==1:
                rows={k0:dict(g,scope=1) for k0,g in jobs.items() if k0 not in ('fp_old','fp_vendor','L86')}
                rows.update(fp_old=old(0),fp_vendor=dict(alg=-1))
            t=paced(c,rows,meta['seed']+ix*100+n,gap=.016 if mode=='gap' else 0,label=mode)
            t.update(**meta,freeze_sha=digest(lock.read_bytes()))
            if ix!=2:
                hashes={};audits={}
                ii,jj=(indices(n,meta['seed']+i) if n>1024 else np.arange(n) for i in (71,73))
                ref,den=refpair(c.get(0,(n,n))[ii,:],c.get(1,(n,n))[:,jj])
                for q,g in rows.items():
                    c.poison();one(c,g)
                    z=c.result()
                    hashes[q]=digest(z)
                    detail=score(z[np.ix_(ii,jj)],ref,den,ii,jj)
                    audits[q]=detail
                    assert not detail['nonfinite'] and (not q.startswith('fp') or detail['rf']<2.e-6)
                t['audit']=dict(ii=ii.tolist(),jj=jj.tolist(),reference=digest(ref),scores=audits)
                for q in families:
                    assert hashes[q+'_tail']==hashes[q+'_match']
                assert len({hashes[q] for q in ['fp','fp_old','fp_nd','fp_asym']})==1,hashes
                if n==8192:assert hashes['fp_vendor']==hashes['fp']
                t['outputs']=hashes
                if ix==0 and rep==1:
                    d=trace(c,rows)
                    assert all(x['sha']==hashes[q] for q,x in d.items())
                    save_json('p19/trace_'+str(n),dict(**meta,records=d,libsha=t['libsha']))
            save_json('p19/'+tag,t);show(tag,t)
        c.close();gc.collect()
if __name__=='__main__':
    cmd=sys.argv[1]
    if cmd=='freeze':print(plan()[1])
    elif cmd=='train':train()
    elif cmd.isdigit():timed(int(cmd))
    else:verify(cmd)
