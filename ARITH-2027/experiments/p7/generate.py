from pathlib import Path
import shutil,hashlib
# P5 and P7 source directories remain private to their builds.
original=Path('experiments/p5/generate.py').read_text()
exec(compile(original.replace('tmp/p5src','tmp/p7src'),'<p5-gen>','exec'))
shutil.copy2('experiments/p7/local.cpp',p)
sub('../CMakeLists.txt','src/batch.cpp)','src/batch.cpp src/local.cpp)')
sub('host_v2.inc','#include "aclrtlaunch_ar_batch.h"','#include "aclrtlaunch_ar_batch.h"\n#include "aclrtlaunch_ar_local.h"')
sub('host_v2.inc','''        } else if((alg==1||alg==2)&&batch>1&&group>64) {''',r'''        } else if((alg==1||alg==2)&&batch>1&&group>160) {
            if(m!=128||n!=128||stripe||scope||native||(style!=2&&style!=3)||protect||group>216||
               ((group-161)&24)==24||bm!=128||bn!=128||sw>1||(style==3&&!share)) std::abort();
            CK(ACLRT_LAUNCH_KERNEL(ar_local)(cores,stream,x,y,z,p,q,k,batch,share,alg,layout,depth,stages,chunk,group,style,sw,a,inv));
        } else if((alg==1||alg==2)&&batch>1&&group>64) {''')
sub('stream.hpp','''    __aicore__ inline void finish() {''',r'''    __aicore__ inline void local_batch(int first,int length,int at,int share,bool initial) {
        const int cores=GetBlockNum(),step=128*E;
        const bool stay=(style==3);
        reuse=share;
        int s=top;
        for(int r=0;r<length;++r) {
            int off=(at+r*cores)*step;
            int ai=share==1?0:off,bi=share==2?0:off;
            const bool init=initial&&r==0;
            if(!r) fetch(ai,bi,0,stay,init);
            for(int k=0;k<E;k+=L) {
                if(k+L<E) fetch(ai,bi,k+L,stay,init);
                else if(r+1<length)fetch(share==1?0:off+cores*step,share==2?0:off+cores*step,0,stay,false);
                WaitFlag<HardEvent::MTE2_MTE1>(s);
                for(int w=0;w<L;w+=TK)
                    inner(s,w,w,k+w==0,k+w+TK==E,w+TK==L,-1,stay?k:-1);
                s=s+1==S?0:s+1;
            }
            retire((first+r*cores)*16384);
        }
    }
    __aicore__ inline void finish() {''')
for f in ('local.cpp','stream.hpp','host_v2.inc'):print(f,hashlib.sha256((p/f).read_bytes()).hexdigest())
