from pathlib import Path
import shutil,hashlib
p=Path('tmp/p16src');p.mkdir(exist_ok=True)
shutil.copy2('CMakeLists.txt',p)
p=p/'src';p.mkdir(exist_ok=True)
for f in Path('src').glob('*'):
    if f.suffix in ('.hpp','.cpp','.inc'):shutil.copy2(f,p)
shutil.copy2('experiments/p16/cycle.inc',p)
def sub(file,a,b):
    f=p/file
    orig=f.read_text()
    assert orig.count(a)==1,(file,a,orig.count(a))
    f.write_text(orig.replace(a,b))
sub('host_v2.inc','    auto gemm=[&]',r'''    const int cyc=(!protect&&alg>=0&&alg<=2)?pa:0;
    const int tune=cyc?pb:0;
    if(cyc) {
        if(cyc<1||cyc>4||tune<0||tune>3||batch!=1||stripe||bm==bn||style!=5||group>=128) std::abort();
        if(alg==0 && (layout!=0||depth!=128||stages!=2)) std::abort();
        if(alg!=0 && !(layout==0&&depth==256&&stages==2) && !(layout==4&&depth==128&&stages==4)) std::abort();
        if(alg==2 && layout!=4) std::abort();
        if((alg==2?2*k:k)%(depth*stages)) std::abort();
    }
    auto gemm=[&]''')
sub('host_v2.inc','layout,depth,stages,group,sw+4*style,row,nr,col,nc','layout,depth,stages,group+256*cyc+2048*tune,sw+4*style,row,nr,col,nc')
f='stream.hpp'
sub(f,'    // For long panels, issue', '    #include "cycle.inc"\n    // For long panels, issue')
sub(f,'        int advance=(style==5','''        if constexpr(BM!=BN) {
            if(cycleOrder) {
                if constexpr (R==4) cycle<128,2,false>(af,bf,co,an,bn,more,first);
                else if(layout==4) cycle<128,4,true>(af,bf,co,an,bn,more,first);
                else cycle<256,2,false>(af,bf,co,an,bn,more,first);
                return;
            }
        }
        int advance=(style==5''')
sub(f,'order=g;sw=path%4;style=path/4;','order=g%256;sw=path%4;style=path/4;cycleOrder=(g/256)%8;delta=(g&4096)?(512/R):0;')
sub(f,'        C.SetGlobalBuffer((__gm__ float*)c);','''        C.SetGlobalBuffer((__gm__ float*)c);
        if(g&2048) C.SetL2CacheHint(CacheMode::CACHE_MODE_DISABLE);''')
for k in ['host_v2.inc','stream.hpp','cycle.inc']:
    print(k,hashlib.sha256((p/k).read_bytes()).hexdigest())
