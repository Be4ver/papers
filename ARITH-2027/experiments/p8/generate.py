from pathlib import Path
import shutil
base=Path('experiments/p7/generate.py').read_text()
exec(compile(base.replace('tmp/p7src','tmp/p8src'),'<p7-gen>','exec'))
shutil.copy2('experiments/p8/panel.cpp',p)
sub('../CMakeLists.txt','src/local.cpp)','src/local.cpp src/panel.cpp)')
sub('host_v2.inc','#include "aclrtlaunch_ar_local.h"','#include "aclrtlaunch_ar_local.h"\n#include "aclrtlaunch_ar_panel.h"')
sub('host_v2.inc','    const bool encode=!native&&alg>0;',r'''    const bool encode=!native&&alg>0;
    const int cache=(!protect && alg>=0 && alg<=2)?pa:0;
    if(cache<0||cache>7)std::abort();''')
sub('host_v2.inc','layout,depth,stages,group,sw+4*style,row,nr,col,nc','layout,depth,stages,group,sw+4*style+64*cache,row,nr,col,nc')
sub('host_v2.inc','chunk,group,style,sw,a,inv','chunk,group,style,sw+2*cache,a,inv')
sub('host_v2.inc','''        } else if((alg==1||alg==2)&&batch>1&&group>160) {''',r'''        } else if(!protect&&pb>0) {
            if(m!=128||n!=128||stripe||scope||native||batch<2||style!=2||share||group<1||group>4||
               (alg!=1&&alg!=2)||(layout!=1&&layout!=4)||bm!=128||bn!=128||pb<2||pb>4||
               (batch*(k/(depth/alg))<pb*cores)) std::abort();
            CK(ACLRT_LAUNCH_KERNEL(ar_panel)(cores,stream,x,y,z,p,q,k,batch,alg,layout,depth,stages,chunk,group,cache,pb,a,inv));
        } else if((alg==1||alg==2)&&batch>1&&group>160) {''')
sub('local.cpp','1,style*4);','1,style*4+(sw/2)*64);')
sub('local.cpp','if(sw) CrossCoreSetFlag','if(sw&1) CrossCoreSetFlag')
sub('repack.hpp','bool right,float scale=1.f) {','bool right,float scale=1.f,int panel=-1) {')
sub('repack.hpp','int p=block/(K/D),u=block%(K/D);','int p=block/(K/D),u=panel>=0?panel:block%(K/D);')
sub('stream.hpp','sw=path%4;style=path/4;','sw=path%4;style=(path/4)&15;')
sub('stream.hpp','''        C.SetGlobalBuffer((__gm__ float*)c);''',r'''        C.SetGlobalBuffer((__gm__ float*)c);
        if(path&64) C.SetL2CacheHint(CacheMode::CACHE_MODE_DISABLE);
        if(path&128) A.SetL2CacheHint(CacheMode::CACHE_MODE_DISABLE);
        if(path&256) B.SetL2CacheHint(CacheMode::CACHE_MODE_DISABLE);''')
sub('stream.hpp','''    __aicore__ inline void finish() {''',r'''    __aicore__ inline void process_panels(int g,int steps,int panels,int slots,int look) {
        int s=0;
        const int cores=GetBlockNum();
        for(int e=0;e<steps+look;++e) {
            if(e<steps) {
                const int j=e%slots;
                const int off=(j*cores+g)*128*L;
                CrossCoreWaitFlag(3+j);
                fetch(off,off,0);
                CrossCoreSetFlag<2,PIPE_MTE2>(8+j);
            }
            const int u=e-look;
            if(u>=0) {
                const int phase=u%panels;
                WaitFlag<HardEvent::MTE2_MTE1>(s);
                for(int w=0;w<L;w+=TK)
                    inner(s,w,w,phase==0&&w==0,phase+1==panels&&w+TK==L,w+TK==L);
                if(phase+1==panels) retire((g+(u/panels)*cores)*16384);
                s=s+1==S?0:s+1;
            }
        }
    }
    __aicore__ inline void finish() {''')
for f in ('panel.cpp','local.cpp','repack.hpp','stream.hpp','host_v2.inc'):print(f,hashlib.sha256((p/f).read_bytes()).hexdigest())
