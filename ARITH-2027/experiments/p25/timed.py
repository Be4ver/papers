from experiment import *
from metrics import score,refpair
from accuracy_campaign import indices
def clock(c,jobs,outcomes):
    c.sizes[5]=60*32*4
    c.buf[5]=dll.reserve_gm(c.sizes[5])
    rows=[]
    for key,g in jobs.items():
        if g.get('pa')!=25 or g['scope']!=0:continue
        dll.poison(c.buf[5],c.sizes[5])
        c.poison();one(c,g)
        assert digest(c.result())==outcomes[key]
        t=c.get(5,(60,32),'u4')[:,:6]
        for i,a in enumerate(t):
            assert list(a[1:])==[i,*split(g),25] and a[0]>0,(i,a)
        rows.append(dict(name=key,config=g,us_raw_ticks=t.tolist(),**traffic(8192,8192,8192,g)))
    dll.release_gm(c.buf[5]);c.buf[5]=None;c.sizes[5]=0
    return rows
def run(rep):
    n=8192
    doc,h=plan();lock=out/'freeze.json';bank=json.loads(lock.read_bytes())
    assert h==bank['protocol'] and bank['sha']==binary
    seed=doc['seeds'][rep]
    x,y=io(n,n,n,seed=seed);src=[digest(x),digest(y)]
    ii,jj=indices(n,seed),indices(n,seed+919)
    ref,den=refpair(x[ii],y[:,jj])
    hf,hden=refpair(x[ii].astype('e'),y[:,jj].astype('e'))
    for family in ('nd','fp'):
        native=family=='nd'
        pick={int(a):doc['candidates'][family][key] for a,key in bank['picked'][family].items()}
        c=Lab(x,y,native=native)
        root='native' if native else 'device'
        best=pick[0]
        ops={family+'_hybrid':best,family+'_serial':dict(best,pa=26)}
        for k in (1,2,3):ops[family+'_mask'+str(k)]=pick[k]
        if native:
            base=native_jobs(n,n,n)
            ops.update({k:v for k,v in base.items() if k in ('half_nd','half_pk','half_dev')})
        else:
            base=core_set(n,n,n)
            ops.update({k:base[k] for k in ['fp','fp_vendor','fp_nd','fp_asym','cast','rot','three']})
            ops.update(fp_old=old(0))
        expect='half_nd' if native else 'fp'
        master={}
        for j,tag in enumerate(('', '_gap','_long','_split','_host')):
            condition=root+tag
            file=out/(condition+'_'+str(rep)+'.json')
            jobs=ops.copy()
            if tag=='_split':
                jobs={family+'_aic':dict(best,scope=1),family+'_pack':dict(best,scope=2),
                   expect:ops[expect],family+'_pack_full':dict(best,scope=2,pa=0,pb=0)}
                if native:jobs['half_pk']=ops['half_pk']
            if tag=='_host':
                keys=[expect,family+'_hybrid',family+'_serial']+(['half_dev'] if native else ['fp_vendor','fp_asym','fp_nd','fp_old','rot'])
                jobs={q:dict(ops[q],scope=3) for q in keys}
            if file.exists():
                prev=json.loads(file.read_bytes())
                assert jobs==prev['configs'] and src==prev['sources'] and binary==prev['libsha']
                if not j:master=prev['outputs']
                continue
            blocks=[41]*3 if tag=='_long' else [3]*13+[2]
            t=paced(c,jobs,seed+int(native)*1009+j,blocks,warm=10,gap=.016 if tag=='_gap' else 0.,label=condition)
            t.update(m=n,n=n,k=n,batch=1,share=0,protocol=h,sources=src,native=native,
                   rep=rep,seed=seed,freeze=digest(lock.read_bytes()))
            result={};values={}
            for key,g in jobs.items():
                if g.get('scope')==2:continue
                c.poison();one(c,g);z=c.result()
                assert np.isfinite(z).all()
                result[key]=digest(z)
                if key in master:assert master[key]==result[key],key
                if not j:
                    a=z[np.ix_(ii,jj)]
                    values[key]=score(a,ref,den,ii,jj)
                    if native:values[key+'_half_input']=score(a,hf,hden,ii,jj)
            for key,v in result.items():
                if not native and key in ('rot','cast','three'):continue
                assert v==result[expect],(key,v,result[expect])
            if not j:
                master=result
                t['scores']=dict(coverage='sample256x256',values=values,ii=ii.tolist(),jj=jj.tolist(),ref=digest(ref),half_ref=digest(hf))
                ev=clock(c,jobs,result)
                save_json('p25/clock_'+root+'_'+str(rep),dict(rep=rep,libsha=binary,records=ev))
            t.update(outputs=result)
            save_json('p25/'+file.stem,t);show(file.stem,t)
        c.close();gc.collect()
if __name__=='__main__':run(int(sys.argv[1]))
