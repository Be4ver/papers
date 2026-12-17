from pathlib import Path
base=Path('experiments/p19/generate.py')
exec(compile(base.read_text().replace('tmp/p19src','tmp/p24src'),str(base),'exec'))
for f in ('merge24.hpp','terms.cpp','terms.inc','sum3.cpp'):shutil.copy2(Path('experiments/p24',f),p)
sub('../CMakeLists.txt','src/tail.cpp)','src/tail.cpp src/terms.cpp src/sum3.cpp)')
sub('stream.hpp','#include "tail.inc"','#include "tail.inc"\n#include "terms.inc"')
sub('host_v2.inc','#include "aclrtlaunch_ar_tail.h"','#include "aclrtlaunch_ar_tail.h"\n#include "aclrtlaunch_ar_terms.h"\n#include "aclrtlaunch_ar_sum3.h"')
sub('host_v2.inc','        } else if(alg>=6 && group>=64) {',r'''        } else if(alg==7 && pa==24 && protect<=1) {
            const int d=depth/2,slots=group/32,g=group%32;
            if(batch!=1||share||native||stripe||bm==bn||layout!=4||g<1||slots==1||slots>4||
               (chunk&65535)!=4096||style!=5||pb<0||pb>1||
               scope<0||scope>4||d<=0||k%d||k/d<stages-1||d*stages>512)std::abort();
            if(scope==0||scope==2||scope==3)pack();
            if(scope!=2) {
                if(slots) {
                    if(!buf[9]||scope==4)std::abort();
                    CK(ACLRT_LAUNCH_KERNEL(ar_terms)(cores,stream,p,q,z,buf[9],factors,m,n,k,pb,bm,bn,d,
                                stages,g,sw+style*4,slots,4096,1.0f/inv,buf[5]));
                } else {
                    if(!buf[6]||!buf[7])std::abort();
                    auto single=[&](Byte *left,Byte *right,Byte *out){
                        CK(ACLRT_LAUNCH_KERNEL(ar_cube)(cores,stream,left,right,out,m,n,k,1,0,1,bm,bn,layout,
                                     d,stages,g,sw+4*style,0,m,0,n));
                    };
                    single(p,q+2ul*nb,buf[6]);
                    single(p+2ul*na,q,buf[7]);
                    single(p+2ul*na,q+2ul*nb,z);
                    if(scope!=4) CK(ACLRT_LAUNCH_KERNEL(ar_sum3)(2*cores,stream,z,buf[6],buf[7],nc,pb,1.0f/inv,factors));
                }
            }
        } else if(alg>=6 && group>=64) {''')
for f in ('merge24.hpp','terms.cpp','terms.inc','sum3.cpp','stream.hpp','host_v2.inc','../CMakeLists.txt'):
    print(f,hashlib.sha256((p/f).read_bytes()).hexdigest())
