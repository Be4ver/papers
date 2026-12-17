from pace import *
from recipes import *
def train(m,n,k):
    seed=230203
    tag=f'grid_{m}_{n}_{k}'
    c=Lab(*io(m,n,k,seed=seed))
    jobs={f'{q}.{i:02d}':cfg for a,q in enumerate(primary) for i,cfg in enumerate(trials(a,k))}
    assert all(sum(x.startswith(q+'.') for x in jobs)==12 for q in primary)
    scores={}
    for gap in [0.,.016 if m>=8192 else .002 if m>=4096 else .0002]:
        name=tag+('_gap' if gap else '_load')
        res=paced(c,jobs,12000+int(not gap),blocks=(3,)*3 if m>=8192 else (7,)*3,warm=4,gap=gap,label=name)
        res.update(m=m,n=n,k=k,seed=seed,native=False,batch=1,share=0)
        save_json(name,res)
        for key,val in res['raw_us'].items():scores[key]=scores.get(key,1.)*float(np.median(val))
    win={}
    for q in primary:
        best=min((name for name in jobs if name.startswith(q+'.')),key=lambda x:scores[x])
        win[q]=jobs[best]
        print(tag,best,round(math.sqrt(scores[best]),2),flush=True)
    c.close()
    save_json(tag+'_frozen',dict(m=m,n=n,k=k,configs=win,seed=seed,score=scores,metric='product of medians in us',candidates=12))
if __name__=='__main__':
    for n in map(int,sys.argv[1:]):train(n,n,n)
