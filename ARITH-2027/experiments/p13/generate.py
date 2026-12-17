from pathlib import Path
import hashlib,shutil
text=Path('experiments/p7/generate.py').read_text()
exec(compile(text.replace('tmp/p7src','tmp/p13src'),'<p7-gen>','exec'))
for name in ['paired.cpp','joined.cpp','pair.inc']:
    shutil.copy2(Path('experiments/p13')/name,p)
sub('../CMakeLists.txt','src/local.cpp)','src/local.cpp src/paired.cpp src/joined.cpp)')
sub('host_v2.inc','#include "aclrtlaunch_ar_local.h"','#include "aclrtlaunch_ar_local.h"\n#include "aclrtlaunch_ar_pair.h"\n#include "aclrtlaunch_ar_join.h"')
sub('host_v2.inc','''        } else if((alg==1||alg==2)&&batch>1&&group>160) {''',r'''        } else if(alg<=2&&batch>1&&group>=217) {
            if(m!=128||n!=128||stripe||k%128||k>512||batch%2||!share||group>241||bm!=128||bn!=128||
               (style!=2&&style!=3)||protect||(layout!=0&&layout!=1&&layout!=4)||(!alg&&layout)||
               (depth!=(alg==2?256:128))||stages*depth*(alg?2:4)>1024) std::abort();
            if(group==241) {
                if(scope!=0&&scope!=1) std::abort();
                if(!scope)pack();
                CK(ACLRT_LAUNCH_KERNEL(ar_pair)(cores,stream,aa,bb,z,k,batch,share,alg,layout,depth,stages,style));
            } else {
                if(!alg||native||scope) std::abort();
                CK(ACLRT_LAUNCH_KERNEL(ar_join)(cores,stream,x,y,z,p,q,k,batch,share,alg,layout,depth,stages,chunk,group,style,sw,a,inv));
            }
        } else if((alg==1||alg==2)&&batch>1&&group>160) {''')
sub('stream.hpp','    __aicore__ inline void finish() {','    #include "pair.inc"\n    __aicore__ inline void finish() {')
sub('stream.hpp','mm.unitFlag=end?3:2;', 'mm.unitFlag=(joined&&BN==256)?0:(end?3:2);')
for f in ('paired.cpp','joined.cpp','pair.inc','stream.hpp','host_v2.inc'):
    print(f,hashlib.sha256((p/f).read_bytes()).hexdigest())
