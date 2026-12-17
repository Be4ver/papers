"""One source of schedules. Shapes are (M,N,K,batch,share)."""
import math
primary=['fp','cast','rot','three','onlyA','onlyB','w64','scaled']
combined={'w64','scaled','scale11','adaptive','rot_guard','cast_guard','w_guard','three_guard'}
def recipe(alg,bm,bn,d,ss,layout,g,w,style=0,chunk=4096,route=3):
    return dict(alg=alg,bm=bm,bn=bn,depth=d*(2 if alg>=2 else 1),stages=ss,layout=layout,
                group=g,sw=w,style=style,chunk=chunk,route=route,cores=20,scope=0)
def trials(a,k):
    # 12 schedules, same budget per algorithm. D is the depth per physical plane.
    for i in range(12):
        bm,bn=(256,128) if i in [0,1,2,3,4,5,10] else ((128,256) if i!=11 else (128,128))
        layout=[4,4,4,4,1,5,4,4,4,1,6,4][i]
        group=[8,13,5,8,13,16,2,8,13,20,10,8][i]
        sw=[2,0,0,2,0,1,3,2,0,3,2,2][i]
        raw=(a in (0,1,6))
        if raw:
            d=[128,128,128,256,128,256,256,128,128,256,256,256][i]//(2 if not a else 1)
            st=4 if d*(4 if not a else 2)*max(bm,bn)*4<=262144 else 2
            path=[5,2,0,4,0,5,4,2,5,4,5,2][i]
            if a==0:
                layout=0 if i not in (1,9,11) else layout
                if i==8:path=1;st=2;group=20;sw=3
            elif a==1 and i==9:layout=0
        else:
            d=[64,64,64,128,64,128,128,64,64,128,128,128][i]
            st=4 if d==64 else 2
            path=[5,0,0,0,0,5,5,0,5,0,5,0][i]
            if a==2 and i in [2,6,8]:path=4
            if a==2 and i in [1,3]:path=2
        d=min(d,k)
        if path==5 and k//d<st-1:path=0
        if path==1 and k%(2*d):path=2
        chunk=8192 if a==1 else 4096
        cfg=recipe(a,bm,bn,d,st,layout,group,sw,path,chunk,3 if a!=2 else 7)
        if a==7:cfg['inv']=4096.
        yield cfg
def stationary(a,k):
    # Fallback policies for short K. Parameters selected in the earlier dedicated S6 sweep.
    single=k<=512
    bm=bn=128
    d=128 if a not in (1,6) or k==128 else 256
    if a==0 and k>128:d=128
    reuse=k<=512 and a in (1,2)
    if a==1 and k==128:return recipe(a,128,128,128,2,0,4,1,7,8192,2)
    if a==0:return recipe(0,128,128,128,2,0,4,0,0)
    return recipe(a,bm,bn,d,2,4,4,1,7 if reuse else 0,8192 if a==1 else 4096,3)
def batch_recipe(a,k,share,native=False,packed=False):
    d=128 if k in (128,384) or a in (0,2,3,4,5,7) else 256
    st=4 if d*(4 if a==0 else 2)*(2 if a>=2 else 1)*128*4<=262144 else 2
    path=(3 if share else 2) if a in (0,1,2) else 0
    lay=0 if a==0 or (native and not packed) else 4
    return recipe(a,128,128,d,st,lay,1,0,path,4096,3)
def fixed(a):
    return recipe(a,256,128,128,2,4,8,2,0,4096,3)
def extra(base):
    j={q:kw.copy() for q,kw in base.items()}
    for lam in (64,86,90):
        j['L'+str(lam)]=dict(j['rot'],a=math.sqrt(1-1/lam),inv=math.sqrt(lam),route=3)
    j['scale11']=dict(j['scaled'],inv=2048.)
    j['adaptive']=dict(j['scaled'],inv=4096.,protect=1)
    j['rot_guard']=dict(j['rot'],protect=1)
    j['cast_guard']=dict(j['cast'],protect=1)
    j['w_guard']=dict(j['w64'],protect=1)
    j['three_guard']=dict(j['three'],protect=1)
    return j
def native_nd(k):
    return recipe(1,128,256,min(k,256),2,0,2,3,4,8192,0)
def native_pack(k):
    return recipe(1,256,128,128,4,4,8,2,5 if k>=384 else 2,8192,3)
