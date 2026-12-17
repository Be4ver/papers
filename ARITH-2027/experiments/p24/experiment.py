"""Three independent FP32 reductions. Test each end-to-end against a host merge
of the three *measured* product planes, then against FP64(A) @ FP64(B).
"""
import os
os.environ['MPG_LIB']=os.getenv('P24_LIB','tmp/p24/libmpg.so')
from pace import *
from locked import *
from term_lab import *
from metrics import score,refpair
from accuracy_campaign import indices,generate,add_counts
import gc
out=Path('results/p24');out.mkdir(exist_ok=True)
binary=digest(Path(os.getenv('MPG_LIB')).read_bytes())
def plans(form):
    ans={}
    for o in range(2):
        m,n=(256,128) if o==0 else (128,256)
        for i,(d,s,w,sw,slots) in enumerate([(128,4,8,2,2),(128,4,13,0,3),(128,4,2,3,4),
                (256,2,8,2,3),(256,2,13,0,2),(256,2,2,3,4)]):
            assert form in ('array','ring')
            ans[f'{form}_{o}{i}']=dict(recipe(7,m,n,d,s,4,w+(32*slots if form=='ring' else 0),sw,5),inv=4096.,pa=24,pb=0,protect=0)
    return ans
def family(core):
    return dict(term=core,left=dict(core,pb=1),guard=dict(core,protect=1),
        s11=dict(core,inv=2048.),s0=dict(core,inv=1.))
def expected(c,z):
    # Return an independent FP32 merge from the three separately launched arrays.
    cfg=dict(z,scope=4,group=z['group']%32)
    c.poison();one(c,cfg)
    u=c.result();v=c.get(6,u.shape);r=c.get(7,u.shape)
    h=[digest(p) for p in (u,v,r)]
    sx,sy=(c.get(8,648)[642:644] if z['protect'] else (np.float32(1),np.float32(1)))
    f=np.float32(1/z['inv']);v*=f;r*=f
    t=(u+(v+r)) if not z['pb'] else ((u+v)+r)
    return (t*sx)*sy,h
def same(x,y,tag):
    if digest(x)==digest(y):return
    ii,jj=np.where(x.view('u4')!=y.view('u4'))
    print('MISMATCH',tag,len(ii),ii[:5],jj[:5],x[ii[:5],jj[:5]],y[ii[:5],jj[:5]],flush=True)
    raise AssertionError('FP32 words')
def verify(kind):
    tests={'smoke':[(256,512,512,1)],'check':[(256,256,512,3),(768,1280,1024,7),(1792,2048,2048,20)],
           'large':[(8192,8192,8192,20)]}
    rows=[]
    for m,n,k,g in tests[kind]:
        seed=3102401 if m==8192 else 12624000+g
        x,y=io(m,n,k,seed=seed)
        c=TermLab(x,y)
        ii=indices(m,seed);jj=indices(n,seed+2)
        ref,den=refpair(x[ii,:],y[:,jj])
        bank=plans('ring')
        if kind=='smoke':bank={'ring_00':bank['ring_00'],'ring_15':bank['ring_15']}
        if kind=='large':bank={'trained':json.loads((out/'freeze.json').read_bytes())['plans']['ring']}
        for name,core in bank.items():
            print('begin',kind,m,g,name,flush=True)
            c.create(threebytes(dict(core,cores=g)),True)
            for q,z in family(dict(core,cores=g)).items():
                if kind=='smoke' and q not in ('term','guard'):continue
                ref32,hh=expected(c,z)
                expected_sha=digest(ref32)
                observed=score(ref32[np.ix_(ii,jj)],ref,den,ii,jj)
                assert observed['rf']<3e-6 and not observed['nonfinite']
                for mode,v in [('array',dict(z,group=z['group']%32)),('ring',z)]:
                    for scope in ([0] if kind=='smoke' else [0,1]):
                        a=dict(v,scope=scope)
                        c.poison()
                        if mode=='ring':dll.poison(c.buf[9],c.sizes[9])
                        one(c,a,0,1 if m>1024 else 2)
                        val=c.result();c.guards()
                        same(val,ref32,(name,q,mode,scope))
                        rows.append(dict(m=m,n=n,k=k,cores=g,seed=seed,key=name,model=q,config=a,impl=mode,
                             array=hh,host=expected_sha,sha=digest(val),scratch=c.ring if mode=='ring' else 8*m*n,
                             guard=GUARD,coverage='full' if m<=2048 else 'sample256',rf=observed['rf']))
                del ref32,val
            c.release_ring()
        c.close();gc.collect()
        print('verified',kind,m,n,k,g,len(rows),flush=True)
    save_json('p24/check_'+kind,dict(libsha=binary,rows=rows))
def plan():
    v=dict(bank={x:plans(x) for x in ('array','ring')},seeds=[12624019,12617031,12617037,12617069],
       sizes=[1024,4096,8192],selection='Two panels of twelve plans on separate training data, pooled median of 15 device calls after 5 warmups. Freeze each best plan at N=8192. Reuse for all other sizes, scales and merge orders. Compare all to P2/P19 and FP32. For P23 matched seeds use identical sources across the treatments. Count each timed trial once. No retuning.')
    f=out/'protocol.json'
    if not f.exists():f.write_text(json.dumps(v,indent=1))
    assert json.loads(f.read_bytes())==v
    return v,digest(f.read_bytes())
def prep(rep,n):
    v,h=plan();seed=v['seeds'][rep]
    x,y=io(n,n,n,seed=seed)
    c=TermLab(x,y);c.create(20*4*3*32768*4,True)
    return c,dict(m=n,n=n,k=n,batch=1,share=0,protocol=h,sources=[digest(x),digest(y)],rep=rep,seed=seed,native=False)
def train():
    v,h=plan();c,meta=prep(0,8192)
    jobs={name:cfg for panel in v['bank'].values() for name,cfg in panel.items()}
    t=paced(c,jobs,meta['seed'],blocks=[3]*5,warm=5,label='train')
    t.update(**meta)
    hashes={}
    for tag,cfg in jobs.items():
        c.poison();one(c,cfg);c.guards()
        val=c.result()
        assert np.isfinite(val).all()
        hashes[tag]=digest(val)
    t.update(outputs=hashes)
    save_json('p24/grid',t);show('train',t)
    assert len(set(hashes.values()))==1
    sel={}
    for q,bank in v['bank'].items():
        win=min(bank,key=lambda name:np.median(t['raw_us'][name]))
        sel[q]=jobs[win]
        print(q,win,np.median(t['raw_us'][win]),flush=True)
    c.close()
    f=out/'freeze.json';assert not f.exists()
    f.write_text(json.dumps(dict(protocol=h,plans=sel,sha=binary,grid=digest((out/'grid.json').read_bytes())),indent=1))
if __name__=='__main__':
    cmd=sys.argv[1]
    if cmd=='train':train()
    elif cmd=='freeze':print(plan()[1])
    else:verify(cmd)
