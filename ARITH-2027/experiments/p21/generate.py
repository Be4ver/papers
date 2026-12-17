from pathlib import Path
import shutil,hashlib
p=Path('tmp/p21src');p.mkdir(exist_ok=True)
shutil.copy2('CMakeLists.txt',p)
p=p/'src';p.mkdir(exist_ok=True)
for f in Path('src').glob('*'):
    if f.suffix in ('.hpp','.cpp','.inc'):shutil.copy2(f,p)
for f in Path('experiments/p21').glob('*.inc'):shutil.copy2(f,p)
def sub(file,a,b):
    f=p/file
    old=f.read_text()
    assert old.count(a)==1,(file,a,old.count(a))
    f.write_text(old.replace(a,b))
h='host_v2.inc'; f='stream.hpp'
sub(h,'    auto gemm=[&]',r'''    const int win=(!protect&&alg>=0&&alg<=2)?pa:0;
    const int pin=win?pb:0;
    if(win) {
        int bytes=depth*(alg==0?4:2);
        if((win!=2&&win!=4&&win!=8)||pin<0||pin>2||batch!=1||share||stripe||bm==bn||style!=5||group<1||group>=256) std::abort();
        if((layout!=0&&layout!=4)||scope<0||scope>3||((bm==256?m:n)%(256*win))) std::abort();
        if(!(bytes==256&&(stages==2||stages==4))&&!(bytes==512&&stages==2)) std::abort();
        if((k*(alg==2?2:1))%(depth*stages)) std::abort();
    }
    auto gemm=[&]''')
sub(h,'layout,depth,stages,group,sw+4*style,row,nr,col,nc1','layout,depth,stages,group+256*(win+16*pin),sw+4*style,row,nr,col,nc1')
sub(f,'    // For long panels, issue', '    #include "pin.inc"\n    // For long panels, issue')
sub(f,'order=g;sw=path%4;style=path/4;','''order=g>256?g%256:g;sw=path%4;style=path/4;
        win21=g>256?(g/256)%16:0;
        pin21=g/4096;''')
sub(f,'        pipe.InitBuffer(a1,AL);pipe.InitBuffer(b1,BL);','''        int wide=256*L*R*S;
        int left=win21?(BM==256?wide:524288-wide):AL;
        pipe.InitBuffer(a1,left);pipe.InitBuffer(b1,524288-left);''')
sub(f,'        const int nx=rows/BM,ny=','''        if constexpr(BM!=BN) {
            if(win21) {
                run21();
                return;
            }
        }
        const int nx=rows/BM,ny=''')
for k in (h,f,'pin.inc'):
    print(k,hashlib.sha256((p/k).read_bytes()).hexdigest())
