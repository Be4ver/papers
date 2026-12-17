from pathlib import Path
import shutil,hashlib
p=Path('tmp/p19src');p.mkdir(exist_ok=True)
shutil.copy2('CMakeLists.txt',p)
p=p/'src';p.mkdir(exist_ok=True)
for f in Path('src').glob('*'):
    if f.suffix in ('.hpp','.cpp','.inc'):shutil.copy2(f,p)
for f in ('tail.cpp','tail.inc'):shutil.copy2(Path('experiments/p19',f),p)
def sub(file,a,b):
    f=p/file
    old=f.read_text()
    assert old.count(a)==1,(file,a,old.count(a))
    f.write_text(old.replace(a,b))
sub('../CMakeLists.txt','src/factor.cpp)','src/factor.cpp src/tail.cpp)')
sub('stream.hpp','p.dstStride=N;',r'''
#ifdef AR_TAIL
        p.dstStride=BN;
#else
        p.dstStride=N;
#endif
        ''')
sub('stream.hpp','#include "plane.inc"','#include "plane.inc"\n#ifdef AR_TAIL\n#include "tail.inc"\n#endif')
sub('host_v2.inc','#include "aclrtlaunch_ar_cube.h"','#include "aclrtlaunch_ar_cube.h"\n#include "aclrtlaunch_ar_tail.h"')
sub('host_v2.inc','''        } else if(alg>=3) {''',r'''        } else if(alg>=6 && group>=64) {
            int slots=group/32,g=group%32;
            const int width=chunk&65535;
            if(batch!=1||share||native||stripe||bm==bn||layout!=4||g<1||slots<2||slots>4||
               (width!=4096&&width!=8192)||(alg==6&&style!=5)||(alg==7&&style!=0&&style!=5)||
               scope<0||scope>1||protect>1||!buf[9]||k%(depth/2)||k/(depth/2)<stages-1)std::abort();
            if(scope==0) pack();
            CK(ACLRT_LAUNCH_KERNEL(ar_tail)(cores,stream,p,q,z,buf[9],factors,m,n,k,alg,bm,bn,depth/2,
                        stages,g,sw+style*4,slots,width,1.0f/inv,buf[5]));
        } else if(alg>=3) {''')
for f in ('tail.cpp','tail.inc','stream.hpp','host_v2.inc','../CMakeLists.txt'):
    print(f,hashlib.sha256((p/f).read_bytes()).hexdigest())
