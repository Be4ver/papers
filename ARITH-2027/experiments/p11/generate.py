from pathlib import Path
import shutil
p=Path('tmp/p11src');p.mkdir(exist_ok=True,parents=True)
def patch(x,b,a):
    assert x.count(b)==1
    return x.replace(b,a)
(p/'CMakeLists.txt').write_text(patch(Path('CMakeLists.txt').read_text(),'src/factor.cpp)','src/factor.cpp src/front.cpp)'))
p=p/'src';p.mkdir(exist_ok=True)
for f in Path('src').glob('*'):
    if f.is_file() and f.suffix in ('.cpp','.hpp','.inc'):shutil.copy2(f,p)
shutil.copy2('experiments/p11/front.cpp',p)
f=p/'host_v2.inc'
x='#include "aclrtlaunch_ar_front.h"\n'+f.read_text()
x=patch(x,'        } else if(stripe) {',r'''        } else if(stripe>0 && pa>0 && !protect) {
            int r=stripe&65535,c=stripe>>16;
            if(pa>4||batch!=1||alg<0||alg>2||layout!=4||scope!=0||bm!=256||bn!=128||
                      r<=0||r>=m||c<=0||c>=n||r%256||c%128||(pa==3&&c<256)||(pa==4&&r<512))std::abort();
            CK(ACLRT_LAUNCH_KERNEL(ar_front)(cores,stream,x,y,z,p,q,m,n,k,alg,layout,depth,stages,group,sw+4*style,chunk,native,stripe,a,inv,buf[5],pa));
        } else if(stripe) {''')
f.write_text(x)
