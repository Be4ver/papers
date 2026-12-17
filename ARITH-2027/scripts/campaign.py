from pace import *
from locked import *
import gc
def bench(shapes,rep,mode_list):
    Path('results/formal').mkdir(exist_ok=True)
    seed=seeds[rep-1]
    for s in shapes:
        m,n,k,b,sh=s
        x,y=io(m,n,k,b,sh,seed)
        aa,bb=digest(x),digest(y)
        c=None
        for mode in mode_list:
            name=label(mode,s,rep)
            if Path('results',name+'.json').exists():
                print('already recorded',name,flush=True)
                continue
            native=mode.startswith('half')
            if c is None or c.native!=native:
                if c:c.close()
                c=Lab(x,y,b,sh,native)
            jobs=variants(mode,*s)
            gap=.016 if mode in ('gap','half_gap') else 0.
            blocks=(3,)*13+(2,) if mode not in ('host','half_host') else (9,8,8,8,8)
            if mode in ('steady','half_steady'):blocks=(41,)*3
            print('running',name,'columns',len(jobs),'free MiB',round(dll.available()/2**20),flush=True)
            res=paced(c,jobs,120573+rep*217+m+k+sh,blocks,warm=10,gap=gap,label=mode)
            res.update(m=m,n=n,k=k,native=native,batch=b,share=sh,seed=seed,rep=rep,sources=[aa,bb])
            save_json(name,res)
            show(name,res)
        if c:c.close()
        del x,y,c;gc.collect()
if __name__=='__main__':bench(shape_set(sys.argv[1]),int(sys.argv[2]),sys.argv[3].split('+'))
