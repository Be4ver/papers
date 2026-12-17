from pathlib import Path
import shutil,hashlib
p=Path('tmp/p15src');p.mkdir(exist_ok=True)
shutil.copy2('CMakeLists.txt',p)
p=p/'src';p.mkdir(exist_ok=True)
for f in Path('src').glob('*'):
    if f.suffix in ('.hpp','.cpp','.inc'):shutil.copy2(f,p)
shutil.copy2('experiments/p15/dual.inc',p)
def sub(file,a,b):
    f=p/file
    orig=f.read_text()
    assert orig.count(a)==1,(file,a,orig.count(a))
    f.write_text(orig.replace(a,b))
sub('host_v2.inc','    auto gemm=[&]',r'''    const int indep=(!protect&&alg>=0&&alg<=2)?pa:0;
    const int bypass=(!protect&&alg>=0&&alg<=2)?pb:0;
    if(indep<0||indep>2||bypass<0||bypass>1) std::abort();
    if((indep||group>=128)&&(batch!=1||stripe||bm==bn||group>247||(layout!=0&&layout!=4))) std::abort();
    if(indep&&(style!=5||((alg==2?k*2:k)%(2*stages*depth))||(stages!=2&&stages!=4)||
       256*stages*depth*(alg==0?4:2)>262144)) std::abort();
    auto gemm=[&]''')
sub('host_v2.inc','layout,depth,stages,group,sw+4*style,row,nr,col,nc','layout,depth,stages,group+1024*indep+4096*bypass,sw+4*style,row,nr,col,nc')
f='stream.hpp'
sub(f,'int oa=0,int ob=0) {','int oa=0,int ob=0,int second=-1) {')
sub(f,'            if(it>=0 && s==1) SetFlag','''            if(second>=0) SetFlag<HardEvent::MTE1_MTE2>(second);
            if(it>=0 && s==1) SetFlag''')
sub(f,'    // For long panels, issue', '    #include "dual.inc"\n    // For long panels, issue')
sub(f,'        int advance=(style==5','''        if(independent){dual(af,bf,co,an,bn,more,first);return;}
        int advance=(style==5''')
sub(f,'order=g;sw=path%4;style=path/4;','order=g%1024;sw=path%4;style=path/4;independent=(g/1024)%4;')
sub(f,'        C.SetGlobalBuffer((__gm__ float*)c);','''        C.SetGlobalBuffer((__gm__ float*)c);
        if(g&4096) C.SetL2CacheHint(CacheMode::CACHE_MODE_DISABLE);''')
sub(f,'        if(sw&1) {','''        if(order>=128) {
            int height=(order-128)/12+1, width=(order-128)%12+1;
            int row=h/(ny*height)*height, hh=min(height,nx-row);
            int rem=h-row*ny;
            int col=rem/(hh*width)*width, ww=min(width,ny-col);
            rem-=col*hh;
            if(sw&1) {u=row+rem/ww;v=col+rem%ww;}
            else {u=row+rem%hh;v=col+rem/hh;}
            if((sw&2)&&((row/height)&1)) v=ny-1-v;
        } else if(sw&1) {''')
for op in ('SetFlag','WaitFlag'):
    sub(f,'(style==1?4:S);i++) '+op+'<HardEvent::MTE1_MTE2>',
          '(independent?2*S:(style==1?4:S));i++) '+op+'<HardEvent::MTE1_MTE2>')
for k in ['host_v2.inc','stream.hpp','dual.inc']:
    print(k,hashlib.sha256((p/k).read_bytes()).hexdigest())
