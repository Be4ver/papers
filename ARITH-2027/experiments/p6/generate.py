from pathlib import Path
import hashlib,shutil
p=Path('tmp/p6src')
p.mkdir(exist_ok=True,parents=True)
shutil.copy2('CMakeLists.txt',p)
p=p/'src'
p.mkdir(exist_ok=True)
for f in Path('src').glob('*'):
    if f.is_file() and f.suffix in ('.hpp','.cpp','.inc'):shutil.copy2(f,p)
def sub(s,x,y):
    assert s.count(x)==1,(s.count(x),x)
    return s.replace(x,y)
f=p/'repack.hpp'
x=f.read_text()
x=sub(x,'        bool planes=alg_>=3;',r'''        bool planes=alg_>=3;
        const bool skew=alg_==2 && a<0.0f;
        const bool first=skew && (right==(inv<0.f));
        const float coef=skew?-a:a;
        const float power=inv>0.f?inv:-inv;
        const float lambda=skew?(1.0f/(1.0f-coef)):1.0f;
        const float mult=skew?(first?lambda/power:power):inv;''')
x=sub(x,'            if(mode==2) {\n                Muls(t,v,a,len);',
'            if(mode==2&&!first) {\n                Muls(t,v,coef,len);')
x=sub(x,'                    if(mode==2) {\n                        Muls(t,t,a,len);',
'                    if(mode==2&&(!skew||first)) {\n                        Muls(t,t,coef,len);')
x=sub(x,'                    if(mode==2||mode==7) {\n                        Muls(t,t,inv,len);',
'                    if((mode==2&&mult!=1.0f)||mode==7) {\n                        Muls(t,t,mult,len);')
f.write_text(x)
print(hashlib.sha256(f.read_bytes()).hexdigest())
