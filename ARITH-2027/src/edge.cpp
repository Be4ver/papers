// Optional driver for tight, nonaligned inputs, same device archive as the release.
// The extra two layout calls take place inside each pair of events.
#include "host.cpp"
extern "C" void edge(int n,int p,int alg,Byte **buf,int nw,int reps,double *out) {
    if(n<1||n>10240||n%16==0||p!=((n+127)/128)*128||alg<0||alg>2)std::abort();
    Byte *x=buf[0],*y=buf[1],*z=buf[2],*a=buf[3],*b=buf[4],*rx=buf[6],*ry=buf[7],*rz=buf[8];
    if(!rx||!ry||!rz) std::abort();
    int dl=alg==2?256:128,lay=alg?1:0;
    int chunk=(alg==2?4096:8192)+((alg==2?7:3)<<16);
    CK(aclrtSynchronizeStream(stream));
    for(int i=-nw;i<reps;i++) {
        CK(aclrtRecordEvent(ev[0],stream));
        CK(ACLRT_LAUNCH_KERNEL(mpg_layout)(40,stream,rx,ry,x,y,nullptr,n,n,n,4));
        if(alg) CK(ACLRT_LAUNCH_KERNEL(ar_pack)(40,stream,x,y,a,b,p*p,p*p,p,p,128,128,dl,lay,alg,chunk,
                          0,127.f/128.f,8.015670776367188f,0,0,nullptr));
        CK(ACLRT_LAUNCH_KERNEL(ar_cube)(20,stream,alg?a:x,alg?b:y,z,p,p,p,1,0,alg,128,128,lay,dl,2,8,8,0,p,0,p));
        CK(ACLRT_LAUNCH_KERNEL(mpg_layout)(40,stream,z,ry,rz,y,nullptr,n,n,n,5));
        CK(aclrtRecordEvent(ev[1],stream));
        CK(aclrtSynchronizeStream(stream));
        if(i>=0) {
            float ms=0; CK(aclrtEventElapsedTime(&ms,ev[0],ev[1]));
            out[i]=ms*1000.;
        }
    }
}
