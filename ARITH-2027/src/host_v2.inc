#include "aclrtlaunch_ar_cube.h"
#include "aclrtlaunch_ar_overlap.h"
#include "aclrtlaunch_ar_pack.h"
#include "aclrtlaunch_ar_ctrl.h"
#include "aclrtlaunch_ar_merge.h"
#include "aclrtlaunch_ar_range.h"
#include "aclrtlaunch_ar_factor.h"
#include "aclnnop/aclnn_mm.h"
struct PlanV2 {
    int version,m,n,k,batch,share,cores,alg,bm,bn,layout,depth,stages,group,sw,chunk,native,scope,stripe,style,protect,pa,pb;
    float a,inv;
};
extern "C" size_t available() {
    size_t f,t;
    CK(aclrtGetMemInfo(ACL_HBM_MEM,&f,&t));
    return f;
}
extern "C" void poison(void *x,size_t bytes) { CK(aclrtMemset(x,bytes,255,bytes)); }
static aclTensor* mat_tensor(void *p,int m,int n,aclDataType dtype) {
    int64_t shape[]={m,n},strides[]={n,1};
    return aclCreateTensor(shape,2,dtype,strides,0,ACL_FORMAT_ND,shape,2,p);
}
static float phases[6];
extern "C" void phase_times(float *out) { std::copy(phases,phases+6,out); }
extern "C" void measure2(PlanV2 *desc,Byte **buf,int nw,int reps,double *times) {
    const auto [version,m,n,k,batch,share,cores,alg,bm,bn,layout,depth,stages,group,sw,chunk,native,scope,stripe,style,protect,pa,pb,a,inv]=*desc;
    if(version!=3) std::abort();
    auto x=buf[0],y=buf[1],z=buf[2],p=buf[3],q=buf[4];
    const int na=m*k*(share==1?1:batch),nb=n*k*(share==2?1:batch),nc=m*n*batch;
    const bool ra=layout==1||layout>=3,rb=layout==1||layout==2||layout>=4;
    const bool encode=!native&&alg>0;
    auto aa=(encode||ra)?p:x,bb=(encode||rb)?q:y;
    auto factors=protect?buf[8]:nullptr;
    auto scaleTable=[&]() {
        if(protect==1) CK(ACLRT_LAUNCH_KERNEL(ar_range)(2*cores,stream,x,y,factors,na,nb));
        if(protect) CK(ACLRT_LAUNCH_KERNEL(ar_factor)(1,stream,factors,2*cores,protect,pa,pb));
    };
    auto subpack=[&](aclrtStream str,int row,int nr,int col,int nc1){
        CK(ACLRT_LAUNCH_KERNEL(ar_pack)(2*cores,str,x,y,p,q,nr*k,nc1*k,k,n,bm,bn,depth,layout,alg,chunk,native,a,inv,row*k,col*k,nullptr));
    };
    auto gemm=[&](int row,int nr,int col,int nc1){
        CK(ACLRT_LAUNCH_KERNEL(ar_cube)(cores,stream,aa,bb,z,m,n,k,batch,share,alg,bm,bn,layout,depth,stages,group,sw+4*style,row,nr,col,nc1));
    };
    bool markers=stripe<0&&buf[5]&&scope==0;
    auto waves=[&](){
        int rows=(-stripe)&65535,cols=(-stripe)>>16;
        subpack(stream,0,rows,0,cols);
        CK(aclrtRecordEvent(gate[0],stream));
        CK(aclrtStreamWaitEvent(aux,gate[0]));
        if(markers) CK(aclrtRecordEvent(gate[5],aux));
        subpack(aux,0,0,cols,n-cols);
        if(markers) CK(aclrtRecordEvent(gate[6],aux));
        CK(aclrtRecordEvent(gate[1],aux));
        subpack(aux,rows,m-rows,0,0);
        if(markers) CK(aclrtRecordEvent(gate[7],aux));
        CK(aclrtRecordEvent(gate[2],aux));
        gemm(0,rows,0,cols);
        if(markers) CK(aclrtRecordEvent(gate[3],stream));
        CK(aclrtStreamWaitEvent(stream,gate[1]));
        gemm(0,rows,cols,n-cols);
        if(markers) CK(aclrtRecordEvent(gate[4],stream));
        CK(aclrtStreamWaitEvent(stream,gate[2]));
        gemm(rows,m-rows,0,n);
    };
    auto pack=[&](){
        if(protect) scaleTable();
        if(encode||layout!=0)
            CK(ACLRT_LAUNCH_KERNEL(ar_pack)(2*cores,stream,x,y,p,q,na,nb,k,n,bm,bn,depth,layout,alg,chunk,native,a,inv,0,0,factors));
    };
    auto products=[&](){
        int d=depth/2;
        auto out=alg>=6?buf[6]:z;
        if(alg!=6) CK(ACLRT_LAUNCH_KERNEL(ar_ctrl)(cores,stream,p,q,out,m,n,k,batch,share,alg,bm,bn,layout,d,stages,group,sw+4*style));
        else CK(ACLRT_LAUNCH_KERNEL(ar_cube)(cores,stream,p,q,out,m,n,k,batch,share,1,bm,bn,layout,d,stages,group,sw+4*style,0,m,0,n));
        if(alg>=6) CK(ACLRT_LAUNCH_KERNEL(ar_cube)(cores,stream,p+2ul*na,q+2ul*nb,z,m,n,k,batch,share,1,bm,bn,layout,d,stages,group,sw+4*style,0,m,0,n));
    };
    auto finishProduct=[&](){
        auto dest=scope==5?buf[7]:z;
        CK(ACLRT_LAUNCH_KERNEL(ar_merge)(2*cores,stream,z,alg>=6?buf[6]:z,dest,nc,alg,1.0f/inv,8192,factors));
    };
    aclTensor *va=nullptr,*vb=nullptr,*vc=nullptr;
    aclOpExecutor *ex=nullptr;
    uint64_t bytes=0;
    void *ws=nullptr,*hx=nullptr,*hy=nullptr,*hz=nullptr;
    if(alg<0) {
        auto typ=native?ACL_FLOAT16:ACL_FLOAT;
        va=mat_tensor(x,m,k,typ); vb=mat_tensor(y,k,n,typ); vc=mat_tensor(z,m,n,ACL_FLOAT);
        if(alg==-1) CK(aclnnMatmulGetWorkspaceSize(va,vb,vc,0,&bytes,&ex));
        else CK(aclnnMmGetWorkspaceSize(va,vb,vc,0,&bytes,&ex));
        CK(aclSetAclOpExecutorRepeatable(ex));
        if(bytes) ws=reserve_gm(bytes);
    }
    const size_t naB=na*(native?2ul:4ul),nbB=nb*(native?2ul:4ul),ncB=nc*4ul;
    if(scope==3) {
        CK(aclrtMallocHost(&hx,naB)); CK(aclrtMallocHost(&hy,nbB)); CK(aclrtMallocHost(&hz,ncB));
        download(hx,x,naB); download(hy,y,nbB);
        memset(hz,0,ncB);
    }
    if((scope==1||scope==4||scope==5)&&alg>=0) pack();
    if(scope==5) { if(alg>=3) products(); else gemm(0,m,0,n); }
    CK(aclrtSynchronizeStream(stream));
    using Clock=std::chrono::steady_clock;
    for(int s=-nw;s<reps;s++) {
        auto start=Clock::now();
        if(scope==3) {
            CK(aclrtMemcpyAsync(x,naB,hx,naB,ACL_MEMCPY_HOST_TO_DEVICE,stream));
            CK(aclrtMemcpyAsync(y,nbB,hy,nbB,ACL_MEMCPY_HOST_TO_DEVICE,stream));
        } else CK(aclrtRecordEvent(ev[0],stream));
        if(alg<0) {
            if(alg==-1) CK(aclnnMatmul(ws,bytes,ex,stream));
            else CK(aclnnMm(ws,bytes,ex,stream));
        } else if(scope==6) {
            scaleTable();
        } else if(alg>=3) {
            if(scope==0||scope==2||scope==3) pack();
            if(scope!=2&&scope!=5) products();
            if((alg>=6||protect)&&scope!=2&&scope!=4) finishProduct();
        } else if(stripe<0) {
            waves();
        } else if(stripe) {
            CK(ACLRT_LAUNCH_KERNEL(ar_overlap)(cores,stream,x,y,z,p,q,m,n,k,alg,layout,depth,stages,group,sw+4*style,chunk,native,stripe,a,inv,buf[5]));
        } else {
            if(scope==0||scope==2||scope==3) pack();
            if(scope!=2&&scope!=5) gemm(0,m,0,n);
            if(protect&&scope!=2&&scope!=4) finishProduct();
        }
        if(scope==3) CK(aclrtMemcpyAsync(hz,ncB,z,ncB,ACL_MEMCPY_DEVICE_TO_HOST,stream));
        else CK(aclrtRecordEvent(ev[1],stream));
        CK(aclrtSynchronizeStream(stream));
        double wall=std::chrono::duration<double,std::micro>(Clock::now()-start).count();
        if(s>=0) {
            float ms=0;
            if(scope!=3) CK(aclrtEventElapsedTime(&ms,ev[0],ev[1]));
            times[s]=scope==3?wall:ms*1000.;
            if(markers) {
                CK(aclrtSynchronizeStream(aux));
                for(int i=0;i<5;i++) {
                    float v=0;
                    CK(aclrtEventElapsedTime(&v,(i==1||i==2)?gate[5]:ev[0],gate[(i==1||i==2)?i+5:i]));
                    phases[i]=v*1000;
                }
                phases[5]=ms*1000.f;
            }
        }
    }
    if(alg<0) {
        CK(aclDestroyAclOpExecutor(ex)); aclDestroyTensor(va); aclDestroyTensor(vb); aclDestroyTensor(vc);
        if(ws) release_gm(ws);
    }
    if(scope==3) { CK(aclrtFreeHost(hx)); CK(aclrtFreeHost(hy)); CK(aclrtFreeHost(hz)); }
}
