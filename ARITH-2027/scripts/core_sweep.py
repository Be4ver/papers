from pace import *
def run():
    m=n=k=8192
    A,B=io(m,n,k,seed=61722)
    p=Lab(A,B)
    h=Lab(A,B,native=True)
    partial=dict(bm=256,bn=128,depth=128,stages=4,sw=2,group=8,layout=4,style=5,scope=1)
    normal=dict(bm=128,bn=256,depth=256,stages=2,sw=3,group=2,layout=0,style=4,scope=1)
    for tag,alg,base,c in [('H',1,partial,h),('ND',1,normal,h),('D',2,partial,p),('S',0,dict(normal,depth=128),p)]:
        jobs={f'C{cores}_{g}_{sw}':dict(base,alg=alg,cores=cores,group=g,sw=sw) for cores in (17,18,19,20)
              for g,sw in ([(2,3),(4,3),(13,0),(20,1),(8,2),(32,1)] if base['layout']==0 else [(8,2),(20,1),(13,0),(5,0)])}
        for cores in [20,19]:
            for style in [0,2,4]:
                jobs[f'C{cores}_style{style}']=dict(base,alg=alg,cores=cores,style=style)
        res=paced(c,jobs,2026557,warm=5,blocks=(7,)*5,gap=0.,label='core_load')
        res.update(m=m,n=n,k=k,native=c.native,seed=61722)
        save_json('core_'+tag,res)
        for key,t in sorted(res['raw_us'].items(),key=lambda x:np.median(x[1])):
            print(tag,key,*np.round(np.percentile(t,[10,50,90]),2),flush=True)
    h.close();p.close()
if __name__=='__main__':run()
