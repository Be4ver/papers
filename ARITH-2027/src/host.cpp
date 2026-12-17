#include "acl/acl.h"
#include "aclrtlaunch_mpg_mat.h"
#include "aclrtlaunch_mpg_layout.h"
#include "aclrtlaunch_mpg_fused.h"
#include "aclrtlaunch_mpg_pack.h"
#include "aclnnop/aclnn_matmul.h"
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <algorithm>
#define CK(x) do { auto rc=(x); if(rc){fprintf(stderr,"ACL failure %d line %d: %s\n",int(rc),__LINE__,#x);std::exit(3);} } while(0)
using Byte=unsigned char;
static aclrtStream stream;
static aclrtEvent ev[2];
static int device;
static aclrtStream aux=nullptr;
static aclrtEvent gate[8]={};
extern "C" void start(int id) {
    device=id;
    CK(aclInit(nullptr)); CK(aclrtSetDevice(id)); CK(aclrtCreateStream(&stream));
    if(const char *sec=std::getenv("LAB_TIMEOUT")) CK(aclrtSetOpExecuteTimeOut(std::atoi(sec)));
    for(auto &e:ev) CK(aclrtCreateEvent(&e));
    CK(aclrtCreateStream(&aux));
    for(auto &e:gate) CK(aclrtCreateEvent(&e));
    size_t f,t;
    CK(aclrtGetMemInfo(ACL_HBM_MEM,&f,&t));
    fprintf(stderr,"ACL %d %s available HBM %.1f MiB\n",id,aclrtGetSocName(),f/1048576.);
}
extern "C" void finish() {
    CK(aclrtSynchronizeStream(stream));
    CK(aclrtSynchronizeStream(aux));
    for(auto e:gate) CK(aclrtDestroyEvent(e));
    CK(aclrtDestroyStream(aux));
    for(auto e:ev) CK(aclrtDestroyEvent(e));
    CK(aclrtDestroyStream(stream)); CK(aclrtResetDevice(device)); CK(aclFinalize());
}
extern "C" void* reserve_gm(size_t bytes) {
    void* p; CK(aclrtMalloc(&p,bytes,ACL_MEM_MALLOC_HUGE_FIRST)); return p;
}
extern "C" void release_gm(void *p) { CK(aclrtFree(p)); }
extern "C" void upload(void* d,void* h,size_t bytes) { CK(aclrtMemcpy(d,bytes,h,bytes,ACL_MEMCPY_HOST_TO_DEVICE)); }
extern "C" void download(void* h,void* d,size_t bytes) { CK(aclrtMemcpy(h,bytes,d,bytes,ACL_MEMCPY_DEVICE_TO_HOST)); }

struct Plan {
    int m,n,k,batch,share,cores,alg,tm,tn,group,order,chunk,scope,repeat,stripe,rm,rn,rk;
    float a,inv;
};
static aclTensor* tensor(void* p,int r,int c) {
    int64_t shape[]={r,c},strides[]={c,1};
    return aclCreateTensor(shape,2,ACL_FLOAT,strides,0,ACL_FORMAT_ND,shape,2,p);
}
extern "C" void measure(Plan *desc,Byte **buf,int nw,int count,double *times) {
    const auto [m,n,k,batch,share,cores,alg,tm,tn,group,order,chunk,scope,repeat,stripe,rm,rn,rk,a,inv]=*desc;
    Byte *x=buf[0],*y=buf[1],*z=buf[2],*p=buf[3],*q=buf[4];
    const int na=m*k*(share==1?1:batch),nb=n*k*(share==2?1:batch),nc=m*n*batch;
    const bool odd=m!=rm||n!=rn||k!=rk;
    const bool scale=buf[9]!=nullptr;
    const bool adapt=(odd||scale)&&alg!=5;
    Byte *rx=(odd||scale)?buf[6]:x,*ry=(odd||scale)?buf[7]:y,*rz=odd?buf[8]:z;
    const int ra=odd?rm*rk:na,rb=odd?rk*rn:nb,rcount=odd?rm*rn:nc;
    auto layout=[&](bool post){
        CK(ACLRT_LAUNCH_KERNEL(mpg_layout)(2*cores,stream,post?z:rx,ry,post?rz:x,y,buf[9],
                       rm,rn,rk,(scale?2:((m-rm>=16||n-rn>=16||k-rk>=16)?4:0))+int(post)));
    };
    const int mode=alg==8?3:((alg==4||alg==7)?2:alg);
    aclTensor *aa=nullptr,*bb=nullptr,*cc=nullptr;
    aclOpExecutor *ex=nullptr;
    uint64_t bytes=0;
    void *ws=nullptr,*hx=nullptr,*hy=nullptr,*hz=nullptr;
    if(alg==5) {
        aa=tensor(rx,rm,rk); bb=tensor(ry,rk,rn); cc=tensor(rz,rm,rn);
        CK(aclnnMatmulGetWorkspaceSize(aa,bb,cc,0,&bytes,&ex));
        CK(aclSetAclOpExecutorRepeatable(ex));
        if(bytes) ws=reserve_gm(bytes);
    }
    if(scope==3) {
        CK(aclrtMallocHost(&hx,ra*4)); CK(aclrtMallocHost(&hy,rb*4)); CK(aclrtMallocHost(&hz,rcount*4));
        download(hx,rx,ra*4); download(hy,ry,rb*4);
        memset(hz,0,rcount*4);
    }
    const bool prepared=alg||order>=100;
    auto pack=[&](Byte* xx,Byte* yy,int side){
        CK(ACLRT_LAUNCH_KERNEL(mpg_pack)(2*cores,stream,xx,yy,p,q,na,nb,mode,a,inv,chunk,side,alg==7?-k:(order>=100?k:0),order>=100?n:0));
    };
    if(adapt&&scope==1) layout(false);
    if(scope==1&&prepared&&alg!=5&&alg!=6) pack(x,y,0);
    CK(aclrtSynchronizeStream(stream));
    using Clock=std::chrono::steady_clock;
    for(int s=-nw;s<count;s++) {
        auto t0=Clock::now();
        if(scope==3) {
            CK(aclrtMemcpyAsync(rx,ra*4,hx,ra*4,ACL_MEMCPY_HOST_TO_DEVICE,stream));
            CK(aclrtMemcpyAsync(ry,rb*4,hy,rb*4,ACL_MEMCPY_HOST_TO_DEVICE,stream));
        } else CK(aclrtRecordEvent(ev[0],stream));
        for(int it=0;it<repeat;it++) {
            auto xx=x+(scope==5?it*na*4:0),yy=y+(scope==4?it*nb*4:0);
            if(adapt&&scope!=1) layout(false);
            if(alg==6) {
                CK(ACLRT_LAUNCH_KERNEL(mpg_fused)(cores,stream,xx,yy,z,p,q,m,n,k,tm,tn,group,order,a,inv,chunk,stripe,buf[5]));
                if(adapt) layout(true);
                continue;
            }
            if(alg==5) {
                CK(aclnnMatmul(ws,bytes,ex,stream));
                continue;
            }
            if(prepared&&scope!=1) {
                if(it==0||scope<4) pack(xx,yy,0);
                else if(scope==4||scope==5) pack(xx,yy,scope==4?2:1);
            }
            if(scope!=2) CK(ACLRT_LAUNCH_KERNEL(mpg_mat)(cores,stream,prepared?p:xx,prepared?q:yy,z,
                           m,n,alg==7?2*k:k,na,nb,batch,share,alg==7?1:alg,tm,tn,group,order));
            if(adapt&&scope!=1&&scope!=2) layout(true);
        }
        if(scope==3) CK(aclrtMemcpyAsync(hz,rcount*4,rz,rcount*4,ACL_MEMCPY_DEVICE_TO_HOST,stream));
        else CK(aclrtRecordEvent(ev[1],stream));
        CK(aclrtSynchronizeStream(stream));
        double wall=std::chrono::duration<double,std::micro>(Clock::now()-t0).count();
        if(s>=0) {
            float ms=0;
            if(scope!=3) CK(aclrtEventElapsedTime(&ms,ev[0],ev[1]));
            times[s]=(scope==3?wall:ms*1000.)/repeat;
        }
    }
    if(alg==5) {
        CK(aclDestroyAclOpExecutor(ex));
        aclDestroyTensor(aa);aclDestroyTensor(bb);aclDestroyTensor(cc);
        if(ws) release_gm(ws);
    }
    if(scope==3) { CK(aclrtFreeHost(hx)); CK(aclrtFreeHost(hy)); CK(aclrtFreeHost(hz)); }
}
#include "host_v2.inc"
