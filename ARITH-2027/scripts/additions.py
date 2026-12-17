"""Supplementary measurements on the pinned binary. Never edit the frozen candidate set."""
from campaign import *
from metrics import score,refpair
from accuracy_campaign import add_counts,put,AC
def gap_phase(rep,n):
    s=(n,n,n,1,0)
    m,n,k,b,sh=s
    name=label('phase_gap',s,rep)
    if Path('results',name+'.json').exists():return
    seed=seeds[rep-1]
    x,y=io(m,n,k,seed=seed)
    c=Lab(x,y)
    jobs=variants('phase',*s)
    z=paced(c,jobs,120573+rep*217+m+k+sh,blocks=(3,)*13+(2,),warm=10,gap=.016,label='phase_gap')
    z.update(m=m,n=n,k=k,native=False,batch=b,share=sh,seed=seed,rep=rep,sources=[digest(x),digest(y)])
    save_json(name,z)
    show(name,z)
    c.close()
def pilot(n):
    s=(n,n,n,1,0)
    seed=seeds[0]
    x,y=io(n,n,n,seed=seed)
    print('start',n,dll.available()//2**20,'MiB')
    for native,modes in [(False,['device','phase','host']),(True,['half','half_host'])]:
        c=Lab(x,y,native=native)
        for mode in modes:
            for key,g in variants(mode,*s).items():
                print(n,mode,key,'free MiB',dll.available()//2**20,end=' ',flush=True)
                print(one(c,g)[0],flush=True)
        c.close()
def batch_accuracy(rep):
    seed=seeds[rep-1]
    for m,n,k,b,sh in batches:
        tag=f'batch_{m}_{n}_{k}_{b}_{sh}_p{rep}'
        if (AC/(tag+'_scores.csv')).exists():continue
        x,y=io(m,n,k,b,sh,seed)
        meta=dict(m=m,n=n,k=k,batch=b,share=sh,seed=seed,coverage='full',kind='normal',source_sha_a=digest(x),source_sha_b=digest(y))
        rows=[]
        baseline=None
        target={'full':refpair(x,y),'half':refpair(x.astype('e'),y.astype('e'))}
        cache={}
        out={}
        for native in [False,True]:
            c=Lab(x,y,b,sh,native)
            jobs=variants('half' if native else 'device',m,n,k,b,sh)
            for key,g in jobs.items():
                if g.get('scope')==2:continue
                c.poison()
                one(c,g)
                z=c.result().reshape(-1,n)
                assert np.isfinite(z).all()
                out[key]=digest(z)
                for label in (['full','half'] if native or key in ('cast','cast_old') else ['full']):
                    ref,den=target[label]
                    uid=(out[key],label)
                    if uid not in cache:
                        cache[uid]=add_counts(score(z,ref.reshape(-1,n),den.reshape(-1,n),base=baseline if label=='full' else None),z)
                    row=dict(cache[uid])
                    if key=='fp':baseline=row['norm']
                    if label=='half':row['amplification']=''
                    row['worst_batch'],row['worst_i']=divmod(int(row['worst_i']),m)
                    rows.append(dict(**meta,name=key,reference=label,sha_gemm=out[key],**row))
            c.close()
        for keys in [('fp','fp_old'),('cast','cast_old','half_nd','half_pk','half_dev'),('rot','rot_old'),('three','three_old')]:
            if len(set(out[q] for q in keys))>1:print('ORDER',tag,keys,flush=True)
        put(rows,tag+'_scores')
        print(tag,len(rows),flush=True)
        del x,y,z,ref,den,target
        gc.collect()
if __name__=='__main__':
    if sys.argv[1]=='phase':gap_phase(int(sys.argv[2]),int(sys.argv[3]))
    elif sys.argv[1]=='pilot':pilot(int(sys.argv[2]))
    elif sys.argv[1]=='accuracy':batch_accuracy(int(sys.argv[2]))
    else:raise ValueError(sys.argv)
