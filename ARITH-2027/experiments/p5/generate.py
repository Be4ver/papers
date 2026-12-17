from pathlib import Path
import hashlib,shutil
p=Path('tmp/p5src')
p.mkdir(exist_ok=True,parents=True)
shutil.copy2('CMakeLists.txt',p)
p=p/'src'
p.mkdir(exist_ok=True)
for f in Path('src').glob('*'):
    if f.is_file() and f.suffix in ('.hpp','.cpp','.inc'):shutil.copy2(f,p)
shutil.copy2('experiments/p5/batch.cpp',p)
def sub(file,match,new):
    f=p/file
    x=f.read_text()
    assert x.count(match)==1,(file,match,x.count(match))
    f.write_text(x.replace(match,new))
sub('../CMakeLists.txt','src/factor.cpp)','src/factor.cpp src/batch.cpp)')
sub('host_v2.inc','#include "aclrtlaunch_ar_cube.h"','#include "aclrtlaunch_ar_cube.h"\n#include "aclrtlaunch_ar_batch.h"')
sub('host_v2.inc','''        } else if(scope==6) {''',r'''        } else if((alg==1||alg==2)&&batch>1&&group>64) {
            if(m!=128||n!=128||stripe||scope||native||style!=2||protect||group>160||
               (group>96&&group<=128)||bm!=128||bn!=128) std::abort();
            CK(ACLRT_LAUNCH_KERNEL(ar_batch)(cores,stream,x,y,z,p,q,k,batch,share,alg,layout,depth,stages,chunk,group,a,inv));
        } else if(scope==6) {''')
sub('stream.hpp','''    __aicore__ inline void finish() {''',r'''    __aicore__ inline void portion(int first,int load,int at,int share) {
        const int me=GetBlockIdx(),cores=GetBlockNum(),step=128*E;
        for(int j=me;j<load;j+=cores) {
            int u=(j+at)*step, v=u+cores*step;
            int ai=share==1?0:u,bi=share==2?0:u;
            int an=share==1?0:v,bn=share==2?0:v;
            piped(ai,bi,(first+j)*16384,an,bn,j+cores<load,j==me);
        }
    }
    __aicore__ inline void finish() {''')
for f in ('batch.cpp','stream.hpp','host_v2.inc'):print(f,hashlib.sha256((p/f).read_bytes()).hexdigest())
