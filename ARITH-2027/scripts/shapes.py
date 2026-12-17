squares=[64,128,256,512,1024,2048,3072,4096,6144,8192]
odd=[127,255,513,1025,2049,4097,8193]
ks=[16,32,64,128,256,512,1024,2048,4096,8192]
updates=[(n,n,k) for n,k in [(64,64),(128,64),(128,128),(128,256),(128,512),(256,128),(512,128),(1024,128),(2048,128),(4096,128),(8192,128),(4096,512),(8192,512)]]
rect=[(8192,128,8192),(128,8192,8192),(4096,1024,4096),(1024,4096,4096)]
allshapes=list(dict.fromkeys([(n,n,n) for n in squares+odd]+[(4096,4096,k) for k in ks]+updates+rect))
reps=[(n,n,n) for n in [512,1024,2048,4096,8192]]+[(4096,4096,128)]
def policy(m,n,k,alg):
    size=max(m,n,k)
    cfg=dict(tm=128,tn=128,group=256,order=8,chunk=4096,stripe=1280)
    if alg==5: return cfg
    if min(m,n)<512 and max(m,n)<=512:
        cfg.update(tm=64,tn=64,order=0,chunk=512)
    elif m==n==1024 and alg==0: cfg.update(tm=64,tn=128)
    if alg==1: cfg.update(group=512)
    if m%128==n%128==k%128==0 and size>=1024 and alg in [1,2,3,6]:
        cfg.update(order=108)
    if m>=4096 and k<=128 and alg==0: cfg.update(order=0)
    if min(m,n)<=128 and max(m,n)>=1024: cfg.update(order=cfg['order']//100*100)
    if alg==6: cfg.update(stripe=2560 if m>2048 else 1024)
    return cfg
