from pathlib import Path
import hashlib,shutil
p=Path('tmp/p4src')
p.mkdir(exist_ok=True,parents=True)
shutil.copy2('CMakeLists.txt',p)
p=p/'src'
p.mkdir(exist_ok=True)
for f in Path('src').glob('*'):
    if f.is_file() and f.suffix in ('.hpp','.cpp','.inc'):shutil.copy2(f,p)
def sub(file,match,new,num=1):
    f=p/file
    x=f.read_text()
    assert x.count(match)==num,(file,match,x.count(match))
    f.write_text(x.replace(match,new))
sub('host_v2.inc','    const bool encode=!native&&alg>0;',r'''    const bool encode=!native&&alg>0;
    const bool rearranged=(alg==2&&group>128);
    const int flag=rearranged?(group>192?16:8):0;
    const int g2=rearranged?(group-(flag==16?192:128)):group;
    if(rearranged && (layout!=4||stripe!=0||k%depth!=0||native||g2<1)) std::abort();''')
sub('host_v2.inc','layout,depth,stages,group,sw+4*style,row,nr,col,nc','layout,depth,stages,g2,sw+4*style,row,nr,col,nc')
sub('host_v2.inc','layout,alg,chunk,native,a,inv,0,0,factors','layout,alg,chunk+(flag<<16),native,a,inv,0,0,factors')
sub('repack.hpp','''                if(mode>=2) {
                    DataCopy(h[idx],y[len],ns);
                    idx+=planes?elems:(right?D*16:BM*D);
                }
                DataCopy(h[idx],y,ns);''',r'''                if(mode==2&&(route&24)) {
                    int jump=K*(right?BN:BM);
                    int halfPanel=right?D*16:BM*D;
                    int base2=p*(2*jump)+(u/2)*outper+(u&1)*halfPanel+r*16;
                    int qbase=base2+((route&16)?jump:0);
                    int pbase=base2+((route&16)?0:jump);
                    DataCopy(h[qbase],y[len],ns);
                    DataCopy(h[pbase],y,ns);
                } else {
                    if(mode>=2) {
                        DataCopy(h[idx],y[len],ns);
                        idx+=planes?elems:(right?D*16:BM*D);
                    }
                    DataCopy(h[idx],y,ns);
                }''')
sub('plane.inc','    __aicore__ inline void control(int batch,int share,int op) {',r'''    __aicore__ inline void exactOrder(int af,int bf,int co,int sa,int sb) {
        int steps=K/L;
        int adv=style==5?min(3*steps,S-1):1;
        int s=top;
        for(int j=0;j<adv;j++)
            fetch(af+(j>=steps?sa:0),bf+((j<steps||j>=steps*2)?sb:0),(j%steps)*L);
        for(int i=0;i<3*steps;i++) {
            int j=i+adv;
            if(j<3*steps) fetch(af+(j>=steps?sa:0),bf+((j<steps||j>=steps*2)?sb:0),(j%steps)*L);
            WaitFlag<HardEvent::MTE2_MTE1>(s);
            for(int w=0;w<L;w+=TK)
                inner(s,w,w,i==0&&w==0,i+1==3*steps&&w+TK==L,w+TK==L);
            s=(s+1==S?0:s+1);
        }
        retire(co);
    }
    __aicore__ inline void control(int batch,int share,int op) {
        bool global3=op==3&&order>128;
        if(global3) order-=128;''')
sub('plane.inc','            planeTile(af,bf,co,na,nb,op);',
    '''            if(global3) exactOrder(af,bf,co,na,nb);
            else planeTile(af,bf,co,na,nb,op);''')
for file in ['plane.inc','repack.hpp','host_v2.inc']:
    print(file,hashlib.sha256((p/file).read_bytes()).hexdigest())
