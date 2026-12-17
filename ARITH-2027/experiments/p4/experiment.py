"""New full-K orders, tested against independent explicit ND GEMM and V1 three-pass results."""
import os
os.environ['MPG_LIB']=os.getenv('P4_LIB','tmp/p4/libmpg.so')
from pace import *
from locked import *
from oracle import unpack,encode_ref,mat_ref
from metrics import score,refpair
from accuracy_campaign import generate,laws,checks,add_counts
from full_reference import root
out=Path('results/p4')
out.mkdir(exist_ok=True)
def cfgs(n):
    if n==8192:
        c=schedule(n,n,n)
        rot=c['rot'];three=c['three'];fp=c['fp']
    else:
        rot=recipe(2,128,128,128,2,4,1,0,2,4096,7)
        three=recipe(3,128,128,128,2,4,1,0)
        fp=recipe(0,128,128,128,2,0,1,0)
    g=lambda z,v=128:dict(z,group=v+z['group'])
    return dict(fp=fp,rot=rot,Qall=g(rot),Pall=g(rot,192),three=three,
                strict=g(three),strict4=g(dict(three,style=5)),strict_old=dict(legacy=True,alg=8,order=8,group=128))
def validate(c,g,x,y,reverse):
    d=g['depth']//2;k=x.shape[1]
    assert k%(2*d)==0
    arrays=[]
    for side,z in enumerate((x,y)):
        p,q=encode_ref(z,2)
        qp=[p,q] if reverse else [q,p]
        expected=np.concatenate(qp,axis=0 if side else 1)
        second,first=unpack(c,g,side)
        if side:
            got=np.stack((first.reshape(-1,d,z.shape[1]),second.reshape(-1,d,z.shape[1])),axis=1).reshape(expected.shape)
        else:
            got=np.stack((first.reshape(z.shape[0],-1,d),second.reshape(z.shape[0],-1,d)),axis=2).reshape(expected.shape)
        assert np.array_equal(got,expected)
        arrays.append(expected)
    h=Lab(*arrays,native=True)
    h.go(alg=1,bm=128,bn=128,layout=0,depth=128,scope=1)
    assert digest(c.result())==digest(h.result())
    h.close()
def run():
    rows=[]
    for n,k in [(128,512),(256,256),(256,1536),(128,4096),(1024,1024),(8192,8192)]:
        g=cfgs(n)
        for kind in (['normal'] if n>=1024 else ['normal','chol','cancel','narrow','ties','signed','mag-4','half']):
            for seed in (checks if n<1024 else [seeds[0]]):
                x,y=generate(kind,n,seed,k)
                c=Lab(x,y)
                if n==8192:
                    p=root(seed)
                    ref,den=[np.load(p/f,mmap_mode='r') for f in ['full.npy','full_abs.npy']]
                    assert [digest(x),digest(y)]==json.load(open('results/paper_raw.json'))['inputs']
                    anchor={r['name']:r['sha'] for r in csv.DictReader(open('results/paper_full.csv'))}
                else:ref,den=refpair(x,y)
                baseline=None;cache={};sign={}
                for q,cfg in g.items():
                    c.poison()
                    one(c,cfg)
                    z=c.result()
                    aa=digest(z)
                    if n==8192 and q in ['fp','rot','three']:assert aa==anchor[q]
                    if q in ['Qall','Pall'] and n<8192:validate(c,cfg,x,y,q=='Pall')
                    if aa not in cache:cache[aa]=add_counts(score(z,ref,den,base=baseline),z)
                    data=cache[aa]
                    if q=='fp':baseline=data['norm']
                    sign[q]=aa
                    rows.append(dict(name=q,n=n,m=n,k=k,seed=seed,kind=kind,sha=aa,coverage='full',**data))
                assert sign['strict']==sign['strict4']==sign['strict_old']
                if n<1024:
                    for nc in [1,7]:
                        for key in ['Qall','Pall','strict','strict4']:
                            one(c,dict(g[key],cores=nc))
                            assert digest(c.result())==sign[key]
                c.close()
            print('checked',n,k,kind,len(rows),flush=True)
        with (out/'accuracy.csv').open('w',newline='') as f:
            wr=csv.DictWriter(f,rows[0]);wr.writeheader();wr.writerows(rows)
def bench(rep):
    n=8192;seed=seeds[rep-1]+1109
    x,y=io(n,n,n,seed=seed)
    c=Lab(x,y)
    base=cfgs(n)
    for gap in [0.,.016]:
        name='p4/'+('gap' if gap else 'load')+'_'+str(rep)
        if Path('results',name+'.json').exists():continue
        jobs=dict(base,vendor=dict(alg=-1))
        for q in ['Qall','Pall','rot','three','strict','strict4']:
            jobs[q+'_pure']=dict(base[q],scope=1)
            if q in ['rot','Qall','Pall']:jobs[q+'_enc']=dict(base[q],scope=2)
        res=paced(c,jobs,seed+83,blocks=(3,)*13+(2,),warm=10,gap=gap,label=name)
        res.update(m=n,n=n,k=n,native=False,batch=1,share=0,seed=seed,rep=rep,sources=[digest(x),digest(y)])
        save_json(name,res);show(name,res)
    c.close()
if __name__=='__main__':
    if sys.argv[1]=='verify':run()
    else:bench(int(sys.argv[1]))
