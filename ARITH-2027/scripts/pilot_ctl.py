from pace import *
def run():
    m=n=k=8192
    x,y=io(m,n,k,seed=2100017)
    c=Lab(x,y)
    jobs={}
    for a in range(8):
        cfg=dict(alg=a,bm=256,bn=128,layout=4,depth=64 if not a else 256 if a>=3 else 128,stages=2 if a in (3,4,5,7) else 4,style=5,route=3,sw=2,group=8)
        if a==0:cfg.update(bm=128,bn=256,depth=128,layout=0,stages=2,style=4,sw=3,group=2)
        for scope in ([0] if not a else [0,1,2,4,5] if a>=6 else [0,1,2]):
            jobs[f'a{a}_s{scope}']=dict(cfg,scope=scope)
    for case in ['load','gap']:
        label='pilot_ctrl_'+case
        res=paced(c,jobs,6102,blocks=(3,)*6,warm=5,gap=.016 if case=='gap' else 0.,label=label)
        res.update(m=m,n=n,k=k,seed=2100017,batch=1,share=0,native=False)
        save_json(label,res);show(label,res)
    c.close()
if __name__=='__main__':run()
