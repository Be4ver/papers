"""Mechanical instantiation of P2 kernel code. P2 source and release build stay untouched."""
from pathlib import Path
from hashlib import sha256
import shutil
def sub(s,x,y):
    assert s.count(x)==1,(s.count(x),x)
    return s.replace(x,y)
def read(p):
    return Path(p).read_text()
def store(p,s):
    Path(p).write_text(s)
dst=Path('tmp/p3src')
dst.mkdir(parents=True,exist_ok=True)
shutil.copy2('CMakeLists.txt',dst)
for p in Path('src').glob('*'):
    if p.is_file() and p.suffix in ('.hpp','.cpp','.inc'):
        (dst/'src').mkdir(exist_ok=True)
        shutil.copy2(p,dst/'src')
dst=dst/'src'
s=read('src/stream.hpp')
assert sha256(s.encode()).hexdigest()=='19928d8663ef8b5be23890adc508780b0b9553621627f117b6bae10a6c498179'
s=sub(s,'template<class T, int BM, int BN>\nclass StreamGemm','template<class T, int BM, int BN, int L, int S, int layout>\nclass Unrolled')
s=sub(s,'int M,N,K,E,L,S,layout,order,sw,alg;','int M,N,K,E,order,sw,alg;')
s=sub(s,'int style=0;', 'static constexpr int style=5;')
s=sub(s,'layout=lay;L=depth;S=stages;order=g;sw=path%4;style=path/4;', 'order=g;sw=path%4;')
start=s.index('    __aicore__ inline void piped(')
end=s.index('    __aicore__ inline void tile(',start)
s=s[:start]+r'''    __aicore__ inline void piped(int af,int bf,int co,int an,int bn,bool more,bool first) {
        constexpr int ahead=S-1;
        if(first) {
            #pragma unroll
            for(int j=0;j<ahead;j++) {
                top=j;
                fetch(af,bf,j*L);
            }
        }
        for(int j=0;j<E/L;j++) {
            int fu=(j+ahead)*L;
            int s=j&(S-1);
            top=(j+ahead)&(S-1);
            if(fu<E) fetch(af,bf,fu);
            else if(more) fetch(an,bn,fu-E);
            WaitFlag<HardEvent::MTE2_MTE1>(s);
            micro=0;
            #pragma unroll
            for(int w=0;w<L;w+=TK)
                inner(s,w,w,(w==0)&&(j==0),(w+TK==L)&&((j+1)*L==E),w+TK==L);
        }
        retire(co);
    }
'''+s[end:]
store(dst/'unrolled.hpp',s)
s=read('src/fast.cpp')
s=sub(s,'#include "stream.hpp"','#include "stream.hpp"\n#include "unrolled.hpp"')
s=sub(s,'    if(mode==0) {',r'''    if(group>128) {
#define UR(T,TM,TN,DL,NS,LY) { Unrolled<T,TM,TN,DL,NS,LY> z1; z1.init(pipe,x,y,z,m,n,k,mode,LY,DL,NS,group-128,sw); z1.run(1,0,0,m,0,n); z1.finish(); }
        if(mode==0) UR(float,256,128,128,2,0)
        else if(layout==0) UR(half,128,256,256,2,0)
        else UR(half,256,128,128,4,4)
#undef UR
        return;
    }
    if(mode==0) {''')
store(dst/'fast.cpp',s)
s=read('src/repack.hpp')
assert sha256(s.encode()).hexdigest()=='936382ab4f93b18f5779d140dee41a9fe67b04fea03e502f1db8e82507613c85'
s=sub(s,'        bool planes=alg_>=3;',r'''        bool planes=alg_>=3;
        const bool unequal=alg_==2&&a<0.f;
        const bool unity=unequal&&(right==(inv<0.f));
        const float forward=unequal?-a:a;
        const float backward=unequal?(unity?-a:1.0f):a;
        const float scale_inv=unequal?(unity?(inv>0.f?inv:-inv):8.0f):inv;''')
s=sub(s,'            if(mode==2) {\n                Muls(t,v,a,len);','            if(mode==2&&!unity) {\n                Muls(t,v,forward,len);')
s=sub(s,'                    if(mode==2) {\n                        Muls(t,t,a,len);','                    if(mode==2&&backward!=1.f) {\n                        Muls(t,t,backward,len);')
s=sub(s,'                        Muls(t,t,inv,len);','                        Muls(t,t,scale_inv,len);')
store(dst/'repack.hpp',s)
print('Generated',dst)
for p in (dst/'fast.cpp',dst/'unrolled.hpp',dst/'repack.hpp'):print(sha256(p.read_bytes()).hexdigest(),p)
