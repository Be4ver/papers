"""P24 formal timing. Only reads frozen schedules. All metrics in microseconds."""
from experiment import *
def trace(c,configs,outputs):
    c.trace(True)
    tags={}
    for q,z in configs.items():
        if q not in ('term_ring','left_ring','guard_ring'):continue
        c.poison()
        one(c,z)
        v=c.get(5,(60,32),'u4')[:,:8].copy()
        slots=z['group']//32
        for i,row in enumerate(v):
            group=i-40 if i>=40 else i//2
            nt=(c.m*c.n//32768+19-group)//20
            assert list(row[3:])==[nt,slots,group,1 if i>=40 else 2,24],(q,i,row)
            assert row[1]+row[2]<=row[0] and row[0]>0
        h=digest(c.result())
        assert outputs[q]==h
        tags[q]=dict(config=z,sha=h,scratch=threebytes(z),times=v.tolist())
    c.trace(False)
    return tags
def timed(rep):
    v,h=plan()
    lock=out/'freeze.json';doc=json.loads(lock.read_bytes())
    assert doc['protocol']==h and doc['sha']==binary
    p19=Path('results/p19/freeze.json')
    for n in v['sizes']:
        c,meta=prep(rep,n)
        base=core_set(n,n,n)
        jobs={key:base[key] for key in ['fp','fp_vendor','fp_nd','fp_asym','cast','rot','three','w64','scaled','adaptive','onlyA','onlyB','L86']}
        jobs['fp_old']=old(0)
        for q,z in json.loads(p19.read_bytes())['plans'].items():jobs[q+'_tail']=z
        for layout,z in doc['plans'].items():
            for q,cfg in family(z).items():jobs[q+'_'+layout]=cfg
        modes=['device','pure','gap','host'] if n==8192 else ['device']
        paths=[out/f'{mode}_{n}_{rep}.json' for mode in modes]
        ii,jj=(indices(n,meta['seed']+i) if n>1024 else np.arange(n) for i in (0,17))
        ref,den=refpair(c.get(0,(n,n))[ii,:],c.get(1,(n,n))[:,jj])
        full={}
        for ix,mode in enumerate(modes):
            tag=paths[ix].stem
            if paths[ix].exists():
                saved=json.loads(paths[ix].read_bytes())
                assert saved['sources']==meta['sources'] and saved['libsha']==binary
                if not ix:full=saved['outputs']
                continue
            rows=jobs
            if mode=='pure':
                rows={q:dict(g,scope=1) if g['alg']>0 else g for q,g in jobs.items()}
            if mode=='host':
                subset=('fp','fp_old','fp_vendor','fp_nd','fp_asym','cast','rot','three','scaled','adaptive','term_array','term_ring','left_ring','guard_ring','s11_ring','s0_ring')
                rows={q:dict(jobs[q],scope=3) for q in subset}
            t=paced(c,rows,meta['seed']+ix*100+n,gap=.016 if mode=='gap' else 0,label=mode)
            t.update(**meta,freeze_sha=digest(lock.read_bytes()),p19=digest(p19.read_bytes()))
            hashes={};audit={}
            for q,g in rows.items():
                c.poison();one(c,g)
                z=c.result();c.guards()
                hashes[q]=digest(z)
                if ix:
                    assert hashes[q]==full[q],(q,rep,mode)
                    continue
                detail=score(z[np.ix_(ii,jj)],ref,den,ii,jj,base=audit.get('fp',{}).get('norm'))
                audit[q]=detail
                assert not detail['nonfinite'] and np.isfinite(z).all()
                if q.startswith(('fp','term_','left_','guard_','s11','s0')):assert detail['rf']<2e-6
            if not ix:
                full=hashes
                assert len({hashes[q] for q in ['fp','fp_old','fp_nd','fp_asym']})==1
                for q in family({}):assert hashes[q+'_array']==hashes[q+'_ring'],q
                for q in ['w64','scaled','adaptive']:assert hashes[q]==hashes[q+'_tail'],q
                if n==8192:
                    prev=Path(f'results/p23/device_{rep}.json')
                    if prev.exists():
                        obj=json.loads(prev.read_bytes())
                        assert t['sources']==obj['sources']
                        joint=sorted(set(hashes)&set(obj['outputs']))
                        assert len(joint)>=12
                        for q in joint:assert hashes[q]==obj['outputs'][q],q
                        t['match']=dict(p23=digest(prev.read_bytes()),controls=joint)
                    assert hashes['fp_vendor']==hashes['fp']
                t['scores']=dict(coverage='sample256x256' if n>1024 else 'full',ii=ii.tolist(),jj=jj.tolist(),ref=digest(ref),values=audit)
                if rep==1:
                    tags=trace(c,rows,hashes)
                    save_json('p24/trace_'+str(n),dict(**meta,records=tags,libsha=t['libsha']))
            t.update(outputs=hashes)
            save_json('p24/'+tag,t);show(tag,t)
        c.close();gc.collect()
if __name__=='__main__':timed(int(sys.argv[1]))
