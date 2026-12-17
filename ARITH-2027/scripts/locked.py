"""Frozen policy. Tuning is read from the archive. Do not retune on holdouts."""
import json,hashlib
from pathlib import Path
from recipes import *
def schedule(m,n,k,batch=1,share=0):
    if batch>1:return {q:batch_recipe(a,k,share) for a,q in enumerate(primary)}
    if m==n==k:
        file=Path('results',f'grid_{m}_{n}_{k}_frozen.json')
        if file.exists():return json.loads(file.read_text())['configs']
        if m>=8192:
            return json.loads(Path('results/grid_8192_8192_8192_frozen.json').read_text())['configs']
    return {q:stationary(a,k) for a,q in enumerate(primary)}
def core_set(m,n,k,batch=1,share=0):
    b=schedule(m,n,k,batch,share)
    z=extra(b)
    if batch==1:
        z['fp_vendor']=dict(alg=-1,scope=0)
        z['fp_nd']=recipe(0,128,256,128,2,0,2,3,4,4096,0)
        if min(m,n,k)>=512:
            z['fp_asym']=recipe(0,128,256,64,2,0,20,3,1,4096,0)
        z['rot_QP128']=recipe(2,256,128,128,2,4,8,2,0,4096,7)
        if m>=2560 and n>2048 and k>=512:
            z['rot_mix']=dict(recipe(2,256,128,64,4,4,8,2,5,4096,7),stripe=1280)
            z['rot_wave']=dict(z['rot_mix'],cols=2048,waves=True)
    return z
def old(a,scope=0,batch=1):
    return dict(legacy=True,alg=a,scope=scope,order=(8 if batch>1 or not a else 108),group=512 if a==1 else 256,
                chunk=4096,tm=128,tn=128,cores=20,stripe=1280)
def comparison(m,n,k,b=1,sh=0,extent='all'):
    z=core_set(m,n,k,b,sh)
    if extent=='batch':
        keep=primary+['L86','adaptive']
        z={q:z[q] for q in keep}
        for a in (0,1,2,3):z[primary[a]+'_old']=old(a,batch=b)
    elif extent=='short':
        keep=primary+['L86','L90','adaptive','rot_guard','fp_vendor','fp_nd','rot_QP128']
        z={q:z[q] for q in keep if q in z}
        z['fp_old']=old(0)
        z['rot_old']=old(2)
    else:
        for a in (0,1,2,3):z[primary[a]+'_old']=old(a)
    return z
def native_jobs(m,n,k,b=1,sh=0):
    f=batch_recipe(1,k,sh,True,True) if b>1 else native_pack(k)
    d=batch_recipe(1,k,sh,True) if b>1 else native_nd(k)
    z=dict(half_nd=d,half_pk=dict(f,scope=1),half_prepare=dict(f,scope=2),half_dev=f)
    if k<=512 and b==1:
        z['half_short']=stationary(1,k)
        z['half_resident']=recipe(1,128,128,min(k,256),2,0,4,1,7,8192,3)
    if b==1:z['half_vendor']=dict(alg=-2,scope=0)
    return z
def variants(mode,m,n,k,b=1,sh=0):
    trimmed=(b>1 or m!=k or m!=n or m>8192)
    z=comparison(m,n,k,b,sh,'batch' if b>1 else 'short' if trimmed else 'all')
    if mode in ['device','gap','hold']:
        if mode=='hold':z={q:z[q] for q in primary+['fp_vendor','L86','L90','adaptive','rot_guard']}
        return z
    if mode=='fixed':
        return {q:fixed(i) for i,q in enumerate(primary)}
    if mode=='steady':
        return {q:z[q] for q in primary+['fp_vendor','L86','adaptive','rot_wave']}
    if mode=='phase':
        candidates=(primary+['adaptive','rot_guard'] if not trimmed else ['fp','cast','rot','three','w64','scaled','adaptive'])
        v={}
        for key in candidates:
            if key not in z:continue
            ctrl=z[key]
            scopes=[1]
            if ctrl.get('layout')!=0 or ctrl['alg']>0:scopes.append(2)
            if key in combined and not trimmed:scopes.extend([4,5])
            if key in ('adaptive','rot_guard'):scopes.append(6)
            for s in scopes:v[f'{key}_s{s}']=dict(ctrl,scope=s)
        return v
    if mode=='host':
        keep=primary+['fp_vendor','fp_nd','L86','L90','adaptive','rot_guard','fp_old','rot_old','rot_wave','rot_mix']
        if trimmed and b==1:keep=['fp','fp_vendor','fp_nd','cast','rot','three','scaled','adaptive']
        return {key:dict(z[key],scope=3) for key in keep if key in z}
    if mode in ('half','half_gap','half_steady'):return native_jobs(m,n,k,b,sh)
    if mode=='half_host':
        return {key:dict(v,scope=3) for key,v in native_jobs(m,n,k,b,sh).items() if key in ['half_nd','half_dev','half_vendor']}
    raise ValueError(mode)
seeds=[3102401,3102417,3102429]
sides=[512,1024,2048,3072,4096,6144,8192]
shorts=[(m,m,k,1,0) for m,ks in [(4096,[128,512,1024,2048]),(8192,[128,512,1024])] for k in ks]
batches=[(128,128,k,320,sh) for k in (128,256,384,512) for sh in range(3)]
def shape_set(key):
    if key=='rect':return shorts
    if key=='batch':return batches
    if key=='main':return [(n,n,n,1,0) for n in sides]
    if key=='new':return [(n,n,n,1,0) for n in (1536,3584,5120)]
    return [(int(n),int(n),int(n),1,0) for n in key.split(',')]
def caseid(s):return '_'.join(map(str,s))
def label(mode,s,rep):return 'formal/'+mode+'_'+caseid(s)+f'_p{rep}'
