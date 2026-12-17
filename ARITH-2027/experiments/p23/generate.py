"""Construct a private P23 staging tree without changing P2 or P19."""
from pathlib import Path
base=Path('experiments/p19/generate.py').read_text()
assert base.count('tmp/p19src')==1
exec(compile(base.replace('tmp/p19src','tmp/p23src'),'p19gen','exec'))
h='host_v2.inc'
sub(h,'    const bool encode=!native&&alg>0;',r'''    const bool encode=!native&&alg>0;
    if(alg==6&&!protect&&(pa||pb)) {
        if(pa<16||pa>192||pb<0||pb>1||batch!=1||share||stripe||native||layout!=4)std::abort();
    }
    const float weight=alg==6?float((!protect&&pa)?pa:64):inv;
    const float high=(alg==6&&!protect&&pb)?0.0f:weight-1.0f;''')
sub(h,'chunk,native,a,inv,0,0,factors','chunk,native,a,weight,0,0,factors')
sub(h,'nc,alg,1.0f/inv,8192,factors','nc,alg,1.0f/weight,8192,factors,high')
sub(h,'slots,width,1.0f/inv,buf[5]','slots,width,1.0f/weight,buf[5],high')
sub('repack.hpp','Muls(v,v,64.0f,len);','Muls(v,v,inv,len);')
f='tail.cpp'
sub(f,'float scale,bool trace,uint64_t &wait','float scale,bool trace,uint64_t &wait,float high')
sub(f,'float scale,GM_ADDR trace)','float scale,GM_ADDR trace,float high)')
sub(f,'slots,chunk,scale,trace!=nullptr,wait);','slots,chunk,scale,trace!=nullptr,wait,high);')
sub('merge.cpp','int chunk,GM_ADDR tab)','int chunk,GM_ADDR tab,float high)')
for name,var,indent in [('tail.cpp','chunk',16),('merge.cpp','len',12)]:
    old=(p/name).read_text()
    l=old.index(' '*indent+'Muls(u,u,63.')
    r=old.index('\n',old.index('Muls(w,w,1.f/64.f,',l))
    code='''if(high==0.f) {
    Sub(v,v,u,SIZE);
    PipeBarrier<PIPE_V>();
    Muls(v,v,scale,SIZE);
    PipeBarrier<PIPE_V>();
    Add(w,u,v,SIZE);
} else {
    Muls(u,u,high,SIZE);
    PipeBarrier<PIPE_V>();
    Add(w,u,v,SIZE);
    PipeBarrier<PIPE_V>();
    Muls(w,w,scale,SIZE);
}'''
    sub(name,old[l:r],'\n'.join(' '*indent+j for j in code.replace('SIZE',var).splitlines()))
for f in ('tail.cpp','tail.inc','stream.hpp','host_v2.inc','repack.hpp','merge.cpp','../CMakeLists.txt'):
    print('P23',f,hashlib.sha256((p/f).read_bytes()).hexdigest())
