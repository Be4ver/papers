from pathlib import Path
import shutil,hashlib
p=Path('tmp/p18src');p.mkdir(exist_ok=True)
shutil.copy2('CMakeLists.txt',p)
p=p/'src';p.mkdir(exist_ok=True)
for f in Path('src').glob('*'):
    if f.suffix in ('.hpp','.cpp','.inc'):shutil.copy2(f,p)
for f in Path('experiments/p18').glob('*.inc'):shutil.copy2(f,p)
def sub(file,a,b):
    f=p/file
    old=f.read_text()
    assert old.count(a)==1,(file,a,old.count(a))
    f.write_text(old.replace(a,b))
h='host_v2.inc';f='stream.hpp';v='repack.hpp'
sub(h,'    auto gemm=[&]',r'''    const int fmt=(!protect&&alg>=0&&alg<=2)?pa:0;
    const int direct=fmt?pb:0;
    if(fmt) {
        if(fmt<1||fmt>3||direct<0||direct>3||(direct&~fmt)||batch!=1||stripe||bm==bn||style!=5||group>=128) std::abort();
        if(layout!=4||depth!=(alg==0?32:alg==1?64:128)||scope<0||scope>3||stages>4) std::abort();
        if(((chunk&65535)/bn)%16||((chunk&65535)/(alg==0?32:64))%16) std::abort();
    }
    auto gemm=[&]''')
sub(h,'layout,depth,stages,group,sw+4*style,row,nr,col,nc1','layout,depth,stages,group+256*(fmt+4*direct),sw+4*style,row,nr,col,nc1')
sub(h,'depth,layout,alg,chunk,native,a,inv,0,0,factors','depth,layout,alg,chunk+(fmt<<19),native,a,inv,0,0,factors')
sub(f,'    // For long panels, issue', '    #include "bypass.inc"\n    // For long panels, issue')
sub(f,'        int advance=(style==5','''        if constexpr(BM!=BN) {
            if(fmt) {
                body18(af,bf,co,an,bn,more,first);
                return;
            }
        }
        int advance=(style==5''')
sub(f,'order=g;sw=path%4;style=path/4;','order=g%256;sw=path%4;style=path/4;fmt=(g/256)%4;direct=(g/1024)%4;')
sub(f,'        SetHF32Mode(false);','        SetHF32Mode(false);\n        copy_init();')
sub(f,'    __aicore__ inline void finish() {','    __aicore__ inline void finish() {\n        copy_end();')
sub(v,'    bool native;','    bool native;\n    #include "l0pack.inc"')
sub(v,'        bool planes=alg_>=3;', '''        bool planes=alg_>=3;
        const bool zformat=route&(right?16:8);''')
sub(v,'                if(nz) {\n                    int blocks=tw*mult/16;', '''                if(zformat&&right) {
                    if(native) turn<uint16_t>(t,v,rows,tw);
                    else turn<float>(t.ReinterpretCast<float>(),v.ReinterpretCast<float>(),rows,tw);
                } else if(nz) {
                    int blocks=tw*mult/16;''')
sub(v,'                if(nz) DataCopy(uh[block*outper*mult+r*16]', '''                if(zformat&&right) DataCopy(uh[(block*outper+r*tw)*mult],t,len*mult);
                else if(zformat) save_left(uh,t,0,block*outper*mult,r,rows);
                else if(nz) DataCopy(uh[block*outper*mult+r*16]''')
sub(v,'            if(nz) {\n                PipeBarrier<PIPE_V>();\n                int blocks=tw/16;', '''            if(zformat&&right) {
                PipeBarrier<PIPE_V>();
                turn<half>(target,y,rows,tw);
                if(mode>=2) turn<half>(target[len],y[len],rows,tw);
                PipeBarrier<PIPE_V>();
            } else if(nz) {
                PipeBarrier<PIPE_V>();
                int blocks=tw/16;''')
sub(v,'            if(nz) {\n                int hstep=', '''            if(zformat) {
                int ix=block*outper;
                if(right) {
                    ix+=r*BN;
                    if(mode>=2) {DataCopy(h[ix],y[len],len);ix+=D*BN;}
                    DataCopy(h[ix],y,len);
                } else {
                    if(mode>=2) {save_left(h,y,len,ix,r,rows);ix+=D*BM;}
                    save_left(h,y,0,ix,r,rows);
                }
                output.FreeTensor(y);
                continue;
            }
            if(nz) {
                int hstep=''')
for k in (h,f,v,'bypass.inc','l0pack.inc'):
    print(k,hashlib.sha256((p/k).read_bytes()).hexdigest())
