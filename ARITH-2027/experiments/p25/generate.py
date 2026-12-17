from pathlib import Path
import shutil,hashlib
p=Path('tmp/p25src');p.mkdir(exist_ok=True,parents=True)
shutil.copy2('CMakeLists.txt',p)
p=p/'src';p.mkdir(exist_ok=True)
for f in Path('src').glob('*'):
    if f.is_file() and f.suffix in ('.cpp','.hpp','.inc'):shutil.copy2(f,p)
shutil.copy2('experiments/p25/head.cpp',p)
def sub(name,old,new,count=1):
    f=p/name
    s=f.read_text()
    assert s.count(old)==count,(name,s.count(old))
    f.write_text(s.replace(old,new))
sub('../CMakeLists.txt','src/factor.cpp)','src/factor.cpp src/head.cpp src/suffix.cpp)')
# Only ar_suffix sees P25 layouts 7 and 8. ar_head and all older controls use stock StreamGemm.
shutil.copy2(p/'stream.hpp',p/'suffix.hpp')
shutil.copy2(p/'fast.cpp',p/'suffix.cpp')
sub('suffix.cpp','stream.hpp','suffix.hpp')
sub('suffix.cpp','ar_cube','ar_suffix')
sub('suffix.hpp','layout==1||layout==2||layout>=4','layout==4||layout==8',3)
sub('suffix.hpp','layout==1||layout>=3','layout==4||layout==7')
sub('suffix.hpp','layout==4||layout==6','layout==4||layout==8',2)
sub('suffix.hpp','layout==4||layout==5','layout==4||layout==7')
sub('host_v2.inc','#include "aclrtlaunch_ar_cube.h"','#include "aclrtlaunch_ar_cube.h"\n#include "aclrtlaunch_ar_head.h"\n#include "aclrtlaunch_ar_suffix.h"')
sub('host_v2.inc','        } else if(scope==6) {',r'''        } else if((pa==25||pa==26)&&!protect&&alg<=1) {
            int cut=256*(pb/8),r=(pb&4)?0:cut,c=(pb&4)?cut:0,mask=pb&3;
            if(batch!=1||share||stripe||native!=alg||!mask||bm==bn||layout!=4||!cut||r>=m||c>=n||
               m%256||n%256||k%256||k<512||scope<0||scope>3||style!=5||k%depth||k/depth<stages-1)
               std::abort();
            auto partial=[&](){
                CK(ACLRT_LAUNCH_KERNEL(ar_pack)(2*cores,stream,x,y,p,q,(mask&1)?(m-r)*k:0,(mask&2)?(n-c)*k:0,
                        k,n,bm,bn,depth,4,alg,chunk,native,1.f,1.f,r*k,c*k,nullptr));
            };
            auto first=[&]() {
                CK(ACLRT_LAUNCH_KERNEL(ar_cube)(cores,stream,x,y,z,m,n,k,1,0,alg,
                      alg?128:256,alg?256:128,0,alg?256:128,2,alg?2:10,alg?19:22,0,r?r:m,0,c?c:n));
            };
            if(scope==2) partial();
            else {
                if(scope==1)first();
                else if(pa==26){first();partial();}
                else CK(ACLRT_LAUNCH_KERNEL(ar_head)(cores,stream,x,y,z,p,q,m,n,k,alg,bm,bn,depth,chunk,pb,buf[5]));
                CK(ACLRT_LAUNCH_KERNEL(ar_suffix)(cores,stream,(mask&1)?p:x,(mask&2)?q:y,z,m,n,k,1,0,
                      alg,bm,bn,(mask==3)?4:6+mask,depth,stages,group,sw+style*4,r,m-r,c,n-c));
            }
        } else if(scope==6) {''')
for f in ('head.cpp','suffix.cpp','suffix.hpp','host_v2.inc','../CMakeLists.txt'):
    print(f,hashlib.sha256((p/f).read_bytes()).hexdigest())
