"""Build P22 in a disposable directory. Keep the original ABI for P2 controls."""
from pathlib import Path
import shutil,hashlib
p=Path('tmp/p22src');p.mkdir(exist_ok=True)
shutil.copy2('CMakeLists.txt',p)
p=p/'src';p.mkdir(exist_ok=True)
for f in Path('src').glob('*'):
    if f.suffix in ('.hpp','.cpp','.inc'):shutil.copy2(f,p)
shutil.copy2('experiments/p22/rect.cpp',p)
def sub(file,a,b):
    f=p/file
    old=f.read_text()
    assert old.count(a)==1,(file,a,old.count(a))
    f.write_text(old.replace(a,b))
sub('../CMakeLists.txt','src/factor.cpp)','src/factor.cpp src/rect.cpp src/retile.cpp)')
(p/'retile.cpp').write_text((p/'repack.cpp').read_text().replace('PackV2','Pack22').replace('ar_pack','ar_retile').replace('repack.hpp','retile.hpp'))
h='host_v2.inc'
s=(p/'repack.hpp').read_text().replace('PackV2','Pack22')
s=s[:s.index('        bool planes=')]+'''        const int L=depth_;
        const int mode=alg_;
        const int iw=right?N:K,cap=right?N:elems/K;
        int wide=right?BN:BM;
        int groups=(cap+wide-1)/wide,panels=K/D;
        int base16=cap/(groups*16)*16,extra=(cap-base16*groups)/16;
        int step=min(right?D:BM,(chunk/(right?BN:D)/8)*8);
        int slices=((right?D:BM)+step-1)/step,count=groups*panels*slices;
'''+s[s.index('        GlobalTensor<float> x,f;'):]
s=s[:s.index('        int len=rows*tw;')]+'''        for(int pos=lane;pos<count;pos+=lanes) {
            int block=pos/slices,r=pos%slices*step;
            int g=block/panels,u=block%panels;
            if(route&(right?2:1)) {
                int cols=right?groups:panels;
                int line=pos/cols;
                r=line%slices*step;
                g=right?pos%cols:line/slices;
                u=right?line/slices:pos%cols;
            }
            int start=g*base16+min(g,extra)*16;
            int edge=base16+(g<extra?16:0),th=right?D:edge,tw=right?edge:D;
            if(r>=th)continue;
            int rows=min(step,th-r),len=rows*tw;
            int read=right?(u*D+r)*N+start:(start+r)*K+u*D;
            int origin=start*panels*L+u*edge*L;
'''+s[s.index('            if(native||mode==0)'):]
s=s.replace('if(nz) {','{').replace('} else DataCopy(t,v,len*mult);','}').replace('if(nz) DataCopy','DataCopy')
s=s.replace('                else DataCopy(uh[base*mult],t,len*mult);\n','').replace('auto y=target;\n            if(nz) y=inter.Get<half>();','auto y=inter.Get<half>();')
s=s.replace('block*outper','origin').replace('int hstep=right?L:BM;','int hstep=right?L:th;').replace('idx+=planes?elems:(right?D*16:BM*D);','idx+=right?D*16:th*D;')
s=s[:s.index('            DataCopyParams c{')]+'''        }
    }
};
'''
assert all(word not in s for word in ['outper','planes','if(nz)','base*','pitch','BM*D'])
(p/'retile.hpp').write_text(s)
sub(h,'#include "aclrtlaunch_ar_cube.h"','''#include "aclrtlaunch_ar_cube.h"
#include "aclrtlaunch_ar_rect.h"
#include "aclrtlaunch_ar_retile.h"''')
sub(h,'    auto gemm=[&](int row,int nr,int col,int nc1){','''    bool flex=!protect&&pa==22;
    if(flex) {
        if(pb||batch!=1||share||stripe||alg<0||alg>2||style!=5||group<1||group>256||sw<0||sw>=4||cores<1||cores>20)std::abort();
        if(m<128||m>16384||n<128||n>16384||k<128||k>16384||m%128||n%128||k%128||bm<128||bn<128||bm>256||bn>256||bm%16||bn%16||bm*bn>32768)std::abort();
        if((layout!=0&&layout!=4)||scope<0||scope>3||(!layout&&(encode||scope==2))||(native&&alg!=1))std::abort();
        int bytes=depth*(alg==0?4:2);
        if(!(bytes==256&&(stages==2||stages==4))&&!(bytes==512&&stages==2))std::abort();
        if((alg==2&&depth!=128)||(k*(alg==2?2:1))%(depth*stages)||(chunk&65535)<2048||(chunk&65535)>8192)std::abort();
    }
    auto gemm=[&](int row,int nr,int col,int nc1){
        if(flex) {
            CK(ACLRT_LAUNCH_KERNEL(ar_rect)(cores,stream,aa,bb,z,m,n,k,alg,bm,bn,layout,depth,stages,group,sw));
            return;
        }''')
sub(h,'        if(encode||layout!=0)','''        if(flex&&layout==4) {
            CK(ACLRT_LAUNCH_KERNEL(ar_retile)(2*cores,stream,x,y,p,q,na,nb,k,n,bm,bn,depth,layout,alg,chunk,native,a,inv,0,0,factors));
            return;
        }
        if(encode||layout!=0)''')
for k in (h,'rect.cpp','retile.cpp','retile.hpp'):
    print(k,hashlib.sha256((p/k).read_bytes()).hexdigest())
