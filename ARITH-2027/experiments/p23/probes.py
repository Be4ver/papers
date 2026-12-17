"""Real 910B3 tests. Significand panels, independent complete 16-bit tests and E2E hashes."""
from experiment import *
from weights import signatures,alphabet
def table():
    return {int(r['q']):r for r in csv.DictReader(open('results/theory/weighted_merges.csv'))}
def normalized():
    t,mult=signatures()
    a=np.zeros((1024,128),'f')
    a[:,0]=t
    b=a.T.copy()
    c=Lab(a,b)
    source=table()
    rows=[]
    for q,record in source.items():
        if q%8==0:print(q,flush=True)
        for di in (0,1):
            g=dict(recipe(6,128,128,128,2,4,1,0,2,4096,3),pa=q,pb=di)
            c.poison();one(c,g);z=c.result()
            expected=record['sha_M' if di else 'sha_direct']
            assert digest(z)==expected,(q,di,expected,digest(z))
            rows.append(dict(q=q,difference=di,name=name(q,di),config=json.dumps(g),sha=expected,
              lib=binary,outputs=z.size,mismatch=0 if di else record['mismatches']))
    c.close()
    write('normalized',rows)
def pairs():
    v=alphabet()
    m,n,k=3968,15872,128
    a=np.zeros((m,k),'f');b=np.zeros((k,n),'f')
    c=Lab(a,b)
    assert len(v)%m==len(v)%n==0
    rows=[];source=table()
    for i in range(0,len(v),m):
        a[:,0]=v[i:i+m]
        for j in range(0,len(v),n):
            b[0,:]=v[j:j+n]
            c.change(a,b)
            ref=a[:,0,None]*b[0,None,:]
            sig=digest(ref)
            for di in (0,1):
                g=dict(recipe(6,128,128,128,2,4,1,0,2,4096,3),pa=69,pb=di)
                c.poison();one(c,g);z=c.result()
                mismatches=bits=0
                for h in range(0,m,256):
                    u=z[h:h+256];w=ref[h:h+256]
                    equal=u==w
                    mismatches+=int(equal.size-equal.sum())
                    bits+=int((u.view('u4')!=w.view('u4')).sum())
                rows.append(dict(row=i,col=j,m=m,n=n,k=k,name=name(69,di),difference=di,lib=binary,num=m*n,
                  mismatch=mismatches,bitdiff=bits,config=json.dumps(g),sha=digest(z),reference=sig))
            print(i,j,rows[-2]['mismatch'],rows[-1]['mismatch'],flush=True)
        write('allpairs',rows)
    c.close()
    for di in (0,1):
        z=[r for r in rows if r['difference']==di]
        assert sum(r['num'] for r in z)==63488**2
        assert sum(r['mismatch'] for r in z)==(0 if di else int(source[69]['inferred_mismatch']))
def grid():
    expected={int(r['method'][1:]):r for r in csv.DictReader(open('results/theory/weighted_integer.csv'))}
    n,k=4096,2048
    x=1+np.arange(2**23,dtype='f')*np.float32(2**-23)
    a=x.reshape(n,k);b=x.reshape(k,n)
    c=Lab(a,b)
    rows=[]
    for q in bank:
        g=job(q,0,False,2)
        c.poison();one(c,g)
        for side in (False,True):
            m,t=map(np.ascontiguousarray,unpack(c,g,side))
            mh,th=digest(m),digest(t)
            assert mh==expected[q]['shaP'] and th==expected[q]['shaQ']
            rows.append(dict(q=q,side=int(side),lib=binary,sha_H=mh,sha_T=th,words=2*m.size,config=json.dumps(g)))
    write('fullgrid',rows)
    c.close()
if __name__=='__main__':
    for item in sys.argv[1:]:
        {'normalized':normalized,'pairs':pairs,'grid':grid}[item]()
