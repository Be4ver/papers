# Isolated build from the frozen generator. Never modify the original kernel.
from pathlib import Path
exec(compile(Path('experiments/p6/generate.py').read_text().replace('tmp/p6src','tmp/p9src'),'<p6-gen>','exec'))
for f in Path('experiments/p9').glob('*.cpp'):shutil.copy2(f,p)
f=p.parent/'CMakeLists.txt'
f.write_text(sub(f.read_text(),'src/factor.cpp)','src/factor.cpp src/blockmax.cpp src/balance.cpp src/unblock.cpp)'))
f=p/'host_v2.inc'
x=''.join('#include "aclrtlaunch_ar_'+t+'.h"\n' for t in ['blockmax','balance','unblock'])+f.read_text()
x=sub(x,'    auto scaleTable=[&]() {',r'''    const int special=protect==1?pa:0;
    if(special&&(special<1||special>3||alg!=2||native||m<128||n<128||k<128||m>4096||n>4096||k>4096||
            (bm!=128&&bm!=256)||bn!=128||m%bm||n%bn||k%128||batch!=1||share||stripe||layout!=4||
            scope<0||scope>6||(depth!=128&&depth!=256)||((chunk&65535)!=4096&&(chunk&65535)!=8192)||
            cores<1||cores>20||(a<0.f&&(chunk&(4<<16))))) std::abort();
    auto scaleTable=[&]() {
        if(special) {
            CK(ACLRT_LAUNCH_KERNEL(ar_blockmax)(2*cores,stream,x,y,factors,m,n,k,special));
            CK(ACLRT_LAUNCH_KERNEL(ar_balance)(1,stream,factors,m,n,k,special));
            return;
        }''')
x=sub(x,'        auto dest=scope==5?buf[7]:z;',r'''        auto dest=scope==5?buf[7]:z;
        if(special==1) {
            CK(ACLRT_LAUNCH_KERNEL(ar_unblock)(2*cores,stream,z,dest,factors,m,n));
            return;
        }
        if(special==3&&scope!=5) return;''')
f.write_text(x)
f=p/'factor.cpp'
f.write_text(sub(f.read_text(),'    t.SetValue(647,float(pb));','    t.SetValue(647,float(pb));\n    t.SetValue(648,0.f);'))
f=p/'repack.cpp'
x=sub(f.read_text(),'    float sa=1.f,sb=1.f;','    float sa=1.f,sb=1.f;\n    int kind=0;')
x=sub(x,'sb=tab.GetValue(641);','sb=tab.GetValue(641);kind=(int)tab.GetValue(648);')
f.write_text(sub(sub(x,'false,sa);','false,sa,table,kind);'),'true,sb);','true,sb,table,kind);'))
f=p/'repack.hpp'
x=sub(f.read_text(),'bool right,float scale=1.f) {','''bool right,float scale=1.f,GM_ADDR shifts=nullptr,int kind=0) {
        GlobalTensor<float> factors;
        if(kind) factors.SetGlobalBuffer((__gm__ float*)shifts);''')
x=sub(x,'            int p=block/(K/D),u=block%(K/D);','''            int p=block/(K/D),u=block%(K/D);
            if(kind) {
                int idx=kind==1?(right?p*BN:p*BM+r)/128:(u*D)/128;
                scale=factors.GetValue((right?544:512)+idx);
            }''')
f.write_text(x)
print(hashlib.sha256(f.read_bytes()).hexdigest())
